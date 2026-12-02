#!/usr/bin/env python3
"""Focused tests for lifecycle scope, hashes, and score-artifact validation helpers."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).with_name("lifecycle_state.py")
SPEC = importlib.util.spec_from_file_location("lifecycle_state", SCRIPT)
lifecycle_state = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lifecycle_state)


def assessment_fixture(skill_id="api-testing-strategy", attempt_id="attempt-1"):
    source_path = ".claude/skills/{}/SKILL.md".format(skill_id)
    second_path = ".claude/skills/{}/references/guide.md".format(skill_id)
    evidence = [{"path": source_path, "line": 5}, {"path": second_path, "line": 11}]
    finding = {
        "findingId": "{}-F01".format(skill_id),
        "criterionRef": "manual-1",
        "priority": "P2",
        "scoreImpact": -1,
        "proposedRemediation": "Clarify the approval boundary.",
        "expectedOutcome": "SMEs can distinguish proposal approval from tool permission.",
        "affectedPaths": [source_path],
        "evidence": evidence,
    }
    return {
        "skillId": skill_id,
        "attemptId": attempt_id,
        "sectionScores": dict(lifecycle_state.WEIGHTS),
        "totalScore": 100,
        "grade": "A",
        "manualCriteria": [{
            "criterionId": "manual-1",
            "status": "not_met",
            "evidence": evidence,
        }],
        "findings": [finding],
    }


def baseline_report_fixture(assessment):
    checker_exit = assessment.get("checkerExitCode", 0)
    rows = [
        "# Skill Assessment and Remediation",
        "",
        "## Baseline assessment",
        "| Detail | Result |",
        "|---|---|",
        "| **Baseline score** | **{}/100** |".format(
            lifecycle_state.number_text(assessment["totalScore"])
        ),
        "| **Baseline grade** | **{}** |".format(assessment["grade"]),
        "",
        "### Baseline checker execution",
        "| Detail | Result |",
        "|---|---|",
        "| **Exit code** | {} |".format(checker_exit),
        "| **Checks passed** | 0 |",
        "| **Checks failed** | 0 |",
        "| **Checks warned** | 0 |",
        "",
        "### Baseline section scores",
        "| Section | Score | Weight |",
        "|---|---:|---:|",
    ]
    for section, weight in lifecycle_state.WEIGHTS.items():
        rows.append("| {} | {} | {} |".format(
            section, assessment["sectionScores"][section], weight
        ))
    rows.extend([
        "",
        "### Findings and evidence",
        "| Finding ID / check | Result | Evidence | Score impact |",
        "|---|---|---|---:|",
    ])
    for finding in assessment["findings"]:
        evidence_text = "; ".join(
            "{}:{}".format(item["path"], item["line"]) for item in finding["evidence"]
        )
        rows.append("| {} | not_met | {} | {} |".format(
            finding["criterionRef"], evidence_text, finding["scoreImpact"]
        ))
    rows.extend([
        "",
        "## Remediation proposals",
        "| Finding | Priority | Proposed change | Expected outcome |",
        "|---|---|---|---|",
    ])
    for finding in assessment["findings"]:
        rows.append("| {} | {} | {}: {} | {} |".format(
            finding["findingId"],
            finding["priority"],
            ", ".join(finding["affectedPaths"]),
            finding["proposedRemediation"],
            finding["expectedOutcome"],
        ))
    return "\n".join(rows)


def post_assessment_fixture():
    assessment = assessment_fixture()
    checker = {
        "checks": [
            {"id": "CHECK-PASS", "status": "pass"},
            {"id": "CHECK-FAIL", "status": "fail"},
            {"id": "CHECK-WARN", "status": "warn"},
        ],
    }
    for check_id, status in (("CHECK-FAIL", "fail"), ("CHECK-WARN", "warn")):
        assessment["findings"].append({
            "findingId": "api-testing-strategy-{}".format(check_id),
            "criterionRef": check_id,
            "priority": "P2",
            "scoreImpact": -1,
            "proposedRemediation": "Address {}.".format(check_id),
            "expectedOutcome": "{} is resolved.".format(check_id),
            "affectedPaths": [".claude/skills/api-testing-strategy/SKILL.md"],
            "evidence": [{"path": ".claude/skills/api-testing-strategy/SKILL.md", "line": 5}],
        })

    rows = [
        "# Skill Assessment and Remediation",
        "",
        "## Post-remediation assessment",
        "| Detail | Result |",
        "|---|---|",
        "| **Revised measured score** | **100/100** |",
        "| **Revised measured grade** | **A** |",
        "| **Checker result** | exit code 1; 1 failure; 1 warning |",
        "",
        "### Baseline versus revised section scores",
        "| # | Section | Baseline | Revised | Change |",
        "|---|---|---:|---:|---:|",
    ]
    for section, score in assessment["sectionScores"].items():
        rows.append("| 1 | {} | {} | {} | 0 |".format(section, score, score))

    evidence_text = ".claude/skills/api-testing-strategy/SKILL.md:5"
    rows.extend([
        "",
        "### Findings and evidence",
        "| Finding ID / check | Result | Evidence | Score impact |",
        "|---|---|---|---:|",
        "| manual-1 | not_met | .claude/skills/api-testing-strategy/SKILL.md:5; "
        ".claude/skills/api-testing-strategy/references/guide.md:11 | -1 |",
        "| CHECK-PASS | pass | {} | 0 |".format(evidence_text),
        "| CHECK-FAIL | fail | {} | -1 |".format(evidence_text),
        "| CHECK-WARN | warn | {} | -1 |".format(evidence_text),
        "",
        "## Remediation proposals",
        "| Finding | Priority | Proposed change | Expected outcome |",
        "|---|---|---|---|",
    ])
    for finding in assessment["findings"]:
        rows.append("| {} | {} | {}: {} | {} |".format(
            finding["findingId"],
            finding["priority"],
            ", ".join(finding["affectedPaths"]),
            finding["proposedRemediation"],
            finding["expectedOutcome"],
        ))

    return assessment, checker, {"stage": "post", "checkerExitCode": 1}, "\n".join(rows)


def comparison_fixture():
    baseline_sections = {
        "Structure & naming": 8,
        "Frontmatter": 10,
        "Description quality": 12,
        "Body sections": 15,
        "Instruction quality": 10,
        "Scripts": 8,
        "Security & safety": 7,
    }
    post_sections = {
        "Structure & naming": 9,
        "Frontmatter": 12,
        "Description quality": 16,
        "Body sections": 16,
        "Instruction quality": 12,
        "Scripts": 9,
        "Security & safety": 6,
    }
    comparison = {
        "baselineSections": baseline_sections,
        "postSections": post_sections,
        "sectionDeltas": {
            section: post_sections[section] - baseline_sections[section]
            for section in lifecycle_state.WEIGHTS
        },
        "baselineTotal": sum(baseline_sections.values()),
        "postTotal": sum(post_sections.values()),
        "totalDelta": sum(post_sections.values()) - sum(baseline_sections.values()),
        "baselineGrade": "C",
        "postGrade": "B",
    }
    return {"api-testing-strategy": comparison}


def comparison_report_fixture(comparisons):
    rows = [
        "# Post-remediation comparison",
        "",
        "## Overall score comparison",
        "| Skill | Baseline score | Revised score | Score delta | Baseline grade | Revised grade |",
        "|---|---:|---:|---:|---|---|",
    ]
    for skill_id, comparison in comparisons.items():
        rows.append("| {} | {}/100 | {}/100 | {} | {} | {} |".format(
            skill_id,
            lifecycle_state.number_text(comparison["baselineTotal"]),
            lifecycle_state.number_text(comparison["postTotal"]),
            lifecycle_state.number_text(comparison["totalDelta"]),
            comparison["baselineGrade"],
            comparison["postGrade"],
        ))
    rows.extend([
        "",
        "## Section score comparison",
        "| Skill | Section | Baseline score | Revised score | Score delta |",
        "|---|---|---:|---:|---:|",
    ])
    for skill_id, comparison in comparisons.items():
        for section in lifecycle_state.WEIGHTS:
            rows.append("| {} | {} | {} | {} | {} |".format(
                skill_id,
                section,
                lifecycle_state.number_text(comparison["baselineSections"][section]),
                lifecycle_state.number_text(comparison["postSections"][section]),
                lifecycle_state.number_text(comparison["sectionDeltas"][section]),
            ))
    return "\n".join(rows)


def build_legacy_run(root, run_id):
    skills_root = root / ".claude" / "skills"
    for skill_id in lifecycle_state.TARGET_IDS:
        target = skills_root / skill_id
        target.mkdir(parents=True, exist_ok=True)
        (target / "SKILL.md").write_text("# {}\n".format(skill_id), encoding="utf-8")
    target = skills_root / "api-testing-strategy"
    (target / "references").mkdir()
    (target / "references" / "guide.md").write_text("Guide.\n", encoding="utf-8")

    manifest = lifecycle_state.make_manifest(run_id)
    run_directory = lifecycle_state.RUNS_ROOT / run_id
    attempt_id = "20261127T162717Z-2bf9c552"
    attempt_directory = (
        run_directory / "skills" / "api-testing-strategy" / "attempts" / attempt_id
    )
    attempt_directory.mkdir(parents=True)

    assessment = assessment_fixture()
    assessment["sectionScores"]["Body sections"] = 3
    assessment["totalScore"] = 83
    assessment["grade"] = "B"
    checker = {
        "skill": str(target),
        "checks": [],
        "failures": 0,
        "warnings": 0,
    }
    attempt = {
        "attemptId": attempt_id,
        "stage": "baseline",
        "state": "IN_PROGRESS",
        "phase": "COMPLETED",
        "checkerExitCode": 0,
        "checkerJson": (
            "skills/api-testing-strategy/attempts/{}/checker.json".format(attempt_id)
        ),
        "stderr": (
            "skills/api-testing-strategy/attempts/{}/stderr.txt".format(attempt_id)
        ),
        "assessmentJson": (
            "skills/api-testing-strategy/attempts/{}/assessment.json".format(attempt_id)
        ),
        "report": (
            "skills/api-testing-strategy/attempts/{}/baseline-report-validated.md".format(
                attempt_id
            )
        ),
        "failureCount": 0,
        "warningCount": 0,
    }
    assessment["attemptId"] = attempt_id
    assessment_path = attempt_directory / "assessment.json"
    report_path = attempt_directory / "baseline-report-validated.md"
    report = baseline_report_fixture(assessment)
    lifecycle_state.write_json(attempt_directory / "checker.json", checker)
    (attempt_directory / "stderr.txt").write_text("", encoding="utf-8")
    lifecycle_state.write_json(assessment_path, assessment)
    report_path.write_text(report, encoding="utf-8")
    lifecycle_state.write_json(attempt_directory / "attempt.json", {
        "exitCode": 0,
        "failureCount": 0,
        "warningCount": 0,
    })

    baseline = {
        "attemptId": attempt_id,
        "assessmentJson": attempt["assessmentJson"],
        "report": attempt["report"],
        "sectionScores": assessment["sectionScores"],
        "totalScore": 83,
        "grade": "B",
    }
    api_item = {
        "state": "COMPLETED",
        "attempts": [attempt],
        "baseline": baseline,
        "blockReason": None,
    }
    findings = {}
    for finding in assessment["findings"]:
        entry = dict(finding)
        entry.update({
            "skillId": "api-testing-strategy",
            "baselineAttemptId": attempt_id,
            "proposalSha256": lifecycle_state.proposal_hash(finding),
            "decision": "PENDING",
            "decisionHistory": [],
            "approvedProposalSha256": None,
            "customRemediation": None,
            "changePlanApproval": None,
            "implementationStatus": "NOT_AUTHORIZED",
            "implementation": None,
        })
        findings[finding["findingId"]] = entry
    progress = {
        "schemaVersion": 1,
        "runId": run_id,
        "manifestSha256": manifest["manifestSha256"],
        "workflowPhase": "AWAITING_NEXT_SKILL",
        "baselineComplete": False,
        "remediationGate": "LOCKED",
        "active": None,
        "skills": {
            skill_id: (
                api_item if skill_id == "api-testing-strategy" else {
                    "state": "NOT_STARTED",
                    "attempts": [],
                    "baseline": None,
                    "blockReason": None,
                }
            )
            for skill_id in lifecycle_state.TARGET_IDS
        },
        "findings": findings,
        "postAssessments": {},
    }
    run_directory.mkdir(parents=True, exist_ok=True)
    lifecycle_state.write_json(run_directory / "manifest.json", manifest)
    lifecycle_state.write_json(run_directory / "progress.json", progress)
    return run_directory, attempt_directory, progress


def build_v2_applied_run(root, run_id):
    run_directory, attempt_directory, _ = build_legacy_run(root, run_id)
    assessment_path = attempt_directory / "assessment.json"
    assessment = lifecycle_state.read_json(assessment_path)
    first = assessment["findings"][0]
    first.update({
        "findingId": "api-testing-strategy-B1",
        "proposedRemediation": "Add the approved When to use section.",
        "expectedOutcome": "The skill has clear API-testing triggers and scope.",
    })
    second = dict(first, findingId="api-testing-strategy-B2",
                  proposedRemediation="Add prerequisites.",
                  expectedOutcome="Required API-testing setup is clear.")
    assessment["findings"] = [first, second]
    lifecycle_state.write_json(assessment_path, assessment)
    (attempt_directory / "baseline-report-validated.md").write_text(
        baseline_report_fixture(assessment), encoding="utf-8"
    )

    progress_path = run_directory / "progress.json"
    progress = lifecycle_state.read_json(progress_path)
    progress["findings"] = {}
    for finding in assessment["findings"]:
        entry = dict(finding)
        entry.update({
            "skillId": "api-testing-strategy",
            "baselineAttemptId": assessment["attemptId"],
            "proposalSha256": lifecycle_state.proposal_hash(finding),
            "decision": "PENDING",
            "decisionHistory": [],
            "approvedProposalSha256": None,
            "customRemediation": None,
            "changePlanApproval": None,
            "implementationStatus": "NOT_AUTHORIZED",
            "implementation": None,
        })
        progress["findings"][finding["findingId"]] = entry
    lifecycle_state.write_json(progress_path, progress)

    with contextlib.redirect_stdout(io.StringIO()):
        lifecycle_state.migrate_run(run_id)
    target_path = ".claude/skills/api-testing-strategy/SKILL.md"
    target = root / target_path
    _, _, migrated = lifecycle_state.load_run(run_id)
    finding = migrated["findings"]["api-testing-strategy-B1"]
    with contextlib.redirect_stdout(io.StringIO()):
        lifecycle_state.record_decision(
            run_id, finding["findingId"], "APPROVE", "Approved B1", ""
        )
    _, _, migrated = lifecycle_state.load_run(run_id)
    finding = migrated["findings"]["api-testing-strategy-B1"]
    plan = {
        "findingId": finding["findingId"],
        "proposalSha256": finding["approvedProposalSha256"],
        "changes": [{
            "path": target_path,
            "beforeSha256": lifecycle_state.sha256(target.read_bytes()),
            "content": "# api-testing-strategy\n\n## When to use\nUse for API tests.\n",
        }],
    }
    plan_path = (
        "skills/api-testing-strategy/implementation/api-testing-strategy-B1/change-plan.json"
    )
    plan_file = run_directory / plan_path
    plan_file.parent.mkdir(parents=True, exist_ok=True)
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    plan_hash = lifecycle_state.sha256(plan_file.read_bytes())
    with contextlib.redirect_stdout(io.StringIO()):
        lifecycle_state.approve_plan(
            run_id, finding["findingId"], plan_path, plan_hash, "Approved exact B1 plan"
        )
        lifecycle_state.apply_approved(run_id, finding["findingId"], plan_path)
        lifecycle_state.record_decision(
            run_id, "api-testing-strategy-B2", "APPROVE", "Approved B2 proposal", ""
        )

    checker_path = plan_file.parent / "checker.json"
    lifecycle_state.write_json(checker_path, {
        "skill": str(target.parent),
        "checks": [{"id": "B1", "status": "pass"}],
        "failures": 0,
        "warnings": 0,
    })
    _, _, migrated = lifecycle_state.load_run(run_id)
    b1 = migrated["findings"]["api-testing-strategy-B1"]
    b1["implementation"]["verification"] = {
        "status": "VERIFIED",
        "checkerJson": checker_path.relative_to(run_directory).as_posix(),
        "checkerSha256": lifecycle_state.sha256(checker_path.read_bytes()),
        "targetSha256": lifecycle_state.sha256(target.read_bytes()),
    }
    migrated["schemaVersion"] = 2
    migrated.pop("orchestration", None)
    lifecycle_state.write_json(progress_path, migrated)
    return run_directory, attempt_directory, checker_path, target


def plan_set_fixture(root, stale_second_plan=False):
    skill_id = "api-testing-strategy"
    target_path = ".claude/skills/{}/SKILL.md".format(skill_id)
    target = root / target_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("Baseline\n", encoding="utf-8")
    directory = root / "runs" / "plan-set-test"
    directory.mkdir(parents=True)
    first_content = "B1 result\n"
    second_content = "B1 and B2 result\n"
    findings = {}
    plan_entries = []
    plans = (
        ("B1", target.read_bytes(), first_content),
        ("B2", first_content.encode("utf-8"), second_content),
    )
    for suffix, before_content, content in plans:
        finding_id = "{}-{}".format(skill_id, suffix)
        proposal_digest = lifecycle_state.sha256((finding_id + "-proposal").encode("utf-8"))
        plan_relative = "skills/{}/{}-plan.json".format(skill_id, suffix.lower())
        before_hash = lifecycle_state.sha256(before_content)
        if stale_second_plan and suffix == "B2":
            before_hash = "0" * 64
        plan = {
            "findingId": finding_id,
            "proposalSha256": proposal_digest,
            "changes": [{
                "path": target_path,
                "beforeSha256": before_hash,
                "content": content,
            }],
        }
        plan_file = directory / plan_relative
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_file.write_text(json.dumps(plan), encoding="utf-8")
        plan_hash = lifecycle_state.sha256(plan_file.read_bytes())
        findings[finding_id] = {
            "findingId": finding_id,
            "skillId": skill_id,
            "decision": "APPROVE",
            "proposalSha256": proposal_digest,
            "approvedProposalSha256": proposal_digest,
            "implementationStatus": "READY",
            "affectedPaths": [target_path],
            "decisionHistory": [],
            "changePlanApproval": {
                "plan": plan_relative,
                "planSha256": plan_hash,
                "proposalSha256": proposal_digest,
            },
        }
        plan_entries.append({
            "findingId": finding_id,
            "changePlan": plan_relative,
            "planSha256": plan_hash,
        })
    plan_set_relative = "skills/{}/plan-set.json".format(skill_id)
    plan_set_file = directory / plan_set_relative
    plan_set_file.parent.mkdir(parents=True, exist_ok=True)
    plan_set_file.write_text(json.dumps({
        "schemaVersion": lifecycle_state.PLAN_SET_SCHEMA_VERSION,
        "runId": directory.name,
        "skillId": skill_id,
        "plans": plan_entries,
    }, indent=2), encoding="utf-8")
    set_hash = lifecycle_state.sha256(plan_set_file.read_bytes())
    for finding in findings.values():
        finding["changePlanApproval"]["authorizationSetSha256"] = set_hash
    progress = {
        "schemaVersion": lifecycle_state.PROGRESS_SCHEMA_VERSION,
        "runId": directory.name,
        "currentSkillId": skill_id,
        "workflowPhase": "REMEDIATION_REVIEW",
        "findings": findings,
        "orchestration": {
            "planSets": {
                set_hash: {
                    "planSet": plan_set_relative,
                    "planSetSha256": set_hash,
                    "status": "AUTHORIZED",
                    "findingIds": [entry["findingId"] for entry in plan_entries],
                    "plans": {},
                },
            },
        },
    }
    return directory, target, progress, plan_set_relative, set_hash


class LifecycleStateTests(unittest.TestCase):
    def test_skill_assigns_complete_lifecycle_responsibility_to_copilot_agent(self):
        skill_path = Path(__file__).parents[1] / "SKILL.md"
        instructions = skill_path.read_text(encoding="utf-8")
        required_instructions = (
            "The invoking GitHub Copilot Agent owns the complete `/skill-lifecycle` workflow",
            "use the existing checker output",
            "read the target skill, existing rubric and report template",
            "calculate the section scores, total and grade",
            "identify evidence-backed findings",
            "prepare the assessment JSON and report",
            "generate a change plan for every finding with an approved remediation",
            "validate the complete plan set with `plan-set-hash`",
            "present all findings together for the SME's individual decisions",
            "present the complete plan set and its exact SHA-256 for explicit SME authorization",
            "must never modify a target skill before explicit implementation authorization",
            "prepare the post-assessment and final comparison",
            "before advancing to the next skill",
            "automatically generates and validates an HTML counterpart",
            "Never overwrite the Markdown reports",
        )
        for instruction in required_instructions:
            with self.subTest(instruction=instruction):
                self.assertIn(instruction, instructions)

    def test_html_report_contains_lifecycle_evidence_and_escapes_source_text(self):
        context = {
            "runId": "run-test",
            "skillId": "api-testing-strategy",
            "reportKind": "Baseline assessment",
            "assessment": {
                "totalScore": 83,
                "grade": "B",
                "sectionScores": {"Body sections": 4},
            },
            "checker": {
                "checks": [
                    {"status": "pass"},
                    {"status": "fail"},
                    {"status": "warn"},
                ],
            },
            "checkerExitCode": 1,
            "weights": {"Body sections": 20},
            "findings": [{
                "findingId": "api-F1",
                "priority": "P2",
                "decision": "APPROVE",
                "implementationStatus": "APPLIED",
                "evidence": [{"path": ".claude/skills/api/SKILL.md", "line": 7}],
                "proposedRemediation": "<script>alert(1)</script>",
                "expectedOutcome": "The example is preserved.",
            }],
            "comparisons": {
                "api-testing-strategy": {
                    "baselineTotal": 83,
                    "postTotal": 99,
                    "totalDelta": 16,
                    "baselineGrade": "B",
                    "postGrade": "A",
                    "baselineSections": {"Body sections": 4},
                    "postSections": {"Body sections": 20},
                    "sectionDeltas": {"Body sections": 16},
                },
            },
        }
        document = lifecycle_state.render_report_html(
            "# Baseline\n\nA report containing <unsafe> source text.", context
        )
        lifecycle_state.validate_html_report(document)
        self.assertIn("83/100", document)
        self.assertIn("1 passed, 1 failed, 1 warnings", document)
        self.assertIn("APPROVE", document)
        self.assertIn("Before-and-after comparison", document)
        self.assertIn("&lt;unsafe&gt;", document)
        self.assertIn("&lt;script&gt;", document)
        self.assertNotIn("<script>", document)

    def test_html_report_validator_rejects_unbalanced_markup(self):
        with self.assertRaisesRegex(ValueError, "unbalanced"):
            lifecycle_state.validate_html_report(
                "<!doctype html><html><head><title>x</title></head>"
                "<body><main><h1>x</main></body></html>"
            )

    def test_manifest_scope_is_exactly_the_fifteen_requested_skills(self):
        expected = (
            "api-testing-strategy",
            "assertion-strategy",
            "continuous-improvement",
            "dsl-governance",
            "execution-stabilization",
            "failure-healing",
            "fix-knowledge-base",
            "framework-scaffolding",
            "locator-naming-convention",
            "locator-source-strategy",
            "manual-to-playwright",
            "script-review",
            "spider",
            "synchronization-strategy",
            "verification-strategy",
        )
        self.assertEqual(lifecycle_state.TARGET_IDS, expected)
        self.assertEqual(len(lifecycle_state.TARGET_IDS), 15)
        self.assertEqual(len(set(lifecycle_state.TARGET_IDS)), 15)
        self.assertNotIn("assess-skill", lifecycle_state.TARGET_IDS)
        self.assertNotIn("skill-lifecycle", lifecycle_state.TARGET_IDS)
        self.assertTrue(all(lifecycle_state.skill_dir(skill_id).is_dir() for skill_id in expected))

    def test_migration_validates_and_preserves_legacy_baseline_evidence(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, attempt_directory, _ = build_legacy_run(root, run_id)
                manifest_before = (run_directory / "manifest.json").read_bytes()
                checker_before = (attempt_directory / "checker.json").read_bytes()
                attempt_before = (attempt_directory / "attempt.json").read_bytes()
                report_before = (attempt_directory / "baseline-report-validated.md").read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)

                migrated = lifecycle_state.read_json(run_directory / "progress.json")
                self.assertEqual(migrated["schemaVersion"], lifecycle_state.PROGRESS_SCHEMA_VERSION)
                self.assertEqual(migrated["currentSkillId"], "api-testing-strategy")
                self.assertEqual(migrated["workflowPhase"], "REMEDIATION_REVIEW")
                self.assertEqual(
                    migrated["skills"]["api-testing-strategy"]["lifecyclePhase"],
                    lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW,
                )
                self.assertEqual(
                    migrated["skills"]["api-testing-strategy"]["baseline"]["totalScore"], 83
                )
                self.assertEqual(
                    migrated["skills"]["api-testing-strategy"]["baseline"]["grade"], "B"
                )
                self.assertEqual(
                    migrated["skills"]["api-testing-strategy"]["attempts"][0]["state"],
                    "COMPLETED",
                )
                for skill_id in lifecycle_state.TARGET_IDS[1:]:
                    self.assertEqual(migrated["skills"][skill_id]["state"], "NOT_STARTED")
                    self.assertEqual(
                        migrated["skills"][skill_id]["lifecyclePhase"],
                        lifecycle_state.LIFECYCLE_NOT_STARTED,
                    )
                self.assertTrue(all(
                    finding["decision"] == "PENDING"
                    and finding["approvedProposalSha256"] is None
                    and finding["implementationStatus"] == "NOT_AUTHORIZED"
                    for finding in migrated["findings"].values()
                ))
                self.assertEqual((run_directory / "manifest.json").read_bytes(), manifest_before)
                self.assertEqual((attempt_directory / "checker.json").read_bytes(), checker_before)
                self.assertEqual((attempt_directory / "attempt.json").read_bytes(), attempt_before)
                self.assertEqual(
                    (attempt_directory / "baseline-report-validated.md").read_bytes(),
                    report_before,
                )

    def test_v2_migration_preserves_applied_b1_and_unauthorized_b2(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, attempt_directory, checker_path, target = build_v2_applied_run(
                    root, run_id
                )
                preserved = {
                    "manifest.json": (run_directory / "manifest.json").read_bytes(),
                    "checker.json": (attempt_directory / "checker.json").read_bytes(),
                    "attempt.json": (attempt_directory / "attempt.json").read_bytes(),
                    "assessment.json": (attempt_directory / "assessment.json").read_bytes(),
                    "baseline-report-validated.md":
                        (attempt_directory / "baseline-report-validated.md").read_bytes(),
                    "post-b1-checker.json": checker_path.read_bytes(),
                }
                target_hash = lifecycle_state.sha256(target.read_bytes())
                target_bytes = target.read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)

                migrated = lifecycle_state.read_json(run_directory / "progress.json")
                b1 = migrated["findings"]["api-testing-strategy-B1"]
                b2 = migrated["findings"]["api-testing-strategy-B2"]
                self.assertEqual(migrated["schemaVersion"], lifecycle_state.PROGRESS_SCHEMA_VERSION)
                self.assertEqual(migrated["workflowPhase"], "REMEDIATION_REVIEW")
                self.assertEqual(migrated["skills"]["api-testing-strategy"]["state"], "COMPLETED")
                self.assertEqual(b1["implementationStatus"], "APPLIED")
                self.assertEqual(b1["implementation"]["verification"]["status"], "VERIFIED")
                self.assertEqual(b1["implementation"]["verification"]["targetSha256"], target_hash)
                self.assertEqual(b2["implementationStatus"], "READY")
                self.assertIsNone(b2["changePlanApproval"])
                self.assertEqual(migrated["orchestration"]["planSets"], {})
                for skill_id in lifecycle_state.TARGET_IDS[1:]:
                    self.assertEqual(migrated["skills"][skill_id]["state"], "NOT_STARTED")
                self.assertTrue((run_directory / "progress.v2.backup.json").is_file())
                self.assertTrue((run_directory / "migration-v2-to-v3.json").is_file())
                self.assertEqual(target.read_bytes(), target_bytes)
                for name, content in preserved.items():
                    path = (
                        checker_path if name == "post-b1-checker.json"
                        else attempt_directory / name
                        if name != "manifest.json"
                        else run_directory / name
                    )
                    self.assertEqual(path.read_bytes(), content)
                progress_after = (run_directory / "progress.json").read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)
                self.assertEqual((run_directory / "progress.json").read_bytes(), progress_after)

    def test_v2_migration_refuses_unexplained_target_drift_without_writing(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, _, _, target = build_v2_applied_run(root, run_id)
                target.write_text(target.read_text(encoding="utf-8") + "Unapproved drift.\n",
                                  encoding="utf-8")
                progress_before = (run_directory / "progress.json").read_bytes()
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "target content differs"):
                    lifecycle_state.migrate_run(run_id)
                self.assertEqual(
                    (run_directory / "progress.json").read_bytes(), progress_before
                )
                self.assertFalse((run_directory / "progress.v2.backup.json").exists())
                self.assertFalse((run_directory / "migration-v2-to-v3.json").exists())

    def test_migration_rejects_tampered_report_without_writing_progress(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, attempt_directory, _ = build_legacy_run(root, run_id)
                report = attempt_directory / "baseline-report-validated.md"
                report.write_text(
                    report.read_text(encoding="utf-8").replace("83/100", "82/100"),
                    encoding="utf-8",
                )
                progress_before = (run_directory / "progress.json").read_bytes()
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "baseline score"):
                    lifecycle_state.migrate_run(run_id)
                self.assertEqual(
                    (run_directory / "progress.json").read_bytes(), progress_before
                )

    def test_next_skill_requires_validated_current_skill_comparison(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        skill_id = "api-testing-strategy"
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, _, _ = build_legacy_run(root, run_id)
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)

                _, _, progress = lifecycle_state.load_run(run_id)
                with contextlib.redirect_stdout(io.StringIO()):
                    for finding_id in list(progress["findings"]):
                        lifecycle_state.record_decision(
                            run_id, finding_id, "SKIP", "test fixture decision", ""
                        )
                    lifecycle_state.close_review(run_id)

                report_path = (
                    run_directory / "skills" / skill_id / "post-remediation-comparison.md"
                )
                report_path.parent.mkdir(parents=True, exist_ok=True)
                report_path.write_text(
                    "No remediations were applied; no post-remediation assessments were required.",
                    encoding="utf-8",
                )
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.finalize_post(
                        run_id, skill_id,
                        "skills/{}/post-remediation-comparison.md".format(skill_id),
                    )

                report_bytes = report_path.read_bytes()
                report_path.write_bytes(report_bytes + b"\nFabricated comparison row.\n")
                with self.assertRaisesRegex(
                    lifecycle_state.LifecycleError, "documented no-remediation"
                ):
                    lifecycle_state.start_attempt(run_id, lifecycle_state.TARGET_IDS[1])
                self.assertIsNone(lifecycle_state.load_run(run_id)[2]["active"])

                report_path.write_bytes(report_bytes)
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.start_attempt(run_id, lifecycle_state.TARGET_IDS[1])
                final_progress = lifecycle_state.load_run(run_id)[2]
                self.assertEqual(final_progress["currentSkillId"], lifecycle_state.TARGET_IDS[1])
                self.assertEqual(final_progress["workflowPhase"], "BASELINE")

    def test_baseline_gate_requires_all_fifteen_completed_without_active_attempt(self):
        progress = {
            "skills": {
                skill_id: {"state": "COMPLETED", "baseline": {"attemptId": "attempt"}}
                for skill_id in lifecycle_state.TARGET_IDS
            },
            "active": None,
        }
        self.assertTrue(lifecycle_state.baseline_complete(progress))
        del progress["skills"]["verification-strategy"]
        self.assertFalse(lifecycle_state.baseline_complete(progress))
        progress["skills"]["verification-strategy"] = {"state": "COMPLETED", "baseline": {"attemptId": "attempt"}}
        progress["active"] = {"stage": "baseline"}
        self.assertFalse(lifecycle_state.baseline_complete(progress))

    def test_baseline_completion_is_derived_and_next_skill_waits_for_current_finalization(self):
        skill_ids = lifecycle_state.TARGET_IDS
        current_id = skill_ids[0]
        next_id = skill_ids[1]
        progress = {
            "workflowPhase": "BASELINE",
            "currentSkillId": current_id,
            "active": None,
            "skills": {
                skill_id: {
                    "state": "NOT_STARTED",
                    "lifecyclePhase": lifecycle_state.LIFECYCLE_NOT_STARTED,
                    "attempts": [],
                    "baseline": None,
                }
                for skill_id in skill_ids
            },
            "findings": {},
            "baselineComplete": True,
            "remediationGate": "OPEN",
        }
        progress["skills"][current_id].update({
            "state": "IN_PROGRESS",
            "lifecyclePhase": lifecycle_state.LIFECYCLE_BASELINE_IN_PROGRESS,
        })
        self.assertFalse(lifecycle_state.baseline_complete(progress))

        with tempfile.TemporaryDirectory() as temp_dir:
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(Path(temp_dir), {}, progress)
            ):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "current skill lifecycle"):
                    lifecycle_state.start_attempt("sequence-test", next_id)

            progress["currentSkillId"] = None
            progress["skills"][current_id].update({
                "state": "COMPLETED",
                "lifecyclePhase": lifecycle_state.LIFECYCLE_COMPLETED,
                "baseline": {"attemptId": "completed"},
            })
            progress["workflowPhase"] = "AWAITING_NEXT_SKILL"
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(Path(temp_dir), {}, progress)
            ):
                with self.assertRaisesRegex(
                    lifecycle_state.LifecycleError, "completed baseline attempt"
                ):
                    lifecycle_state.start_attempt("sequence-test", next_id)

            target = Path(temp_dir) / "target"
            target.mkdir()
            (target / "SKILL.md").write_text("# Next\n", encoding="utf-8")
            digest, _ = lifecycle_state.fingerprint(target)
            manifest = {
                "targets": [{
                    "id": next_id,
                    "sourceFingerprint": digest,
                }],
            }
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(Path(temp_dir) / "run", manifest, progress)
            ), mock.patch.object(lifecycle_state, "skill_dir", return_value=target), \
                    mock.patch.object(lifecycle_state, "validate_finalized_skill") as validate_previous, \
                    mock.patch.object(lifecycle_state, "ROOT", Path(temp_dir)), \
                    mock.patch.object(lifecycle_state, "save_progress"), \
                    contextlib.redirect_stdout(io.StringIO()):
                lifecycle_state.start_attempt("sequence-test", next_id)
            validate_previous.assert_called_once_with(
                Path(temp_dir) / "run", manifest, progress, current_id
            )
            self.assertEqual(progress["currentSkillId"], next_id)
            self.assertEqual(
                progress["skills"][next_id]["lifecyclePhase"],
                lifecycle_state.LIFECYCLE_BASELINE_IN_PROGRESS,
            )
            self.assertEqual(progress["active"]["skillId"], next_id)

    def test_canonical_manifest_hash_is_stable(self):
        value = {"runId": "unit-test", "targets": list(lifecycle_state.TARGET_IDS)}
        self.assertEqual(
            lifecycle_state.sha256(lifecycle_state.canonical_json(value)),
            lifecycle_state.sha256(lifecycle_state.canonical_json(value)),
        )

    def test_approved_proposal_hash_binds_scope_and_expected_outcome(self):
        finding = {
            "proposedRemediation": "Clarify the sequence.",
            "expectedOutcome": "SMEs follow the workflow consistently.",
            "affectedPaths": [".claude/skills/api-testing-strategy/SKILL.md"],
        }
        original = lifecycle_state.proposal_hash(finding)
        finding["affectedPaths"] = [".claude/skills/api-testing-strategy/references/guide.md"]
        self.assertNotEqual(original, lifecycle_state.proposal_hash(finding))

    def test_change_path_cannot_escape_the_target_skill(self):
        with self.assertRaises(lifecycle_state.LifecycleError):
            lifecycle_state.validate_change_path("api-testing-strategy", ".claude/skills/other/SKILL.md")
        with self.assertRaises(lifecycle_state.LifecycleError):
            lifecycle_state.validate_change_path("api-testing-strategy", ".claude/skills/api-testing-strategy/../other.md")

    def test_assessment_engine_files_cannot_be_remediation_targets(self):
        for path in lifecycle_state.PROTECTED_REMEDIATION_PATHS:
            with self.subTest(path=path):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "protected from remediation writes"):
                    lifecycle_state.validate_remediation_path("api-testing-strategy", path)

    def test_assessment_total_must_equal_section_scores(self):
        sections = {
            "Structure & naming": 10,
            "Frontmatter": 15,
            "Description quality": 20,
            "Body sections": 20,
            "Instruction quality": 15,
            "Scripts": 10,
            "Security & safety": 10,
        }
        self.assertEqual(sum(sections.values()), 100)
        self.assertNotEqual(sum(sections.values()), 99)

    def test_assessment_grade_uses_existing_bands_and_p1_cap(self):
        sections = dict(lifecycle_state.WEIGHTS)
        checker = {"checks": []}
        assessment = {
            "skillId": "api-testing-strategy",
            "attemptId": "attempt-1",
            "sectionScores": sections,
            "totalScore": 100,
            "grade": "B",
            "manualCriteria": [],
            "findings": [],
        }
        with self.assertRaises(lifecycle_state.LifecycleError):
            lifecycle_state.validate_assessment(assessment, "api-testing-strategy", {"attemptId": "attempt-1"}, checker)

        assessment["findings"] = [{
            "findingId": "api-testing-strategy-F01",
            "criterionRef": "manual-1",
            "priority": "P1",
            "scoreImpact": 0,
            "proposedRemediation": "Correct the issue.",
            "expectedOutcome": "The skill passes the relevant check.",
            "affectedPaths": [".claude/skills/api-testing-strategy/SKILL.md"],
            "evidence": [{"path": ".claude/skills/api-testing-strategy/SKILL.md", "line": 1}],
        }]
        assessment["grade"] = "C"
        lifecycle_state.validate_assessment(assessment, "api-testing-strategy", {"attemptId": "attempt-1"}, checker)

    def test_individual_report_must_match_score_sections_findings_and_evidence(self):
        assessment = assessment_fixture()
        checker = {"checks": []}
        attempt = {"stage": "baseline", "checkerExitCode": 0}
        report = baseline_report_fixture(assessment)
        lifecycle_state.validate_individual_report(report, assessment, checker, attempt)

        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "baseline score differs"):
            lifecycle_state.validate_individual_report(
                report.replace("100/100", "99/100"), assessment, checker, attempt
            )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "evidence or score impact"):
            lifecycle_state.validate_individual_report(
                report.replace("guide.md:11", "guide.md:12"), assessment, checker, attempt
            )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "evidence or score impact"):
            lifecycle_state.validate_individual_report(
                report.replace("| not_met |", "| met |"), assessment, checker, attempt
            )

    def test_post_report_accepts_template_format_without_pass_count(self):
        assessment, checker, attempt, report = post_assessment_fixture()
        checker_summary = next(
            row for row in lifecycle_state.markdown_table_rows(report)
            if any("checker result" in lifecycle_state.markdown_normalize(cell) for cell in row)
        )
        self.assertNotIn("passed", lifecycle_state.markdown_normalize(" ".join(checker_summary)))
        lifecycle_state.validate_individual_report(report, assessment, checker, attempt)

    def test_post_report_rejects_incorrect_pass_fail_or_warning_counts(self):
        assessment, checker, attempt, report = post_assessment_fixture()
        incorrect_summaries = (
            "exit code 1; 0 failures; 1 warning",
            "exit code 1; 1 failure; 0 warnings",
        )
        for summary in incorrect_summaries:
            with self.subTest(summary=summary):
                tampered = report.replace(
                    "exit code 1; 1 failure; 1 warning", summary
                )
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "checker .* count differs"):
                    lifecycle_state.validate_individual_report(
                        tampered, assessment, checker, attempt
                    )

    def test_post_report_rejects_incorrect_or_missing_checker_statuses(self):
        assessment, checker, attempt, report = post_assessment_fixture()
        wrong_status = report.replace("| CHECK-FAIL | fail |", "| CHECK-FAIL | pass |")
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "checker status differs"):
            lifecycle_state.validate_individual_report(
                wrong_status, assessment, checker, attempt
            )

        contradictory_status = report.replace(
            "| CHECK-FAIL | fail |", "| CHECK-FAIL | fail, not pass |"
        )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "checker status differs"):
            lifecycle_state.validate_individual_report(
                contradictory_status, assessment, checker, attempt
            )

        missing_status = report.replace(
            "| CHECK-WARN | warn | .claude/skills/api-testing-strategy/SKILL.md:5 | -1 |\n",
            "",
        )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "missing checker status"):
            lifecycle_state.validate_individual_report(
                missing_status, assessment, checker, attempt
            )

    def test_post_report_rejects_tampered_assessment_content(self):
        assessment, checker, attempt, report = post_assessment_fixture()
        tampered = report.replace("| **Revised measured score** | **100/100** |",
                                  "| **Revised measured score** | **99/100** |")
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "report score differs"):
            lifecycle_state.validate_individual_report(
                tampered, assessment, checker, attempt
            )

        wrong_section_score = report.replace(
            "| 1 | Structure & naming | 10 | 10 | 0 |",
            "| 1 | Structure & naming | 10 | 9 | -1 |",
        )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "revised score differs"):
            lifecycle_state.validate_individual_report(
                wrong_section_score, assessment, checker, attempt
            )

    def test_post_comparison_report_matches_computed_scores_grades_and_sections(self):
        comparisons = comparison_fixture()
        lifecycle_state.validate_post_comparison_report(
            comparison_report_fixture(comparisons), comparisons
        )

    def test_post_comparison_report_rejects_mismatched_or_tampered_values(self):
        comparisons = comparison_fixture()
        report = comparison_report_fixture(comparisons)
        altered_reports = (
            (report.replace("| 70/100 | 80/100 |", "| 69/100 | 80/100 |", 1),
             "overall baseline score differs"),
            (report.replace("| 10 | C | B |", "| 9 | C | B |", 1),
             "overall score delta differs"),
            (report.replace("| 70/100 | 80/100 | 10 | C | B |",
                            "| 70/100 | 80/100 | 10 | D | B |", 1),
             "overall grade differs"),
            (report.replace("| api-testing-strategy | Structure & naming | 8 | 9 | 1 |",
                            "| api-testing-strategy | Structure & naming | 8 | 8 | 1 |", 1),
             "section revised score differs"),
            (report.replace("| api-testing-strategy | Structure & naming | 8 | 9 | 1 |",
                            "| api-testing-strategy | Structure & naming | 8 | 9 | 0 |", 1),
             "section score delta differs"),
            (report.replace("| api-testing-strategy | 70/100 |",
                            "| unknown-skill | 70/100 |", 1),
             "unexpected skill"),
            (report.replace("| api-testing-strategy | Structure & naming | 8 | 9 | 1 |\n", "", 1),
             "exactly one row per skill section"),
        )
        for tampered, expected_error in altered_reports:
            with self.subTest(expected_error=expected_error):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, expected_error):
                    lifecycle_state.validate_post_comparison_report(tampered, comparisons)

    def test_post_comparison_report_handles_no_applied_remediations(self):
        report = "No remediations were applied; no post-remediation assessments were required."
        lifecycle_state.validate_post_comparison_report(report, {})
        invalid_reports = (
            report + "\n| Skill | Baseline score | Revised score |\n| fake-skill | 100/100 | 0/100 |",
            report + "\nUnsupported comparison narrative.",
            "## Summary\n" + report,
            "**{}**".format(report),
            " " + report,
            report + "\n\n",
        )
        for invalid_report in invalid_reports:
            with self.subTest(invalid_report=invalid_report):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "only the documented"):
                    lifecycle_state.validate_post_comparison_report(invalid_report, {})

    def test_finalize_post_rejects_invalid_empty_comparison_without_completing_run(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            skill_id = "api-testing-strategy"
            skill_directory = directory / "skills" / skill_id
            skill_directory.mkdir(parents=True)
            report = skill_directory / "post-remediation-comparison.md"
            report.write_text(
                "No remediations were applied; no post-remediation assessments were required.\n"
                "| Skill | Baseline score | Revised score |\n"
                "| forged-skill | 100/100 | 0/100 |\n",
                encoding="utf-8",
            )
            progress = {
                "workflowPhase": "POST_REMEDIATION",
                "currentSkillId": skill_id,
                "active": None,
                "findings": {},
                "postAssessments": {},
                "manifestSha256": "test-manifest",
                "skills": {
                    skill_id: {"lifecyclePhase": lifecycle_state.LIFECYCLE_POST_REMEDIATION},
                },
            }
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, progress)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "only the documented"):
                    lifecycle_state.finalize_post(
                        "temporary-test-run", skill_id,
                        "skills/{}/post-remediation-comparison.md".format(skill_id),
                    )

            self.assertFalse((skill_directory / "comparison.json").exists())
            self.assertEqual(progress["workflowPhase"], "POST_REMEDIATION")
            self.assertEqual(
                progress["skills"][skill_id]["lifecyclePhase"],
                lifecycle_state.LIFECYCLE_POST_REMEDIATION,
            )

    def test_finalize_post_completes_only_current_skill_without_remediation(self):
        skill_id = lifecycle_state.TARGET_IDS[0]
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            skill_directory = directory / "skills" / skill_id
            skill_directory.mkdir(parents=True)
            report = skill_directory / "post-remediation-comparison.md"
            report.write_text(
                "No remediations were applied; no post-remediation assessments were required.",
                encoding="utf-8",
            )
            progress = {
                "workflowPhase": "POST_REMEDIATION",
                "currentSkillId": skill_id,
                "active": None,
                "findings": {},
                "postAssessments": {},
                "manifestSha256": "test-manifest",
                "skills": {
                    target_id: {
                        "state": "COMPLETED" if target_id == skill_id else "NOT_STARTED",
                        "baseline": {"attemptId": "baseline"} if target_id == skill_id else None,
                        "lifecyclePhase": (
                            lifecycle_state.LIFECYCLE_POST_REMEDIATION
                            if target_id == skill_id else lifecycle_state.LIFECYCLE_NOT_STARTED
                        ),
                    }
                    for target_id in lifecycle_state.TARGET_IDS
                },
            }
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, progress)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(
                        lifecycle_state, "generate_skill_html_reports",
                        return_value=["skills/{}/post-remediation-comparison.html".format(skill_id)],
                    ) as render_html, \
                    mock.patch.object(lifecycle_state, "save_progress"), \
                    mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                    contextlib.redirect_stdout(io.StringIO()):
                lifecycle_state.finalize_post(
                    "sequential-test", skill_id,
                    "skills/{}/post-remediation-comparison.md".format(skill_id),
                )

            render_html.assert_called_once_with(directory, skill_id, progress, {})
            self.assertTrue((skill_directory / "comparison.json").is_file())
            self.assertEqual(
                progress["skills"][skill_id]["lifecyclePhase"],
                lifecycle_state.LIFECYCLE_COMPLETED,
            )
            self.assertEqual(progress["workflowPhase"], "AWAITING_NEXT_SKILL")
            self.assertIsNone(progress["currentSkillId"])
            self.assertEqual(lifecycle_state.next_skill_id(progress), lifecycle_state.TARGET_IDS[1])

    def test_consolidated_report_requires_exact_fifteen_scorecard_rows(self):
        records = {
            skill_id: {
                "totalScore": 100,
                "grade": "A",
                "report": "skills/{}/attempts/a/baseline-report.md".format(skill_id),
                "findings": [],
            }
            for skill_id in lifecycle_state.TARGET_IDS
        }
        rows = [
            "# Consolidated baseline",
            "",
            "## Baseline scorecard",
            "| Skill | Baseline score | Grade | Report |",
            "|---|---:|---|---|",
        ]
        for skill_id, record in records.items():
            rows.append("| {} | 100/100 | A | `{}` |".format(skill_id, record["report"]))
        report = "\n".join(rows)
        lifecycle_state.validate_consolidated_report(report, records)

        duplicate = report + "\n| {} | 100/100 | A | `{}` |".format(
            lifecycle_state.TARGET_IDS[0], records[lifecycle_state.TARGET_IDS[0]]["report"]
        )
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "duplicate skill"):
            lifecycle_state.validate_consolidated_report(duplicate, records)

        missing = "\n".join(rows[:-1])
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "each of the 15 skills"):
            lifecycle_state.validate_consolidated_report(missing, records)

        wrong_score = report.replace("| 100/100 | A |", "| 99/100 | A |", 1)
        with self.assertRaisesRegex(lifecycle_state.LifecycleError, "score differs"):
            lifecycle_state.validate_consolidated_report(wrong_score, records)

    def test_forged_gate_flags_do_not_unlock_remediation(self):
        progress = {
            "workflowPhase": "REMEDIATION_REVIEW",
            "currentSkillId": lifecycle_state.TARGET_IDS[0],
            "skills": {
                lifecycle_state.TARGET_IDS[0]: {
                    "lifecyclePhase": lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW,
                },
            },
            "baselineComplete": True,
            "remediationGate": "OPEN",
            "active": None,
            "findings": {},
            "skills": {
                skill_id: {
                    "state": "COMPLETED",
                    "baseline": {"attemptId": "forged"},
                    "attempts": [],
                    "lifecyclePhase": (
                        lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW
                        if skill_id == lifecycle_state.TARGET_IDS[0]
                        else lifecycle_state.LIFECYCLE_COMPLETED
                    ),
                }
                for skill_id in lifecycle_state.TARGET_IDS
            },
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(lifecycle_state.LifecycleError, "completed baseline attempt"):
                lifecycle_state.validate_remediation_gate(Path(temp_dir), {}, progress)

    def test_remediation_recovery_allows_incomplete_provenance_during_baseline_validation(self):
        skill_id = lifecycle_state.TARGET_IDS[0]
        attempt_id = "baseline-attempt"
        baseline_files = [{"path": "SKILL.md", "sha256": "a" * 64}]
        attempt = {
            "attemptId": attempt_id,
            "stage": "baseline",
            "phase": "COMPLETED",
            "state": "COMPLETED",
            "checkerExitCode": 0,
            "checkerJson": "skills/{}/attempts/{}/checker.json".format(skill_id, attempt_id),
            "assessmentJson": "skills/{}/attempts/{}/assessment.json".format(skill_id, attempt_id),
            "report": "skills/{}/attempts/{}/baseline-report.md".format(skill_id, attempt_id),
        }
        record = {
            "attemptId": attempt_id,
            "assessmentJson": attempt["assessmentJson"],
            "report": attempt["report"],
            "sectionScores": dict(lifecycle_state.WEIGHTS),
            "totalScore": 100,
            "grade": "A",
            "sourceFiles": baseline_files,
        }
        skills = {target_id: {} for target_id in lifecycle_state.TARGET_IDS}
        skills[skill_id] = {
            "state": "COMPLETED",
            "baseline": record,
            "attempts": [attempt],
            "baselineFiles": baseline_files,
            "lifecyclePhase": lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW,
        }
        progress = {
            "workflowPhase": "REMEDIATION_REVIEW",
            "currentSkillId": skill_id,
            "active": None,
            "skills": skills,
            "findings": {},
        }
        assessment = {
            "sectionScores": dict(lifecycle_state.WEIGHTS),
            "totalScore": 100,
            "grade": "A",
            "findings": [],
        }
        checker = {"checks": []}

        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            attempt_dir = directory / "skills" / skill_id / "attempts" / attempt_id
            attempt_dir.mkdir(parents=True)
            (attempt_dir / "checker.json").write_text("{}", encoding="utf-8")
            (attempt_dir / "assessment.json").write_text("{}", encoding="utf-8")
            (attempt_dir / "baseline-report.md").write_text("report", encoding="utf-8")

            with mock.patch.object(
                lifecycle_state, "read_json", side_effect=[checker, assessment]
            ), mock.patch.object(
                lifecycle_state, "validate_checker_result", return_value=(0, 0)
            ), mock.patch.object(
                lifecycle_state, "validate_assessment", return_value=[]
            ), mock.patch.object(
                lifecycle_state, "validate_individual_report"
            ), mock.patch.object(
                lifecycle_state, "validate_skill_provenance"
            ) as validate_provenance:
                lifecycle_state.validate_remediation_gate(
                    directory, {}, progress, skill_id, allow_incomplete=True
                )

        self.assertEqual(validate_provenance.call_count, 2)
        self.assertTrue(all(call.args[-1] is True for call in validate_provenance.call_args_list))

    def test_resume_restores_phase_and_revalidates_remediation_gate(self):
        progress = {
            "workflowPhase": "PAUSED",
            "resumePhase": "AWAITING_NEXT_SKILL",
            "updatedAt": None,
        }
        with mock.patch.object(lifecycle_state, "load_run", return_value=(Path("."), {}, progress)), \
                mock.patch.object(lifecycle_state, "save_progress") as save, \
                mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                contextlib.redirect_stdout(io.StringIO()):
            lifecycle_state.resume_run("resume-test")
        self.assertEqual(progress["workflowPhase"], "AWAITING_NEXT_SKILL")
        self.assertIsNone(progress["resumePhase"])
        save.assert_called_once()

        progress.update({
            "workflowPhase": "PAUSED",
            "resumePhase": "REMEDIATION_REVIEW",
            "currentSkillId": lifecycle_state.TARGET_IDS[0],
            "baselineComplete": True,
            "remediationGate": "OPEN",
            "active": None,
            "findings": {},
            "skills": {
                lifecycle_state.TARGET_IDS[0]: {
                    "state": "COMPLETED",
                    "baseline": {"attemptId": "forged"},
                    "attempts": [],
                    "lifecyclePhase": lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW,
                },
            },
        })
        with mock.patch.object(lifecycle_state, "load_run", return_value=(Path("."), {}, progress)), \
                mock.patch.object(lifecycle_state, "save_progress") as save, \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(lifecycle_state.LifecycleError):
                lifecycle_state.resume_run("resume-test")
        save.assert_not_called()

    def test_close_review_handles_rejected_and_skipped_findings_without_custom_data(self):
        progress = {
            "workflowPhase": "REMEDIATION_REVIEW",
            "currentSkillId": "api-testing-strategy",
            "skills": {
                "api-testing-strategy": {
                    "lifecyclePhase": lifecycle_state.LIFECYCLE_REMEDIATION_REVIEW,
                },
            },
            "findings": {
                "rejected": {
                    "decision": "REJECT",
                    "implementationStatus": "NOT_AUTHORIZED",
                    "customRemediation": None,
                },
                "skipped": {
                    "decision": "SKIP",
                    "implementationStatus": "NOT_AUTHORIZED",
                    "customRemediation": None,
                },
            },
        }
        with mock.patch.object(
            lifecycle_state, "load_run", return_value=(Path("."), {}, progress)
        ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                mock.patch.object(lifecycle_state, "save_progress"), \
                mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                contextlib.redirect_stdout(io.StringIO()):
            lifecycle_state.close_review("decision-test")
        self.assertEqual(progress["workflowPhase"], "POST_REMEDIATION")

    def test_all_sme_decisions_have_separate_expected_transitions(self):
        proposal_digest = "a" * 64
        decisions = ("APPROVE", "REJECT", "SKIP", "CUSTOM")
        for decision in decisions:
            with self.subTest(decision=decision):
                finding = {
                    "findingId": "api-testing-strategy-F01",
                    "skillId": "api-testing-strategy",
                    "proposalSha256": proposal_digest,
                    "decision": "PENDING",
                    "decisionHistory": [],
                    "implementationStatus": "NOT_AUTHORIZED",
                    "affectedPaths": [".claude/skills/api-testing-strategy/SKILL.md"],
                }
                progress = {
                    "workflowPhase": "REMEDIATION_REVIEW",
                    "findings": {finding["findingId"]: finding},
                }
                custom_text = "Use an explicit approval record." if decision == "CUSTOM" else ""
                with mock.patch.object(
                    lifecycle_state, "load_run", return_value=(Path("."), {}, progress)
                ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                        mock.patch.object(lifecycle_state, "save_progress"), \
                        mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                        contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.record_decision(
                        "decision-test", finding["findingId"], decision, "SME choice", custom_text
                    )

                    if decision == "APPROVE":
                        self.assertEqual(finding["implementationStatus"], "READY")
                        self.assertEqual(finding["approvedProposalSha256"], proposal_digest)
                    elif decision in ("REJECT", "SKIP"):
                        self.assertEqual(finding["implementationStatus"], "NOT_AUTHORIZED")
                        self.assertIsNone(finding["approvedProposalSha256"])
                    else:
                        custom_hash = lifecycle_state.sha256(custom_text.strip())
                        self.assertEqual(finding["customRemediation"]["approval"], "PENDING")
                        self.assertEqual(finding["implementationStatus"], "NOT_AUTHORIZED")
                        lifecycle_state.confirm_custom(
                            "decision-test", finding["findingId"], custom_hash, "Approve this exact text"
                        )
                        self.assertEqual(finding["customRemediation"]["approval"], "APPROVED")
                        self.assertEqual(finding["approvedProposalSha256"], custom_hash)
                        self.assertEqual(finding["implementationStatus"], "READY")

    def test_batch_decisions_are_selective_and_atomic(self):
        skill_id = "api-testing-strategy"
        findings = {}
        for suffix in ("B1", "B2", "B3"):
            finding_id = "{}-{}".format(skill_id, suffix)
            findings[finding_id] = {
                "findingId": finding_id,
                "skillId": skill_id,
                "proposalSha256": "a" * 64,
                "decision": "PENDING",
                "decisionHistory": [],
                "implementationStatus": "NOT_AUTHORIZED",
                "affectedPaths": [".claude/skills/{}/SKILL.md".format(skill_id)],
            }
        progress = {
            "runId": "batch-test",
            "currentSkillId": skill_id,
            "workflowPhase": "REMEDIATION_REVIEW",
            "findings": findings,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            batch_file = directory / "decisions.json"
            valid_batch = {
                "schemaVersion": 1,
                "skillId": skill_id,
                "decisions": [
                    {"findingId": "{}-B1".format(skill_id), "decision": "APPROVE"},
                    {"findingId": "{}-B2".format(skill_id), "decision": "SKIP"},
                ],
            }
            batch_file.write_text(json.dumps(valid_batch), encoding="utf-8")
            saved_progress = []
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, progress)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(
                        lifecycle_state, "save_progress",
                        side_effect=lambda _directory, saved: saved_progress.append(saved),
                    ), \
                    mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                    contextlib.redirect_stdout(io.StringIO()):
                lifecycle_state.record_decisions("batch-test", "decisions.json")
            result = saved_progress[0]
            self.assertEqual(
                result["findings"]["{}-B1".format(skill_id)]["implementationStatus"], "READY"
            )
            self.assertEqual(result["findings"]["{}-B2".format(skill_id)]["decision"], "SKIP")
            self.assertEqual(result["findings"]["{}-B3".format(skill_id)]["decision"], "PENDING")

            before = json.dumps(result, sort_keys=True)
            valid_batch["decisions"].append(valid_batch["decisions"][0])
            batch_file.write_text(json.dumps(valid_batch), encoding="utf-8")
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, result)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(lifecycle_state, "save_progress") as save:
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "duplicate finding"):
                    lifecycle_state.record_decisions("batch-test", "decisions.json")
            save.assert_not_called()
            self.assertEqual(json.dumps(result, sort_keys=True), before)

    def test_plan_set_approval_authorizes_and_applies_only_exact_plans(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            directory, target, progress, plan_set_path, set_hash = plan_set_fixture(root)
            progress["orchestration"]["planSets"] = {}
            for finding in progress["findings"].values():
                finding["changePlanApproval"].pop("authorizationSetSha256")
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(
                        lifecycle_state, "load_run", return_value=(directory, {}, progress)
                    ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(lifecycle_state, "save_progress"), \
                    mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                    contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "exact plan-set file"):
                    lifecycle_state.approve_plan_set(
                        directory.name, plan_set_path, "0" * 64, "wrong hash"
                    )
                lifecycle_state.approve_plan_set(
                    directory.name, plan_set_path, set_hash, "Approve only this set"
                )
                for finding in progress["findings"].values():
                    self.assertEqual(
                        finding["changePlanApproval"]["authorizationSetSha256"], set_hash
                    )
                    self.assertEqual(
                        finding["decisionHistory"][-1]["decision"], "CHANGE_PLAN_APPROVED"
                    )
                lifecycle_state.apply_plan_set(directory.name, plan_set_path)

            self.assertEqual(target.read_text(encoding="utf-8"), "B1 and B2 result\n")
            self.assertTrue(all(
                finding["implementationStatus"] == "APPLIED"
                for finding in progress["findings"].values()
            ))
            self.assertEqual(
                progress["orchestration"]["planSets"][set_hash]["status"], "APPLIED"
            )

    def test_plan_set_preflights_every_plan_before_any_write(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            directory, target, progress, plan_set_path, _ = plan_set_fixture(
                root, stale_second_plan=True
            )
            original = target.read_bytes()
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(
                        lifecycle_state, "load_run", return_value=(directory, {}, progress)
                    ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(lifecycle_state, "apply_approved") as apply:
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "preflight hash mismatch"):
                    lifecycle_state.apply_plan_set(directory.name, plan_set_path)
            apply.assert_not_called()
            self.assertEqual(target.read_bytes(), original)
            plan_set_record = next(iter(progress["orchestration"]["planSets"].values()))
            self.assertEqual(plan_set_record["status"], "AUTHORIZED")

    def test_partial_plan_set_application_resumes_with_the_same_authorization(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            directory, target, progress, plan_set_path, set_hash = plan_set_fixture(root)
            original_apply = lifecycle_state.apply_approved
            calls = []

            def fail_second_apply(run_id, finding_id, plan_path):
                calls.append(finding_id)
                if len(calls) == 2:
                    raise lifecycle_state.LifecycleError("simulated second-plan failure")
                return original_apply(run_id, finding_id, plan_path)

            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(
                        lifecycle_state, "load_run", return_value=(directory, {}, progress)
                    ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(lifecycle_state, "save_progress"), \
                    mock.patch.object(
                        lifecycle_state, "apply_approved", side_effect=fail_second_apply
                    ):
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(
                        lifecycle_state.LifecycleError, "resume with the same"
                    ):
                        lifecycle_state.apply_plan_set(directory.name, plan_set_path)
                    record = progress["orchestration"]["planSets"][set_hash]
                    self.assertEqual(record["status"], "PARTIAL")
                    self.assertEqual(record["appliedFindingIds"], ["api-testing-strategy-B1"])
                    self.assertEqual(
                        progress["findings"]["api-testing-strategy-B1"]["implementationStatus"],
                        "APPLIED",
                    )
                    self.assertEqual(
                        progress["findings"]["api-testing-strategy-B2"]["implementationStatus"],
                        "READY",
                    )
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.apply_plan_set(directory.name, plan_set_path)

            self.assertEqual(target.read_text(encoding="utf-8"), "B1 and B2 result\n")
            self.assertEqual(
                progress["orchestration"]["planSets"][set_hash]["status"], "APPLIED"
            )

    def test_orchestrator_pauses_for_findings_and_advances_only_after_final_comparison(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, _, _ = build_legacy_run(root, run_id)
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)
                first_output = io.StringIO()
                with contextlib.redirect_stdout(first_output):
                    lifecycle_state.orchestrate(run_id)
                self.assertEqual(json.loads(first_output.getvalue())["action"], "SME_DECISIONS_REQUIRED")

                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.record_decision(
                        run_id, "api-testing-strategy-F01", "SKIP", "Preserve the finding", ""
                    )

                def stop_at_manual_assessment(current_run_id):
                    directory, _, progress = lifecycle_state.load_run(current_run_id)
                    active = progress["active"]
                    item = lifecycle_state.find_active_item(progress, active)
                    attempt = lifecycle_state.find_active_attempt(item, active["attemptId"])
                    attempt["phase"] = "MANUAL_REVIEW"
                    attempt["checkerExitCode"] = 0
                    lifecycle_state.save_progress(directory, progress)

                output = io.StringIO()
                with mock.patch.object(lifecycle_state, "run_checker", side_effect=stop_at_manual_assessment), \
                        contextlib.redirect_stdout(output):
                    lifecycle_state.orchestrate(run_id)
                response = json.loads(output.getvalue())
                self.assertEqual(response["action"], "ASSESSMENT_REQUIRED")
                self.assertEqual(response["skillId"], lifecycle_state.TARGET_IDS[1])
                progress = lifecycle_state.read_json(run_directory / "progress.json")
                self.assertEqual(progress["currentSkillId"], lifecycle_state.TARGET_IDS[1])
                self.assertEqual(progress["workflowPhase"], "BASELINE")
                self.assertEqual(progress["active"]["skillId"], lifecycle_state.TARGET_IDS[1])
                self.assertEqual(
                    progress["skills"]["api-testing-strategy"]["lifecyclePhase"],
                    lifecycle_state.LIFECYCLE_COMPLETED,
                )
                self.assertTrue(
                    (run_directory / "skills" / "api-testing-strategy"
                     / "post-remediation-comparison.md").is_file()
                )

    def test_orchestrator_requires_plan_hash_authorization_after_finding_approval(self):
        run_id = lifecycle_state.MIGRATABLE_RUN_ID
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            runs_root = root / "assessment-reports" / "skill-lifecycle" / "runs"
            with mock.patch.object(lifecycle_state, "ROOT", root), \
                    mock.patch.object(lifecycle_state, "RUNS_ROOT", runs_root):
                run_directory, _, _ = build_legacy_run(root, run_id)
                with contextlib.redirect_stdout(io.StringIO()):
                    lifecycle_state.migrate_run(run_id)
                    lifecycle_state.record_decision(
                        run_id, "api-testing-strategy-F01", "APPROVE", "Approve proposal", ""
                    )
                target = root / ".claude" / "skills" / "api-testing-strategy" / "SKILL.md"
                target_before = target.read_bytes()
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    lifecycle_state.orchestrate(run_id)
                self.assertEqual(json.loads(output.getvalue())["action"], "PLAN_SET_REQUIRED")
                progress = lifecycle_state.read_json(run_directory / "progress.json")
                finding = progress["findings"]["api-testing-strategy-F01"]
                self.assertEqual(finding["implementationStatus"], "READY")
                self.assertIsNone(finding["changePlanApproval"])
                self.assertIsNone(finding["implementation"])
                self.assertEqual(target.read_bytes(), target_before)

    def test_plan_approval_binds_exact_file_bytes_and_proposal(self):
        skill_id = "api-testing-strategy"
        target_path = ".claude/skills/{}/SKILL.md".format(skill_id)
        target = lifecycle_state.ROOT / target_path
        proposal_digest = "b" * 64
        plan = {
            "findingId": "{}-F01".format(skill_id),
            "proposalSha256": proposal_digest,
            "changes": [{
                "path": target_path,
                "beforeSha256": lifecycle_state.sha256(target.read_bytes()),
                "content": "Approved exact contents.\n",
            }],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            plan_file = directory / "change-plan.json"
            plan_file.write_text(json.dumps(plan), encoding="utf-8")
            finding = {
                "findingId": plan["findingId"],
                "skillId": skill_id,
                "decision": "APPROVE",
                "proposalSha256": proposal_digest,
                "approvedProposalSha256": proposal_digest,
                "implementationStatus": "READY",
                "affectedPaths": [target_path],
                "decisionHistory": [],
            }
            progress = {
                "workflowPhase": "REMEDIATION_REVIEW",
                "findings": {finding["findingId"]: finding},
                "updatedAt": None,
            }
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, progress)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"), \
                    mock.patch.object(lifecycle_state, "save_progress"), \
                    mock.patch.object(lifecycle_state, "now", return_value="2026-01-01T00:00:00Z"), \
                    contextlib.redirect_stdout(io.StringIO()):
                _, _, actual_hash = lifecycle_state.validate_change_plan(
                    directory, finding["findingId"], finding, "change-plan.json"
                )
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "supplied plan hash"):
                    lifecycle_state.approve_plan(
                        "plan-test", finding["findingId"], "change-plan.json", "0" * 64, "approve"
                    )
                lifecycle_state.approve_plan(
                    "plan-test", finding["findingId"], "change-plan.json", actual_hash, "approve exact plan"
                )
                lifecycle_state.require_plan_approval(directory, finding, plan_file, actual_hash)

            original_target = target.read_bytes()
            changed_plan = dict(plan)
            changed_plan["changes"] = [dict(plan["changes"][0], content="Changed after approval.\n")]
            plan_file.write_text(json.dumps(changed_plan), encoding="utf-8")
            _, _, changed_hash = lifecycle_state.validate_change_plan(
                directory, finding["findingId"], finding, "change-plan.json"
            )
            self.assertNotEqual(actual_hash, changed_hash)
            with self.assertRaisesRegex(lifecycle_state.LifecycleError, "SME-approved plan hash"):
                lifecycle_state.require_plan_approval(directory, finding, plan_file, changed_hash)
            with mock.patch.object(
                lifecycle_state, "load_run", return_value=(directory, {}, progress)
            ), mock.patch.object(lifecycle_state, "validate_remediation_gate"):
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "SME-approved plan hash"):
                    lifecycle_state.apply_approved(
                        "plan-test", finding["findingId"], "change-plan.json"
                    )
            self.assertEqual(target.read_bytes(), original_target)

    def test_provenance_accepts_only_recorded_approved_target_changes(self):
        skill_id = "api-testing-strategy"
        relative_target = ".claude/skills/{}/SKILL.md".format(skill_id)
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            target = root / relative_target
            target.parent.mkdir(parents=True)
            original_content = b"# Baseline\n"
            target.write_bytes(original_content)
            baseline_hash, baseline_files = lifecycle_state.fingerprint(target.parent)
            run_directory = root / "runs" / "provenance-test"
            findings = {}
            transitions = (
                ("F01", original_content, "# Approved change\n", "2026-01-01T00:00:02Z"),
                ("F02", b"# Approved change\n", "# Approved twice\n", "2026-01-01T00:00:01Z"),
            )
            for index, (suffix, before_content, after_content, finished_at) in enumerate(transitions):
                finding_id = "{}-{}".format(skill_id, suffix)
                finding_dir = (
                    run_directory / "skills" / skill_id / "implementation" / finding_id
                )
                finding_dir.mkdir(parents=True)
                backup_name = "backup-0.bin"
                (finding_dir / backup_name).write_bytes(before_content)
                plan_relative = (
                    "skills/{}/implementation/{}/change-plan.json".format(skill_id, finding_id)
                )
                backup_relative = (
                    "skills/{}/implementation/{}/{}".format(skill_id, finding_id, backup_name)
                )
                finding = {
                    "findingId": finding_id,
                    "skillId": skill_id,
                    "decision": "APPROVE",
                    "proposedRemediation": "Clarify sequence {}".format(index + 1),
                    "expectedOutcome": "The workflow is clear {}".format(index + 1),
                    "affectedPaths": [relative_target],
                    "implementationStatus": "APPLIED",
                    "implementation": {
                        "finishedAt": finished_at,
                        "plan": plan_relative,
                        "backups": [{
                            "path": relative_target,
                            "backup": backup_relative,
                        }],
                        "changedPaths": [relative_target],
                    },
                }
                finding["proposalSha256"] = lifecycle_state.proposal_hash(finding)
                finding["approvedProposalSha256"] = finding["proposalSha256"]
                plan = {
                    "findingId": finding_id,
                    "proposalSha256": finding["approvedProposalSha256"],
                    "changes": [{
                        "path": relative_target,
                        "beforeSha256": lifecycle_state.sha256(before_content),
                        "content": after_content,
                    }],
                }
                plan_file = finding_dir / "change-plan.json"
                plan_file.write_text(json.dumps(plan), encoding="utf-8")
                plan_hash = lifecycle_state.sha256(plan_file.read_bytes())
                finding["implementation"]["planSha256"] = plan_hash
                finding["changePlanApproval"] = {
                    "plan": plan_relative,
                    "planSha256": plan_hash,
                    "proposalSha256": finding["approvedProposalSha256"],
                }
                findings[finding_id] = finding
            manifest = {
                "targets": [{
                    "id": skill_id,
                    "sourceFingerprint": baseline_hash,
                }],
            }
            progress = {
                "skills": {
                    skill_id: {
                        "baselineFiles": baseline_files,
                    },
                },
                "findings": findings,
            }
            target.write_bytes(b"# Approved twice\n")
            with mock.patch.object(lifecycle_state, "ROOT", root):
                lifecycle_state.validate_skill_provenance(
                    run_directory, manifest, progress, skill_id
                )

                target.write_text("# Unapproved drift\n", encoding="utf-8")
                with self.assertRaisesRegex(lifecycle_state.LifecycleError, "target content differs"):
                    lifecycle_state.validate_skill_provenance(
                        run_directory, manifest, progress, skill_id
                    )


if __name__ == "__main__":
    unittest.main()
