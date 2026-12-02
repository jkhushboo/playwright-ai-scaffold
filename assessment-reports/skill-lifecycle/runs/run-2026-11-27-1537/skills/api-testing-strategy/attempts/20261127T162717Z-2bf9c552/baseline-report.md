# Skill Assessment and Remediation: `api-testing-strategy`

| | |
|---|---|
| **Target path** | `.claude/skills/api-testing-strategy` |
| **Assessed on** | 2026-11-27 |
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
|--------|--------|
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\api-testing-strategy --json` |
| **Exit code** | 1 |
| **Checks passed** | 19 |
| **Checks failed** | 5 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/api-testing-strategy/attempts/20261127T162717Z-2bf9c552/checker.json` |

### Baseline section scores

| # | Section | Score | Weight | Status |
|---|---------|------:|------:|--------|
| 1 | Structure & naming | 10 | 10 | ✅ |
| 2 | Frontmatter | 14 | 15 | ✅ |
| 3 | Description quality | 20 | 20 | ✅ |
| 4 | Body sections | 4 | 20 | ❌ |
| 5 | Instruction quality | 15 | 15 | ✅ |
| 6 | Scripts | 10 | 10 | ✅ |
| 7 | Security & safety | 10 | 10 | ✅ |
| | **Total** | **83** | **100** | |

Status: ✅ ≥ 90% of the weight · ⚠️ 60–89% · ❌ < 60%

### Automated check results

| Check | Section | Status | Checker detail |
|-------|---------|--------|----------------|
| S1 | Structure & naming | pass | SKILL.md exists |
| S2 | Structure & naming | pass | Located under a recognised skills root |
| S3 | Structure & naming | pass | Subfolders OK |
| S4 | Structure & naming | pass | All supporting files are referenced |
| F1 | Frontmatter | pass | Frontmatter found |
| F2 | Frontmatter | pass | name = 'api-testing-strategy' |
| F3 | Frontmatter | pass | name format OK |
| F4 | Frontmatter | pass | name matches folder |
| F5 | Frontmatter | pass | description present |
| F6 | Frontmatter | warn | Unknown keys: `argument-hint`, `user-invocable` |
| D1 | Description quality | pass | description length 308 (needs 50-1024) |
| D2 | Description quality | pass | Has a 'when to use' clause |
| B1 | Body sections | fail | Missing 'When to use' section |
| B2 | Body sections | fail | Missing 'Prerequisites' section |
| B3 | Body sections | fail | Missing 'Steps' section |
| B4 | Body sections | pass | 'Validation' section present |
| B5 | Body sections | fail | Missing 'Examples' section |
| B6 | Body sections | fail | Missing 'Conventions / rules' section |
| Q1 | Instruction quality | pass | 100 lines (limit 500) |
| Q2 | Instruction quality | pass | Numbered steps found |
| Q3 | Instruction quality | pass | No vague filler |
| X0 | Scripts | pass | No scripts/ folder; manually judged whether automation is needed |
| C1 | Security & safety | pass | No secret-like strings |
| C2 | Security & safety | pass | No unguarded destructive commands |
| C3 | Security & safety | pass | Does not bypass checks |

### Manual criteria

| Criterion | Result | Evidence | Assessment |
|-----------|--------|----------|------------|
| One skill does one job | met | `.claude/skills/api-testing-strategy/SKILL.md:8` | The content is consistently API test strategy. |
| Description states what the skill does and a concrete outcome | met | `.claude/skills/api-testing-strategy/SKILL.md:3` | It describes designing and writing API tests and names their coverage. |
| Trigger terms are included | met | `.claude/skills/api-testing-strategy/SKILL.md:3` | Writing, generating, reviewing, fixing, and API paths are explicit. |
| Description is specific and non-colliding | met | `.claude/skills/api-testing-strategy/SKILL.md:3` | Scope is specifically Playwright API tests and operationId traceability. |
| Instructions are imperative and agent-directed | met | `.claude/skills/api-testing-strategy/SKILL.md:17` | The workflow uses direct commands such as “Run”. |
| Real paths, commands, and names are used | met | `.claude/skills/api-testing-strategy/SKILL.md:17`; `package.json:23`; `tests/api/items.api.spec.ts:1` | The named inventory command and worked example were verified in the repository. |
| Hard constraints use MUST/NEVER language | met | `.claude/skills/api-testing-strategy/SKILL.md:92` | “Never disable TLS checks...” is an explicit prohibition; uppercase styling is not required for the prohibition to be unambiguous. |
| Script arguments, errors, and repeatability | not applicable | No `scripts/` folder | The skill has no scripts; the rubric awards full points when its instructions need no skill-specific automation. |
| No internal hostnames, customer data, or personal data | met | `.claude/skills/api-testing-strategy/SKILL.md:92` | Full-file review found only generic paths and examples; no internal hostnames or personal data. |

### Findings and evidence

#### 1. Frontmatter (-1 point)

| Finding ID / check | Result | Evidence | Score impact |
|--------------------|--------|----------|-------------:|
| api-testing-strategy-F6 / F6 | warn | `.claude/skills/api-testing-strategy/SKILL.md:4` `argument-hint`; `.claude/skills/api-testing-strategy/SKILL.md:5` `user-invocable` | -1 |

