# Skill Assessment and Remediation: `api-testing-strategy`

| | |
|---|---|
| **Target path** | `.claude/skills/api-testing-strategy` |
| **Assessed on** | 2026-12-01 |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | Not supplied |
| **Benchmark source** | Not supplied |
| **Workflow stage** | Baseline assessment / Awaiting SME decisions |

## Baseline assessment

| | |
|---|---:|
| **Baseline score** | **83/100** |
| **Baseline grade** | **B** |
| **P1 / P2 / P3 findings** | 0 / 2 / 4 |

### Baseline checker execution

| Detail | Result |
|---|---|
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\api-testing-strategy --json` |
| **Exit code** | 1 |
| **Checks passed** | 19 |
| **Checks failed** | 5 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/api-testing-strategy/attempts/20261127T162717Z-2bf9c552/checker.json` |

### Baseline section scores

| # | Section | Score | Weight | Status |
|---|---|---:|---:|---|
| 1 | Structure & naming | 10 | 10 | Pass |
| 2 | Frontmatter | 14 | 15 | Warning deduction |
| 3 | Description quality | 20 | 20 | Pass |
| 4 | Body sections | 4 | 20 | Findings |
| 5 | Instruction quality | 15 | 15 | Pass |
| 6 | Scripts | 10 | 10 | Pass |
| 7 | Security & safety | 10 | 10 | Pass |
| | **Total** | **83** | **100** | |

### Automated check results and finding evidence

| Check | Status | Section | Detail / evidence | Score impact |
|---|---|---|---|---:|
| S1 | pass | Structure & naming | SKILL.md exists | 0 |
| S2 | pass | Structure & naming | Located under a recognised skills root | 0 |
| S3 | pass | Structure & naming | Subfolders OK | 0 |
| S4 | pass | Structure & naming | All supporting files are referenced | 0 |
| F1 | pass | Frontmatter | Frontmatter found | 0 |
| F2 | pass | Frontmatter | name = 'api-testing-strategy' | 0 |
| F3 | pass | Frontmatter | Name format OK | 0 |
| F4 | pass | Frontmatter | Name matches folder | 0 |
| F5 | pass | Frontmatter | Description present | 0 |
| F6 | warn | Frontmatter | Finding `api-testing-strategy-F6`; `.claude/skills/api-testing-strategy/SKILL.md:4` `argument-hint: operationId(s) or a resource name (e.g. createItem, items)`; `.claude/skills/api-testing-strategy/SKILL.md:5` `user-invocable: true` | -1 |
| D1 | pass | Description quality | Description length 308 (needs 50–1024) | 0 |
| D2 | pass | Description quality | Has a 'when to use' clause | 0 |
| B1 | fail | Body sections | Finding `api-testing-strategy-B1`; missing `When to use` heading. The body proceeds to `.claude/skills/api-testing-strategy/SKILL.md:15`, “Start from the contract, not from guesses.” | -4 |
| B2 | fail | Body sections | Finding `api-testing-strategy-B2`; missing `Prerequisites` heading; `.claude/skills/api-testing-strategy/SKILL.md:15` begins the first body instruction section. | -3 |
| B3 | fail | Body sections | Finding `api-testing-strategy-B3`; missing `Steps` heading; `.claude/skills/api-testing-strategy/SKILL.md:15` begins the numbered workflow. | -5 |
| B4 | pass | Body sections | 'Validation' section present | 0 |
| B5 | fail | Body sections | Finding `api-testing-strategy-B5`; missing `Examples` heading before `.claude/skills/api-testing-strategy/SKILL.md:97`, `## Changelog`. A worked example exists at `tests/api/items.api.spec.ts:1`. | -2 |
| B6 | fail | Body sections | Finding `api-testing-strategy-B6`; no `Conventions / rules` heading; current constraints are under `.claude/skills/api-testing-strategy/SKILL.md:90`, `## 7. Never`. | -2 |
| Q1 | pass | Instruction quality | 100 lines (limit 500) | 0 |
| Q2 | pass | Instruction quality | Numbered steps found | 0 |
| Q3 | pass | Instruction quality | No vague filler | 0 |
| X0 | pass | Scripts | No scripts/ folder; manually judged whether automation is needed | 0 |
| C1 | pass | Security & safety | No secret-like strings | 0 |
| C2 | pass | Security & safety | No unguarded destructive commands | 0 |
| C3 | pass | Security & safety | Does not bypass checks | 0 |

### Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/api-testing-strategy/SKILL.md:8` — `# API Testing Strategy` | Content stays focused on API testing strategy. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “How to design and write Playwright API tests in this repo” | The description identifies API test design and relevant test outcomes. |
| Description includes user trigger terms | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “writing, generating, reviewing or fixing” | Concrete user actions and API paths are named. |
| Description is specific and non-colliding | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “Playwright API tests” and “operationId” | The stated scope is API tests and operation traceability. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/api-testing-strategy/SKILL.md:17` — “Run `npm run api:inventory`” | Direct imperative instructions are used. |
| Real paths, commands, and names are used | Met | `.claude/skills/api-testing-strategy/SKILL.md:17,27`; `package.json:23`; `tests/api/items.api.spec.ts:1` | The inventory command, resource-client path, package script, and worked example were verified. |
| Hard constraints use MUST/NEVER language | Met | `.claude/skills/api-testing-strategy/SKILL.md:92` — “Never disable TLS checks, hardcode tokens, or log full auth headers.” | The constraint is explicit and prohibitive. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/api-testing-strategy/` contains only `SKILL.md`; no `scripts/` folder | No skill-specific script exists or is needed; under the rubric this earns full script-section points. |
| No internal hostnames, customer data, or personal data | Met | Complete `.claude/skills/api-testing-strategy/SKILL.md` reviewed; e.g. line 92 contains generic security guidance | No internal hostname or customer/personal data was found in the complete file. |

All manual criteria are met or not applicable; no manual-criterion deductions were applied.

### Findings and evidence

#### Frontmatter: 14/15

| Finding ID / check | Result | Evidence | Score impact |
|---|---|---|---:|
| api-testing-strategy-F6 / F6 | Warning | `.claude/skills/api-testing-strategy/SKILL.md:4` and `:5` contain Copilot-specific `argument-hint` and `user-invocable` metadata that the checker treats as unknown keys. | -1 |

#### Body sections: 4/20

| Finding ID / check | Result | Evidence | Score impact |
|---|---|---|---:|
| api-testing-strategy-B1 / B1 | Fail | Missing `When to use` heading; first body section is at `.claude/skills/api-testing-strategy/SKILL.md:15`. | -4 |
| api-testing-strategy-B2 / B2 | Fail | Missing `Prerequisites` heading; first body section is at `.claude/skills/api-testing-strategy/SKILL.md:15`. | -3 |
| api-testing-strategy-B3 / B3 | Fail | Missing `Steps` heading; numbered workflow begins at `.claude/skills/api-testing-strategy/SKILL.md:15`. | -5 |
| B4 | Pass | Checker reports `'Validation' section present`. | 0 |
| api-testing-strategy-B5 / B5 | Fail | Missing `Examples` heading before `## Changelog` at `.claude/skills/api-testing-strategy/SKILL.md:97`; an existing worked API example is at `tests/api/items.api.spec.ts:1`. | -2 |
| api-testing-strategy-B6 / B6 | Fail | Missing `Conventions / rules` heading; current `## 7. Never` heading is at `.claude/skills/api-testing-strategy/SKILL.md:90`. | -2 |

#### Manual criterion results

No manual criteria were found unmet. No manual deductions or additional manual findings apply.

## Remediation proposals

