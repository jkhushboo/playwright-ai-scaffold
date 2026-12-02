# Skill Assessment and Remediation: `assertion-strategy`

| | |
|---|---|
| **Target path** | `.claude/skills/assertion-strategy` |
| **Assessed on** | 2026-12-01 |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | Not supplied |
| **Benchmark source** | Not supplied |
| **Workflow stage** | Reassessment complete; final comparison pending |

## Baseline assessment

| | |
|---|---:|
| **Baseline score** | **74/100** |
| **Baseline grade** | **C** |
| **P1 / P2 / P3 findings** | 0 / 3 / 6 |

### Baseline checker execution

| Detail | Result |
|---|---|
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\assertion-strategy --json` |
| **Exit code** | 1 |
| **Checks passed** | 17 |
| **Checks failed** | 7 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/assertion-strategy/attempts/20261201T183320Z-ed9598c0/checker.json` |

## Reassessment

| | |
|---|---:|
| **Revised measured score** | **99/100** |
| **Revised measured grade** | **A** |
| **Checker result** | Exit code 0; 0 failed, 1 warning |

The post-assessment used the unchanged checker and rubric. The checker reported 24 checks passed, 0 failed, and 1 warning. F6 remains warned because `user-invocable` is preserved as directed.

### Post-assessment checker results

| Check | Status | Detail |
|---|---|---|
| S1 | pass | SKILL.md exists |
| S2 | pass | Located under a recognised skills root |
| S3 | pass | Subfolders OK |
| S4 | pass | All supporting files are referenced |
| F1 | pass | Frontmatter found |
| F2 | pass | name = 'assertion-strategy' |
| F3 | pass | Name format OK |
| F4 | pass | name matches folder |
| F5 | pass | description present |
| F6 | warn | Unknown key: `user-invocable` |
| D1 | pass | Description length 227 (needs 50–1024) |
| D2 | pass | Has a 'when to use' clause |
| B1 | pass | 'When to use' section present |
| B2 | pass | 'Prerequisites' section present |
| B3 | pass | 'Steps' section present |
| B4 | pass | 'Validation' section present |
| B5 | pass | 'Examples' section present |
| B6 | pass | 'Conventions / rules' section present |
| Q1 | pass | 112 lines (limit 500) |
| Q2 | pass | Numbered steps found |
| Q3 | pass | No vague filler |
| X0 | pass | No scripts/ folder; manually judged whether automation is needed |
| C1 | pass | No secret-like strings |
| C2 | pass | No unguarded destructive commands |
| C3 | pass | Does not bypass checks |

### Baseline versus revised section scores

| # | Section | Baseline | Revised | Change |
|---|---|---:|---:|---:|
| 1 | Structure & naming | 10 | 10 | 0 |
| 2 | Frontmatter | 14 | 14 | 0 |
| 3 | Description quality | 20 | 20 | 0 |
| 4 | Body sections | 0 | 20 | +20 |
| 5 | Instruction quality | 10 | 15 | +5 |
| 6 | Scripts | 10 | 10 | 0 |
| 7 | Security & safety | 10 | 10 | 0 |
| | **Total** | **74** | **99** | **+25** |
| | **Grade** | **C** | **A** | |

### Findings and evidence

| Check | Status | Evidence | Score impact |
|---|---|---|---:|
| F6 | warn | `.claude/skills/assertion-strategy/SKILL.md:4` — `user-invocable: true` remains preserved. | -1 |

#### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| assertion-strategy-F6 | warn | Unresolved / skipped | Copilot metadata was preserved; warning remains. |
| assertion-strategy-B1 | fail | Resolved | `## When to use` added; checker B1 passes. |
| assertion-strategy-B2 | fail | Resolved | `## Prerequisites` added; checker B2 passes. |
| assertion-strategy-B3 | fail | Resolved | Existing workflow is grouped under `## Steps`; checker B3 passes. |
| assertion-strategy-B4 | fail | Resolved | `## Validation` added; checker B4 passes. |
| assertion-strategy-B5 | fail | Resolved | Verified Page Object examples and matcher references added; checker B5 passes. |
| assertion-strategy-B6 | fail | Resolved | Prohibitions are grouped under `## Conventions / rules`; checker B6 passes. |
| assertion-strategy-Q2 | fail | Resolved | The workflow is numbered; checker Q2 passes. |
| assertion-strategy-QM3 | not_met | Resolved | Existing hard constraints use explicit `NEVER` wording. |

## Remediation proposals

