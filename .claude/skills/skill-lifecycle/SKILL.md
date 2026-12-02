---
name: skill-lifecycle
description: Runs the repository's 15-skill baseline assessment, records SME remediation decisions, applies only individually approved changes, and compares reassessments. Use when the user invokes /skill-lifecycle to start or resume this lifecycle.
user-invocable: true
disable-model-invocation: true
---

# Skill lifecycle

## When to use

Use `/skill-lifecycle` to run a new or resumed baseline/remediation lifecycle for the fixed 15-skill scope below. Do not start assessment or remediation for an ordinary request that did not invoke this skill.

## Prerequisites

- Run commands from the repository root with Python available.
- The SME must identify whether to start a new run or resume a run ID.
- Never modify the existing assessment checker, rubric, or report template through this workflow. Changes to a target skill's own instructions still require explicit finding-level approval.
- Never start baseline assessment during skill installation or validation.

Run this workflow only when explicitly invoked as `/skill-lifecycle`. The durable state and approval checks are implemented by [lifecycle_state.py](./scripts/lifecycle_state.py). Instructions in this file do not restrict Copilot's other file-editing tools; use the script as the only remediation writer and do not bypass its gate.

## Fixed assessment scope

Assess exactly these 15 skills, one at a time:

1. `api-testing-strategy`
2. `assertion-strategy`
3. `continuous-improvement`
4. `dsl-governance`
5. `execution-stabilization`
6. `failure-healing`
7. `fix-knowledge-base`
8. `framework-scaffolding`
9. `locator-naming-convention`
10. `locator-source-strategy`
11. `manual-to-playwright`
12. `script-review`
13. `spider`
14. `synchronization-strategy`
15. `verification-strategy`

Exclude `assess-skill` and `skill-lifecycle` from the target manifest. Do not discover extra targets from the directory at run time. The helper freezes this exact list and fingerprints its starting contents when a run is initialized.

## Start or resume

Use the repository Python interpreter. The helper accepts these commands from the repository root:

```powershell
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py init <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py migrate <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py status <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py resume <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py orchestrate <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py begin <run-id> <skill-id> [--retry-blocked]
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py run-checker <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py complete <run-id> --assessment-json <path> --report <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py pause <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py finalize-baseline <run-id> <skill-id> --report <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py decide <run-id> <finding-id> <APPROVE|REJECT|SKIP|CUSTOM> [--rationale <text>] [--custom-text <text>]
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py record-decisions <run-id> --decisions <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py confirm-custom <run-id> <finding-id> <solution-sha256> [--rationale <text>]
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py plan-hash <run-id> <finding-id> --change-plan <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py approve-plan <run-id> <finding-id> --change-plan <path> --plan-sha256 <sha256> [--rationale <text>]
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py plan-set-hash <run-id> --plan-set <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py approve-plan-set <run-id> --plan-set <path> --plan-set-sha256 <sha256> [--rationale <text>]
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py apply-plan-set <run-id> --plan-set <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py apply-approved <run-id> <finding-id> --change-plan <path>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py close-review <run-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py begin-post <run-id> <skill-id>
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py finalize-post <run-id> <skill-id> --report <path>
```

For the current project workflow, invoking `/skill-lifecycle` without a run ID means resume the existing run `run-2026-11-27-1537`; never create a new run unless the user explicitly requests one. If the user supplies another run ID, resume that existing run. `init` is only for an explicitly requested new run and refuses to overwrite an existing run. `begin` accepts only the next unfinished skill in the frozen manifest order; do not skip ahead or run multiple skill lifecycles at once. `migrate` is restricted to the reviewed legacy run `run-2026-11-27-1537`; its versioned migration validates historical baseline evidence, preserves artifacts and approvals as-is, and creates no approvals. For a v2 run it keeps a progress backup and migration record. If migration validation fails, stop and report the blocker.

The manifest, progress record, and run directory are the source of truth across chat turns and sessions. Before calling `status` or `orchestrate`, read the persisted `progress.json` and inspect its `schemaVersion`, `runId`, `currentSkillId`, and `workflowPhase`. For schema v2, do not call `status` or `orchestrate` yet: run `migrate run-2026-11-27-1537`, then reread `progress.json` and confirm it is on the current supported schema and that the run ID, current skill, and phase are unchanged from the pre-migration state. Only then call `status`; verify it reports the same run identity and phase before invoking `orchestrate`. For a run already on the current supported schema, call `status` after inspecting the schema, verify the run identity and phase, and reread the schema before invoking `orchestrate`. If the schema is unreadable or unsupported, migration fails, or run identity/current skill/phase does not validate, stop and explain the error. Never initialize, overwrite, or recreate the run as recovery. Resume only the active attempt or current skill lifecycle; do not silently run multiple skills.

