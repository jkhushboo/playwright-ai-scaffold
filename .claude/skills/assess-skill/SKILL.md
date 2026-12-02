---
name: assess-skill
description: Assesses an existing Copilot Agent Skill against the team's rubric, produces an evidence-based report and prioritized remediation proposals, and guides SME-approved fixes, reassessment and score comparison. Use when the user asks to assess, audit, review, score, grade, lint or validate an existing skill, or asks "does this skill follow the guidelines".
---

# Assess a Copilot Agent Skill

## When to use
- The user asks to review, audit, score, grade or validate an existing skill in `.claude/skills/` or `~/.copilot/skills/`.
- Before merging a PR that adds or changes a skill.
- Do NOT use this to create a new skill. This skill assesses existing skills and coordinates only explicitly approved remediation.

## Prerequisites
- Python 3.8+ available on PATH.
- The target skill folder, which contains `SKILL.md`. If the user does not give a target, list the skill folders under `.claude/skills/` and ask which to assess, or assess all only when requested.
- An SME who can decide on proposed remediation. Record the acceptance benchmark and its source when supplied; never assume a value.

## Steps
1. Identify the target folder. Use the supplied path, or discover folders under `.claude/skills/` and ask the user to select a target. Do not start an assessment until the target is unambiguous.
2. Establish the baseline without editing the target. Run:
   `python3 .claude/skills/assess-skill/scripts/check_skill.py <target-skill-folder> --json`
   On Windows, use `python` instead of `python3` if `python3` is not available. Preserve the JSON output, including its check IDs, sections, statuses and details, outside the target skill folder; record its path or include it in the separate report or chat. A non-zero exit code indicates failed checks; retain and assess the emitted results.
3. Read `.claude/skills/assess-skill/references/rubric.md`, the target `SKILL.md`, and its supporting files needed to understand its instructions. Read every file in the target's `scripts/` folder in full.
4. Evaluate every rubric section:
   a. Apply the automated results to their corresponding checks.
   b. Judge each manual criterion and cite the exact evidence.
   c. Calculate section scores, total score and grade using the rubric's existing scoring rules. Never give full marks when a check in that section failed. Apply the existing P1 grade cap.
5. Use `templates/assessment-report.md` as a source template to create a completed baseline report separately; never overwrite or fill in the source template. For every failed or partial criterion, record a finding with its ID, evidence, score impact, priority, reason, proposed change and expected outcome. Keep estimated score effects explicitly marked as projections.
6. Present the baseline and all remediation proposals to the SME. The SME may decide on findings selectively and in any order; undecided findings do not block the baseline assessment or decisions on other findings and must remain unchanged. For each finding, request and record **Approve**, **Reject**, or **Custom remediation**. A custom remediation is a proposal, not approval: obtain the SME's explicit approval of that exact solution before implementing it. Do not infer approval from a request to assess, from silence, or from approval of another finding.
7. Implement only findings explicitly approved by the SME, within the agreed scope. Apply an SME override only after that custom solution is explicitly approved. Leave rejected and undecided findings unchanged. During assessment and proposal generation, never modify the target skill. Do not save the report inside the target skill folder; provide it in chat or save it only to a separate location the user approves. Never overwrite `templates/assessment-report.md`.
8. Reassess after approved changes using the same checker command and the same rubric. Record the actual automated results and manually evaluate the same criteria. Do not substitute projected scores for measured results.
9. Compare the baseline and revised results in the report: overall and section scores, grades, score deltas, and each finding's status (resolved, unresolved, rejected, undecided, or new). Preserve the baseline results.
10. Evaluate final acceptance only against an SME-supplied benchmark. Record its value, scope and source; do not infer a benchmark from the rubric's grade bands. If no benchmark is supplied, mark acceptance **Pending - no benchmark supplied**.
11. Validate that section scores sum to the total, no section exceeds its weight, every failed check has a remediation proposal, and only explicitly approved proposals were implemented. Reply with the assessment, SME decisions, implementation summary, reassessment comparison and benchmark status.

## Conventions / rules
- Base every score and finding on cited evidence. Never guess.
- Preserve the rubric's weights, deductions, scoring method, grade boundaries and priority mapping. Priorities are **P1** (blocks merge: security issues or invalid frontmatter), **P2** (stops the skill from triggering or working reliably), and **P3** (polish).
- Grades remain **A** ≥ 90, **B** 75–89, **C** 60–74, **D** 40–59, and **F** < 40. Any P1 issue caps the grade at C.
- Assessment and proposal generation are read-only with respect to the target skill. A proposal or projected score never authorizes a change.
- Require a recorded SME decision for each remediation. Implement only individually approved solutions; rejected and undecided proposals remain unchanged.
- Require explicit SME approval of the exact custom remediation before applying an override.
- Keep projected scores separate from baseline and reassessment scores.
- Keep the acceptance benchmark configurable and SME-supplied. If it is absent or ambiguous, do not claim acceptance; mark it pending.

## Validation
- Use the same `.claude/skills/assess-skill/scripts/check_skill.py` checker and `references/rubric.md` for baseline and reassessment.
- Confirm every checker failure appears in the report with evidence and a proposed remediation.
- Confirm the baseline and revised section scores, totals and grades are internally consistent and compared using the same rules.
- Confirm rejected and undecided proposals were not implemented and the report distinguishes proposals, approved changes, measured reassessment and final acceptance.

## Examples
User: "Assess `.claude/skills/<target-skill>` with the standard rubric. Report proposals first; do not edit until I approve specific findings. Benchmark: not supplied."

SME decisions are recorded per finding, for example:

| Finding | SME decision |
|---|---|
| F1 | Approve |
| D2 | Reject |
| B3 | Custom remediation: `<proposed solution>`; awaiting explicit approval |
