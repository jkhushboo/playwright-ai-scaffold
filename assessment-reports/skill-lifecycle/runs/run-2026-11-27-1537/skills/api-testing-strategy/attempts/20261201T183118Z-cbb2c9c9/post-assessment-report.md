# Skill Assessment and Remediation: `api-testing-strategy`

| | |
|---|---|
| **Target path** | `.claude/skills/api-testing-strategy` |
| **Assessed on** | 2026-12-01 |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | Not supplied |
| **Benchmark source** | Not supplied |
| **Workflow stage** | Reassessment complete; final comparison pending |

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

| # | Section | Baseline | Weight | Status |
|---|---|---:|---:|---|
| 1 | Structure & naming | 10 | 10 | Pass |
| 2 | Frontmatter | 14 | 15 | Warning deduction |
| 3 | Description quality | 20 | 20 | Pass |
| 4 | Body sections | 4 | 20 | Findings |
| 5 | Instruction quality | 15 | 15 | Pass |
| 6 | Scripts | 10 | 10 | Pass |
| 7 | Security & safety | 10 | 10 | Pass |
| | **Total** | **83** | **100** | |

## Reassessment

| | |
|---|---:|
| **Revised measured score** | **99/100** |
| **Revised measured grade** | **A** |
| **Checker result** | Exit code 0; 0 failed, 1 warning |

The post-assessment used the unchanged checker and rubric. The checker reported 24 checks passed, 0 failed, and 1 warning. The remaining warning is F6 for the preserved Copilot `argument-hint` and `user-invocable` metadata.

### Post-assessment checker results

| Check | Status | Detail |
|---|---|---|
| S1 | pass | SKILL.md exists |
| S2 | pass | Located under a recognised skills root |
| S3 | pass | Subfolders OK |
| S4 | pass | All supporting files are referenced |
| F1 | pass | Frontmatter found |
| F2 | pass | name = 'api-testing-strategy' |
| F3 | pass | Name format OK |
| F4 | pass | name matches folder |
| F5 | pass | description present |
| F6 | warn | Unknown keys: `argument-hint`, `user-invocable` |
| D1 | pass | Description length 308 (needs 50-1024) |
| D2 | pass | Has a 'when to use' clause |
| B1 | pass | 'When to use' section present |
| B2 | pass | 'Prerequisites' section present |
| B3 | pass | 'Steps' section present |
| B4 | pass | Checker detail: 'Validation' section present |
| B5 | pass | 'Examples' section present |
| B6 | pass | 'Conventions / rules' section present |
| Q1 | pass | 142 lines (limit 500) |
| Q2 | pass | Numbered steps found |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts/ folder; manually judged whether automation is needed |
| C1 | pass | No secret-like strings |
| C2 | pass | No unguarded destructive commands |
| C3 | pass | Does not bypass checks |

**Checker note:** B4 remains a pass because the unchanged checker matches validation-related wording, including `validation matrix` in `.claude/skills/api-testing-strategy/SKILL.md:76`. There is no separate `## Validation` heading in the file; the scoring below preserves the checker result for consistency with the baseline and does not claim such a heading exists.

### Baseline versus revised section scores

| # | Section | Baseline | Revised | Change |
|---|---|---:|---:|---:|
| 1 | Structure & naming | 10 | 10 | 0 |
| 2 | Frontmatter | 14 | 14 | 0 |
| 3 | Description quality | 20 | 20 | 0 |
| 4 | Body sections | 4 | 20 | +16 |
| 5 | Instruction quality | 15 | 15 | 0 |
| 6 | Scripts | 10 | 10 | 0 |
| 7 | Security & safety | 10 | 10 | 0 |
| | **Total** | **83** | **99** | **+16** |
| | **Grade** | **B** | **A** | |

### Findings and evidence

| Finding ID / check | Result | Evidence | Score impact |
|---|---|---|---:|
| api-testing-strategy-F6 / F6 | warn | `.claude/skills/api-testing-strategy/SKILL.md:4` — `argument-hint: operationId(s) or a resource name (e.g. createItem, items)` | -1 |
| api-testing-strategy-F6 / F6 | warn | `.claude/skills/api-testing-strategy/SKILL.md:5` — `user-invocable: true` | -1 |

#### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| api-testing-strategy-F6 | warn | Unresolved / skipped | Preserved Copilot metadata as directed; warning remains. |
| api-testing-strategy-B1 | fail | Resolved | `## When to use` is present; checker B1 passes. |
| api-testing-strategy-B2 | fail | Resolved | `## Prerequisites` is present; checker B2 passes. |
| api-testing-strategy-B3 | fail | Resolved | `## Steps` groups the existing workflow; checker B3 passes. |
| api-testing-strategy-B5 | fail | Resolved | Verified example added from `tests/api/items.api.spec.ts`; checker B5 passes. |
| api-testing-strategy-B6 | fail | Resolved | Existing prohibitions are under `## Conventions / rules`; checker B6 passes. |

## Remediation proposals