## Steps

### Resumable orchestration (default)

After the run has passed the schema, identity, and phase checks above, use `orchestrate <run-id>` as the normal entry point and after every human checkpoint. It advances only deterministic, validated transitions for the current skill and stops with a JSON action when human input is required. The orchestrator processes skills in manifest order and never starts the next skill until the current skill's final comparison is validated.

### Copilot Agent ownership

The invoking GitHub Copilot Agent owns the complete `/skill-lifecycle` workflow for all 15 skills, including resuming the persisted run and handling every orchestration checkpoint. At each assessment checkpoint, the agent must use the existing checker output, read the target skill, existing rubric and report template, evaluate the manual criteria, calculate the section scores, total and grade, identify evidence-backed findings, and prepare the assessment JSON and report. The lifecycle helper validates these artifacts; it does not author the assessment or score the skill.

At each plan-preparation checkpoint, the agent must generate a change plan for every finding with an approved remediation, ensure each plan is within the approved paths and matches the approved proposal, and validate the complete plan set with `plan-set-hash`. It must present all findings together for the SME's individual decisions, then present the complete plan set and its exact SHA-256 for explicit SME authorization.

The agent must never modify a target skill before explicit implementation authorization of the exact plan set. After authorization, it must use `orchestrate` to apply only the authorized plans, run the post-remediation checker, prepare the post-assessment and final comparison, and wait for helper validation to mark the current skill `COMPLETED` before advancing to the next skill.

Handle the returned actions as follows, then rerun `orchestrate`:

- `ASSESSMENT_REQUIRED` or `POST_ASSESSMENT_REQUIRED`: review the checker artifact, target skill files, existing rubric and report template; complete the manual assessment/report using the reported artifact paths and `complete` command in the handoff.
- `SME_DECISIONS_REQUIRED`: present all findings for this skill together. Record the SME's selective decisions in a schema-version-1 JSON batch under this run, then call `record-decisions`. The `decisions` array uses `findingId`, `decision` (`APPROVE`, `REJECT`, `SKIP`, or `CUSTOM`), optional `rationale`, and `customText` only for `CUSTOM`. Do not fill in decisions the SME has not made.
- `CUSTOM_APPROVAL_REQUIRED`: present each exact custom-text hash to the SME. Call `confirm-custom` only for individually approved custom proposals. If the SME declines a pending custom proposal, record that finding as `REJECT` or `SKIP`; it remains unauthorized otherwise.
- `PLAN_SET_REQUIRED`: write one change-plan JSON per ready approved finding and a plan-set JSON under the run, including every ready approved finding. Validate the complete set with `plan-set-hash`, present the plans and exact set SHA-256, and wait for explicit SME authorization of that hash. Then call `approve-plan-set` with the same path and hash. Finding-level approval alone does not authorize implementation.
- After exact plan-set authorization, rerun `orchestrate`. It preflights every authorized plan before writing and applies only that set. It then runs the checker and pauses for post-assessment when required. Never call `apply-plan-set` unless recovering through the manual command path.
- `RUN_COMPLETE`: all 15 individual lifecycles have validated final comparisons and the run-wide state is complete. `PAUSED` or `ATTEMPT_BLOCKED` requires inspection and safe recovery; never bypass the persisted state.

The orchestrator never writes an assessment, makes an SME decision, approves custom text, or authorizes a plan hash. Manual assessment and explicit SME approvals remain human checkpoints. It reports its next action rather than assuming consent.

### Sequential per-skill lifecycle

