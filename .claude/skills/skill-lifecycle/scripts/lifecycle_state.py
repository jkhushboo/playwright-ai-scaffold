#!/usr/bin/env python3
"""Persist skill-lifecycle runs and gate checker, decision, and remediation transitions.

Usage:
  python lifecycle_state.py init <run-id>
  python lifecycle_state.py migrate <run-id>
  python lifecycle_state.py status <run-id>
  python lifecycle_state.py resume <run-id>
  python lifecycle_state.py begin <run-id> <skill-id> [--retry-blocked]
  python lifecycle_state.py run-checker <run-id>
  python lifecycle_state.py complete <run-id> --assessment-json <path> --report <path>
  python lifecycle_state.py pause <run-id>
  python lifecycle_state.py finalize-baseline <run-id> <skill-id> --report <path>
  python lifecycle_state.py decide <run-id> <finding-id> <APPROVE|REJECT|SKIP|CUSTOM>
  python lifecycle_state.py confirm-custom <run-id> <finding-id> <solution-sha256>
  python lifecycle_state.py plan-hash <run-id> <finding-id> --change-plan <path>
  python lifecycle_state.py approve-plan <run-id> <finding-id> --change-plan <path> --plan-sha256 <sha256>
  python lifecycle_state.py apply-approved <run-id> <finding-id> --change-plan <path>
  python lifecycle_state.py record-decisions <run-id> --decisions <path>
  python lifecycle_state.py plan-set-hash <run-id> --plan-set <path>
  python lifecycle_state.py approve-plan-set <run-id> --plan-set <path> --plan-set-sha256 <sha256>
  python lifecycle_state.py apply-plan-set <run-id> --plan-set <path>
  python lifecycle_state.py orchestrate <run-id>
  python lifecycle_state.py close-review <run-id>
  python lifecycle_state.py begin-post <run-id> <skill-id>
  python lifecycle_state.py finalize-post <run-id> <skill-id> --report <path>
  python lifecycle_state.py render-html <run-id>

The assessment checker remains the source of automated checks. This helper validates
artifacts and state; it does not score skills or prevent other tools from editing files.
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from render_reports import render_report_html, validate_html_report


ROOT = Path(__file__).resolve().parents[4]
RUNS_ROOT = ROOT / "assessment-reports" / "skill-lifecycle" / "runs"
CHECKER = ROOT / ".claude" / "skills" / "assess-skill" / "scripts" / "check_skill.py"
TARGET_IDS = (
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
TARGET_COUNT = len(TARGET_IDS)
MIGRATABLE_RUN_ID = "run-2026-11-27-1537"
PROTECTED_REMEDIATION_PATHS = {
    ".claude/skills/assess-skill/scripts/check_skill.py",
    ".claude/skills/assess-skill/references/rubric.md",
    ".claude/skills/assess-skill/templates/assessment-report.md",
}
WEIGHTS = {
    "Structure & naming": 10,
    "Frontmatter": 15,
    "Description quality": 20,
    "Body sections": 20,
    "Instruction quality": 15,
    "Scripts": 10,
    "Security & safety": 10,
}
VALID_STATES = {"NOT_STARTED", "IN_PROGRESS", "COMPLETED", "BLOCKED"}
VALID_DECISIONS = {"APPROVE", "REJECT", "SKIP", "CUSTOM"}
PROGRESS_SCHEMA_VERSION = 3
ORCHESTRATION_SCHEMA_VERSION = 1
PLAN_SET_SCHEMA_VERSION = 1
LIFECYCLE_NOT_STARTED = "NOT_STARTED"
LIFECYCLE_BASELINE_IN_PROGRESS = "BASELINE_IN_PROGRESS"
LIFECYCLE_BASELINE_REPORT_READY = "BASELINE_REPORT_READY"
LIFECYCLE_REMEDIATION_REVIEW = "REMEDIATION_REVIEW"
LIFECYCLE_POST_REMEDIATION = "POST_REMEDIATION"
LIFECYCLE_COMPLETED = "COMPLETED"
LIFECYCLE_BLOCKED = "BLOCKED"
RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")
FINDING_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$")


class LifecycleError(Exception):
    """An expected validation or state-transition failure."""


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def proposal_hash(finding):
    proposal = {
        "proposedRemediation": finding["proposedRemediation"].strip(),
        "expectedOutcome": finding["expectedOutcome"].strip(),
        "affectedPaths": sorted(path.replace("\\", "/") for path in finding["affectedPaths"]),
    }
    return sha256(canonical_json(proposal))


def require(condition, message):
    if not condition:
        raise LifecycleError(message)


def validate_run_id(run_id):
    require(bool(RUN_ID_RE.fullmatch(run_id)), "run-id must use letters, numbers, dot, underscore, or hyphen")
    return run_id


def run_dir(run_id):
    validate_run_id(run_id)
    path = RUNS_ROOT / run_id
    require(path.resolve().parent == RUNS_ROOT.resolve(), "run path escapes the configured runs directory")
    return path


def relative_to(path, parent, label):
    resolved = Path(path).resolve()
    base = Path(parent).resolve()
    try:
        resolved.relative_to(base)
    except ValueError:
        raise LifecycleError("{} must be inside {}".format(label, base))
    return resolved


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".lifecycle-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, str(path))
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def write_json(path, value):
    atomic_write(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as error:
        raise LifecycleError("cannot read valid JSON from {}: {}".format(path, error))


def skill_dir(skill_id):
    require(skill_id in TARGET_IDS,
            "skill is not in the frozen {}-skill scope: {}".format(TARGET_COUNT, skill_id))
    path = ROOT / ".claude" / "skills" / skill_id
    relative_to(path, ROOT / ".claude" / "skills", "skill path")
    return path


def fingerprint(path):
    path = Path(path)
    require(path.is_dir() and (path / "SKILL.md").is_file(), "skill directory or SKILL.md is missing: {}".format(path))
    records = []
    for item in sorted(path.rglob("*"), key=lambda entry: entry.as_posix().lower()):
        if item.is_symlink():
            raise LifecycleError("symlinks are not supported in a target skill: {}".format(item))
        if item.is_file():
            relative_to(item, path, "skill file")
            records.append({
                "path": item.relative_to(path).as_posix(),
                "sha256": sha256(item.read_bytes()),
            })
    require(records, "target skill contains no files: {}".format(path))
    return sha256(canonical_json(records)), records


def make_manifest(run_id):
    targets = []
    for skill_id in TARGET_IDS:
        path = skill_dir(skill_id)
        digest, files = fingerprint(path)
        targets.append({
            "id": skill_id,
            "path": path.relative_to(ROOT).as_posix(),
            "sourceFingerprint": digest,
            "sourceFileCount": len(files),
        })
    manifest = {
        "schemaVersion": 1,
        "runId": run_id,
        "createdAt": now(),
        "targetCount": TARGET_COUNT,
        "targets": targets,
    }
    manifest["manifestSha256"] = sha256(canonical_json(manifest))
    return manifest


def validate_manifest(manifest, run_id):
    require(manifest.get("schemaVersion") == 1, "unsupported manifest schema")
    require(manifest.get("runId") == run_id, "manifest run-id mismatch")
    targets = manifest.get("targets")
    require(isinstance(targets, list) and len(targets) == TARGET_COUNT,
            "manifest must contain exactly {} targets".format(TARGET_COUNT))
    ids = [target.get("id") for target in targets]
    require(all(isinstance(skill_id, str) for skill_id in ids), "manifest target IDs must be strings")
    require(len(set(ids)) == TARGET_COUNT, "manifest target IDs must be unique")
    require(ids == list(TARGET_IDS), "manifest target IDs or order do not match the fixed scope")
    for target in targets:
        expected = (ROOT / target["path"]).resolve()
        require(expected == skill_dir(target["id"]).resolve(), "manifest target path mismatch for {}".format(target["id"]))
        require(isinstance(target.get("sourceFingerprint"), str), "manifest source fingerprint missing")
    saved = manifest.get("manifestSha256")
    unhashed = dict(manifest)
    unhashed.pop("manifestSha256", None)
    require(saved == sha256(canonical_json(unhashed)), "manifest hash mismatch")


def load_run(run_id):
    directory = run_dir(run_id)
    require(directory.is_dir(), "run does not exist: {}".format(directory))
    manifest = read_json(directory / "manifest.json")
    validate_manifest(manifest, run_id)
    progress = read_json(directory / "progress.json")
    require(progress.get("schemaVersion") == PROGRESS_SCHEMA_VERSION,
            "unsupported progress schema; migrate this run before resuming")
    require(progress.get("runId") == run_id, "progress run-id mismatch")
    require(progress.get("manifestSha256") == manifest["manifestSha256"], "progress references a different manifest")
    require(set(progress.get("skills", {})) == set(TARGET_IDS), "progress does not contain exactly the manifest targets")
    orchestration = progress.get("orchestration")
    require(isinstance(orchestration, dict)
            and orchestration.get("schemaVersion") == ORCHESTRATION_SCHEMA_VERSION
            and isinstance(orchestration.get("planSets"), dict),
            "orchestration state is missing or unsupported")
    return directory, manifest, progress


def save_progress(directory, progress):
    write_json(directory / "progress.json", progress)


def active_attempt(progress):
    active = progress.get("active")
    require(isinstance(active, dict), "there is no active skill attempt")
    require(active.get("stage") in ("baseline", "post"), "active attempt has an invalid stage")
    require(active.get("skillId") in TARGET_IDS, "active attempt skill is outside the frozen scope")
    require(isinstance(active.get("attemptId"), str) and active["attemptId"],
            "active attempt ID is missing")
    return active


def target_record(manifest, skill_id):
    for target in manifest["targets"]:
        if target["id"] == skill_id:
            return target
    raise LifecycleError("skill is not in the frozen manifest: {}".format(skill_id))


def next_skill_id(progress):
    return next(
        (skill_id for skill_id in TARGET_IDS
         if progress["skills"][skill_id].get("lifecyclePhase") != LIFECYCLE_COMPLETED),
        None,
    )


def attempt_dir(directory, skill_id, attempt_id):
    path = directory / "skills" / skill_id / "attempts" / attempt_id
    return relative_to(path, directory / "skills" / skill_id / "attempts", "attempt path")


def init_run(run_id):
    directory = run_dir(run_id)
    require(not directory.exists(), "run already exists; use status/resume rather than overwriting it")
    manifest = make_manifest(run_id)
    progress = {
        "schemaVersion": PROGRESS_SCHEMA_VERSION,
        "runId": run_id,
        "manifestSha256": manifest["manifestSha256"],
        "createdAt": now(),
        "updatedAt": now(),
        "workflowPhase": "BASELINE",
        "resumePhase": None,
        "baselineComplete": False,
        "remediationGate": "PER_SKILL",
        "currentSkillId": None,
        "active": None,
        "skills": {
            skill_id: {
                "state": "NOT_STARTED",
                "lifecyclePhase": LIFECYCLE_NOT_STARTED,
                "attempts": [],
                "baseline": None,
                "baselineFiles": None,
                "blockReason": None,
            }
            for skill_id in TARGET_IDS
        },
        "findings": {},
        "postAssessments": {},
        "orchestration": {
            "schemaVersion": ORCHESTRATION_SCHEMA_VERSION,
            "planSets": {},
        },
    }
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / "manifest.json", manifest)
    write_json(directory / "progress.json", progress)
    print("Initialized run {} with the frozen {}-skill manifest.".format(run_id, TARGET_COUNT))
    print("No skills were assessed. Run: python .claude\\skills\\skill-lifecycle\\scripts\\lifecycle_state.py begin {} <skill-id>".format(run_id))


def migrate_v2_progress(directory, manifest, progress):
    run_id = manifest["runId"]
    require(progress.get("runId") == run_id
            and progress.get("manifestSha256") == manifest["manifestSha256"],
            "schema-v2 progress does not match the frozen manifest")
    require(set(progress.get("skills", {})) == set(TARGET_IDS)
            and isinstance(progress.get("findings"), dict),
            "schema-v2 progress does not contain the exact frozen scope")
    require(isinstance(progress.get("schemaMigrations", []), list),
            "schema-v2 migration history is invalid")
    skill_id = progress.get("currentSkillId")
    require(skill_id in TARGET_IDS
            and progress.get("workflowPhase") in ("REMEDIATION_REVIEW", "POST_REMEDIATION")
            and progress.get("active") is None,
            "schema-v2 run is not at a safe migration checkpoint")
    require(progress["skills"][skill_id].get("lifecyclePhase") in (
        LIFECYCLE_REMEDIATION_REVIEW, LIFECYCLE_POST_REMEDIATION
    ), "schema-v2 current skill phase is inconsistent")
    for previous_skill_id in TARGET_IDS[:TARGET_IDS.index(skill_id)]:
        validate_finalized_skill(directory, manifest, progress, previous_skill_id)
    for later_skill_id in TARGET_IDS[TARGET_IDS.index(skill_id) + 1:]:
        item = progress["skills"][later_skill_id]
        require(item.get("state") == "NOT_STARTED"
                and item.get("lifecyclePhase") == LIFECYCLE_NOT_STARTED
                and not item.get("attempts")
                and item.get("baseline") is None,
                "schema-v2 later skill {} is not untouched".format(later_skill_id))

    validate_remediation_gate(
        directory, manifest, progress, skill_id, allow_incomplete=True
    )
    for finding in progress["findings"].values():
        if finding.get("skillId") != skill_id:
            continue
        decision = finding.get("decision")
        status = finding.get("implementationStatus")
        require(decision in VALID_DECISIONS or decision == "PENDING",
                "schema-v2 finding has an invalid decision")
        if decision in ("APPROVE", "CUSTOM"):
            if decision == "CUSTOM":
                custom = finding.get("customRemediation")
                if isinstance(custom, dict) and custom.get("approval") == "APPROVED":
                    validate_finding_approval(finding)
                else:
                    require(status == "NOT_AUTHORIZED",
                            "pending custom remediation is incorrectly authorized")
            else:
                validate_finding_approval(finding)
            require(status in ("READY", "APPLIED", "IN_PROGRESS", "BLOCKED")
                    or (decision == "CUSTOM" and status == "NOT_AUTHORIZED"),
                    "schema-v2 approved finding status is inconsistent")
        else:
            require(status == "NOT_AUTHORIZED"
                    and finding.get("approvedProposalSha256") is None,
                    "schema-v2 rejected, skipped, or pending finding is authorized")

    orchestration = progress.get("orchestration")
    if orchestration is None:
        orchestration = {
            "schemaVersion": ORCHESTRATION_SCHEMA_VERSION,
            "planSets": {},
        }
    require(isinstance(orchestration, dict)
            and orchestration.get("schemaVersion") == ORCHESTRATION_SCHEMA_VERSION
            and isinstance(orchestration.get("planSets"), dict),
            "schema-v2 orchestration metadata is invalid")

    migrated = json.loads(json.dumps(progress))
    migrated["schemaVersion"] = PROGRESS_SCHEMA_VERSION
    migrated["orchestration"] = orchestration
    migrated.setdefault("schemaMigrations", []).append({
        "from": 2,
        "to": PROGRESS_SCHEMA_VERSION,
        "at": now(),
    })
    return migrated


def migrate_run(run_id):
    require(run_id == MIGRATABLE_RUN_ID,
            "only the reviewed legacy run {} is eligible for this migration".format(MIGRATABLE_RUN_ID))
    directory = run_dir(run_id)
    require(directory.is_dir(), "run does not exist: {}".format(directory))
    manifest = read_json(directory / "manifest.json")
    validate_manifest(manifest, run_id)
    progress = read_json(directory / "progress.json")
    if progress.get("schemaVersion") == PROGRESS_SCHEMA_VERSION:
        load_run(run_id)
        print("Run {} is already on schema {}.".format(run_id, PROGRESS_SCHEMA_VERSION))
        return
    if progress.get("schemaVersion") == 2:
        progress_path = directory / "progress.json"
        original_bytes = progress_path.read_bytes()
        migrated = migrate_v2_progress(directory, manifest, progress)
        backup_path = directory / "progress.v2.backup.json"
        migration_path = directory / "migration-v2-to-v3.json"
        original_hash = sha256(original_bytes)
        if backup_path.exists():
            require(backup_path.read_bytes() == original_bytes,
                    "existing schema-v2 progress backup differs; refusing migration")
        else:
            atomic_write(backup_path, original_bytes)
        migrated_at = migrated["schemaMigrations"][-1]["at"]
        if migration_path.exists():
            existing_migration = read_json(migration_path)
            require(existing_migration.get("runId") == run_id
                    and existing_migration.get("fromSchemaVersion") == 2
                    and existing_migration.get("toSchemaVersion") == PROGRESS_SCHEMA_VERSION
                    and existing_migration.get("sourceProgressSha256") == original_hash
                    and isinstance(existing_migration.get("migratedAt"), str),
                    "existing migration record differs; refusing migration")
            migrated_at = existing_migration["migratedAt"]
            migrated["schemaMigrations"][-1]["at"] = migrated_at
        migration_record = {
            "runId": run_id,
            "fromSchemaVersion": 2,
            "toSchemaVersion": PROGRESS_SCHEMA_VERSION,
            "sourceProgressSha256": original_hash,
            "migratedAt": migrated_at,
        }
        if migration_path.exists():
            require(read_json(migration_path) == migration_record,
                    "existing migration record differs; refusing migration")
        else:
            write_json(migration_path, migration_record)
        save_progress(directory, migrated)
        print("Migrated {} from schema 2 to schema {} without changing baseline or finding approvals.".format(
            run_id, PROGRESS_SCHEMA_VERSION
        ))
        return
    require(progress.get("schemaVersion") == 1, "migration requires progress schema version 1")
    require(progress.get("runId") == run_id
            and progress.get("manifestSha256") == manifest["manifestSha256"],
            "legacy progress does not match the frozen manifest")
    require(progress.get("workflowPhase") == "AWAITING_NEXT_SKILL"
            and progress.get("active") is None
            and progress.get("baselineComplete") is False
            and progress.get("remediationGate") == "LOCKED",
            "legacy run is not at the reviewed migration checkpoint")
    require(set(progress.get("skills", {})) == set(TARGET_IDS),
            "legacy progress does not contain the exact frozen manifest")
    require(progress.get("postAssessments") == {},
            "legacy run already contains post-assessment state")
    api_skill_id = "api-testing-strategy"
    api_item = progress["skills"][api_skill_id]
    require(api_item.get("state") == "COMPLETED"
            and isinstance(api_item.get("baseline"), dict)
            and len(api_item.get("attempts", [])) == 1,
            "legacy api-testing-strategy baseline state is not migration-ready")
    for skill_id in TARGET_IDS:
        if skill_id == api_skill_id:
            continue
        item = progress["skills"][skill_id]
        require(item.get("state") == "NOT_STARTED"
                and not item.get("attempts")
                and item.get("baseline") is None,
                "legacy skill {} is not untouched; refusing migration".format(skill_id))
    require(progress.get("findings") and isinstance(progress["findings"], dict),
            "legacy finding evidence is missing")

    baseline = api_item["baseline"]
    attempt = get_attempt(api_item, baseline.get("attemptId"))
    require(attempt.get("stage") == "baseline"
            and attempt.get("phase") == "COMPLETED"
            and attempt.get("state") in ("IN_PROGRESS", "COMPLETED"),
            "legacy baseline attempt is not complete")
    target = skill_dir(api_skill_id)
    source_fingerprint, source_files = fingerprint(target)
    require(source_fingerprint == target_record(manifest, api_skill_id)["sourceFingerprint"],
            "target changed since the legacy run was initialized; refusing migration")

    out = attempt_dir(directory, api_skill_id, attempt["attemptId"])
    assessment_path = relative_to(directory / baseline.get("assessmentJson"), out, "assessment JSON")
    report_path = relative_to(directory / baseline.get("report"), out, "baseline report")
    checker_path = relative_to(directory / attempt.get("checkerJson"), out, "checker JSON")
    attempt_path = out / "attempt.json"
    require(assessment_path.is_file() and report_path.is_file() and checker_path.is_file()
            and attempt_path.is_file(),
            "legacy baseline evidence is incomplete; refusing migration")
    assessment = read_json(assessment_path)
    checker_result = read_json(checker_path)
    attempt_log = read_json(attempt_path)
    require(attempt_log.get("exitCode") == attempt.get("checkerExitCode")
            and attempt_log.get("failureCount") == attempt.get("failureCount")
            and attempt_log.get("warningCount") == attempt.get("warningCount"),
            "legacy checker attempt record differs from persisted progress")
    failures, _ = validate_checker_result(checker_result, target)
    require(attempt.get("checkerExitCode") in (0, 1)
            and ((attempt["checkerExitCode"] == 0) == (failures == 0)),
            "legacy checker exit code conflicts with its results")
    findings = validate_assessment(assessment, api_skill_id, attempt, checker_result)
    validate_individual_report(
        report_path.read_text(encoding="utf-8-sig"), assessment, checker_result, attempt
    )
    require(assessment.get("totalScore") == 83 and assessment.get("grade") == "B"
            and baseline.get("totalScore") == 83 and baseline.get("grade") == "B"
            and baseline.get("sectionScores") == assessment.get("sectionScores"),
            "legacy api-testing-strategy baseline is not the expected validated 83/B record")
    require(baseline.get("assessmentJson") == attempt.get("assessmentJson")
            and baseline.get("report") == attempt.get("report"),
            "legacy baseline paths differ from the completed attempt")
    stored_finding_ids = {
        finding_id for finding_id, finding in progress["findings"].items()
        if finding.get("skillId") == api_skill_id
    }
    require(stored_finding_ids == {finding["findingId"] for finding in findings},
            "legacy finding ledger differs from assessment evidence")
    require(all(finding.get("skillId") == api_skill_id
                for finding in progress["findings"].values()),
            "legacy finding ledger contains out-of-scope skill records")
    for finding in findings:
        stored = progress["findings"][finding["findingId"]]
        for field in (
            "findingId", "criterionRef", "priority", "scoreImpact", "evidence",
            "proposedRemediation", "expectedOutcome", "affectedPaths",
        ):
            require(stored.get(field) == finding.get(field),
                    "legacy finding data differs for {}".format(finding["findingId"]))
        require(stored.get("proposalSha256") == proposal_hash(finding)
                and stored.get("decision") == "PENDING"
                and stored.get("decisionHistory") == []
                and stored.get("approvedProposalSha256") is None
                and stored.get("customRemediation") is None
                and stored.get("changePlanApproval") is None
                and stored.get("implementationStatus") == "NOT_AUTHORIZED"
                and not stored.get("implementation"),
                "legacy finding approval or implementation state is unsafe")

    migrated = json.loads(json.dumps(progress))
    migrated["schemaVersion"] = PROGRESS_SCHEMA_VERSION
    migrated["orchestration"] = {
        "schemaVersion": ORCHESTRATION_SCHEMA_VERSION,
        "planSets": {},
    }
    migrated["currentSkillId"] = api_skill_id
    migrated["workflowPhase"] = "REMEDIATION_REVIEW"
    migrated["remediationGate"] = "PER_SKILL"
    migrated["baselineComplete"] = False
    for skill_id in TARGET_IDS:
        item = migrated["skills"][skill_id]
        if skill_id == api_skill_id:
            item["lifecyclePhase"] = LIFECYCLE_REMEDIATION_REVIEW
            item["baselineFiles"] = source_files
            item["baseline"]["sourceFiles"] = source_files
            migrated_attempt = get_attempt(item, baseline["attemptId"])
            migrated_attempt["state"] = "COMPLETED"
        else:
            item["lifecyclePhase"] = LIFECYCLE_NOT_STARTED
            item["baselineFiles"] = None
    migrated["updatedAt"] = now()
    save_progress(directory, migrated)
    print("Migrated {} to schema {}. api-testing-strategy is review-ready; no SME approval was created.".format(
        run_id, PROGRESS_SCHEMA_VERSION
    ))


def show_status(run_id):
    directory, manifest, progress = load_run(run_id)
    counts = {state: 0 for state in VALID_STATES}
    for item in progress["skills"].values():
        require(item.get("state") in VALID_STATES, "invalid skill state in progress record")
        counts[item["state"]] += 1
    active = progress["active"]
    if isinstance(active, dict):
        active_item = find_active_item(progress, active)
        active_attempt_record = get_attempt(active_item, active.get("attemptId"))
        active = dict(active)
        active["phase"] = active_attempt_record.get("phase")
    current_skill_id = progress.get("currentSkillId")
    current_skill_gate = "LOCKED"
    if current_skill_id in TARGET_IDS:
        lifecycle_phase = progress["skills"][current_skill_id].get("lifecyclePhase")
        if lifecycle_phase in (LIFECYCLE_REMEDIATION_REVIEW, LIFECYCLE_POST_REMEDIATION):
            current_skill_gate = "OPEN"
    print(json.dumps({
        "runId": run_id,
        "manifestSha256": manifest["manifestSha256"],
        "workflowPhase": progress["workflowPhase"],
        "currentSkillId": current_skill_id,
        "currentSkillGate": current_skill_gate,
        "active": active,
        "states": counts,
        "lifecyclePhases": {
            phase: sum(
                item.get("lifecyclePhase") == phase
                for item in progress["skills"].values()
            )
            for phase in (
                LIFECYCLE_NOT_STARTED,
                LIFECYCLE_BASELINE_IN_PROGRESS,
                LIFECYCLE_BASELINE_REPORT_READY,
                LIFECYCLE_REMEDIATION_REVIEW,
                LIFECYCLE_POST_REMEDIATION,
                LIFECYCLE_COMPLETED,
                LIFECYCLE_BLOCKED,
            )
        },
        "baselineComplete": baseline_complete(progress),
        "remediationGate": "PER_SKILL",
        "runDirectory": directory.relative_to(ROOT).as_posix(),
    }, indent=2))


def baseline_complete(progress):
    return (
        set(progress.get("skills", {})) == set(TARGET_IDS)
        and all(progress["skills"][skill_id].get("state") == "COMPLETED"
                and progress["skills"][skill_id].get("baseline") for skill_id in TARGET_IDS)
        and progress.get("active") is None
    )


def fingerprint_digest(records):
    return sha256(canonical_json(records))


def validate_skill_provenance(directory, manifest, progress, skill_id, allow_incomplete=False):
    item = progress["skills"][skill_id]
    source_files = item.get("baselineFiles")
    require(isinstance(source_files, list) and source_files,
            "baseline file hashes are missing for {}".format(skill_id))
    baseline_files = {}
    for record in source_files:
        require(isinstance(record, dict)
                and isinstance(record.get("path"), str)
                and isinstance(record.get("sha256"), str)
                and re.fullmatch(r"[a-fA-F0-9]{64}", record["sha256"]),
                "baseline file hash record is invalid for {}".format(skill_id))
        relative = record["path"]
        require(relative not in baseline_files and ".." not in Path(relative).parts,
                "baseline file list has duplicate or unsafe paths for {}".format(skill_id))
        baseline_files[relative] = record["sha256"].lower()
    require(
        fingerprint_digest([
            {"path": path, "sha256": baseline_files[path]}
            for path in sorted(baseline_files, key=lambda value: value.lower())
        ]) == target_record(manifest, skill_id)["sourceFingerprint"],
        "stored baseline file hashes differ from the frozen manifest for {}".format(skill_id),
    )

    expected_files = dict(baseline_files)
    findings = [
        finding for finding in progress["findings"].values()
        if finding.get("skillId") == skill_id
    ]
    applied = sorted(
        (finding for finding in findings if finding.get("implementationStatus") == "APPLIED"),
        key=lambda finding: finding.get("implementation", {}).get("finishedAt", ""),
    )
    incomplete = [
        finding for finding in findings
        if finding.get("implementationStatus") in ("IN_PROGRESS", "BLOCKED")
    ]
    require(not incomplete or allow_incomplete,
            "an interrupted implementation must be resumed before continuing")
    partial_allowed = {}

    applied_plans = []
    for finding in applied:
        validate_finding_approval(finding)
        implementation = finding.get("implementation")
        require(isinstance(implementation, dict),
                "implementation journal is missing for {}".format(finding["findingId"]))
        plan_file, plan, plan_hash = validate_change_plan(
            directory, finding["findingId"], finding, implementation.get("plan")
        )
        require(implementation.get("planSha256") == plan_hash,
                "implementation plan hash differs for {}".format(finding["findingId"]))
        require_plan_approval(directory, finding, plan_file, plan_hash)
        changes = plan["changes"]
        expected_paths = {change["path"].replace("\\", "/") for change in changes}
        changed_paths = {
            path.replace("\\", "/")
            for path in implementation.get("changedPaths", [])
        }
        require(changed_paths == expected_paths,
                "implementation evidence does not cover the approved plan for {}".format(finding["findingId"]))
        backups = {
            item.get("path"): item.get("backup")
            for item in implementation.get("backups", [])
        }
        backup_paths = set()
        for change in changes:
            relative = change["path"].replace("\\", "/")
            skill_relative = Path(relative).relative_to(
                Path(".claude") / "skills" / skill_id
            ).as_posix()
            before_hash = change.get("beforeSha256")
            before_hash = before_hash.lower() if isinstance(before_hash, str) else None
            after_hash = sha256(change["content"])
            if before_hash is not None and before_hash != after_hash:
                backup_relative = backups.get(relative)
                require(isinstance(backup_relative, str),
                        "implementation backup is missing for {}".format(relative))
                backup = path_in_run(directory, backup_relative, "implementation backup")
                require(backup.is_file() and sha256(backup.read_bytes()) == before_hash,
                        "implementation backup hash differs for {}".format(relative))
                backup_paths.add(relative)
        require(set(backups) == backup_paths,
                "implementation backups differ from changed pre-existing plan files for {}".format(
                    finding["findingId"]
                ))
        applied_plans.append((finding, changes))

    remaining_plans = list(applied_plans)
    while remaining_plans:
        ready_index = None
        ready_changes = None
        for index, (_, changes) in enumerate(remaining_plans):
            normalized_changes = []
            for change in changes:
                relative = change["path"].replace("\\", "/")
                skill_relative = Path(relative).relative_to(
                    Path(".claude") / "skills" / skill_id
                ).as_posix()
                before_hash = change.get("beforeSha256")
                before_hash = before_hash.lower() if isinstance(before_hash, str) else None
                normalized_changes.append((skill_relative, before_hash, sha256(change["content"])))
            if all(expected_files.get(path) == before for path, before, _ in normalized_changes):
                ready_index = index
                ready_changes = normalized_changes
                break
        require(ready_index is not None,
                "approved implementations do not form a valid baseline-to-current provenance chain for {}".format(
                    skill_id
                ))
        for path, _, after_hash in ready_changes:
            expected_files[path] = after_hash
        remaining_plans.pop(ready_index)

    if allow_incomplete:
        for finding in incomplete:
            implementation = finding.get("implementation")
            require(isinstance(implementation, dict),
                    "interrupted implementation journal is missing")
            plan_file, plan, plan_hash = validate_change_plan(
                directory, finding["findingId"], finding, implementation.get("plan")
            )
            require(implementation.get("planSha256") == plan_hash,
                    "interrupted implementation plan hash differs")
            require_plan_approval(directory, finding, plan_file, plan_hash)
            for change in plan["changes"]:
                relative = change["path"].replace("\\", "/")
                skill_relative = Path(relative).relative_to(
                    Path(".claude") / "skills" / skill_id
                ).as_posix()
                before_hash = change.get("beforeSha256")
                before_hash = before_hash.lower() if isinstance(before_hash, str) else None
                require(expected_files.get(skill_relative) == before_hash,
                        "interrupted change does not follow recorded provenance for {}".format(relative))
                partial_allowed[skill_relative] = {before_hash, sha256(change["content"])}
                if before_hash is None:
                    expected_files[skill_relative] = None

    actual_records = fingerprint(skill_dir(skill_id))[1]
    actual_files = {record["path"]: record["sha256"] for record in actual_records}
    missing_allowed = {
        path for path, hashes in partial_allowed.items()
        if None in hashes and path not in actual_files
    }
    require(set(actual_files) | missing_allowed == set(expected_files),
            "target file set differs from baseline and approved implementation records for {}".format(skill_id))
    for relative, expected_hash in expected_files.items():
        allowed = partial_allowed.get(relative)
        actual_hash = actual_files.get(relative)
        require(actual_hash == expected_hash
                or (allowed is not None and actual_hash in allowed),
                "target content differs from baseline and approved implementation records for {}".format(relative))


def markdown_normalize(value):
    text = html.unescape(str(value))
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 \2", text)
    text = text.replace("`", "").replace("*", "").replace("~", "")
    return re.sub(r"\s+", " ", text).strip().casefold()


def markdown_table_rows(text):
    rows = []
    for line in text.splitlines():
        if "|" not in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells):
            continue
        rows.append(cells)
    return rows


def number_text(value):
    return format(value, "g") if isinstance(value, (int, float)) else str(value)


def report_has_row_value(rows, label, value):
    normalized_label = markdown_normalize(label)
    normalized_value = markdown_normalize(value)
    return any(
        any(normalized_label in markdown_normalize(cell) for cell in row)
        and any(normalized_value == markdown_normalize(cell)
                or normalized_value in markdown_normalize(cell) for cell in row)
        for row in rows
    )


def report_has_evidence_rows(rows, reference, evidence):
    normalized_reference = markdown_normalize(reference)
    for item in evidence:
        normalized_path = markdown_normalize(item["path"])
        line = item.get("line")
        matched = False
        for row in rows:
            row_text = markdown_normalize(" ".join(row))
            if normalized_reference not in row_text or normalized_path not in row_text:
                continue
            if line is None or re.search(r"(?<!\d){}(?!\d)".format(line), row_text):
                matched = True
                break
        if not matched:
            return False
    return True


def report_has_reference_result(rows, reference, statuses):
    normalized_reference = markdown_normalize(reference)
    normalized_statuses = tuple(markdown_normalize(status) for status in statuses)
    return any(
        any(normalized_reference == markdown_normalize(cell) for cell in row)
        and len(row) > 1
        and any(status in markdown_normalize(row[1]) for status in normalized_statuses)
        for row in rows
    )


def checker_status_aliases(status):
    return {
        "pass": ("pass", "✅"),
        "fail": ("fail", "❌"),
        "warn": ("warn", "⚠️"),
    }[status]


def reported_checker_statuses(value):
    normalized = markdown_normalize(value)
    status_patterns = {
        "pass": r"\bpass(?:ed)?\b",
        "fail": r"\bfail(?:ed|ure|ures)?\b",
        "warn": r"\bwarn(?:ed|ing|ings)?\b",
    }
    return {
        status for status, pattern in status_patterns.items()
        if re.search(pattern, normalized)
    }


def checker_report_count_values(text, category):
    patterns = {
        "failed": (
            r"\b(?:checks?\s+)?failed\s*[:=]?\s*(\d+)\b",
            r"\b(\d+)\s+(?:checks?\s+)?failed\b",
            r"\bfailures?\s*[:=]?\s*(\d+)\b",
            r"\b(\d+)\s+failures?\b",
        ),
        "warnings": (
            r"\b(?:checks?\s+)?warn(?:ed|ing|ings)\s*[:=]?\s*(\d+)\b",
            r"\b(\d+)\s+(?:checks?\s+)?warn(?:ed|ing|ings)\b",
        ),
    }[category]
    normalized = markdown_normalize(text)
    return [
        int(match.group(1))
        for pattern in patterns
        for match in re.finditer(pattern, normalized)
    ]


def validate_post_checker_summary(rows, checker_result, attempt):
    summary_rows = [
        row for row in rows
        if any("checker result" in markdown_normalize(cell) for cell in row)
    ]
    require(summary_rows, "post-assessment report is missing its checker result row")
    expected_counts = {
        "failed": sum(check["status"] == "fail" for check in checker_result["checks"]),
        "warnings": sum(check["status"] == "warn" for check in checker_result["checks"]),
    }
    for row in summary_rows:
        summary_text = " ".join(row)
        exit_codes = [
            int(match.group(1))
            for match in re.finditer(r"\bexit\s+code\s*[:=]?\s*(\d+)\b", markdown_normalize(summary_text))
        ]
        require(exit_codes and all(code == attempt.get("checkerExitCode") for code in exit_codes),
                "post-assessment report checker exit code differs from checker results")
        for category, expected in expected_counts.items():
            reported = checker_report_count_values(summary_text, category)
            require(reported and all(count == expected for count in reported),
                    "post-assessment report checker {} count differs from checker results".format(category))


def validate_reported_check_statuses(rows, checker_result):
    for check in checker_result["checks"]:
        check_id = markdown_normalize(check["id"])
        matching_rows = [
            row for row in rows
            if any(check_id == markdown_normalize(cell) for cell in row)
        ]
        if check["status"] != "pass":
            require(matching_rows, "post-assessment report is missing checker status for {}".format(check["id"]))
        for row in matching_rows:
            require(len(row) > 1 and reported_checker_statuses(row[1]) == {check["status"]},
                    "post-assessment report checker status differs for {}".format(check["id"]))


def validate_individual_report(report_text, assessment, checker_result, attempt):
    require(isinstance(report_text, str) and report_text.strip(),
            "individual Markdown report is empty")
    normalized_report = markdown_normalize(report_text)
    require(not re.search(r"\{\{[^{}]+\}\}", report_text),
            "individual Markdown report contains unfilled template placeholders")
    rows = markdown_table_rows(report_text)
    stage = attempt.get("stage")
    if stage == "baseline":
        require("baseline assessment" in normalized_report,
                "individual report is missing the baseline assessment section")
        require(report_has_row_value(rows, "Baseline score", "{}/100".format(
            number_text(assessment["totalScore"])
        )), "individual report baseline score differs from assessment JSON")
        require(report_has_row_value(rows, "Baseline grade", assessment["grade"]),
                "individual report baseline grade differs from assessment JSON")
        checker_fields = (
            ("Exit code", attempt.get("checkerExitCode")),
            ("Checks passed", sum(check["status"] == "pass" for check in checker_result["checks"])),
            ("Checks failed", sum(check["status"] == "fail" for check in checker_result["checks"])),
            ("Checks warned", sum(check["status"] == "warn" for check in checker_result["checks"])),
        )
        for label, value in checker_fields:
            require(value is not None and report_has_row_value(rows, label, value),
                    "individual report {} differs from checker results".format(label))
        section_label = "Baseline section scores"
    elif stage == "post":
        require("revised measured score" in normalized_report
                and "baseline versus revised section scores" in normalized_report,
                "post-assessment report is missing its measured comparison sections")
        require(report_has_row_value(rows, "Revised measured score", "{}/100".format(
            number_text(assessment["totalScore"])
        )), "post-assessment report score differs from assessment JSON")
        require(report_has_row_value(rows, "Revised measured grade", assessment["grade"]),
                "post-assessment report grade differs from assessment JSON")
        validate_post_checker_summary(rows, checker_result, attempt)
        section_label = "Baseline versus revised section scores"
    else:
        raise LifecycleError("individual report attempt has an invalid stage")

    section_heading = markdown_normalize(section_label)
    require(section_heading in normalized_report,
            "individual report is missing its section-score table")
    if stage == "post":
        section_header = next((
            row for row in rows
            if any(markdown_normalize(cell) == "section" for cell in row)
            and any(markdown_normalize(cell) == "revised" for cell in row)
        ), None)
        require(section_header is not None,
                "post-assessment report section table is missing its Revised column")
        section_column = next(index for index, cell in enumerate(section_header)
                              if markdown_normalize(cell) == "section")
        revised_column = next(index for index, cell in enumerate(section_header)
                              if markdown_normalize(cell) == "revised")
        for section in WEIGHTS:
            matching_rows = [
                row for row in rows
                if len(row) > max(section_column, revised_column)
                and markdown_normalize(row[section_column]) == markdown_normalize(section)
            ]
            expected_score = number_text(assessment["sectionScores"][section])
            require(any(markdown_normalize(row[revised_column]) == markdown_normalize(expected_score)
                        for row in matching_rows),
                    "post-assessment report revised score differs for section {}".format(section))
    else:
        for section, weight in WEIGHTS.items():
            score = number_text(assessment["sectionScores"][section])
            normalized_section = markdown_normalize(section)
            matching_rows = [
                row for row in rows
                if any(normalized_section == markdown_normalize(cell) for cell in row)
            ]
            require(any(
                any(markdown_normalize(score) == markdown_normalize(cell)
                    or markdown_normalize("{}/{}".format(score, number_text(weight))) == markdown_normalize(cell)
                    for cell in row)
                and any(markdown_normalize(number_text(weight)) == markdown_normalize(cell)
                        or markdown_normalize("{}/{}".format(score, number_text(weight))) == markdown_normalize(cell)
                        for cell in row)
                for row in matching_rows
            ), "individual report score differs for section {}".format(section))

    validate_reported_check_statuses(rows, checker_result)

    require("findings and evidence" in normalized_report,
            "individual report is missing its findings and evidence section")
    require("remediation proposals" in normalized_report,
            "individual report is missing its remediation proposals section")
    for finding in assessment["findings"]:
        finding_id = finding["findingId"]
        criterion_ref = finding["criterionRef"]
        require(markdown_normalize(finding_id) in normalized_report,
                "individual report is missing finding {}".format(finding_id))
        expected_statuses = []
        for check in checker_result["checks"]:
            if check["id"] == criterion_ref:
                expected_statuses.extend(checker_status_aliases(check["status"]))
        for criterion in assessment["manualCriteria"]:
            if criterion["criterionId"] == criterion_ref and criterion["status"] == "not_met":
                expected_statuses.extend(("not_met", "partial", "fail", "⚠️", "❌"))
        require(any(
            markdown_normalize(criterion_ref) in markdown_normalize(" ".join(row))
            and markdown_normalize(number_text(finding["scoreImpact"])) in markdown_normalize(" ".join(row))
            for row in rows
        ) and expected_statuses
                and report_has_reference_result(rows, criterion_ref, expected_statuses)
                and report_has_evidence_rows(rows, criterion_ref, finding["evidence"]),
            "individual report evidence or score impact differs for {}".format(finding_id))
        require(markdown_normalize(finding["priority"]) in normalized_report,
                "individual report is missing the priority for {}".format(finding_id))
        require(markdown_normalize(finding["proposedRemediation"]) in normalized_report,
                "individual report is missing the proposal for {}".format(finding_id))
        require(markdown_normalize(finding["expectedOutcome"]) in normalized_report,
                "individual report is missing the expected outcome for {}".format(finding_id))
        for path in finding["affectedPaths"]:
            require(markdown_normalize(path) in normalized_report,
                    "individual report is missing approved affected path {} for {}".format(path, finding_id))

    for criterion in assessment["manualCriteria"]:
        if criterion["status"] != "not_met":
            continue
        criterion_id = criterion["criterionId"]
        require(markdown_normalize(criterion_id) in normalized_report
                and report_has_evidence_rows(rows, criterion_id, criterion["evidence"]),
                "individual report is missing unmet manual criterion evidence for {}".format(criterion_id))


def validate_consolidated_report(report_text, baseline_records):
    require(isinstance(report_text, str) and report_text.strip(),
            "consolidated baseline report is empty")
    require(not re.search(r"\{\{[^{}]+\}\}", report_text),
            "consolidated baseline report contains unfilled template placeholders")
    lines = report_text.splitlines()
    heading_index = next(
        (index for index, line in enumerate(lines)
         if markdown_normalize(line).lstrip("# ") == "baseline scorecard"),
        None,
    )
    require(heading_index is not None,
            "consolidated report must contain a 'Baseline scorecard' section")
    section_lines = []
    for line in lines[heading_index + 1:]:
        if line.lstrip().startswith("#"):
            break
        section_lines.append(line)
    rows = markdown_table_rows("\n".join(section_lines))
    expected_headers = {
        "skill": ("skill", "skill id", "target"),
        "score": ("baseline score", "score"),
        "grade": ("grade",),
        "report": ("report", "individual report"),
    }
    header = None
    columns = {}
    for row_index, row in enumerate(rows):
        normalized_cells = [markdown_normalize(cell) for cell in row]
        candidate = {}
        for key, aliases in expected_headers.items():
            candidate[key] = next(
                (index for index, cell in enumerate(normalized_cells) if cell in aliases),
                None,
            )
        if all(index is not None for index in candidate.values()):
            header = row_index
            columns = candidate
            break
    require(header is not None, "consolidated report scorecard needs Skill, Score, Grade, and Report columns")

    seen = {}
    for row in rows[header + 1:]:
        if len(row) <= max(columns.values()):
            continue
        skill_id = markdown_normalize(row[columns["skill"]]).strip("`")
        if not skill_id:
            continue
        require(skill_id in baseline_records,
                "consolidated scorecard contains out-of-scope skill {}".format(skill_id))
        require(skill_id not in seen,
                "consolidated scorecard contains duplicate skill {}".format(skill_id))
        record = baseline_records[skill_id]
        expected_score = "{}/100".format(number_text(record["totalScore"]))
        require(markdown_normalize(row[columns["score"]]) == markdown_normalize(expected_score),
                "consolidated score differs for {}".format(skill_id))
        require(markdown_normalize(row[columns["grade"]]) == markdown_normalize(record["grade"]),
                "consolidated grade differs for {}".format(skill_id))
        require(markdown_normalize(record["report"]) in markdown_normalize(row[columns["report"]]),
                "consolidated report reference differs for {}".format(skill_id))
        seen[skill_id] = True
    require(set(seen) == set(TARGET_IDS),
            "consolidated scorecard must contain each of the {} skills exactly once".format(TARGET_COUNT))

    normalized_report = markdown_normalize(report_text)
    for skill_id, record in baseline_records.items():
        for finding in record["findings"]:
            require(markdown_normalize(finding["findingId"]) in normalized_report,
                    "consolidated report is missing finding {}".format(finding["findingId"]))


def markdown_section_table(report_text, heading):
    lines = report_text.splitlines()
    normalized_heading = markdown_normalize(heading)
    matches = [
        index for index, line in enumerate(lines)
        if line.lstrip().startswith("#")
        and markdown_normalize(line.lstrip("# ").strip()) == normalized_heading
    ]
    require(len(matches) == 1, "comparison report must contain one '{}' section".format(heading))
    section_lines = []
    for line in lines[matches[0] + 1:]:
        if line.lstrip().startswith("#"):
            break
        section_lines.append(line)
    return markdown_table_rows("\n".join(section_lines))


def validate_post_comparison_report(report_text, comparisons):
    require(isinstance(report_text, str) and report_text.strip(),
            "post-remediation comparison report is empty")
    require(isinstance(comparisons, dict),
            "post-remediation comparisons must be an object")
    require(not re.search(r"\{\{[^{}]+\}\}", report_text),
            "post-remediation comparison report contains unfilled placeholders")
    if not comparisons:
        normalized_empty_report = report_text.replace("\r\n", "\n").replace("\r", "\n")
        require(
            normalized_empty_report
            in (
                "No remediations were applied; no post-remediation assessments were required.",
                "No remediations were applied; no post-remediation assessments were required.\n",
            ),
            "comparison report must contain only the documented no-remediation statement",
        )
        return

    overall_rows = markdown_section_table(report_text, "Overall score comparison")
    overall_headers = [
        "skill", "baseline score", "revised score", "score delta",
        "baseline grade", "revised grade",
    ]
    require(overall_rows and [markdown_normalize(cell) for cell in overall_rows[0]] == overall_headers,
            "overall comparison table has missing or invalid columns")
    overall_data = overall_rows[1:]
    require(all(len(row) == len(overall_headers) for row in overall_data),
            "overall comparison table contains an incomplete row")
    overall_by_skill = {}
    for row in overall_data:
        skill_id = markdown_normalize(row[0]).strip("`")
        require(skill_id in comparisons, "overall comparison contains an unexpected skill {}".format(skill_id))
        require(skill_id not in overall_by_skill, "overall comparison contains duplicate skill {}".format(skill_id))
        expected = comparisons[skill_id]
        require(markdown_normalize(row[1]) == markdown_normalize(
            "{}/100".format(number_text(expected["baselineTotal"]))
        ), "overall baseline score differs for {}".format(skill_id))
        require(markdown_normalize(row[2]) == markdown_normalize(
            "{}/100".format(number_text(expected["postTotal"]))
        ), "overall revised score differs for {}".format(skill_id))
        require(markdown_normalize(row[3]) == markdown_normalize(
            number_text(expected["totalDelta"])
        ), "overall score delta differs for {}".format(skill_id))
        require(markdown_normalize(row[4]) == markdown_normalize(expected["baselineGrade"])
                and markdown_normalize(row[5]) == markdown_normalize(expected["postGrade"]),
                "overall grade differs for {}".format(skill_id))
        overall_by_skill[skill_id] = True
    require(set(overall_by_skill) == set(comparisons),
            "overall comparison must contain exactly one row for every reassessed skill")

    section_rows = markdown_section_table(report_text, "Section score comparison")
    section_headers = [
        "skill", "section", "baseline score", "revised score", "score delta",
    ]
    require(section_rows and [markdown_normalize(cell) for cell in section_rows[0]] == section_headers,
            "section comparison table has missing or invalid columns")
    section_data = section_rows[1:]
    expected_section_count = len(comparisons) * len(WEIGHTS)
    require(len(section_data) == expected_section_count,
            "section comparison must contain exactly one row per skill section")
    seen_sections = set()
    for row in section_data:
        require(len(row) == len(section_headers), "section comparison contains an incomplete row")
        skill_id = markdown_normalize(row[0]).strip("`")
        section = markdown_normalize(row[1])
        require(skill_id in comparisons, "section comparison contains an unexpected skill {}".format(skill_id))
        require(section in {markdown_normalize(name) for name in WEIGHTS},
                "section comparison contains an unexpected section {}".format(row[1]))
        key = (skill_id, section)
        require(key not in seen_sections, "section comparison contains a duplicate skill/section row")
        expected = comparisons[skill_id]
        section_name = next(name for name in WEIGHTS if markdown_normalize(name) == section)
        require(markdown_normalize(row[2]) == markdown_normalize(
            number_text(expected["baselineSections"][section_name])
        ), "section baseline score differs for {} / {}".format(skill_id, section_name))
        require(markdown_normalize(row[3]) == markdown_normalize(
            number_text(expected["postSections"][section_name])
        ), "section revised score differs for {} / {}".format(skill_id, section_name))
        require(markdown_normalize(row[4]) == markdown_normalize(
            number_text(expected["sectionDeltas"][section_name])
        ), "section score delta differs for {} / {}".format(skill_id, section_name))
        seen_sections.add(key)
    expected_sections = {
        (skill_id, markdown_normalize(section))
        for skill_id in comparisons for section in WEIGHTS
    }
    require(seen_sections == expected_sections,
            "section comparison is missing one or more skill sections")


def validate_completed_baselines(
    directory, manifest, progress, check_source_fingerprints=False, skill_ids=None,
    allow_incomplete=False,
):
    require(set(progress.get("skills", {})) == set(TARGET_IDS)
            and progress.get("active") is None,
            "baseline validation requires the exact frozen manifest and no active attempt")
    require(isinstance(progress.get("findings"), dict), "baseline finding ledger is missing")
    selected_ids = tuple(TARGET_IDS if skill_ids is None else skill_ids)
    require(selected_ids and all(skill_id in TARGET_IDS for skill_id in selected_ids),
            "baseline validation scope is empty or outside the frozen manifest")
    require(len(set(selected_ids)) == len(selected_ids),
            "baseline validation scope contains duplicates")
    baseline_records = {}
    expected_finding_ids = set()
    for skill_id in selected_ids:
        item = progress["skills"][skill_id]
        require(item.get("state") == "COMPLETED" and isinstance(item.get("baseline"), dict),
                "completed baseline record is missing for {}".format(skill_id))
        record = item["baseline"]
        require(isinstance(item.get("attempts"), list),
                "baseline attempts are missing for {}".format(skill_id))
        try:
            attempt = get_attempt(item, record.get("attemptId"))
        except LifecycleError:
            raise LifecycleError("completed baseline attempt is missing or invalid for {}".format(skill_id))
        require(record.get("attemptId") == attempt.get("attemptId")
                and attempt.get("stage") == "baseline" and attempt.get("phase") == "COMPLETED"
                and attempt.get("state") == "COMPLETED",
                "completed baseline attempt is missing or invalid for {}".format(skill_id))
        target = skill_dir(skill_id)
        if check_source_fingerprints:
            expected_fingerprint = target_record(manifest, skill_id)["sourceFingerprint"]
            actual_fingerprint, _ = fingerprint(target)
            require(actual_fingerprint == expected_fingerprint,
                    "baseline target changed after run initialization: {}".format(skill_id))
        out = attempt_dir(directory, skill_id, attempt["attemptId"])
        assessment_path = relative_to(directory / record["assessmentJson"], out, "assessment JSON")
        report_path = relative_to(directory / record["report"], out, "individual report")
        checker_path = relative_to(directory / attempt["checkerJson"], out, "checker JSON")
        require(assessment_path.is_file() and report_path.is_file() and report_path.stat().st_size > 0,
                "baseline report artifacts are missing for {}".format(skill_id))
        require(attempt.get("assessmentJson") == record["assessmentJson"]
                and attempt.get("report") == record["report"],
                "baseline attempt paths differ from the recorded artifacts for {}".format(skill_id))
        checker_result = read_json(checker_path)
        failures, _ = validate_checker_result(checker_result, target)
        require(attempt.get("checkerExitCode") in (0, 1)
                and ((attempt.get("checkerExitCode") == 0) == (failures == 0)),
                "checker exit code conflicts with results for {}".format(skill_id))
        assessment = read_json(assessment_path)
        findings = validate_assessment(assessment, skill_id, attempt, checker_result)
        report_text = report_path.read_text(encoding="utf-8-sig")
        validate_individual_report(report_text, assessment, checker_result, attempt)
        require(
            assessment["sectionScores"] == record["sectionScores"]
            and assessment["totalScore"] == record["totalScore"]
            and assessment["grade"] == record["grade"],
            "baseline score record differs from its assessment JSON for {}".format(skill_id),
        )
        require(record.get("sourceFiles") == item.get("baselineFiles"),
                "baseline source hashes differ from the per-skill lifecycle record for {}".format(skill_id))
        validate_skill_provenance(
            directory, manifest, progress, skill_id, allow_incomplete
        )
        stored_ids = {
            finding_id for finding_id, finding in progress["findings"].items()
            if finding.get("skillId") == skill_id
        }
        require(stored_ids == {finding["findingId"] for finding in findings},
                "baseline finding ledger differs from assessment JSON for {}".format(skill_id))
        for finding in findings:
            expected_finding_ids.add(finding["findingId"])
            stored = progress["findings"][finding["findingId"]]
            for field in (
                "findingId", "criterionRef", "priority", "scoreImpact", "evidence",
                "proposedRemediation", "expectedOutcome", "affectedPaths",
            ):
                require(stored.get(field) == finding.get(field),
                        "baseline finding data differs from assessment JSON for {}".format(finding["findingId"]))
            require(stored.get("baselineAttemptId") == attempt["attemptId"]
                    and stored.get("proposalSha256") == proposal_hash(finding),
                    "baseline finding approval scope is invalid for {}".format(finding["findingId"]))
        baseline_records[skill_id] = {
            "totalScore": assessment["totalScore"],
            "grade": assessment["grade"],
            "report": record["report"],
            "findings": findings,
        }
    selected_findings = {
        finding_id for finding_id, finding in progress["findings"].items()
        if finding.get("skillId") in selected_ids
    }
    require(selected_findings == expected_finding_ids,
            "baseline finding ledger contains missing or unexpected findings")
    return baseline_records


def validate_remediation_gate(directory, manifest, progress, skill_id=None, allow_incomplete=False):
    require(progress.get("workflowPhase") in ("REMEDIATION_REVIEW", "POST_REMEDIATION"),
            "workflow is not at a remediation-enabled phase")
    skill_id = skill_id or progress.get("currentSkillId")
    require(skill_id in TARGET_IDS and progress.get("currentSkillId") == skill_id,
            "remediation gate is open only for the current skill")
    item = progress["skills"][skill_id]
    require(item.get("lifecyclePhase") in (
        LIFECYCLE_REMEDIATION_REVIEW, LIFECYCLE_POST_REMEDIATION
    ), "skill is not in its remediation or post-remediation lifecycle phase")
    baseline_records = validate_completed_baselines(
        directory, manifest, progress, check_source_fingerprints=False,
        skill_ids=(skill_id,), allow_incomplete=allow_incomplete,
    )
    validate_skill_provenance(
        directory, manifest, progress, skill_id, allow_incomplete
    )
    return baseline_records


def validated_post_comparisons(directory, skill_id, progress):
    applied = [
        finding for finding in progress["findings"].values()
        if finding.get("skillId") == skill_id
        and finding.get("implementationStatus") == "APPLIED"
    ]
    if not applied:
        require(skill_id not in progress.get("postAssessments", {}),
                "post-assessment exists without an applied remediation")
        return {}

    status = progress.get("postAssessments", {}).get(skill_id)
    require(isinstance(status, dict) and status.get("state") == "COMPLETED",
            "post-assessment is incomplete for {}".format(skill_id))
    post_record = status.get("postAttempt")
    require(isinstance(post_record, dict),
            "post-assessment record is missing for {}".format(skill_id))
    attempt = get_attempt(status, post_record.get("attemptId"))
    require(attempt.get("stage") == "post" and attempt.get("phase") == "COMPLETED"
            and attempt.get("state") == "COMPLETED",
            "completed post-assessment attempt is missing or invalid for {}".format(skill_id))
    out = attempt_dir(directory, skill_id, attempt["attemptId"])
    assessment_path = path_in_run(
        directory, post_record.get("assessmentJson"), "post assessment JSON"
    )
    individual_report_path = path_in_run(
        directory, post_record.get("report"), "post assessment report"
    )
    checker_path = path_in_run(directory, attempt.get("checkerJson"), "post checker JSON")
    relative_to(assessment_path, out, "post assessment JSON")
    relative_to(individual_report_path, out, "post assessment report")
    relative_to(checker_path, out, "post checker JSON")
    require(assessment_path.is_file() and individual_report_path.is_file()
            and individual_report_path.stat().st_size > 0,
            "post-assessment artifacts are missing for {}".format(skill_id))
    checker_result = read_json(checker_path)
    failures, _ = validate_checker_result(checker_result, skill_dir(skill_id))
    require(attempt.get("checkerExitCode") in (0, 1)
            and ((attempt.get("checkerExitCode") == 0) == (failures == 0)),
            "post checker exit code conflicts with results for {}".format(skill_id))
    assessment = read_json(assessment_path)
    validate_assessment(assessment, skill_id, attempt, checker_result)
    validate_individual_report(
        individual_report_path.read_text(encoding="utf-8-sig"),
        assessment,
        checker_result,
        attempt,
    )
    baseline = progress["skills"][skill_id]["baseline"]
    expected_comparison = {
        "baselineSections": baseline["sectionScores"],
        "postSections": assessment["sectionScores"],
        "sectionDeltas": {
            name: assessment["sectionScores"][name] - baseline["sectionScores"][name]
            for name in WEIGHTS
        },
        "baselineTotal": baseline["totalScore"],
        "postTotal": assessment["totalScore"],
        "totalDelta": assessment["totalScore"] - baseline["totalScore"],
        "baselineGrade": baseline["grade"],
        "postGrade": assessment["grade"],
    }
    require(post_record.get("comparison") == expected_comparison,
            "post comparison does not match baseline and assessment for {}".format(skill_id))
    return {skill_id: expected_comparison}


def generate_skill_html_reports(directory, skill_id, progress, comparisons):
    item = progress["skills"][skill_id]
    findings = sorted(
        (
            finding for finding in progress.get("findings", {}).values()
            if finding.get("skillId") == skill_id
        ),
        key=lambda finding: finding.get("findingId", ""),
    )
    attempts = list(item.get("attempts", []))
    post_status = progress.get("postAssessments", {}).get(skill_id, {})
    attempts.extend(post_status.get("attempts", []))
    generated = []
    report_names = {
        "baseline-report.md": "Baseline assessment",
        "baseline-report-validated.md": "Validated baseline assessment",
        "post-assessment-report.md": "Post-remediation assessment",
    }

    for attempt in attempts:
        if attempt.get("state") != "COMPLETED" or attempt.get("stage") not in ("baseline", "post"):
            continue
        output_directory = attempt_dir(directory, skill_id, attempt["attemptId"])
        assessment_path = path_in_run(
            directory, attempt.get("assessmentJson"), "assessment JSON"
        )
        checker_path = path_in_run(
            directory, attempt.get("checkerJson"), "checker JSON"
        )
        require(assessment_path.is_file() and checker_path.is_file(),
                "assessment evidence is missing for {}".format(attempt["attemptId"]))
        relative_to(assessment_path, output_directory, "assessment JSON")
        relative_to(checker_path, output_directory, "checker JSON")
        assessment = read_json(assessment_path)
        checker_result = read_json(checker_path)
        failures, _ = validate_checker_result(checker_result, skill_dir(skill_id))
        require(attempt.get("checkerExitCode") in (0, 1)
                and ((attempt.get("checkerExitCode") == 0) == (failures == 0)),
                "checker exit code conflicts with results for {}".format(skill_id))
        validate_assessment(assessment, skill_id, attempt, checker_result)

        for name, report_kind in report_names.items():
            if attempt.get("stage") == "baseline" and not name.startswith("baseline-report"):
                continue
            if attempt.get("stage") == "post" and name != "post-assessment-report.md":
                continue
            source = output_directory / name
            if not source.is_file():
                continue
            warning = None
            try:
                validate_individual_report(
                    source.read_text(encoding="utf-8-sig"),
                    assessment,
                    checker_result,
                    attempt,
                )
            except LifecycleError as error:
                warning = str(error)
            context = {
                "runId": progress["runId"],
                "skillId": skill_id,
                "reportKind": report_kind,
                "assessment": assessment,
                "checker": checker_result,
                "checkerExitCode": attempt.get("checkerExitCode"),
                "weights": WEIGHTS,
                "findings": findings,
                "comparisons": comparisons,
                "sourceValidationWarning": warning,
            }
            document = render_report_html(source.read_text(encoding="utf-8-sig"), context)
            validate_html_report(document)
            target = source.with_suffix(".html")
            if target.exists():
                require(target.read_text(encoding="utf-8") == document,
                        "existing HTML report differs; refusing to overwrite {}".format(target))
            else:
                atomic_write(target, document)
            validate_html_report(target.read_text(encoding="utf-8"))
            generated.append(target.relative_to(directory).as_posix())

    comparison_report = directory / "skills" / skill_id / "post-remediation-comparison.md"
    comparison_json_path = directory / "skills" / skill_id / "comparison.json"
    require(comparison_report.is_file() and comparison_json_path.is_file(),
            "final comparison evidence is missing for {}".format(skill_id))
    comparison_record = read_json(comparison_json_path)
    require(comparison_record.get("skills") == comparisons
            and comparison_record.get("report")
            == comparison_report.relative_to(directory).as_posix(),
            "comparison JSON differs from validated comparison evidence for {}".format(skill_id))
    comparison_text = comparison_report.read_text(encoding="utf-8-sig")
    validate_post_comparison_report(comparison_text, comparisons)
    comparison_context = {
        "runId": progress["runId"],
        "skillId": skill_id,
        "reportKind": "Post-remediation comparison",
        "findings": findings,
        "comparisons": comparisons,
    }
    comparison_html = render_report_html(comparison_text, comparison_context)
    validate_html_report(comparison_html)
    comparison_html_path = comparison_report.with_suffix(".html")
    if comparison_html_path.exists():
        require(comparison_html_path.read_text(encoding="utf-8") == comparison_html,
                "existing HTML report differs; refusing to overwrite {}".format(comparison_html_path))
    else:
        atomic_write(comparison_html_path, comparison_html)
    validate_html_report(comparison_html_path.read_text(encoding="utf-8"))
    generated.append(comparison_html_path.relative_to(directory).as_posix())
    return generated


def render_completed_html_reports(run_id):
    directory, _, progress = load_run(run_id)
    completed = [
        skill_id for skill_id in TARGET_IDS
        if progress["skills"][skill_id].get("state") == "COMPLETED"
        and progress["skills"][skill_id].get("lifecyclePhase") == LIFECYCLE_COMPLETED
    ]
    results = {}
    for skill_id in completed:
        comparisons = validated_post_comparisons(directory, skill_id, progress)
        skill = progress["skills"][skill_id]
        final_comparison = skill.get("finalComparison")
        require(isinstance(final_comparison, dict),
                "completed skill has no final comparison: {}".format(skill_id))
        comparison_json_path = path_in_run(
            directory, final_comparison.get("comparisonJson"), "comparison JSON"
        )
        require(comparison_json_path.is_file(),
                "comparison JSON is missing for {}".format(skill_id))
        comparison_record = read_json(comparison_json_path)
        require(comparison_record.get("runId") == run_id
                and comparison_record.get("manifestSha256") == progress["manifestSha256"]
                and comparison_record.get("skills") == comparisons
                and comparison_record.get("report") == final_comparison.get("report")
                and comparison_record.get("generatedAt") == final_comparison.get("completedAt"),
                "comparison JSON differs from lifecycle state for {}".format(skill_id))
        results[skill_id] = generate_skill_html_reports(
            directory, skill_id, progress, comparisons
        )
    print(json.dumps({"runId": run_id, "completedSkills": completed, "generatedHtml": results},
                     indent=2, ensure_ascii=False))


def validate_finalized_skill(directory, manifest, progress, skill_id):
    item = progress["skills"][skill_id]
    require(item.get("state") == "COMPLETED"
            and item.get("lifecyclePhase") == LIFECYCLE_COMPLETED,
            "previous skill lifecycle is not marked completed: {}".format(skill_id))
    validate_completed_baselines(
        directory, manifest, progress, check_source_fingerprints=False,
        skill_ids=(skill_id,),
    )
    comparisons = validated_post_comparisons(directory, skill_id, progress)
    final_comparison = item.get("finalComparison")
    require(isinstance(final_comparison, dict),
            "completed skill has no validated final comparison: {}".format(skill_id))
    expected_report = directory / "skills" / skill_id / "post-remediation-comparison.md"
    report = path_in_run(directory, final_comparison.get("report"), "final comparison report")
    require(report == expected_report.resolve(),
            "final comparison report path is invalid for {}".format(skill_id))
    require(report.is_file() and report.stat().st_size > 0,
            "final comparison report is missing for {}".format(skill_id))
    validate_post_comparison_report(
        report.read_text(encoding="utf-8-sig"), comparisons
    )
    expected_json = directory / "skills" / skill_id / "comparison.json"
    comparison_path = path_in_run(
        directory, final_comparison.get("comparisonJson"), "comparison JSON"
    )
    require(comparison_path == expected_json.resolve() and comparison_path.is_file(),
            "final comparison JSON is missing or misplaced for {}".format(skill_id))
    comparison_record = read_json(comparison_path)
    require(comparison_record.get("runId") == progress["runId"]
            and comparison_record.get("manifestSha256") == progress["manifestSha256"]
            and comparison_record.get("skills") == comparisons
            and comparison_record.get("report") == final_comparison.get("report")
            and comparison_record.get("generatedAt") == final_comparison.get("completedAt"),
            "final comparison JSON differs from validated baseline and post-assessment data")


def start_attempt(run_id, skill_id, stage="baseline", retry_blocked=False):
    directory, manifest, progress = load_run(run_id)
    require(skill_id in TARGET_IDS,
            "skill is not in the frozen {}-skill scope".format(TARGET_COUNT))
    require(progress.get("active") is None, "another skill attempt is active")
    require(stage in ("baseline", "post"), "invalid attempt stage")
    item = progress["skills"][skill_id]
    require(stage == "baseline", "use begin-post for post-remediation attempts")
    require(progress["workflowPhase"] in ("BASELINE", "AWAITING_NEXT_SKILL"), "baseline phase is not accepting another skill")
    require(progress.get("currentSkillId") in (None, skill_id),
            "finish the current skill lifecycle before starting another skill")
    require(next_skill_id(progress) == skill_id,
            "skills must be assessed in the frozen manifest order")
    for previous_skill_id in TARGET_IDS[:TARGET_IDS.index(skill_id)]:
        validate_finalized_skill(directory, manifest, progress, previous_skill_id)
    if item["state"] == "BLOCKED":
        require(retry_blocked, "skill is BLOCKED; explicitly pass --retry-blocked after resolving the cause")
    else:
        require(item["state"] == "NOT_STARTED", "skill is not available for a baseline attempt")
    expected = target_record(manifest, skill_id)["sourceFingerprint"]
    actual, _ = fingerprint(skill_dir(skill_id))
    if actual != expected:
        item["state"] = "BLOCKED"
        item["lifecyclePhase"] = LIFECYCLE_BLOCKED
        item["blockReason"] = "target contents differ from the frozen baseline snapshot"
        progress["currentSkillId"] = skill_id
        progress["updatedAt"] = now()
        save_progress(directory, progress)
        raise LifecycleError("target changed since run initialization; a new run is required")
    attempt_id = "{}-{}".format(dt.datetime.now().strftime("%Y%m%dT%H%M%SZ"), uuid.uuid4().hex[:8])
    out = attempt_dir(directory, skill_id, attempt_id)
    out.mkdir(parents=True, exist_ok=False)
    attempt = {
        "attemptId": attempt_id,
        "stage": "baseline",
        "state": "IN_PROGRESS",
        "phase": "CHECKER",
        "startedAt": now(),
        "checkerExitCode": None,
        "checkerJson": None,
        "stderr": None,
        "assessmentJson": None,
        "report": None,
    }
    item["attempts"].append(attempt)
    item["state"] = "IN_PROGRESS"
    item["lifecyclePhase"] = LIFECYCLE_BASELINE_IN_PROGRESS
    item["blockReason"] = None
    progress["currentSkillId"] = skill_id
    progress["workflowPhase"] = "BASELINE"
    progress["active"] = {"stage": "baseline", "skillId": skill_id, "attemptId": attempt_id}
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print(json.dumps({"skillId": skill_id, "attemptId": attempt_id, "attemptDirectory": out.relative_to(ROOT).as_posix()}, indent=2))


def get_attempt(skill_item, attempt_id):
    for attempt in skill_item["attempts"]:
        if attempt["attemptId"] == attempt_id:
            return attempt
    raise LifecycleError("attempt is not recorded for this skill")


def validate_checker_result(result, target_path):
    require(isinstance(result, dict), "checker JSON root must be an object")
    require(isinstance(result.get("checks"), list), "checker JSON has no checks array")
    expected = os.path.normcase(os.path.abspath(str(target_path)))
    actual = result.get("skill")
    require(isinstance(actual, str) and os.path.normcase(os.path.abspath(actual)) == expected,
            "checker JSON identifies a different skill path")
    checks = result["checks"]
    require(all(isinstance(check, dict) and check.get("status") in ("pass", "fail", "warn")
                for check in checks), "checker JSON contains an invalid check")
    failures = sum(check["status"] == "fail" for check in checks)
    warnings = sum(check["status"] == "warn" for check in checks)
    require(result.get("failures") == failures and result.get("warnings") == warnings,
            "checker summary counts do not match its checks")
    return failures, warnings


def run_checker(run_id):
    directory, manifest, progress = load_run(run_id)
    active = active_attempt(progress)
    skill_id = active["skillId"]
    item = progress["skills"][skill_id] if active["stage"] == "baseline" else progress["postAssessments"][skill_id]
    skill_item = progress["skills"][skill_id]
    attempt = get_attempt(item, active["attemptId"])
    require(attempt["phase"] == "CHECKER", "checker has already run for this attempt")
    target = skill_dir(skill_id)
    out = attempt_dir(directory, skill_id, attempt["attemptId"])
    if (out / "checker.json").exists() or (out / "stderr.txt").exists():
        attempt.update({"state": "BLOCKED", "phase": "BLOCKED", "finishedAt": now(), "error": "partial checker artifacts already exist"})
        item["state"] = "BLOCKED"
        skill_item["lifecyclePhase"] = (
            LIFECYCLE_BLOCKED if active["stage"] == "baseline"
            else LIFECYCLE_POST_REMEDIATION
        )
        item["blockReason"] = "partial checker artifacts must be preserved; create a new attempt"
        progress["active"] = None
        progress["updatedAt"] = now()
        write_json(out / "attempt.json", {"error": attempt["error"], "finishedAt": attempt["finishedAt"]})
        save_progress(directory, progress)
        raise LifecycleError("partial checker artifacts were preserved; start a new attempt rather than overwriting them")
    command = [sys.executable, str(CHECKER), str(target), "--json"]
    started = now()
    try:
        completed = subprocess.run(command, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError as error:
        attempt.update({"state": "BLOCKED", "phase": "BLOCKED", "finishedAt": now(), "error": str(error)})
        item["state"] = "BLOCKED"
        skill_item["lifecyclePhase"] = (
            LIFECYCLE_BLOCKED if active["stage"] == "baseline"
            else LIFECYCLE_POST_REMEDIATION
        )
        item["blockReason"] = "checker could not be launched"
        progress["active"] = None
        progress["updatedAt"] = now()
        write_json(out / "attempt.json", {"command": command, "startedAt": started, "finishedAt": now(), "error": str(error)})
        save_progress(directory, progress)
        raise LifecycleError("checker could not be launched: {}".format(error))
    atomic_write(out / "checker.json", completed.stdout)
    atomic_write(out / "stderr.txt", completed.stderr)
    try:
        result = json.loads(completed.stdout.decode("utf-8-sig"))
        failures, warnings = validate_checker_result(result, target)
        require(completed.returncode in (0, 1), "checker returned an execution/usage exit code {}".format(completed.returncode))
        require((completed.returncode == 0) == (failures == 0), "checker exit code conflicts with its failure count")
    except (UnicodeDecodeError, json.JSONDecodeError, LifecycleError) as error:
        attempt.update({
            "state": "BLOCKED",
            "phase": "BLOCKED",
            "finishedAt": now(),
            "checkerExitCode": completed.returncode,
            "checkerJson": (out / "checker.json").relative_to(directory).as_posix(),
            "stderr": (out / "stderr.txt").relative_to(directory).as_posix(),
            "error": str(error),
        })
        item["state"] = "BLOCKED"
        skill_item["lifecyclePhase"] = (
            LIFECYCLE_BLOCKED if active["stage"] == "baseline"
            else LIFECYCLE_POST_REMEDIATION
        )
        item["blockReason"] = "checker output was invalid or checker execution failed"
        progress["active"] = None
        progress["updatedAt"] = now()
        write_json(out / "attempt.json", {
            "command": command, "startedAt": started, "finishedAt": now(),
            "exitCode": completed.returncode, "error": str(error),
        })
        save_progress(directory, progress)
        raise LifecycleError("checker attempt is BLOCKED; raw output was preserved: {}".format(error))
    attempt.update({
        "phase": "MANUAL_REVIEW",
        "finishedAt": now(),
        "checkerExitCode": completed.returncode,
        "checkerJson": (out / "checker.json").relative_to(directory).as_posix(),
        "stderr": (out / "stderr.txt").relative_to(directory).as_posix(),
        "failureCount": failures,
        "warningCount": warnings,
    })
    write_json(out / "attempt.json", {
        "command": command,
        "startedAt": started,
        "finishedAt": attempt["finishedAt"],
        "exitCode": completed.returncode,
        "failureCount": failures,
        "warningCount": warnings,
    })
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Checker JSON preserved. Exit code: {} ({} failures, {} warnings).".format(completed.returncode, failures, warnings))


def validate_assessment(assessment, skill_id, attempt, checker_result):
    require(isinstance(assessment, dict), "assessment JSON root must be an object")
    require(assessment.get("skillId") == skill_id, "assessment JSON skillId mismatch")
    require(assessment.get("attemptId") == attempt["attemptId"], "assessment JSON attemptId mismatch")
    sections = assessment.get("sectionScores")
    require(isinstance(sections, dict) and set(sections) == set(WEIGHTS), "assessment must score all seven existing rubric sections")
    total = assessment.get("totalScore")
    require(isinstance(total, (int, float)) and not isinstance(total, bool), "totalScore must be numeric")
    for name, weight in WEIGHTS.items():
        value = sections[name]
        require(isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= weight,
                "invalid score for section {}".format(name))
    require(sum(sections.values()) == total, "section scores do not sum to totalScore")
    require(assessment.get("grade") in ("A", "B", "C", "D", "F"), "grade is missing or invalid")
    expected_grade = "A" if total >= 90 else "B" if total >= 75 else "C" if total >= 60 else "D" if total >= 40 else "F"
    findings = assessment.get("findings")
    require(isinstance(findings, list), "findings must be an array")
    if any(isinstance(finding, dict) and finding.get("priority") == "P1" for finding in findings):
        if expected_grade in ("A", "B"):
            expected_grade = "C"
    require(assessment["grade"] == expected_grade, "grade does not match the existing rubric bands and P1 cap")
    criteria = assessment.get("manualCriteria")
    require(isinstance(criteria, list), "manualCriteria must be an array, including not-applicable criteria")
    criterion_ids = set()
    for criterion in criteria:
        require(isinstance(criterion, dict), "manual criterion record must be an object")
        criterion_id = criterion.get("criterionId")
        require(isinstance(criterion_id, str) and criterion_id, "manual criterionId is required")
        require(criterion_id not in criterion_ids, "duplicate manual criterionId: {}".format(criterion_id))
        criterion_ids.add(criterion_id)
        require(criterion.get("status") in ("met", "not_met", "not_applicable"), "invalid manual criterion status")
        evidence = criterion.get("evidence")
        require(isinstance(evidence, list), "manual criterion evidence must be an array")
        if criterion["status"] != "not_applicable":
            require(len(evidence) > 0, "manual criterion requires evidence: {}".format(criterion_id))
            for item in evidence:
                require(isinstance(item, dict) and isinstance(item.get("path"), str) and item["path"],
                        "manual criterion evidence requires a source path")
                require(isinstance(item.get("line"), int) and item["line"] > 0,
                        "manual criterion evidence requires a positive line number")
    finding_ids = set()
    refs = set()
    for finding in findings:
        require(isinstance(finding, dict), "finding must be an object")
        finding_id = finding.get("findingId")
        require(isinstance(finding_id, str) and FINDING_ID_RE.fullmatch(finding_id), "findingId is missing or invalid")
        require(finding_id not in finding_ids, "duplicate findingId: {}".format(finding_id))
        finding_ids.add(finding_id)
        criterion_ref = finding.get("criterionRef")
        require(isinstance(criterion_ref, str) and criterion_ref, "finding criterionRef is required")
        refs.add(criterion_ref)
        require(finding.get("priority") in ("P1", "P2", "P3"), "finding priority must be P1, P2, or P3")
        require(isinstance(finding.get("scoreImpact"), (int, float)), "finding scoreImpact must be numeric")
        require(isinstance(finding.get("proposedRemediation"), str) and finding["proposedRemediation"].strip(),
                "finding proposedRemediation is required")
        require(isinstance(finding.get("expectedOutcome"), str) and finding["expectedOutcome"].strip(),
                "finding expectedOutcome is required")
        affected_paths = finding.get("affectedPaths")
        require(isinstance(affected_paths, list) and affected_paths,
                "finding affectedPaths must list the approved write scope")
        for affected_path in affected_paths:
            validate_change_path(skill_id, affected_path)
        evidence = finding.get("evidence")
        require(isinstance(evidence, list) and evidence, "finding requires evidence")
        for item in evidence:
            require(isinstance(item, dict) and isinstance(item.get("path"), str) and item["path"],
                    "finding evidence requires a source path")
            require(item.get("line") is None or (isinstance(item.get("line"), int) and item["line"] > 0),
                    "finding evidence line must be positive or null")
    for check in checker_result["checks"]:
        if check["status"] != "pass":
            require(check["id"] in refs, "non-pass checker result has no finding: {}".format(check["id"]))
    for criterion in criteria:
        if criterion["status"] == "not_met":
            require(criterion["criterionId"] in refs,
                    "unmet manual criterion has no finding: {}".format(criterion["criterionId"]))
    return findings


def path_in_run(directory, raw, label):
    require(isinstance(raw, str) and raw, "{} path is required".format(label))
    return relative_to(directory / raw, directory, label)


def complete_attempt(run_id, assessment_json, report_path):
    directory, manifest, progress = load_run(run_id)
    active = active_attempt(progress)
    skill_id = active["skillId"]
    stage = active["stage"]
    item = progress["skills"][skill_id] if stage == "baseline" else progress["postAssessments"][skill_id]
    attempt = get_attempt(item, active["attemptId"])
    require(attempt["phase"] == "MANUAL_REVIEW", "checker must be valid before completing assessment")
    out = attempt_dir(directory, skill_id, attempt["attemptId"])
    assessment_path = path_in_run(directory, assessment_json, "assessment JSON")
    report_file = path_in_run(directory, report_path, "individual report")
    relative_to(assessment_path, out, "assessment JSON")
    relative_to(report_file, out, "individual report")
    require(assessment_path.is_file(), "assessment JSON does not exist")
    require(report_file.is_file() and report_file.stat().st_size > 0, "individual report is missing or empty")
    assessment = read_json(assessment_path)
    raw_checker = read_json(out / "checker.json")
    findings = validate_assessment(assessment, skill_id, attempt, raw_checker)
    validate_individual_report(
        report_file.read_text(encoding="utf-8-sig"), assessment, raw_checker, attempt
    )
    record = {
        "attemptId": attempt["attemptId"],
        "assessmentJson": assessment_path.relative_to(directory).as_posix(),
        "report": report_file.relative_to(directory).as_posix(),
        "sectionScores": assessment["sectionScores"],
        "totalScore": assessment["totalScore"],
        "grade": assessment["grade"],
        "completedAt": now(),
    }
    attempt["state"] = "COMPLETED"
    attempt.update({
        "phase": "COMPLETED",
        "assessmentJson": record["assessmentJson"],
        "report": record["report"],
        "completedAt": record["completedAt"],
    })
    progress["active"] = None
    if stage == "baseline":
        source_fingerprint, source_files = fingerprint(skill_dir(skill_id))
        require(source_fingerprint == target_record(manifest, skill_id)["sourceFingerprint"],
                "target changed during baseline assessment for {}".format(skill_id))
        record["sourceFiles"] = source_files
        for finding in findings:
            require(finding["findingId"] not in progress["findings"],
                    "findingId already exists in this run")
            entry = dict(finding)
            entry.update({
                "skillId": skill_id,
                "baselineAttemptId": attempt["attemptId"],
                "proposalSha256": proposal_hash(finding),
                "decision": "PENDING",
                "decisionHistory": [],
                "approvedProposalSha256": None,
                "customRemediation": None,
                "implementationStatus": "NOT_AUTHORIZED",
                "implementation": None,
            })
            progress["findings"][entry["findingId"]] = entry
        item["state"] = "COMPLETED"
        item["lifecyclePhase"] = LIFECYCLE_BASELINE_REPORT_READY
        item["baselineFiles"] = source_files
        item["baseline"] = record
        item["blockReason"] = None
        progress["baselineComplete"] = baseline_complete(progress)
        progress["workflowPhase"] = "BASELINE_REPORT_READY"
    else:
        baseline = progress["skills"][skill_id]["baseline"]
        record["comparison"] = {
            "baselineSections": baseline["sectionScores"],
            "postSections": assessment["sectionScores"],
            "sectionDeltas": {
                name: assessment["sectionScores"][name] - baseline["sectionScores"][name]
                for name in WEIGHTS
            },
            "baselineTotal": baseline["totalScore"],
            "postTotal": assessment["totalScore"],
            "totalDelta": assessment["totalScore"] - baseline["totalScore"],
            "baselineGrade": baseline["grade"],
            "postGrade": assessment["grade"],
        }
        attempt["comparison"] = record["comparison"]
        item["state"] = "COMPLETED"
        item["baselineAttemptId"] = baseline["attemptId"]
        item["postAttempt"] = record
        progress["skills"][skill_id]["lifecyclePhase"] = LIFECYCLE_POST_REMEDIATION
        progress["postAssessments"][skill_id]["state"] = "COMPLETED"
        progress["workflowPhase"] = "POST_REMEDIATION"
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    if stage == "baseline":
        print("Completed baseline for {}. Progress: {}/{}.".format(
            skill_id,
            sum(1 for value in progress["skills"].values() if value["state"] == "COMPLETED"),
            TARGET_COUNT,
        ))
    else:
        print("Completed post-remediation assessment for {}. Total score delta: {:+}.".format(
            skill_id, record["comparison"]["totalDelta"]))


def pause_run(run_id):
    directory, _, progress = load_run(run_id)
    require(progress.get("active") is None, "cannot pause with an active assessment attempt")
    require(progress["workflowPhase"] in (
        "BASELINE_REPORT_READY", "AWAITING_NEXT_SKILL", "REMEDIATION_REVIEW", "POST_REMEDIATION"
    ), "run is not at a user pause point")
    progress["resumePhase"] = progress["workflowPhase"]
    progress["workflowPhase"] = "PAUSED"
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Run paused. Resume with: python .claude\\skills\\skill-lifecycle\\scripts\\lifecycle_state.py resume {}".format(run_id))


def resume_run(run_id):
    directory, manifest, progress = load_run(run_id)
    if progress["workflowPhase"] == "PAUSED":
        resume_phase = progress.get("resumePhase")
        require(resume_phase, "paused run has no resume phase")
        progress["workflowPhase"] = resume_phase
        if resume_phase in ("REMEDIATION_REVIEW", "POST_REMEDIATION"):
            validate_remediation_gate(directory, manifest, progress)
        elif resume_phase == "BASELINE_REPORT_READY":
            skill_id = progress.get("currentSkillId")
            validate_completed_baselines(
                directory, manifest, progress, skill_ids=(skill_id,)
            )
        progress["resumePhase"] = None
        progress["updatedAt"] = now()
        save_progress(directory, progress)
    print("Resumed state for {}: {}".format(run_id, progress["workflowPhase"]))
    print(json.dumps(progress.get("active"), indent=2))


def finalize_baseline(run_id, skill_id, report_path):
    directory, manifest, progress = load_run(run_id)
    require(skill_id in TARGET_IDS and progress.get("currentSkillId") == skill_id,
            "baseline finalization is allowed only for the current skill")
    require(progress["workflowPhase"] == "BASELINE_REPORT_READY",
            "current skill is not awaiting baseline report review")
    records = validate_completed_baselines(
        directory, manifest, progress, check_source_fingerprints=True,
        skill_ids=(skill_id,),
    )
    report = path_in_run(directory, report_path, "individual baseline report")
    require(report.relative_to(directory).as_posix() == records[skill_id]["report"],
            "baseline report path differs from the validated individual report")
    item = progress["skills"][skill_id]
    item["lifecyclePhase"] = LIFECYCLE_REMEDIATION_REVIEW
    progress["workflowPhase"] = "REMEDIATION_REVIEW"
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Baseline for {} validated. Its per-skill remediation review is available; no finding is approved by this transition.".format(
        skill_id
    ))


def append_decision(finding, event):
    finding["decisionHistory"].append(event)
    finding["decision"] = event["decision"]
    finding["decisionTimestamp"] = event["timestamp"]
    finding["decisionRationale"] = event["rationale"]


def apply_decision(finding, decision, rationale, custom_text, timestamp=None):
    require(decision in VALID_DECISIONS, "decision must be APPROVE, REJECT, SKIP, or CUSTOM")
    require(finding["implementationStatus"] not in ("IN_PROGRESS", "APPLIED"),
            "cannot change a finding decision while implementation is active or complete")
    if finding["implementationStatus"] == "BLOCKED":
        changed_paths = finding.get("implementation", {}).get("changedPaths", [])
        require(not changed_paths,
                "partial implementation must be resumed or repaired before changing its decision")
    event = {
        "decision": decision,
        "timestamp": timestamp or now(),
        "rationale": rationale.strip() if rationale else "not provided",
    }
    if decision == "CUSTOM":
        require(isinstance(custom_text, str) and custom_text.strip(),
                "CUSTOM requires the exact proposed remediation text")
        custom = custom_text.strip()
        custom_hash = sha256(custom)
        event["customRemediation"] = custom
        event["customProposalSha256"] = custom_hash
        finding["customRemediation"] = {
            "text": custom,
            "sha256": custom_hash,
            "approval": "PENDING",
            "approvalTimestamp": None,
            "approvalRationale": None,
        }
        finding["approvedProposalSha256"] = None
        finding["implementationStatus"] = "NOT_AUTHORIZED"
    elif decision == "APPROVE":
        require(not custom_text.strip() if isinstance(custom_text, str) else custom_text is None,
                "customText is only valid for a CUSTOM decision")
        finding["approvedProposalSha256"] = finding["proposalSha256"]
        finding["implementationStatus"] = "READY"
    else:
        require(not custom_text.strip() if isinstance(custom_text, str) else custom_text is None,
                "customText is only valid for a CUSTOM decision")
        finding["approvedProposalSha256"] = None
        finding["implementationStatus"] = "NOT_AUTHORIZED"
        finding["customRemediation"] = None
    finding["changePlanApproval"] = None
    append_decision(finding, event)
    return event


def record_decision(run_id, finding_id, decision, rationale, custom_text):
    directory, manifest, progress = load_run(run_id)
    require(finding_id in progress["findings"], "finding does not exist in this run")
    finding = progress["findings"][finding_id]
    validate_remediation_gate(directory, manifest, progress, finding.get("skillId"))
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "finding decisions are available only during the current skill's remediation review")
    event = apply_decision(finding, decision, rationale, custom_text)
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("{} recorded for {} at {}.".format(decision, finding_id, event["timestamp"]))
    if decision == "CUSTOM":
        print("Custom proposal is pending explicit approval. It is not authorized for implementation.")


def record_decisions(run_id, decisions_path):
    directory, manifest, progress = load_run(run_id)
    skill_id = progress.get("currentSkillId")
    validate_remediation_gate(directory, manifest, progress, skill_id)
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "batch decisions are available only during remediation review")
    batch_path = path_in_run(directory, decisions_path, "decision batch")
    batch = read_json(batch_path)
    require(isinstance(batch, dict) and batch.get("schemaVersion") == 1
            and batch.get("skillId") == skill_id
            and isinstance(batch.get("decisions"), list) and batch["decisions"],
            "decision batch must contain schemaVersion 1, the current skill, and decisions")
    candidate = json.loads(json.dumps(progress))
    seen = set()
    events = []
    for item in batch["decisions"]:
        require(isinstance(item, dict), "each batch decision must be an object")
        finding_id = item.get("findingId")
        require(isinstance(finding_id, str) and finding_id in candidate["findings"],
                "batch decision references an unknown finding")
        require(finding_id not in seen, "decision batch contains duplicate finding {}".format(finding_id))
        seen.add(finding_id)
        finding = candidate["findings"][finding_id]
        require(finding.get("skillId") == skill_id,
                "decision batch cannot include findings outside the current skill")
        decision = item.get("decision")
        rationale = item.get("rationale", "")
        custom_text = item.get("customText", "")
        require(isinstance(rationale, str) and isinstance(custom_text, str),
                "decision rationale and customText must be strings")
        events.append((
            finding_id,
            apply_decision(finding, decision, rationale, custom_text),
        ))
    candidate["updatedAt"] = now()
    save_progress(directory, candidate)
    print(json.dumps({
        "skillId": skill_id,
        "recorded": [
            {"findingId": finding_id, "decision": event["decision"], "timestamp": event["timestamp"]}
            for finding_id, event in events
        ],
        "pendingFindings": sorted(
            finding_id for finding_id, finding in candidate["findings"].items()
            if finding.get("skillId") == skill_id and finding.get("decision") == "PENDING"
        ),
    }, indent=2))


def confirm_custom(run_id, finding_id, solution_hash, rationale):
    directory, manifest, progress = load_run(run_id)
    require(finding_id in progress["findings"], "finding does not exist in this run")
    finding = progress["findings"][finding_id]
    validate_remediation_gate(directory, manifest, progress, finding.get("skillId"))
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "custom approval is available only during the current skill's remediation review")
    custom = finding.get("customRemediation")
    require(finding["decision"] == "CUSTOM" and isinstance(custom, dict), "finding has no pending custom solution")
    require(custom["approval"] == "PENDING", "custom solution is not awaiting approval")
    require(solution_hash == custom["sha256"], "approval hash does not match the exact custom solution")
    event = {
        "decision": "CUSTOM_APPROVED",
        "timestamp": now(),
        "rationale": rationale.strip() if rationale else "explicit approval; rationale not provided",
        "customProposalSha256": solution_hash,
    }
    custom["approval"] = "APPROVED"
    custom["approvalTimestamp"] = event["timestamp"]
    custom["approvalRationale"] = event["rationale"]
    finding["approvedProposalSha256"] = solution_hash
    finding["implementationStatus"] = "READY"
    finding["changePlanApproval"] = None
    finding["decisionHistory"].append(event)
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Exact custom proposal approved for {}. This authorizes no other finding.".format(finding_id))


def validate_change_path(skill_id, raw_path):
    require(isinstance(raw_path, str) and raw_path, "change path is required")
    normalized = raw_path.replace("\\", "/")
    expected_prefix = ".claude/skills/{}/".format(skill_id)
    require(normalized.startswith(expected_prefix), "change path must be inside the approved target skill")
    require(".." not in Path(normalized).parts, "parent traversal is not allowed")
    path = relative_to(ROOT / normalized, skill_dir(skill_id), "change path")
    cursor = ROOT
    for part in Path(normalized).parts:
        cursor = cursor / part
        require(not cursor.is_symlink(), "symlink change paths are not allowed")
    require(path.parent.is_dir(), "change parent directory must already exist")
    return path


def validate_remediation_path(skill_id, raw_path):
    require(isinstance(raw_path, str) and raw_path, "change path is required")
    normalized = raw_path.replace("\\", "/")
    require(normalized not in PROTECTED_REMEDIATION_PATHS,
            "assessment checker, rubric, and report template are protected from remediation writes")
    return validate_change_path(skill_id, raw_path)


def validate_change_plan(directory, finding_id, finding, plan_path):
    plan_file = path_in_run(directory, plan_path, "change plan")
    require(plan_file.is_file(), "change plan does not exist")
    plan_bytes = plan_file.read_bytes()
    try:
        plan = json.loads(plan_bytes.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LifecycleError("change plan is not valid UTF-8 JSON: {}".format(error))
    require(isinstance(plan, dict), "change plan JSON root must be an object")
    expected_proposal_hash = finding.get("approvedProposalSha256")
    require(isinstance(expected_proposal_hash, str) and expected_proposal_hash,
            "no approved proposal hash is recorded")
    require(plan.get("findingId") == finding_id, "change plan findingId mismatch")
    require(plan.get("proposalSha256") == expected_proposal_hash,
            "change plan does not match the exact approved proposal")
    changes = plan.get("changes")
    require(isinstance(changes, list) and changes, "change plan must contain at least one file change")
    require(all(isinstance(change, dict) and isinstance(change.get("content"), str) for change in changes),
            "each change must provide new file content")
    skill_id = finding["skillId"]
    approved_paths = {
        validate_change_path(skill_id, approved_path)
        for approved_path in finding["affectedPaths"]
    }
    seen = set()
    for change in changes:
        path = validate_remediation_path(skill_id, change.get("path"))
        require(path in approved_paths, "change path is outside the finding's approved affectedPaths")
        require(path not in seen, "duplicate path in change plan")
        seen.add(path)
        before_hash = change.get("beforeSha256")
        require(before_hash is None or (
            isinstance(before_hash, str) and re.fullmatch(r"[a-fA-F0-9]{64}", before_hash)
        ), "beforeSha256 must be a SHA-256 digest or null")
    return plan_file, plan, sha256(plan_bytes)


def validate_finding_approval(finding):
    if finding.get("decision") == "APPROVE":
        require(finding.get("approvedProposalSha256") == finding.get("proposalSha256"),
                "approved finding proposal hash is inconsistent")
    elif finding.get("decision") == "CUSTOM":
        custom = finding.get("customRemediation")
        require(isinstance(custom, dict) and custom.get("approval") == "APPROVED"
                and isinstance(custom.get("text"), str)
                and custom.get("sha256") == finding.get("approvedProposalSha256")
                and custom.get("sha256") == sha256(custom["text"]),
                "custom remediation lacks explicit approval of its exact text")
    else:
        raise LifecycleError("finding has no approved remediation decision")


def require_plan_approval(directory, finding, plan_file, plan_hash):
    approval = finding.get("changePlanApproval")
    require(isinstance(approval, dict), "the exact change plan has not been explicitly approved")
    require(
        approval.get("plan") == plan_file.relative_to(directory).as_posix()
        and approval.get("planSha256") == plan_hash
        and approval.get("proposalSha256") == finding.get("approvedProposalSha256"),
        "change plan differs from the exact SME-approved plan hash or proposal",
    )


def show_plan_hash(run_id, finding_id, plan_path):
    directory, manifest, progress = load_run(run_id)
    require(finding_id in progress["findings"], "finding does not exist in this run")
    finding = progress["findings"][finding_id]
    validate_remediation_gate(directory, manifest, progress, finding.get("skillId"))
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "change plans can only be prepared during remediation review")
    require(finding.get("decision") in ("APPROVE", "CUSTOM")
            and finding.get("implementationStatus") == "READY",
            "finding has no approved proposal ready for a change plan")
    validate_finding_approval(finding)
    plan_file, _, plan_hash = validate_change_plan(directory, finding_id, finding, plan_path)
    print(json.dumps({
        "findingId": finding_id,
        "proposalSha256": finding["approvedProposalSha256"],
        "changePlan": plan_file.relative_to(directory).as_posix(),
        "changePlanSha256": plan_hash,
    }, indent=2))


def approve_plan(run_id, finding_id, plan_path, supplied_hash, rationale):
    directory, manifest, progress = load_run(run_id)
    require(finding_id in progress["findings"], "finding does not exist in this run")
    finding = progress["findings"][finding_id]
    validate_remediation_gate(directory, manifest, progress, finding.get("skillId"))
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "change plans can only be approved during remediation review")
    require(finding.get("decision") in ("APPROVE", "CUSTOM")
            and finding.get("implementationStatus") == "READY",
            "finding has no approved proposal ready for a change plan")
    validate_finding_approval(finding)
    plan_file, _, actual_hash = validate_change_plan(directory, finding_id, finding, plan_path)
    require(supplied_hash == actual_hash,
            "supplied plan hash does not match the exact change-plan file")
    event = {
        "decision": "CHANGE_PLAN_APPROVED",
        "timestamp": now(),
        "rationale": rationale.strip() if rationale else "explicit plan approval; rationale not provided",
        "planSha256": actual_hash,
        "proposalSha256": finding["approvedProposalSha256"],
        "plan": plan_file.relative_to(directory).as_posix(),
    }
    finding["changePlanApproval"] = {
        "plan": event["plan"],
        "planSha256": actual_hash,
        "proposalSha256": finding["approvedProposalSha256"],
        "approvalTimestamp": event["timestamp"],
        "approvalRationale": event["rationale"],
    }
    finding.setdefault("decisionHistory", []).append(event)
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Exact change plan approved for {} (SHA-256 {}).".format(finding_id, actual_hash))


def validate_plan_set(directory, progress, plan_set_path, allow_applied=False):
    set_file = path_in_run(directory, plan_set_path, "plan set")
    require(set_file.is_file(), "plan set does not exist")
    raw = set_file.read_bytes()
    try:
        plan_set = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LifecycleError("plan set is not valid UTF-8 JSON: {}".format(error))
    skill_id = progress.get("currentSkillId")
    require(isinstance(plan_set, dict)
            and plan_set.get("schemaVersion") == PLAN_SET_SCHEMA_VERSION
            and plan_set.get("runId") == progress.get("runId")
            and plan_set.get("skillId") == skill_id
            and isinstance(plan_set.get("plans"), list)
            and plan_set["plans"],
            "plan set must identify this run/current skill and contain plans")
    set_hash = sha256(raw)
    entries = []
    seen = set()
    for item in plan_set["plans"]:
        require(isinstance(item, dict), "each plan-set entry must be an object")
        finding_id = item.get("findingId")
        require(isinstance(finding_id, str)
                and finding_id in progress["findings"]
                and finding_id not in seen,
                "plan set contains an unknown or duplicate finding")
        seen.add(finding_id)
        finding = progress["findings"][finding_id]
        require(finding.get("skillId") == skill_id
                and finding.get("decision") in ("APPROVE", "CUSTOM"),
                "plan set includes a finding without an approved decision")
        status = finding.get("implementationStatus")
        require(status == "READY" or (
            allow_applied and status in ("APPLIED", "BLOCKED")
            and finding.get("changePlanApproval", {}).get("authorizationSetSha256") == set_hash
        ), "plan set entry is neither ready nor already applied by this authorized set")
        validate_finding_approval(finding)
        plan_file, plan, plan_hash = validate_change_plan(
            directory, finding_id, finding, item.get("changePlan")
        )
        require(item.get("planSha256") == plan_hash,
                "plan-set hash differs from the exact change-plan file for {}".format(finding_id))
        if status in ("APPLIED", "BLOCKED"):
            implementation = finding.get("implementation", {})
            require(implementation.get("plan") == plan_file.relative_to(directory).as_posix()
                    and implementation.get("planSha256") == plan_hash,
                    "resumed plan-set entry differs from its implementation record")
        entries.append({
            "findingId": finding_id,
            "planFile": plan_file,
            "plan": plan,
            "planSha256": plan_hash,
            "status": status,
        })

    ready_ids = {
        finding_id for finding_id, finding in progress["findings"].items()
        if finding.get("skillId") == skill_id
        and finding.get("decision") in ("APPROVE", "CUSTOM")
        and finding.get("implementationStatus") == "READY"
    }
    entry_ids = {entry["findingId"] for entry in entries}
    require(ready_ids.issubset(entry_ids),
            "plan set omits ready approved findings: {}".format(", ".join(sorted(ready_ids - entry_ids))))
    simulated = {}
    for entry in entries:
        if entry["status"] == "APPLIED":
            continue
        for change in entry["plan"]["changes"]:
            target = validate_remediation_path(skill_id, change["path"])
            require(not target.is_symlink(), "plan target is a symlink")
            current_hash = simulated.get(
                target,
                sha256(target.read_bytes()) if target.is_file() else None,
            )
            before_hash = change.get("beforeSha256")
            if isinstance(before_hash, str):
                before_hash = before_hash.lower()
            if entry["status"] == "BLOCKED":
                after_hash = sha256(change["content"])
                require(current_hash in (before_hash, after_hash),
                        "partial plan-set preflight hash mismatch for {}".format(change["path"]))
            else:
                require(current_hash == before_hash,
                        "plan-set preflight hash mismatch for {}".format(change["path"]))
            simulated[target] = sha256(change["content"])
    return set_file, plan_set, set_hash, entries


def show_plan_set_hash(run_id, plan_set_path):
    directory, manifest, progress = load_run(run_id)
    validate_remediation_gate(directory, manifest, progress)
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "plan sets can only be prepared during remediation review")
    set_file, _, set_hash, entries = validate_plan_set(
        directory, progress, plan_set_path
    )
    print(json.dumps({
        "skillId": progress["currentSkillId"],
        "planSet": set_file.relative_to(directory).as_posix(),
        "planSetSha256": set_hash,
        "plans": [
            {
                "findingId": entry["findingId"],
                "changePlan": entry["planFile"].relative_to(directory).as_posix(),
                "planSha256": entry["planSha256"],
                "proposalSha256": progress["findings"][entry["findingId"]]["approvedProposalSha256"],
            }
            for entry in entries
        ],
    }, indent=2))


def approve_plan_set(run_id, plan_set_path, supplied_hash, rationale):
    directory, manifest, progress = load_run(run_id)
    validate_remediation_gate(directory, manifest, progress)
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "plan sets can only be approved during remediation review")
    set_file, _, actual_hash, entries = validate_plan_set(
        directory, progress, plan_set_path
    )
    require(supplied_hash == actual_hash,
            "supplied plan-set hash does not match the exact plan-set file")
    timestamp = now()
    rationale = rationale.strip() if rationale else "explicit plan-set approval; rationale not provided"
    plan_set_record = {
        "planSet": set_file.relative_to(directory).as_posix(),
        "planSetSha256": actual_hash,
        "status": "AUTHORIZED",
        "approvedAt": timestamp,
        "approvalRationale": rationale,
        "findingIds": [entry["findingId"] for entry in entries],
        "plans": {
            entry["findingId"]: {
                "changePlan": entry["planFile"].relative_to(directory).as_posix(),
                "planSha256": entry["planSha256"],
                "proposalSha256": progress["findings"][entry["findingId"]]["approvedProposalSha256"],
            }
            for entry in entries
        },
    }
    existing = progress.setdefault("orchestration", {}).setdefault("planSets", {}).get(actual_hash)
    if existing is not None:
        require(existing.get("planSet") == plan_set_record["planSet"]
                and existing.get("planSetSha256") == actual_hash
                and existing.get("findingIds") == plan_set_record["findingIds"]
                and existing.get("plans") == plan_set_record["plans"],
                "an approval record already exists for a different plan-set state")
        print("Exact plan set was already approved (SHA-256 {}).".format(actual_hash))
        return
    progress["orchestration"]["planSets"][actual_hash] = plan_set_record
    for entry in entries:
        finding = progress["findings"][entry["findingId"]]
        plan_relative = entry["planFile"].relative_to(directory).as_posix()
        approval = {
            "plan": plan_relative,
            "planSha256": entry["planSha256"],
            "proposalSha256": finding["approvedProposalSha256"],
            "authorizationSetSha256": actual_hash,
            "approvalTimestamp": timestamp,
            "approvalRationale": rationale,
        }
        finding["changePlanApproval"] = approval
        finding.setdefault("decisionHistory", []).append({
            "decision": "CHANGE_PLAN_APPROVED",
            "timestamp": timestamp,
            "rationale": rationale,
            "plan": plan_relative,
            "planSha256": entry["planSha256"],
            "proposalSha256": finding["approvedProposalSha256"],
            "authorizationSetSha256": actual_hash,
        })
    progress["updatedAt"] = timestamp
    save_progress(directory, progress)
    print("Exact plan set approved (SHA-256 {}). It authorizes only the listed plans.".format(actual_hash))


def apply_plan_set(run_id, plan_set_path):
    directory, manifest, progress = load_run(run_id)
    skill_id = progress.get("currentSkillId")
    validate_remediation_gate(
        directory, manifest, progress, skill_id, allow_incomplete=True
    )
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "authorized plan sets may be applied only during remediation review")
    set_file, _, set_hash, entries = validate_plan_set(
        directory, progress, plan_set_path, allow_applied=True
    )
    record = progress.get("orchestration", {}).get("planSets", {}).get(set_hash)
    require(isinstance(record, dict)
            and record.get("status") in ("AUTHORIZED", "APPLYING", "PARTIAL", "APPLIED")
            and record.get("planSet") == set_file.relative_to(directory).as_posix()
            and record.get("planSetSha256") == set_hash
            and record.get("findingIds") == [entry["findingId"] for entry in entries],
            "the exact plan set has not been explicitly authorized")
    for entry in entries:
        finding = progress["findings"][entry["findingId"]]
        approval = finding.get("changePlanApproval", {})
        require(approval.get("authorizationSetSha256") == set_hash
                and approval.get("plan") == entry["planFile"].relative_to(directory).as_posix()
                and approval.get("planSha256") == entry["planSha256"]
                and approval.get("proposalSha256") == finding.get("approvedProposalSha256"),
                "plan set approval does not match {}".format(entry["findingId"]))
    record["status"] = "APPLYING"
    record.setdefault("appliedFindingIds", [])
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    try:
        for entry in entries:
            if entry["status"] == "APPLIED":
                continue
            apply_approved(
                run_id,
                entry["findingId"],
                entry["planFile"].relative_to(directory).as_posix(),
            )
            _, _, progress = load_run(run_id)
            record = progress["orchestration"]["planSets"][set_hash]
            record.setdefault("appliedFindingIds", [])
            if entry["findingId"] not in record["appliedFindingIds"]:
                record["appliedFindingIds"].append(entry["findingId"])
            progress["updatedAt"] = now()
            save_progress(directory, progress)
    except (LifecycleError, OSError) as error:
        _, _, progress = load_run(run_id)
        record = progress["orchestration"]["planSets"][set_hash]
        record["status"] = "PARTIAL" if record.get("appliedFindingIds") else "AUTHORIZED"
        record["lastError"] = str(error)
        record["updatedAt"] = now()
        save_progress(directory, progress)
        raise LifecycleError(
            "plan-set application stopped safely; resume with the same exact plan set: {}".format(error)
        )
    _, _, progress = load_run(run_id)
    record = progress["orchestration"]["planSets"][set_hash]
    record["status"] = "APPLIED"
    record["appliedAt"] = now()
    record.pop("lastError", None)
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Applied all explicitly authorized plans in set {}.".format(set_hash))


def apply_approved(run_id, finding_id, plan_path):
    directory, manifest, progress = load_run(run_id)
    require(finding_id in progress["findings"], "finding does not exist in this run")
    finding = progress["findings"][finding_id]
    validate_remediation_gate(
        directory, manifest, progress, finding.get("skillId"), allow_incomplete=True
    )
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW",
            "approved changes may be applied only during remediation review")
    require(finding["decision"] in ("APPROVE", "CUSTOM"), "REJECT, SKIP, and pending findings cannot be implemented")
    validate_finding_approval(finding)
    status = finding.get("implementationStatus")
    require(status in ("READY", "IN_PROGRESS", "BLOCKED"),
            "finding is not ready for implementation or resumption")
    expected_hash = finding.get("approvedProposalSha256")
    require(isinstance(expected_hash, str) and expected_hash, "no approved proposal hash is recorded")
    plan_file, plan, plan_hash = validate_change_plan(directory, finding_id, finding, plan_path)
    require(plan.get("proposalSha256") == expected_hash,
            "change plan does not match the exact approved proposal")
    require_plan_approval(directory, finding, plan_file, plan_hash)
    changes = plan["changes"]
    implementation = finding.get("implementation")
    resuming = status in ("IN_PROGRESS", "BLOCKED")
    if resuming:
        require(isinstance(implementation, dict)
                and implementation.get("planSha256") == plan_hash
                and implementation.get("plan") == plan_file.relative_to(directory).as_posix(),
                "resume must use the exact original implementation plan")
    skill_id = finding["skillId"]
    prepared = []
    for change in changes:
        path = validate_remediation_path(skill_id, change.get("path"))
        expected_before = change.get("beforeSha256")
        if isinstance(expected_before, str):
            expected_before = expected_before.lower()
        desired_hash = sha256(change["content"])
        already_applied = path.is_file() and sha256(path.read_bytes()) == desired_hash
        if not already_applied and expected_before is None:
            require(not path.exists(), "create-only path already exists: {}".format(path))
        elif not already_applied:
            require(path.is_file() and sha256(path.read_bytes()) == expected_before,
                    "pre-change hash mismatch; refusing to overwrite {}".format(path))
        prepared.append((path, change["content"], expected_before, already_applied))

    implementation_dir = directory / "skills" / skill_id / "implementation" / finding_id
    implementation_dir.mkdir(parents=True, exist_ok=True)
    if not resuming:
        backups = []
        for index, (path, _, expected_before, already_applied) in enumerate(prepared):
            if expected_before is not None and not already_applied:
                backup = implementation_dir / "backup-{}.bin".format(index)
                require(path.is_file() and sha256(path.read_bytes()) == expected_before,
                        "pre-change hash mismatch while preparing backup for {}".format(path))
                atomic_write(backup, path.read_bytes())
                backups.append({"path": path.relative_to(ROOT).as_posix(), "backup": backup.relative_to(directory).as_posix()})
        finding["implementation"] = {
            "startedAt": now(),
            "plan": plan_file.relative_to(directory).as_posix(),
            "planSha256": plan_hash,
            "backups": backups,
            "changedPaths": [],
        }
    finding["implementationStatus"] = "IN_PROGRESS"
    finding["implementation"].pop("error", None)
    finding["implementation"].pop("finishedAt", None)
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    try:
        changed_paths = finding["implementation"]["changedPaths"]
        for path, content, expected_before, _ in prepared:
            require(not path.is_symlink(), "symlink appeared during implementation: {}".format(path))
            desired_hash = sha256(content)
            if path.is_file() and sha256(path.read_bytes()) == desired_hash:
                relative_path = path.relative_to(ROOT).as_posix()
                if relative_path not in changed_paths:
                    changed_paths.append(relative_path)
                    progress["updatedAt"] = now()
                    save_progress(directory, progress)
                continue
            if expected_before is not None:
                require(path.is_file() and sha256(path.read_bytes()) == expected_before,
                        "file changed after preflight; refusing to overwrite {}".format(path))
            else:
                require(not path.exists(), "create-only path appeared after preflight: {}".format(path))
            mode = path.stat().st_mode if path.exists() else None
            fd, temp_name = tempfile.mkstemp(prefix=".skill-lifecycle-", suffix=".tmp", dir=str(path.parent))
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content.encode("utf-8"))
                    stream.flush()
                    os.fsync(stream.fileno())
                if mode is not None:
                    os.chmod(temp_name, mode)
                os.replace(temp_name, str(path))
            except Exception:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass
                raise
            finding["implementation"]["changedPaths"].append(path.relative_to(ROOT).as_posix())
            progress["updatedAt"] = now()
            save_progress(directory, progress)
    except Exception as error:
        finding["implementationStatus"] = "BLOCKED"
        finding["implementation"]["error"] = str(error)
        finding["implementation"]["finishedAt"] = now()
        progress["updatedAt"] = now()
        save_progress(directory, progress)
        raise LifecycleError("implementation was interrupted or blocked; inspect the journal and backups: {}".format(error))
    finding["implementationStatus"] = "APPLIED"
    finding["implementation"]["finishedAt"] = now()
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Applied approved finding {} to {} file(s).".format(finding_id, len(prepared)))


def close_review(run_id):
    directory, manifest, progress = load_run(run_id)
    skill_id = progress.get("currentSkillId")
    validate_remediation_gate(directory, manifest, progress, skill_id)
    require(progress["workflowPhase"] == "REMEDIATION_REVIEW", "run is not in remediation review")
    pending_custom = []
    for finding_id, finding in progress["findings"].items():
        if finding.get("skillId") != skill_id:
            continue
        custom = finding.get("customRemediation")
        if finding.get("decision") == "CUSTOM" and isinstance(custom, dict) and custom.get("approval") == "PENDING":
            pending_custom.append(finding_id)
    require(not pending_custom, "custom proposals still need explicit approval or rejection: {}".format(", ".join(pending_custom)))
    undecided = [
        finding_id for finding_id, finding in progress["findings"].items()
        if finding.get("skillId") == skill_id and finding.get("decision") == "PENDING"
    ]
    require(not undecided, "findings still need APPROVE, REJECT, SKIP, or CUSTOM decisions: {}".format(", ".join(undecided)))
    unapplied = [
        finding_id for finding_id, finding in progress["findings"].items()
        if finding.get("skillId") == skill_id
        and finding.get("decision") in ("APPROVE", "CUSTOM")
        and finding.get("implementationStatus") != "APPLIED"
    ]
    require(not unapplied,
            "approved findings must be applied before review closes: {}".format(", ".join(unapplied)))
    progress["skills"][skill_id]["lifecyclePhase"] = LIFECYCLE_POST_REMEDIATION
    progress["workflowPhase"] = "POST_REMEDIATION"
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Remediation review closed. Reassess skills with applied findings; SKIP/REJECT remain unchanged.")


def begin_post(run_id, skill_id):
    directory, manifest, progress = load_run(run_id)
    validate_remediation_gate(directory, manifest, progress, skill_id)
    require(progress["workflowPhase"] == "POST_REMEDIATION", "close remediation review before post-assessment")
    require(progress["active"] is None, "another attempt is active")
    require(progress.get("currentSkillId") == skill_id,
            "post-assessment is allowed only for the current skill lifecycle")
    require(skill_id in TARGET_IDS and progress["skills"][skill_id]["state"] == "COMPLETED",
            "post-assessment target must have a completed baseline")
    applied = [finding for finding in progress["findings"].values()
               if finding["skillId"] == skill_id and finding["implementationStatus"] == "APPLIED"]
    require(applied, "skill has no applied remediation to reassess")
    status = progress["postAssessments"].get(skill_id, {"state": "NOT_STARTED", "attempts": []})
    require(status["state"] in ("NOT_STARTED", "BLOCKED"), "post-assessment is already completed or active")
    attempt_id = "{}-{}".format(dt.datetime.now().strftime("%Y%m%dT%H%M%SZ"), uuid.uuid4().hex[:8])
    out = attempt_dir(directory, skill_id, attempt_id)
    out.mkdir(parents=True, exist_ok=False)
    attempt = {
        "attemptId": attempt_id,
        "stage": "post",
        "state": "IN_PROGRESS",
        "phase": "CHECKER",
        "startedAt": now(),
        "checkerExitCode": None,
        "checkerJson": None,
        "stderr": None,
        "assessmentJson": None,
        "report": None,
    }
    status["state"] = "IN_PROGRESS"
    status["attempts"].append(attempt)
    progress["postAssessments"][skill_id] = status
    progress["active"] = {"stage": "post", "skillId": skill_id, "attemptId": attempt_id}
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print(json.dumps({"skillId": skill_id, "attemptId": attempt_id, "stage": "post"}, indent=2))


def finalize_post(run_id, skill_id, report_path):
    directory, manifest, progress = load_run(run_id)
    validate_remediation_gate(directory, manifest, progress, skill_id)
    require(progress["workflowPhase"] == "POST_REMEDIATION", "run is not in post-remediation phase")
    require(progress.get("active") is None, "cannot finalize while an assessment attempt is active")
    require(progress.get("currentSkillId") == skill_id,
            "final comparison is allowed only for the current skill lifecycle")
    comparisons = validated_post_comparisons(directory, skill_id, progress)
    report = path_in_run(directory, report_path, "post-remediation comparison report")
    expected_report = directory / "skills" / skill_id / "post-remediation-comparison.md"
    require(report == expected_report.resolve(),
            "comparison report must be stored separately under the current skill directory")
    require(report.is_file() and report.stat().st_size > 0,
            "post-remediation comparison report is missing or empty")
    validate_post_comparison_report(report.read_text(encoding="utf-8-sig"), comparisons)
    comparison_json = directory / "skills" / skill_id / "comparison.json"
    comparison_record = {
        "runId": run_id,
        "manifestSha256": progress["manifestSha256"],
        "generatedAt": now(),
        "skills": comparisons,
        "report": report.relative_to(directory).as_posix(),
    }
    if comparison_json.exists():
        existing_comparison = read_json(comparison_json)
        require(existing_comparison.get("runId") == run_id
                and existing_comparison.get("manifestSha256") == progress["manifestSha256"]
                and existing_comparison.get("skills") == comparisons
                and existing_comparison.get("report") == comparison_record["report"],
                "existing per-skill comparison record differs; refusing to overwrite it")
        comparison_record = existing_comparison
    else:
        write_json(comparison_json, comparison_record)
    generated_html = generate_skill_html_reports(
        directory, skill_id, progress, comparisons
    )
    skill_item = progress["skills"][skill_id]
    skill_item["lifecyclePhase"] = LIFECYCLE_COMPLETED
    skill_item["finalComparison"] = {
        "report": report.relative_to(directory).as_posix(),
        "comparisonJson": comparison_json.relative_to(directory).as_posix(),
        "completedAt": comparison_record["generatedAt"],
    }
    progress["currentSkillId"] = None
    progress["baselineComplete"] = baseline_complete(progress)
    all_lifecycles_complete = all(
        progress["skills"][target_id].get("lifecyclePhase") == LIFECYCLE_COMPLETED
        for target_id in TARGET_IDS
    )
    if all_lifecycles_complete:
        for previous_skill_id in TARGET_IDS:
            if previous_skill_id != skill_id:
                validate_finalized_skill(
                    directory, manifest, progress, previous_skill_id
                )
    progress["workflowPhase"] = "COMPLETE" if all_lifecycles_complete else "AWAITING_NEXT_SKILL"
    progress["updatedAt"] = now()
    save_progress(directory, progress)
    print("Final comparison validated for {}. Run status: {}.".format(
        skill_id, progress["workflowPhase"]
    ))
    print("Validated HTML reports: {}".format(", ".join(generated_html)))


def render_post_comparison_report(comparisons):
    if not comparisons:
        return "No remediations were applied; no post-remediation assessments were required."
    lines = [
        "# Post-remediation comparison",
        "",
        "## Overall score comparison",
        "| Skill | Baseline score | Revised score | Score delta | Baseline grade | Revised grade |",
        "|---|---:|---:|---:|---|---|",
    ]
    for skill_id, comparison in comparisons.items():
        lines.append("| {} | {}/100 | {}/100 | {} | {} | {} |".format(
            skill_id,
            number_text(comparison["baselineTotal"]),
            number_text(comparison["postTotal"]),
            number_text(comparison["totalDelta"]),
            comparison["baselineGrade"],
            comparison["postGrade"],
        ))
    lines.extend([
        "",
        "## Section score comparison",
        "| Skill | Section | Baseline score | Revised score | Score delta |",
        "|---|---|---:|---:|---:|",
    ])
    for skill_id, comparison in comparisons.items():
        for section in WEIGHTS:
            lines.append("| {} | {} | {} | {} | {} |".format(
                skill_id,
                section,
                number_text(comparison["baselineSections"][section]),
                number_text(comparison["postSections"][section]),
                number_text(comparison["sectionDeltas"][section]),
            ))
    return "\n".join(lines)


def emit_orchestration(action, message, **details):
    result = {"action": action, "message": message}
    result.update(details)
    print(json.dumps(result, indent=2, ensure_ascii=False))


def invoke_quietly(function, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args)


def assessment_handoff(directory, skill_id, active, attempt):
    out = attempt_dir(directory, skill_id, active["attemptId"])
    report_name = "baseline-report.md" if active["stage"] == "baseline" else "post-assessment-report.md"
    return {
        "skillId": skill_id,
        "stage": active["stage"],
        "attemptId": active["attemptId"],
        "checkerExitCode": attempt.get("checkerExitCode"),
        "checkerArtifact": attempt.get("checkerJson"),
        "assessmentJson": (out / "assessment.json").relative_to(directory).as_posix(),
        "report": (out / report_name).relative_to(directory).as_posix(),
        "completionCommand": (
            "complete {} --assessment-json {} --report {}".format(
                directory.name,
                (out / "assessment.json").relative_to(directory).as_posix(),
                (out / report_name).relative_to(directory).as_posix(),
            )
        ),
    }


def orchestrate(run_id):
    for _ in range(100):
        directory, manifest, progress = load_run(run_id)
        phase = progress.get("workflowPhase")
        if phase == "PAUSED":
            emit_orchestration("PAUSED", "Resume the persisted run before orchestration.")
            return
        if phase == "COMPLETE":
            emit_orchestration("RUN_COMPLETE", "All 15 skill lifecycles are complete.")
            return

        if phase == "BASELINE_REPORT_READY":
            skill_id = progress["currentSkillId"]
            report_path = progress["skills"][skill_id]["baseline"]["report"]
            invoke_quietly(finalize_baseline, run_id, skill_id, report_path)
            continue

        if phase in ("BASELINE", "AWAITING_NEXT_SKILL"):
            active = progress.get("active")
            if active is not None:
                item = find_active_item(progress, active)
                attempt = find_active_attempt(item, active["attemptId"])
                if attempt.get("phase") == "CHECKER":
                    invoke_quietly(run_checker, run_id)
                    continue
                if attempt.get("phase") == "MANUAL_REVIEW":
                    emit_orchestration(
                        "ASSESSMENT_REQUIRED",
                        "Checker evidence is ready; produce and validate the manual rubric assessment and report, then resume orchestration.",
                        **assessment_handoff(directory, active["skillId"], active, attempt)
                    )
                    return
                emit_orchestration(
                    "ATTEMPT_BLOCKED",
                    "The active attempt is not at an automatable checkpoint.",
                    skillId=active.get("skillId"),
                    attemptId=active.get("attemptId"),
                    phase=attempt.get("phase"),
                    error=attempt.get("error"),
                )
                return
            next_id = next_skill_id(progress)
            if next_id is None:
                raise LifecycleError("no unfinished skill exists but the run is not complete")
            if phase == "BASELINE" and progress.get("currentSkillId") is not None:
                raise LifecycleError("baseline phase has no active attempt for its current skill")
            invoke_quietly(start_attempt, run_id, next_id)
            continue

        if phase == "REMEDIATION_REVIEW":
            skill_id = progress["currentSkillId"]
            findings = [
                (finding_id, finding)
                for finding_id, finding in progress["findings"].items()
                if finding.get("skillId") == skill_id
            ]
            pending = [
                finding_id for finding_id, finding in findings
                if finding.get("decision") == "PENDING"
            ]
            if pending:
                emit_orchestration(
                    "SME_DECISIONS_REQUIRED",
                    "Review all findings for this skill together. Decisions remain individual and are never inferred.",
                    skillId=skill_id,
                    findings=[
                        {
                            "findingId": finding_id,
                            "priority": finding.get("priority"),
                            "evidence": finding.get("evidence"),
                            "scoreImpact": finding.get("scoreImpact"),
                            "proposedRemediation": finding.get("proposedRemediation"),
                            "expectedOutcome": finding.get("expectedOutcome"),
                            "affectedPaths": finding.get("affectedPaths"),
                            "decision": finding.get("decision"),
                        }
                        for finding_id, finding in findings
                    ],
                    batchDecisionSchema={
                        "schemaVersion": 1,
                        "skillId": skill_id,
                        "decisions": [{
                            "findingId": "<finding-id>",
                            "decision": "APPROVE|REJECT|SKIP|CUSTOM",
                            "rationale": "<optional>",
                            "customText": "<required only for CUSTOM>",
                        }],
                    },
                )
                return
            custom_pending = [
                {
                    "findingId": finding_id,
                    "customText": finding["customRemediation"]["text"],
                    "solutionSha256": finding["customRemediation"]["sha256"],
                }
                for finding_id, finding in findings
                if finding.get("decision") == "CUSTOM"
                and finding.get("customRemediation", {}).get("approval") == "PENDING"
            ]
            if custom_pending:
                emit_orchestration(
                    "CUSTOM_APPROVAL_REQUIRED",
                    "Each custom solution needs explicit approval of its exact text hash.",
                    skillId=skill_id,
                    customProposals=custom_pending,
                )
                return

            ready = [
                (finding_id, finding)
                for finding_id, finding in findings
                if finding.get("decision") in ("APPROVE", "CUSTOM")
                and finding.get("implementationStatus") == "READY"
            ]
            missing_plan_approval = [
                finding_id for finding_id, finding in ready
                if not isinstance(finding.get("changePlanApproval"), dict)
            ]
            if missing_plan_approval:
                emit_orchestration(
                    "PLAN_SET_REQUIRED",
                    "Prepare and validate plans for all ready approved findings, then present the exact plan-set hash for explicit SME authorization.",
                    skillId=skill_id,
                    findingIds=missing_plan_approval,
                )
                return

            authorized_sets = [
                record for record in progress.get("orchestration", {}).get("planSets", {}).values()
                if record.get("status") in ("AUTHORIZED", "PARTIAL", "APPLYING")
            ]
            pending_sets = []
            for record in authorized_sets:
                set_path = record.get("planSet")
                if set_path:
                    pending_sets.append(set_path)
            if pending_sets:
                invoke_quietly(apply_plan_set, run_id, pending_sets[0])
                continue

            individual_ready = [
                (finding_id, finding)
                for finding_id, finding in findings
                if finding.get("implementationStatus") in ("READY", "IN_PROGRESS", "BLOCKED")
                and isinstance(finding.get("changePlanApproval"), dict)
                and not finding["changePlanApproval"].get("authorizationSetSha256")
            ]
            if individual_ready:
                finding_id, finding = individual_ready[0]
                invoke_quietly(
                    apply_approved,
                    run_id,
                    finding_id,
                    finding["changePlanApproval"]["plan"],
                )
                continue

            invoke_quietly(close_review, run_id)
            continue

        if phase == "POST_REMEDIATION":
            skill_id = progress["currentSkillId"]
            active = progress.get("active")
            if active is not None:
                item = find_active_item(progress, active)
                attempt = find_active_attempt(item, active["attemptId"])
                if attempt.get("phase") == "CHECKER":
                    invoke_quietly(run_checker, run_id)
                    continue
                if attempt.get("phase") == "MANUAL_REVIEW":
                    emit_orchestration(
                        "POST_ASSESSMENT_REQUIRED",
                        "Post-checker evidence is ready; assess against the unchanged rubric and create the report, then resume orchestration.",
                        **assessment_handoff(directory, skill_id, active, attempt)
                    )
                    return
                emit_orchestration(
                    "ATTEMPT_BLOCKED",
                    "The active post-assessment attempt is not at an automatable checkpoint.",
                    skillId=skill_id,
                    attemptId=active.get("attemptId"),
                    phase=attempt.get("phase"),
                    error=attempt.get("error"),
                )
                return

            post = progress.get("postAssessments", {}).get(skill_id)
            if isinstance(post, dict) and post.get("state") == "COMPLETED":
                comparisons = validated_post_comparisons(directory, skill_id, progress)
                report_path = directory / "skills" / skill_id / "post-remediation-comparison.md"
                content = render_post_comparison_report(comparisons)
                if report_path.exists():
                    require(report_path.read_text(encoding="utf-8-sig") == content,
                            "existing comparison report differs from the computed result")
                else:
                    atomic_write(report_path, content)
                invoke_quietly(
                    finalize_post,
                    run_id,
                    skill_id,
                    report_path.relative_to(directory).as_posix(),
                )
                continue

            applied = [
                finding for finding in progress["findings"].values()
                if finding.get("skillId") == skill_id
                and finding.get("implementationStatus") == "APPLIED"
            ]
            if applied:
                invoke_quietly(begin_post, run_id, skill_id)
                continue
            report_path = directory / "skills" / skill_id / "post-remediation-comparison.md"
            content = render_post_comparison_report({})
            if report_path.exists():
                require(report_path.read_text(encoding="utf-8-sig") == content,
                        "existing no-remediation report differs from the documented result")
            else:
                atomic_write(report_path, content)
            invoke_quietly(
                finalize_post,
                run_id,
                skill_id,
                report_path.relative_to(directory).as_posix(),
            )
            continue

        emit_orchestration(
            "UNSUPPORTED_STATE",
            "Orchestrator does not automatically advance this persisted workflow phase.",
            workflowPhase=phase,
        )
        return
    raise LifecycleError("orchestrator exceeded its safe transition limit")


def find_active_item(progress, active):
    if active["stage"] == "baseline":
        return progress["skills"][active["skillId"]]
    status = progress["postAssessments"][active["skillId"]]
    return status


def find_active_attempt(item, attempt_id):
    return get_attempt(item, attempt_id)


def main():
    parser = argparse.ArgumentParser(description="Manage persisted skill-lifecycle run state.")
    sub = parser.add_subparsers(dest="action", required=True)
    p = sub.add_parser("init")
    p.add_argument("run_id")
    p = sub.add_parser("migrate")
    p.add_argument("run_id")
    p = sub.add_parser("status")
    p.add_argument("run_id")
    p = sub.add_parser("resume")
    p.add_argument("run_id")
    p = sub.add_parser("begin")
    p.add_argument("run_id")
    p.add_argument("skill_id")
    p.add_argument("--retry-blocked", action="store_true")
    p = sub.add_parser("run-checker")
    p.add_argument("run_id")
    p = sub.add_parser("complete")
    p.add_argument("run_id")
    p.add_argument("--assessment-json", required=True)
    p.add_argument("--report", required=True)
    p = sub.add_parser("pause")
    p.add_argument("run_id")
    p = sub.add_parser("finalize-baseline")
    p.add_argument("run_id")
    p.add_argument("skill_id")
    p.add_argument("--report", required=True)
    p = sub.add_parser("decide")
    p.add_argument("run_id")
    p.add_argument("finding_id")
    p.add_argument("decision", choices=sorted(VALID_DECISIONS))
    p.add_argument("--rationale", default="")
    p.add_argument("--custom-text", default="")
    p = sub.add_parser("record-decisions")
    p.add_argument("run_id")
    p.add_argument("--decisions", required=True)
    p = sub.add_parser("confirm-custom")
    p.add_argument("run_id")
    p.add_argument("finding_id")
    p.add_argument("solution_sha256")
    p.add_argument("--rationale", default="")
    p = sub.add_parser("plan-hash")
    p.add_argument("run_id")
    p.add_argument("finding_id")
    p.add_argument("--change-plan", required=True)
    p = sub.add_parser("approve-plan")
    p.add_argument("run_id")
    p.add_argument("finding_id")
    p.add_argument("--change-plan", required=True)
    p.add_argument("--plan-sha256", required=True)
    p.add_argument("--rationale", default="")
    p = sub.add_parser("plan-set-hash")
    p.add_argument("run_id")
    p.add_argument("--plan-set", required=True)
    p = sub.add_parser("approve-plan-set")
    p.add_argument("run_id")
    p.add_argument("--plan-set", required=True)
    p.add_argument("--plan-set-sha256", required=True)
    p.add_argument("--rationale", default="")
    p = sub.add_parser("apply-plan-set")
    p.add_argument("run_id")
    p.add_argument("--plan-set", required=True)
    p = sub.add_parser("apply-approved")
    p.add_argument("run_id")
    p.add_argument("finding_id")
    p.add_argument("--change-plan", required=True)
    p = sub.add_parser("close-review")
    p.add_argument("run_id")
    p = sub.add_parser("begin-post")
    p.add_argument("run_id")
    p.add_argument("skill_id")
    p = sub.add_parser("finalize-post")
    p.add_argument("run_id")
    p.add_argument("skill_id")
    p.add_argument("--report", required=True)
    p = sub.add_parser("render-html")
    p.add_argument("run_id")
    p = sub.add_parser("orchestrate")
    p.add_argument("run_id")
    args = parser.parse_args()
    try:
        if args.action == "init":
            init_run(args.run_id)
        elif args.action == "migrate":
            migrate_run(args.run_id)
        elif args.action == "status":
            show_status(args.run_id)
        elif args.action == "resume":
            resume_run(args.run_id)
        elif args.action == "begin":
            start_attempt(args.run_id, args.skill_id, retry_blocked=args.retry_blocked)
        elif args.action == "run-checker":
            run_checker(args.run_id)
        elif args.action == "complete":
            complete_attempt(args.run_id, args.assessment_json, args.report)
        elif args.action == "pause":
            pause_run(args.run_id)
        elif args.action == "finalize-baseline":
            finalize_baseline(args.run_id, args.skill_id, args.report)
        elif args.action == "decide":
            record_decision(args.run_id, args.finding_id, args.decision, args.rationale, args.custom_text)
        elif args.action == "record-decisions":
            record_decisions(args.run_id, args.decisions)
        elif args.action == "confirm-custom":
            confirm_custom(args.run_id, args.finding_id, args.solution_sha256, args.rationale)
        elif args.action == "plan-hash":
            show_plan_hash(args.run_id, args.finding_id, args.change_plan)
        elif args.action == "approve-plan":
            approve_plan(
                args.run_id, args.finding_id, args.change_plan, args.plan_sha256, args.rationale
            )
        elif args.action == "plan-set-hash":
            show_plan_set_hash(args.run_id, args.plan_set)
        elif args.action == "approve-plan-set":
            approve_plan_set(
                args.run_id, args.plan_set, args.plan_set_sha256, args.rationale
            )
        elif args.action == "apply-plan-set":
            apply_plan_set(args.run_id, args.plan_set)
        elif args.action == "apply-approved":
            apply_approved(args.run_id, args.finding_id, args.change_plan)
        elif args.action == "orchestrate":
            orchestrate(args.run_id)
        elif args.action == "close-review":
            close_review(args.run_id)
        elif args.action == "begin-post":
            begin_post(args.run_id, args.skill_id)
        elif args.action == "finalize-post":
            finalize_post(args.run_id, args.skill_id, args.report)
        elif args.action == "render-html":
            render_completed_html_reports(args.run_id)
    except LifecycleError as error:
        print("[skill-lifecycle] {}".format(error), file=sys.stderr)
        return 2
    except OSError as error:
        print("[skill-lifecycle] filesystem error: {}".format(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