The following status reflects the preserved baseline findings and explicit SME decisions; the post-assessment does not create new proposals.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| api-testing-strategy-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation or its argument hint. | No safe target-only edit is recommended on current evidence. Preserve these Copilot extension fields and seek a rubric/checker-owner decision on their treatment; do not remove them unless the SME confirms any loss of invocation or argument-hint behavior is acceptable. | Avoid breaking Copilot skill invocation or its argument hint. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| api-testing-strategy-B1 | P2 | Required use-boundary heading was missing at baseline. | Add a dedicated '## When to use' section that states the skill's API-test authoring, review, and repair triggers and its boundary. | The body explicitly defines when the skill applies, and checker B1 passes. | +4 |
| api-testing-strategy-B2 | P3 | Required setup information was not grouped under the expected heading. | Add a '## Prerequisites' section listing the contract/configuration inputs and required fixtures or project setup before applying the strategy. | Required inputs and setup are explicit, and checker B2 passes. | +3 |
| api-testing-strategy-B3 | P2 | The ordered workflow lacked the expected heading. | Organize the existing ordered workflow under a '## Steps' heading while preserving the contract-first, client, assertion, case, data, and tagging guidance. | The execution sequence is clearly grouped and checker B3 passes without changing the existing testing rules. | +5 |
| api-testing-strategy-B5 | P3 | There was no discoverable examples section. | Add an '## Examples' section with a concise, verified walkthrough based on tests/api/items.api.spec.ts, covering status, contract, business fields, and cleanup. | The guidance has a discoverable example section grounded in an existing API spec, and checker B5 passes. | +2 |
| api-testing-strategy-B6 | P3 | Constraints were not under the rubric-recognized heading. | Add a '## Conventions / rules' section and organize existing constraints under it, preserving the current explicit security and assertion prohibitions. | The constraints are collected under the rubric-recognized section heading, and checker B6 passes. | +2 |

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---|---|---|---|
| api-testing-strategy-F6 | Skip | Preserve `argument-hint` and `user-invocable` metadata; impact on invocation is not established. | N/A |
| api-testing-strategy-B1 | Approve | Add the missing `When to use` section using the existing API-testing scope. | N/A |
| api-testing-strategy-B2 | Approve | Add the `Prerequisites` section covering required contracts, configuration, fixtures, and setup. | N/A |
| api-testing-strategy-B3 | Approve | Add the `Steps` heading and organize the existing workflow without changing its guidance. | N/A |
| api-testing-strategy-B5 | Custom remediation approved | Exact example based on the verified `tests/api/items.api.spec.ts` was explicitly approved before plan preparation. | Approved |
| api-testing-strategy-B6 | Approve | Organize existing constraints under `Conventions / rules`, preserving security and assertion prohibitions. | N/A |

## Approved implementation

| Finding | Approved solution | SME approval recorded | Changed path(s) | Implementation result |
|---|---|---|---|---|
| api-testing-strategy-B1 | Add `## When to use` for API-test authoring, review, fixing, and scope. | Finding-level approval; implementation verified before this plan set. | `.claude/skills/api-testing-strategy/SKILL.md` | Applied and verified. |
| api-testing-strategy-B2 | Add prerequisites for contract/configuration, environment, fixtures, and test data. | Exact plan-set SHA-256 `bdd32c3cb61d562a5b1d52ccc7e2de2b8a505ee886412a46578684b896ce4cbd` explicitly approved. | `.claude/skills/api-testing-strategy/SKILL.md` | Applied by the authorized plan set. |
| api-testing-strategy-B3 | Group existing workflow under `## Steps` without changing its guidance. | Exact plan-set SHA-256 explicitly approved. | `.claude/skills/api-testing-strategy/SKILL.md` | Applied by the authorized plan set. |
| api-testing-strategy-B5 | Add the exact custom example from the existing items API spec. | Custom text approval and exact plan-set SHA-256 explicitly approved. | `.claude/skills/api-testing-strategy/SKILL.md` | Applied by the authorized plan set. |
| api-testing-strategy-B6 | Group existing constraints under `## Conventions / rules` and preserve prohibitions. | Exact plan-set SHA-256 explicitly approved. | `.claude/skills/api-testing-strategy/SKILL.md` | Applied by the authorized plan set. |

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| api-testing-strategy-F6 | Skipped | The SME directed preservation of both Copilot metadata keys; no metadata change was authorized. |

## Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/api-testing-strategy/SKILL.md:8` — `# API Testing Strategy` | Content stays focused on API testing strategy. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “How to design and write Playwright API tests in this repo” | The description identifies API test design and relevant test outcomes. |
| Description includes user trigger terms | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “writing, generating, reviewing or fixing” | Concrete user actions and API paths are named. |
| Description is specific and non-colliding | Met | `.claude/skills/api-testing-strategy/SKILL.md:3` — “Playwright API tests” and “operationId” | The stated scope is API tests and operation traceability. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/api-testing-strategy/SKILL.md:30` — “Run `npm run api:inventory`” | Direct imperative instructions are used. |
| Real paths, commands, and names are used | Met | `.claude/skills/api-testing-strategy/SKILL.md:30,40`; `package.json:23`; `tests/api/items.api.spec.ts:1` | The inventory command, resource-client path, package script, and worked example were verified. |
| Hard constraints use MUST/NEVER language | Met | `.claude/skills/api-testing-strategy/SKILL.md:134` — “Never disable TLS checks, hardcode tokens, or log full auth headers.” | The constraint is explicit and prohibitive. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/api-testing-strategy/` contains only `SKILL.md`; no `scripts/` folder | No skill-specific script exists or is needed; under the rubric this earns full script-section points. |
| No internal hostnames, customer data, or personal data | Met | Complete `.claude/skills/api-testing-strategy/SKILL.md` reviewed; e.g. line 134 contains generic security guidance | No internal hostname or customer/personal data was found in the complete file. |

## Projected scores (not measured results)

Historical baseline scenarios: P1-only proposal scenario **83/100** · P1 + P2 proposal scenario **92/100** · All proposals scenario **99/100**. The measured revised score is **99/100**; these historical projections are not substituted for the measured result.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