The following status reflects the preserved baseline findings and SME decisions; the post-assessment does not create new proposals.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| assertion-strategy-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation. | No safe target-only edit is recommended on current evidence. Preserve the Copilot `user-invocable` field and seek a rubric/checker-owner decision on its treatment; do not remove it unless the SME confirms that changing invocation behavior is acceptable. | Avoid breaking Copilot skill invocation. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| assertion-strategy-B1 | P2 | The skill lacked an explicit use boundary. | Add a dedicated `## When to use` section defining when assertion-strategy applies to writing or reviewing a Page Object verify step and where verification-strategy supplies the expected signal. | The skill's trigger and boundary are explicit, and checker B1 passes. | +4 |
| assertion-strategy-B2 | P3 | Prerequisite inputs were not grouped under the expected heading. | Add a `## Prerequisites` section stating that the expected outcome must already be verified and that the agent should consult the existing assertion guidance and learned-patterns reference before writing a verify step. | Required inputs and prior guidance are explicit, and checker B2 passes. | +3 |
| assertion-strategy-B3 | P2 | Workflow guidance lacked the expected heading. | Organize the existing matcher, soft-versus-hard, and prohibition guidance under a `## Steps` heading without changing its technical advice. | The workflow is clearly grouped under the expected heading, and checker B3 passes. | +5 |
| assertion-strategy-B4 | P2 | Validation checks lacked a discoverable section. | Add a `## Validation` section that groups the existing positive-signal, soft-assertion, and redundant-assertion checks without weakening them. | Validation guidance is discoverable under the expected heading, and checker B4 passes. | +4 |
| assertion-strategy-B5 | P3 | There was no discoverable Examples section. | Add an `## Examples` section using verified repository assertion patterns for visibility, text, value, count, and state matchers; keep the examples illustrative of existing guidance. | A discoverable examples section demonstrates the existing matcher guidance, and checker B5 passes. | +2 |
| assertion-strategy-B6 | P3 | Existing constraints were not grouped under the rubric-recognized heading. | Add a `## Conventions / rules` section and organize the existing assertion prohibitions beneath it without weakening their meaning. | Hard constraints are grouped under the expected heading, and checker B6 passes. | +2 |
| assertion-strategy-Q2 | P3 | The workflow was not a numbered sequence. | Present the skill's workflow as a numbered list of steps, retaining the existing matcher selection, soft/hard assertion, and prohibition guidance. | The workflow has a clear numbered sequence, and checker Q2 passes. | +3 |
| assertion-strategy-QM3 | P3 | Hard constraints did not use the rubric's required MUST/NEVER language. | Rewrite the existing hard prohibitions using explicit MUST/NEVER language while preserving their current meaning and scope. | Hard constraints meet the rubric's MUST/NEVER wording criterion without changing which assertions are prohibited. | +2 |

## SME decisions

| Finding | Decision | Rationale / custom solution | Explicit custom approval |
|---|---|---|---|
| assertion-strategy-F6 | Skip | Not provided | N/A |
| assertion-strategy-B1 | Approve | Not provided | N/A |
| assertion-strategy-B2 | Approve | Not provided | N/A |
| assertion-strategy-B3 | Approve | Not provided | N/A |
| assertion-strategy-B4 | Approve | Not provided | N/A |
| assertion-strategy-B5 | Approve | Not provided | N/A |
| assertion-strategy-B6 | Approve | Not provided | N/A |
| assertion-strategy-Q2 | Approve | Not provided | N/A |
| assertion-strategy-QM3 | Approve | Not provided | N/A |

## Approved implementation

| Finding | Approved solution | SME approval recorded | Changed path(s) | Implementation result |
|---|---|---|---|---|
| assertion-strategy-B1 | Add `## When to use` with the assertion/verification boundary. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-B2 | Add prerequisites for verified expected results and existing guidance. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-B3 | Group existing workflow guidance under `## Steps`. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-B4 | Add `## Validation` grouping existing checks. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-B5 | Add examples grounded in existing Page Objects and matcher patterns. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-B6 | Group existing prohibitions under `## Conventions / rules`. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-Q2 | Present workflow as numbered steps. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |
| assertion-strategy-QM3 | Use explicit `NEVER` wording for the existing prohibitions. | Finding decision and exact plan-set hash explicitly approved. | `.claude/skills/assertion-strategy/SKILL.md` | Applied. |

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| assertion-strategy-F6 | Skipped | The SME directed preservation of `user-invocable`; no metadata change was authorized. |

## Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/assertion-strategy/SKILL.md:7` — `# Assertion Strategy` | Content stays focused on choosing and writing Playwright assertions. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “turn a verified expected result into the right Playwright expect() call” | The task and outcome are explicit. |
| Description includes user trigger terms | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “Use whenever script-generator writes the verify step of a Page Object action.” | A concrete generation and verify-step trigger is named. |
| Description is specific and non-colliding | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “Playwright expect() call - matcher choice, soft vs. hard assertions” | The scope is specifically assertion implementation. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/assertion-strategy/SKILL.md:25` — “Choose a matcher.” | The numbered workflow directly instructs the agent. |
| Real paths, commands, and names are used | Met | `.claude/skills/assertion-strategy/SKILL.md:101,103`; `package.json:40`; `src/core/BasePage.ts:84` | The reference path, command, and framework method were verified. |
| Hard constraints use MUST/NEVER language | Met | `.claude/skills/assertion-strategy/SKILL.md:88` — “NEVER assert on exact pixel positions...” | Hard constraints now use explicit NEVER wording. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/assertion-strategy/` contains no `scripts/` folder | No skill-specific script exists or is needed; under the rubric this earns full script-section points. |
| No internal hostnames, customer data, or personal data | Met | Complete updated skill and learned-patterns reference reviewed; e.g. `.claude/skills/assertion-strategy/SKILL.md:88` | No internal hostname or customer/personal data was found in the complete skill materials. |

## Projected scores (not measured results)

Historical baseline scenarios: P1-only proposal scenario **74/100** · P1 + P2 proposal scenario **87/100** · All score-recovering proposals scenario **99/100**. The revised measured score is **99/100**; historical projections are not substituted for the measured result.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