#### 2. Body sections (16 points)

| Finding ID / check | Result | Evidence | Score impact |
|--------------------|--------|----------|-------------:|
| api-testing-strategy-B1 / B1 | fail | No `## When to use` heading; the body proceeds to `.claude/skills/api-testing-strategy/SKILL.md:15`, “Start from the contract...” | -4 |
| api-testing-strategy-B2 / B2 | fail | No `## Prerequisites` heading; the body proceeds to `.claude/skills/api-testing-strategy/SKILL.md:15` | -3 |
| api-testing-strategy-B3 / B3 | fail | No `## Steps` heading; current workflow heading is `.claude/skills/api-testing-strategy/SKILL.md:15` | -5 |
| B4 | pass | `'Validation' section present` | 0 |
| api-testing-strategy-B5 / B5 | fail | No `## Examples` heading before `.claude/skills/api-testing-strategy/SKILL.md:97`, `## Changelog`; the cited worked spec exists at `tests/api/items.api.spec.ts:1` | -2 |
| api-testing-strategy-B6 / B6 | fail | No `## Conventions / rules` heading; the constraints are under `.claude/skills/api-testing-strategy/SKILL.md:90`, `## 7. Never` | -2 |

Other checks passed with no deductions. All unmet automated checks are represented by findings; no manual criterion was found unmet.

## Remediation proposals

Proposals are not approvals. Projected effects are estimates only.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---------|----------|--------|-----------------|------------------|-----------------------:|
| api-testing-strategy-F6 | P3 | The checker warns on two top-level fields, but removing Copilot extension metadata could affect invocation or the argument hint. | No safe target-only edit is recommended on current evidence. Preserve these Copilot extension fields and seek a rubric/checker-owner decision on their treatment; do not remove them unless the SME confirms any loss of invocation or argument-hint behavior is acceptable. | Avoid breaking Copilot skill invocation or its argument hint. The warning remains pending policy/checker alignment. | +0 |
| api-testing-strategy-B1 | P2 | The body lacks the rubric-required use-boundary heading. | Add a dedicated '## When to use' section that states the skill's API-test authoring, review, and repair triggers and its boundary. | The body explicitly defines when the skill applies, and checker B1 passes. | +4 |
| api-testing-strategy-B2 | P3 | Required inputs and setup are not collected under the rubric-required heading. | Add a '## Prerequisites' section listing the contract/configuration inputs and required fixtures or project setup before applying the strategy. | Required inputs and setup are explicit, and checker B2 passes. | +3 |
| api-testing-strategy-B3 | P2 | The workflow lacks the rubric-required Steps heading. | Organize the existing ordered workflow under a '## Steps' heading while preserving the contract-first, client, assertion, case, data, and tagging guidance. | The execution sequence is clearly grouped and checker B3 passes without changing the existing testing rules. | +5 |
| api-testing-strategy-B5 | P3 | There is no discoverable Examples section, although the skill points to an existing worked spec. | Add an '## Examples' section with a concise, verified walkthrough based on tests/api/items.api.spec.ts, covering status, contract, business fields, and cleanup. | The guidance has a discoverable example section grounded in an existing API spec, and checker B5 passes. | +2 |
| api-testing-strategy-B6 | P3 | The current `Never` section does not use the rubric-recognized section heading. | Add a '## Conventions / rules' section and organize existing constraints under it, preserving the current explicit security and assertion prohibitions. | The constraints are collected under the rubric-recognized section heading, and checker B6 passes. | +2 |

### Proposed snippets

No snippets are supplied; the proposals describe structural updates and defer the F6 decision pending confirmation that Copilot behavior will be preserved.

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---------|----------|----------------------------------|-------------------------------------|
| api-testing-strategy-F6 | Undecided | Not provided | N/A |
| api-testing-strategy-B1 | Undecided | Not provided | N/A |
| api-testing-strategy-B2 | Undecided | Not provided | N/A |
| api-testing-strategy-B3 | Undecided | Not provided | N/A |
| api-testing-strategy-B5 | Undecided | Not provided | N/A |
| api-testing-strategy-B6 | Undecided | Not provided | N/A |

Only individually approved proposals may be implemented. Rejected and undecided findings remain unchanged.

## Approved implementation

No findings are approved. No target files have been changed.

## Not implemented

| Finding | Status | Reason left unchanged |
|---------|--------|-----------------------|
| api-testing-strategy-F6 | Undecided | Preserve the Copilot extension fields pending an explicit policy decision. |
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
|---|---------|---------:|--------:|-------:|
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
|---------|-----------------|----------------|-------|
| api-testing-strategy-F6 | warn | Not assessed | No remediation approved. |
| api-testing-strategy-B1 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B2 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B3 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B5 | fail | Not assessed | No remediation approved. |
| api-testing-strategy-B6 | fail | Not assessed | No remediation approved. |

## Projected scores (not measured results)

P1-only proposal scenario: **83/100** · P1 + P2 proposal scenario: **92/100** · All score-recovering proposals scenario: **99/100**. These projections assume the five body-heading findings are resolved; F6 remains a warning unless policy owners determine a safe metadata treatment. None of these values is a measured reassessment.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
