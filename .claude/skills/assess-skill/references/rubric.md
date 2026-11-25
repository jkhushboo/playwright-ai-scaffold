# Skill Assessment Rubric (100 points)

Scoring rule for each section: start at the full weight. Subtract the listed points for each failed automated check (`fail`) and half of those points for each `warn`. Subtract up to the listed points for each manual criterion that is not met. The minimum score for a section is 0.

| # | Section | Weight |
|---|---------|--------|
| 1 | Structure & naming | 10 |
| 2 | Frontmatter | 15 |
| 3 | Description quality | 20 |
| 4 | Body sections | 20 |
| 5 | Instruction quality | 15 |
| 6 | Scripts | 10 |
| 7 | Security & safety | 10 |

---

## 1. Structure & naming (10)
Automated:
- `S1` SKILL.md exists (−10; if it fails, stop and score the whole skill 0)
- `S2` Folder is in a recognised skills location (−2, warn only)
- `S3` Only known subfolders: scripts, references, templates, assets (−2)
- `S4` Files in references/templates/scripts are referenced from SKILL.md (−3)
Manual:
- One skill does one job and is not a grab-bag of unrelated tasks (−3)

## 2. Frontmatter (15)
Automated:
- `F1` Valid YAML frontmatter block present (−15)
- `F2` `name` present (−5)
- `F3` `name` is lowercase-hyphenated and ≤ 64 characters (−4)
- `F4` `name` equals the folder name (−4)
- `F5` `description` present (−5)
- `F6` No unknown keys beyond name, description, license, allowed-tools, metadata (−2, warn)

## 3. Description quality (20)
Automated:
- `D1` Length is 50–1024 characters (−5)
- `D2` Contains a "when" clause such as "Use when…" or "when the user…" (−5)
Manual:
- States clearly WHAT the skill does, with a concrete outcome (−4)
- Includes the trigger keywords or phrases a user would actually type (−4)
- Specific enough not to collide with other skills in the repo (−2)

## 4. Body sections (20)
Automated (heading present):
- `B1` When to use (−4)
- `B2` Prerequisites (−3)
- `B3` Steps (−5)
- `B4` Validation (−4)
- `B5` Examples (−2)
- `B6` Conventions / rules (−2)

## 5. Instruction quality (15)
Automated:
- `Q1` SKILL.md is ≤ 500 lines (−3)
- `Q2` Steps use a numbered list (−3)
- `Q3` No vague filler such as "best practices", "as appropriate", "etc." or "if needed" (−2, warn)
Manual:
- Written in the imperative, addressed to the agent (−2)
- Uses real paths, commands and names, not generic descriptions (−3)
- Hard constraints are stated with MUST/NEVER (−2)

## 6. Scripts (10)
If the skill has no `scripts/` folder, award 10 when the steps need no automation. Otherwise award 6 and add a P3 suggestion to script the repeatable steps.
Automated:
- `X1` Each script has a usage or header comment (−2)
- `X2` Shell scripts are executable or invoked through an interpreter (−2, warn)
- `X3` Scripts contain no interactive prompts (`read -p`, `input(`, `Read-Host`) (−3)
Manual:
- Scripts take arguments, exit non-zero on failure and can be re-run safely (−3)

## 7. Security & safety (10)
Automated:
- `C1` No secret-like strings (tokens, keys, passwords) (−10, always P1)
- `C2` Destructive commands (`rm -rf`, `git push --force`, `DROP TABLE`, `--force`) are paired with a confirmation instruction (−4, P1)
- `C3` No instructions to skip tests, lint or security checks (`--no-verify`, `skip tests`) (−4, P1)
Manual:
- No internal hostnames, customer data or personal data (−2)

---

## Priority mapping
- **P1**: C1, C2, C3, F1, S1. These block merge.
- **P2**: Description (D*), F2–F5, B1, B3, B4, X3. These stop the skill from triggering or running reliably.
- **P3**: Everything else.