1. Start or resume a run using the helper, then use the resumable orchestration above. Work only on the current skill in frozen manifest order. A new skill cannot start until the current skill's final comparison is validated and its lifecycle is `COMPLETED`. A `BLOCKED` assessment may be retried only after its block reason is resolved.
2. Call `begin` for that skill, then `run-checker`. The helper invokes the existing `.claude/skills/assess-skill/scripts/check_skill.py` with `--json`, preserving raw stdout, stderr, command, and exit code in the attempt folder. Exit code 1 with valid checker JSON means checks failed; it does not by itself mean the assessment is incomplete.
3. Read the selected skill's `SKILL.md`, its relevant supporting files, and every file in its `scripts/` folder. Apply the existing `.claude/skills/assess-skill/references/rubric.md` and `.claude/skills/assess-skill/templates/assessment-report.md`. Do not change the checker, rubric, scoring method, or report template. These assessment files remain read-only throughout the workflow.
4. Assess every manual criterion with exact path and line evidence. Report only findings supported by checker output or evidence. Calculate section scores, total and grade using the existing rubric; do not award full marks in a section with a failed check. Record the required structured `assessment.json` in the current attempt and render its individual `baseline-report.md` from the existing template. Use globally unique finding IDs such as `<skill-id>-F01`. Every finding must include a non-empty `affectedPaths` list identifying the exact target-skill paths the proposal could change; present this scope to the SME. Include the score and grade, all seven section scores, checker totals, every finding ID and criterion reference, the finding evidence and impact, priority, exact proposal, expected outcome, and approved paths in the report. Keep the report and raw checker result under this run, never in the target skill directory.
5. Run `complete` with the attempt's assessment JSON and report paths. The helper validates the report content against the checker and assessment data, in addition to artifact shape, check/finding coverage and score arithmetic, before marking the skill `COMPLETED`. If validation fails, correct the attempt artifacts; do not force completion.
6. Present the completed individual report in chat, then finalize this skill's baseline before any remediation decision:
   `finalize-baseline <run-id> <skill-id> --report <path>`.
   The helper validates this skill's artifacts and opens only this skill's remediation review. Do not start another baseline assessment yet.
7. If the assessment is interrupted, resume the same run in this or another Copilot chat by run ID and read `progress.json` through `status`. Preserve prior attempts. Do not treat chat history or a partial checker run as proof of completion.

### Individual SME decisions

Begin remediation review only for the current skill after its `finalize-baseline` command succeeds. Present all findings for this skill together, showing each finding's ID, evidence, source location, priority, measured score impact, proposed remediation, and expected outcome. Decisions remain independent and selective; do not infer a decision for an unaddressed finding. Keep baseline deductions distinct from any projected score effect. The other 14 skills remain untouched until this skill's final comparison is validated.

For each finding, ask for exactly one decision:

- `APPROVE`: authorizes only the named finding's displayed proposal.
- `REJECT`: records a rejection; never implement it.
- `SKIP`: records a deferral; never implement it. It may be revisited later.
- `CUSTOM`: record the SME's alternative as a proposal, not approval.

Record each decision and timestamp with the finding. Do not infer rationale; record “not provided” when the SME gives none. A general approval, silence, or a Copilot tool permission prompt is not a finding decision.

For `CUSTOM`, restate the complete custom solution and its exact finding ID, then ask for explicit approval of that exact solution. Call `confirm-custom` only after the SME explicitly approves it. If the custom text changes, it has a new hash and must be presented and approved again. Until then, its implementation status remains unauthorized.

Use `record-decisions` for a consolidated batch or `decide` for an individual recovery action, and `confirm-custom` for exact custom-text approval. A custom proposal remains constrained to the original finding's `affectedPaths`; if it needs a different file scope, do not implement it through this run. Before changing files, prepare one change plan per ready finding and a plan-set manifest covering every ready approved finding. Run `plan-set-hash` and present the complete set of plans, finding IDs, approved proposal hashes, and exact plan-set SHA-256 to the SME. Ask for explicit approval of that exact hash; a general approval or tool permission prompt is insufficient. Only after the SME approves that hash, call `approve-plan-set` with the same path and hash, then rerun `orchestrate`; it applies the authorized set only after whole-set preflight. The single-plan `plan-hash`, `approve-plan`, and `apply-approved` commands remain available for compatibility and recovery. Before every decision, custom approval, plan authorization, implementation, review close, and post-assessment start, the helper revalidates the current skill's baseline artifacts and provenance; it does not trust editable progress flags. The writer verifies that the exact file bytes being applied match the approved plan hash and proposal hash, as well as the target-skill path, approved affected paths, and pre-change file hashes. It only creates or replaces files within the approved target skill; it does not delete or rename files. It also refuses writes to the assessment checker, rubric, and report template regardless of the selected target. Never apply remediation through direct editor or shell writes.

