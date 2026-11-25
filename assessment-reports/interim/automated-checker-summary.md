# Automated Checker Summary

## Evidence status

Actual automated checker output is available for four of the 15 skills:

- `manual-to-playwright`
- `api-testing-strategy`
- `assertion-strategy`
- `continuous-improvement`

No actual checker output was found or supplied for the remaining 11 skills. Those entries below are marked **missing evidence**, not pass, fail, or warning.

This summary distinguishes structural checker results from qualitative functional findings.

## 1. manual-to-playwright

Actual checker result:

| Check | Status | Detail |
|---|---|---|
| S1 | pass | SKILL.md exists |
| S2 | pass | Located under a recognised skills root |
| S3 | pass | Subfolders OK |
| S4 | fail | `assets/spec.template.ts` is not referenced from SKILL.md |
| F1 | pass | Frontmatter found |
| F2 | pass | name present |
| F3 | pass | name format OK |
| F4 | pass | name matches folder |
| F5 | pass | description present |
| F6 | warn | Unknown key: `user-invocable` |
| D1 | pass | Description length valid |
| D2 | pass | Has a “when to use” clause |
| B1 | fail | Missing “When to use” section |
| B2 | pass | Prerequisites section present |
| B3 | pass | Steps section present |
| B4 | pass | Validation section present |
| B5 | pass | Examples section present |
| B6 | pass | Conventions/rules section present |
| Q1 | pass | 167 lines |
| Q2 | pass | Numbered steps found |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts folder; no script automation needed |
| C1 | pass | No secret-like strings |
| C2 | pass | No unguarded destructive commands |
| C3 | pass | No test/lint bypass |

Summary: 2 failures, 1 warning.

## 2. api-testing-strategy

Actual checker result:

| Check | Status | Detail |
|---|---|---|
| S1–S4 | pass/pass/pass/pass | Structure checks pass |
| F1–F5 | pass | Frontmatter fields pass |
| F6 | warn | Unknown keys: `argument-hint`, `user-invocable` |
| D1–D2 | pass/pass | Description length and when clause pass |
| B1 | fail | Missing “When to use” section |
| B2 | fail | Missing “Prerequisites” section |
| B3 | fail | Missing “Steps” section |
| B4 | pass | “Validation” section present |
| B5 | fail | Missing “Examples” section |
| B6 | fail | Missing “Conventions / rules” section |
| Q1 | pass | 100 lines |
| Q2 | pass | Numbered steps found |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts folder; no script automation needed |
| C1–C3 | pass | Security and safety checks pass |

Summary: 5 failures, 1 warning.

## 3. assertion-strategy

Actual checker result:

| Check | Status | Detail |
|---|---|---|
| S1–S4 | pass/pass/pass/pass | Structure checks pass |
| F1–F5 | pass | Frontmatter fields pass |
| F6 | warn | Unknown key: `user-invocable` |
| D1–D2 | pass/pass | Description length and when clause pass |
| B1 | fail | Missing “When to use” section |
| B2 | fail | Missing “Prerequisites” section |
| B3 | fail | Missing “Steps” section |
| B4 | fail | Missing “Validation” section |
| B5 | fail | Missing “Examples” section |
| B6 | fail | Missing “Conventions / rules” section |
| Q1 | pass | 83 lines |
| Q2 | fail | No numbered list of steps |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts folder; no script automation needed |
| C1–C3 | pass | Security and safety checks pass |

Summary: 7 failures, 1 warning.

## 4. continuous-improvement

Actual checker result:

| Check | Status | Detail |
|---|---|---|
| S1–S4 | pass/pass/pass/pass | Structure checks pass |
| F1–F5 | pass | Frontmatter fields pass |
| F6 | warn | Unknown key: `user-invocable` |
| D1–D2 | pass/pass | Description length and when clause pass |
| B1 | fail | Missing “When to use” section |
| B2 | fail | Missing “Prerequisites” section |
| B3 | fail | Missing “Steps” section |
| B4 | fail | Missing “Validation” section |
| B5 | fail | Missing “Examples” section |
| B6 | pass | “Conventions / rules” section present |
| Q1 | pass | 130 lines |
| Q2 | fail | No numbered list of steps |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts folder; no script automation needed |
| C1–C3 | pass | Security and safety checks pass |

Summary: 6 failures, 1 warning.

## 5–15. Remaining skills

Actual structural checker output is missing for the remaining 11 skills:

| Skill | Checker status |
|---|---|
| 5. `dsl-governance` | Not in scope of this interim report; no saved artifact listed in the completed assessment context |
| 6. Not yet assigned or completed | Missing evidence |
| 7. Not yet assigned or completed | Missing evidence |
| 8. Not yet assigned or completed | Missing evidence |
| 9. Not yet assigned or completed | Missing evidence |
| 10. Not yet assigned or completed | Missing evidence |
| 11. Not yet assigned or completed | Missing evidence |
| 12. Not yet assigned or completed | Missing evidence |
| 13. Not yet assigned or completed | Missing evidence |
| 14. Not yet assigned or completed | Missing evidence |
| 15. Not yet assigned or completed | Missing evidence |

No pass/fail claim is made for these entries.

## Structural interpretation

The current checker failures are structural findings:

- Missing rubric headings.
- Missing numbered execution steps.
- One unreferenced asset.
- A frontmatter warning for `user-invocable`.

They are not, by themselves, evidence that the relevant skill is functionally incorrect.
