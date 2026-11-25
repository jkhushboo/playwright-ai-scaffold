---
name: assess-skill
description: Audits a GitHub Copilot Agent Skill (SKILL.md and its folder) against the team's skill-authoring guidelines, scores it section by section out of 100, and produces remediation steps for every gap. Use when the user asks to assess, audit, review, score, grade, lint or validate a skill, or asks "does this skill follow the guidelines".
---

# Assess a Copilot Agent Skill

## When to use
- The user asks to review, audit, score, grade or validate a skill in `.github/skills/`, `.claude/skills/` or `~/.copilot/skills/`.
- Before merging a PR that adds or changes a skill.
- Do NOT use this to create a new skill. This skill only assesses existing skills.

## Prerequisites
- Python 3.8+ available on PATH.
- The path to the skill folder (the folder that contains `SKILL.md`). If the user did not give one, list the folders under `.github/skills/` and ask which one to assess, or assess all of them if asked.

## Steps
1. Run the automated checks:
   `python3 .github/skills/assess-skill/scripts/check_skill.py <skill-folder> --json`
   Keep the JSON output. Each check has an `id`, a `section`, a `status` (`pass`/`fail`/`warn`) and a `detail`.
2. Read `references/rubric.md`. It defines the 7 sections, their weights, the check IDs and the manual criteria for each section.
3. Read the target `SKILL.md` and every file in `scripts/` in full.
4. For each section in the rubric:
   a. Use the automated results for that section's check IDs.
   b. Judge the **manual criteria** yourself, and cite a line or quote as evidence for each one.
   c. Score the section with the rubric's scoring rule. Never give full marks if any check in that section failed.
5. For every failed or partial criterion, write a remediation step that:
   - names the exact file and line or section to change,
   - says what to change, and
   - includes a corrected snippet where one helps (for example a rewritten `description`).
   Give each fix a priority: **P1** (blocks merge: security issues or invalid frontmatter), **P2** (stops the skill from triggering or working reliably), **P3** (polish).
6. Fill in `templates/assessment-report.md` and write the result to `<skill-folder>/ASSESSMENT.md`, unless the user asked for the report in chat only.
7. Reply with the overall score, the grade, the section score table and the P1 fixes. Link to the full report.

## Conventions / rules
- Base every score on evidence. Never guess a score without citing the file content.
- Do NOT modify the assessed skill's files unless the user explicitly asks you to apply the fixes.
- If the user asks you to apply fixes, apply P1 fixes first, then re-run step 1 and report the score before and after.
- Grades: A ≥ 90, B 75–89, C 60–74, D 40–59, F < 40. Any P1 issue caps the grade at C.

## Validation
- The section scores add up to the overall score, and no section exceeds its weight.
- Every failed check from the script appears in the report with a remediation step.
- If you applied fixes, re-run the script and confirm that the fixed checks now pass.

## Examples
User: "Assess the create-api-endpoint skill"
→ Run `check_skill.py .github/skills/create-api-endpoint --json`, read the rubric, and write `.github/skills/create-api-endpoint/ASSESSMENT.md` with a reply such as: "Score 72/100 (C). P1: none. P2: description has no trigger words; Validation section missing."