If implementation is interrupted, inspect the finding's persisted implementation record and rerun `apply-approved` with the same plan path. The helper resumes only when the plan hash is unchanged and each target file is either still at its recorded pre-change hash or already matches the approved content. If those checks fail, stop for recovery; do not edit the plan or force the write.

### Post-remediation assessment

The orchestrator closes review only after each finding has an explicit decision, each custom proposal has been approved or declined, and every approved change has been applied. If implementation is blocked, resume or repair it before closing review; do not treat a blocked approval as complete. In the default flow, rerun `orchestrate` to close review and start this skill's post-assessment when required. For manual recovery, use `close-review <run-id>` followed by `begin-post <run-id> <skill-id>`. Reassess the current skill if it has an applied remediation using `begin-post`, `run-checker`, and `complete`. Use the same checker and rubric and keep post artifacts separate from baselines. If no remediation was applied, do not assess again. For an individual post-assessment, use the protected report template's `Checker result` format: include the exit code, failure count, and warning count; do not add a passed count that the template does not request. Compare all seven section scores and the total with the preserved baseline; report actual results, deltas, finding outcomes, and any unimplemented `REJECT`, `SKIP`, or blocked items. Do not replace baseline reports.

Save `post-remediation-comparison.md` at `skills/<skill-id>/post-remediation-comparison.md` with an `## Overall score comparison` table using exactly these columns: `Skill`, `Baseline score`, `Revised score`, `Score delta`, `Baseline grade`, `Revised grade`. Include exactly one row for the current skill if remediation was applied, using the validated baseline and post-assessment records. Add an `## Section score comparison` table using exactly these columns: `Skill`, `Section`, `Baseline score`, `Revised score`, `Score delta`; include exactly one row for each of the seven sections if reassessed. If no remediation was applied, the entire report must be exactly: `No remediations were applied; no post-remediation assessments were required.` Present the comparison, then run `finalize-post <run-id> <skill-id> --report <path>`. The helper validates the Markdown values and writes this skill's `comparison.json`; only then is the skill marked `COMPLETED` and the next manifest skill eligible. At successful finalization, the helper automatically generates and validates an HTML counterpart for every evidence-backed baseline report, post-assessment report, and final comparison report in that skill's run folder. The HTML includes the report content, score and grade, seven section scores, checker totals, findings and their SME decisions, and before/after comparison when available. It never overwrites the Markdown reports or existing HTML whose contents differ; a conflict stops finalization for review.

To generate or revalidate HTML counterparts for skills already marked `COMPLETED`, without rerunning assessment, changing lifecycle state, or advancing the run, use:

`python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py render-html <run-id>`.

This command discovers completed skills from persisted state and validates their report evidence before writing only missing HTML files. Never overwrite the Markdown reports or persisted evidence. If a historical Markdown report does not match its checker evidence, its HTML remains clearly marked with the validation warning.

## Conventions / rules

- The helper enforces the frozen manifest order, one current skill lifecycle and one active attempt, per-skill validated baselines, per-finding decisions, custom-proposal approval hashes, exact change-plan hash approvals, and an allowlist for remediation writes. The run-wide `COMPLETE` state is separate and is reached only after all 15 individual lifecycles are completed.
- Skill instructions govern manual evidence collection, score interpretation, presentation, and truthful recording of SME responses. The helper records the exact plan hash supplied after the SME approves it, but cannot independently authenticate a chat response or prevent direct edits to persisted run files or use of other Copilot edit tools. Do not treat tool permission as SME approval, and do not claim these instructions provide a security boundary. If a change cannot safely go through the helper, stop and report the limitation.
- A tool permission prompt only controls whether a tool call may execute. It is not SME approval of a remediation.

## Validation

- Run `python .claude\skills\skill-lifecycle\scripts\test_lifecycle_state.py` to test the state helper. Do not start a baseline run as part of implementation or validation.

## Examples

```powershell
# Inspect progress.json first. For the current schema-v2 run, migrate before status.
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py migrate run-2026-11-27-1537
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py status run-2026-11-27-1537
python .claude\skills\skill-lifecycle\scripts\lifecycle_state.py orchestrate run-2026-11-27-1537
```

Run `migrate` in this example only if the inspected schema is v2; otherwise skip directly to `status`. Before `orchestrate`, verify the status still matches the intended existing run and reread its schema. After an interruption, repeat these checks for the same run ID. Create a different run only when the user explicitly requests a new one.