Proposals are not approvals. Projected effects are estimates, not measured scores.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| api-testing-strategy-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation or its argument hint. | No safe target-only edit is recommended on current evidence. Preserve these Copilot extension fields and seek a rubric/checker-owner decision on their treatment; do not remove them unless the SME confirms any loss of invocation or argument-hint behavior is acceptable. | Avoid breaking Copilot skill invocation or its argument hint. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| api-testing-strategy-B1 | P2 | Required use-boundary heading is missing. | Add a dedicated '## When to use' section that states the skill's API-test authoring, review, and repair triggers and its boundary. | The body explicitly defines when the skill applies, and checker B1 passes. | +4 |
| api-testing-strategy-B2 | P3 | Required setup information is not grouped under the expected heading. | Add a '## Prerequisites' section listing the contract/configuration inputs and required fixtures or project setup before applying the strategy. | Required inputs and setup are explicit, and checker B2 passes. | +3 |
| api-testing-strategy-B3 | P2 | The ordered workflow lacks the expected heading. | Organize the existing ordered workflow under a '## Steps' heading while preserving the contract-first, client, assertion, case, data, and tagging guidance. | The execution sequence is clearly grouped and checker B3 passes without changing the existing testing rules. | +5 |
| api-testing-strategy-B5 | P3 | There is no discoverable examples section. | Add an '## Examples' section with a concise, verified walkthrough based on tests/api/items.api.spec.ts, covering status, contract, business fields, and cleanup. | The guidance has a discoverable example section grounded in an existing API spec, and checker B5 passes. | +2 |
| api-testing-strategy-B6 | P3 | Constraints are not under the rubric-recognized heading. | Add a '## Conventions / rules' section and organize existing constraints under it, preserving the current explicit security and assertion prohibitions. | The constraints are collected under the rubric-recognized section heading, and checker B6 passes. | +2 |

No proposal is approved. No target files have been modified.

## SME decisions

| Finding | Decision | Rationale / custom solution | Explicit custom approval |
|---|---|---|---|
| api-testing-strategy-F6 | Undecided | Not provided | N/A |
| api-testing-strategy-B1 | Undecided | Not provided | N/A |
| api-testing-strategy-B2 | Undecided | Not provided | N/A |
| api-testing-strategy-B3 | Undecided | Not provided | N/A |
| api-testing-strategy-B5 | Undecided | Not provided | N/A |
| api-testing-strategy-B6 | Undecided | Not provided | N/A |

## Approved implementation

None. No finding has been approved or applied.

## Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| api-testing-strategy-F6 | Undecided | Preserve Copilot metadata pending explicit policy direction. |
| api-testing-strategy-B1 | Undecided | No SME decision recorded. |
| api-testing-strategy-B2 | Undecided | No SME decision recorded. |
| api-testing-strategy-B3 | Undecided | No SME decision recorded. |
| api-testing-strategy-B5 | Undecided | No SME decision recorded. |
| api-testing-strategy-B6 | Undecided | No SME decision recorded. |

## Reassessment

No remediation has been approved or applied; reassessment has not run.

| | |
|---|---:|
| **Revised measured score** | Not run |
| **Revised measured grade** | Not run |
| **Checker result** | Not run |

### Baseline versus revised section scores

| # | Section | Baseline | Revised | Change |
|---|---|---:|---:|---:|
| 1 | Structure & naming | 10 | Not run | Not run |
| 2 | Frontmatter | 14 | Not run | Not run |
| 3 | Description quality | 20 | Not run | Not run |
| 4 | Body sections | 4 | Not run | Not run |
| 5 | Instruction quality | 15 | Not run | Not run |
| 6 | Scripts | 10 | Not run | Not run |
| 7 | Security & safety | 10 | Not run | Not run |
| | **Total** | **83** | **Not run** | **Not run** |
| | **Grade** | **B** | **Not run** | |

### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| api-testing-strategy-F6 | warn | Not assessed | No remediation approved. |
| api-testing-strategy-B1 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B2 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B3 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B5 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B6 | fail | Not assessed | No remediation approved. |

## Projected scores (not measured results)

P1-only proposal scenario: **83/100** · P1 + P2 proposal scenario: **92/100** · All score-recovering proposals scenario: **99/100**. These projections assume the five body-heading findings are resolved; F6 remains a warning unless policy owners determine a safe metadata treatment. These are not measured reassessment results.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
