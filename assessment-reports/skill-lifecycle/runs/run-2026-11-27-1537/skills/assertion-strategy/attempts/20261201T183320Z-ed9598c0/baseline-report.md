# Skill Assessment and Remediation: `assertion-strategy`

| | |
|---|---|
| **Target path** | `.claude/skills/assertion-strategy` |
| **Assessed on** | 2026-12-01 |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | Not supplied |
| **Benchmark source** | Not supplied |
| **Workflow stage** | Baseline assessment / Awaiting SME decisions |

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

### Baseline section scores

| # | Section | Score | Weight | Status |
|---|---|---:|---:|---|
| 1 | Structure & naming | 10 | 10 | Pass |
| 2 | Frontmatter | 14 | 15 | Warning deduction |
| 3 | Description quality | 20 | 20 | Pass |
| 4 | Body sections | 0 | 20 | Findings |
| 5 | Instruction quality | 10 | 15 | Findings |
| 6 | Scripts | 10 | 10 | Pass |
| 7 | Security & safety | 10 | 10 | Pass |
| | **Total** | **74** | **100** | |

### Automated check results and finding evidence

| Check | Status | Section | Detail / evidence | Score impact |
|---|---|---|---|---:|
| S1 | pass | Structure & naming | SKILL.md exists | 0 |
| S2 | pass | Structure & naming | Located under a recognised skills root | 0 |
| S3 | pass | Structure & naming | Subfolders OK | 0 |
| S4 | pass | Structure & naming | All supporting files are referenced | 0 |
| F1 | pass | Frontmatter | Frontmatter found | 0 |
| F2 | pass | Frontmatter | name = 'assertion-strategy' | 0 |
| F3 | pass | Frontmatter | Name format OK | 0 |
| F4 | pass | Frontmatter | Name matches folder | 0 |
| F5 | pass | Frontmatter | Description present | 0 |
| F6 | warn | Frontmatter | `.claude/skills/assertion-strategy/SKILL.md:4` — `user-invocable: true` is treated as an unknown key | -1 |
| D1 | pass | Description quality | Description length 227 (needs 50–1024) | 0 |
| D2 | pass | Description quality | Has a 'when to use' clause | 0 |
| B1 | fail | Body sections | Missing 'When to use' section; the body begins at `.claude/skills/assertion-strategy/SKILL.md:10` | -4 |
| B2 | fail | Body sections | Missing 'Prerequisites' section; the body begins at `.claude/skills/assertion-strategy/SKILL.md:10` | -3 |
| B3 | fail | Body sections | Missing 'Steps' section; the first guidance heading is `.claude/skills/assertion-strategy/SKILL.md:14`, `## Matcher choice` | -5 |
| B4 | fail | Body sections | Missing 'Validation' section; the current guidance instead has `.claude/skills/assertion-strategy/SKILL.md:46`, `## What not to assert on` | -4 |
| B5 | fail | Body sections | Missing 'Examples' section before `.claude/skills/assertion-strategy/SKILL.md:76`, `## Changelog` | -2 |
| B6 | fail | Body sections | Missing 'Conventions / rules' section; prohibitions appear under `.claude/skills/assertion-strategy/SKILL.md:46`, `## What not to assert on` | -2 |
| Q1 | pass | Instruction quality | 83 lines (limit 500) | 0 |
| Q2 | fail | Instruction quality | No numbered list of steps; the workflow is presented as bullets, e.g. `.claude/skills/assertion-strategy/SKILL.md:16` | -3 |
| Q3 | pass | Instruction quality | No vague filler | 0 |
| X0 | pass | Scripts | No scripts/ folder; manually judged whether automation is needed | 0 |
| C1 | pass | Security & safety | No secret-like strings | 0 |
| C2 | pass | Security & safety | No unguarded destructive commands | 0 |
| C3 | pass | Security & safety | Does not bypass checks | 0 |

### Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/assertion-strategy/SKILL.md:7` — `# Assertion Strategy` | The content is focused on choosing and writing Playwright assertions. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “turn a verified expected result into the right Playwright expect() call” | The task and outcome are explicit. |
| Description includes user trigger terms | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “Use whenever script-generator writes the verify step of a Page Object action.” | A concrete generation and verify-step trigger is named. |
| Description is specific and non-colliding | Met | `.claude/skills/assertion-strategy/SKILL.md:3` — “Playwright expect() call - matcher choice, soft vs. hard assertions” | The scope is specifically assertion implementation, not deciding what signal proves success. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/assertion-strategy/SKILL.md:37` — “Use a hard assertion” | The skill directly tells the agent what to do. |
| Real paths, commands, and names are used | Met | `.claude/skills/assertion-strategy/SKILL.md:72,74`; `package.json:40`; `src/core/BasePage.ts:84` | The learned-patterns path, `lookup-fix` command, and `BasePage.verify()` implementation were verified. |
| Hard constraints use MUST/NEVER language | Not met | `.claude/skills/assertion-strategy/SKILL.md:48` — “Don't assert on exact pixel positions, computed CSS values, or class” | The prohibition is clear, but the rubric specifically requires MUST/NEVER wording. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/assertion-strategy/` contains `SKILL.md` and `references/learned-patterns.md`; no `scripts/` folder | The workflow uses existing project commands and does not need a skill-specific script, so the rubric awards the full Scripts-section weight. |
| No internal hostnames, customer data, or personal data | Met | Complete `.claude/skills/assertion-strategy/SKILL.md` and its learned-patterns reference reviewed; e.g. line 48 contains generic assertion guidance | No internal hostname or customer/personal data was found in the complete skill materials. |

### Findings and evidence

#### Frontmatter: 14/15

| Check | Status | Evidence | Score impact |
|---|---|---|---:|
| F6 | warn | `.claude/skills/assertion-strategy/SKILL.md:4` — `user-invocable: true` is recognized as an unknown key by the checker. | -1 |

#### Body sections: 0/20

| Check | Status | Evidence | Score impact |
|---|---|---|---:|
| B1 | fail | Missing `When to use` heading; the body begins with `.claude/skills/assertion-strategy/SKILL.md:10`, “This is the code-level half of checking a step's outcome.” | -4 |
| B2 | fail | Missing `Prerequisites` heading; the body begins at `.claude/skills/assertion-strategy/SKILL.md:10`. | -3 |
| B3 | fail | Missing `Steps` heading; current first guidance heading is `.claude/skills/assertion-strategy/SKILL.md:14`, `## Matcher choice`. | -5 |
| B4 | fail | Missing `Validation` heading; related guidance currently appears under `.claude/skills/assertion-strategy/SKILL.md:46`, `## What not to assert on`. | -4 |
| B5 | fail | Missing `Examples` heading before `.claude/skills/assertion-strategy/SKILL.md:76`, `## Changelog`. | -2 |
| B6 | fail | Missing `Conventions / rules` heading; constraints currently appear under `.claude/skills/assertion-strategy/SKILL.md:46`, `## What not to assert on`. | -2 |

#### Instruction quality: 10/15

| Criterion | Status | Evidence | Score impact |
|---|---|---|---:|
| Q2 | fail | No numbered workflow; `.claude/skills/assertion-strategy/SKILL.md:16` starts a bullet list with `- **Visibility** (`toBeVisible`)`. | -3 |
| Q-M3 | not_met | `.claude/skills/assertion-strategy/SKILL.md:48` uses “Don't assert on...” rather than explicit MUST/NEVER wording. | -2 |

## Remediation proposals

Proposals are not approvals. Projected effects are estimates, not measured scores.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| assertion-strategy-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation. | No safe target-only edit is recommended on current evidence. Preserve the Copilot `user-invocable` field and seek a rubric/checker-owner decision on its treatment; do not remove it unless the SME confirms that changing invocation behavior is acceptable. | Avoid breaking Copilot skill invocation. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| assertion-strategy-B1 | P2 | The skill lacks an explicit use boundary. | Add a dedicated `## When to use` section defining when assertion-strategy applies to writing or reviewing a Page Object verify step and where verification-strategy supplies the expected signal. | The skill's trigger and boundary are explicit, and checker B1 passes. | +4 |
| assertion-strategy-B2 | P3 | Required setup and prerequisite inputs are not grouped under the expected heading. | Add a `## Prerequisites` section stating that the expected outcome must already be verified and that the agent should consult the existing assertion guidance and learned-patterns reference before writing a verify step. | Required inputs and prior guidance are explicit, and checker B2 passes. | +3 |
| assertion-strategy-B3 | P2 | Matcher, soft/hard, and prohibition guidance has no Steps heading. | Organize the existing matcher, soft-versus-hard, and prohibition guidance under a `## Steps` heading without changing its technical advice. | The workflow is clearly grouped under the expected heading, and checker B3 passes. | +5 |
| assertion-strategy-B4 | P2 | Validation guidance has no Validation heading. | Add a `## Validation` section that groups the existing positive-signal, soft-assertion, and redundant-assertion checks without weakening them. | Validation guidance is discoverable under the expected heading, and checker B4 passes. | +4 |
| assertion-strategy-B5 | P3 | There is no discoverable Examples section. | Add an `## Examples` section using verified repository assertion patterns for visibility, text, value, count, and state matchers; keep the examples illustrative of existing guidance. | A discoverable examples section demonstrates the existing matcher guidance, and checker B5 passes. | +2 |
| assertion-strategy-B6 | P3 | Existing constraints are not under the rubric-recognized heading. | Add a `## Conventions / rules` section and organize the existing assertion prohibitions beneath it without weakening their meaning. | Hard constraints are grouped under the expected heading, and checker B6 passes. | +2 |
| assertion-strategy-Q2 | P3 | The workflow is not a numbered sequence. | Present the skill's workflow as a numbered list of steps, retaining the existing matcher selection, soft/hard assertion, and prohibition guidance. | The workflow has a clear numbered sequence, and checker Q2 passes. | +3 |
| assertion-strategy-QM3 | P3 | Hard constraints use “Don't” rather than the rubric's MUST/NEVER wording. | Rewrite the existing hard prohibitions using explicit MUST/NEVER language while preserving their current meaning and scope. | Hard constraints meet the rubric's MUST/NEVER wording criterion without changing which assertions are prohibited. | +2 |

### Proposed snippets

No snippet is authorized or prepared at baseline; any implementation plan must be reviewed and approved first.

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---|---|---|---|
| assertion-strategy-F6 | Undecided | Not provided | N/A |
| assertion-strategy-B1 | Undecided | Not provided | N/A |
| assertion-strategy-B2 | Undecided | Not provided | N/A |
| assertion-strategy-B3 | Undecided | Not provided | N/A |
| assertion-strategy-B4 | Undecided | Not provided | N/A |
| assertion-strategy-B5 | Undecided | Not provided | N/A |
| assertion-strategy-B6 | Undecided | Not provided | N/A |
| assertion-strategy-Q2 | Undecided | Not provided | N/A |
| assertion-strategy-QM3 | Undecided | Not provided | N/A |

Only findings with explicit individual approval may be implemented. A custom solution requires separate explicit approval of its exact text. No target files have been modified.

## Approved implementation

None. No finding has been approved or applied.

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| assertion-strategy-F6 | Undecided | No SME decision recorded. |
| assertion-strategy-B1 | Undecided | No SME decision recorded. |
| assertion-strategy-B2 | Undecided | No SME decision recorded. |
| assertion-strategy-B3 | Undecided | No SME decision recorded. |
| assertion-strategy-B4 | Undecided | No SME decision recorded. |
| assertion-strategy-B5 | Undecided | No SME decision recorded. |
| assertion-strategy-B6 | Undecided | No SME decision recorded. |
| assertion-strategy-Q2 | Undecided | No SME decision recorded. |
| assertion-strategy-QM3 | Undecided | No SME decision recorded. |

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
| 4 | Body sections | 0 | Not run | Not run |
| 5 | Instruction quality | 10 | Not run | Not run |
| 6 | Scripts | 10 | Not run | Not run |
| 7 | Security & safety | 10 | Not run | Not run |
| | **Total** | **74** | **Not run** | **Not run** |
| | **Grade** | **C** | **Not run** | |

### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| assertion-strategy-F6 | warn | Not assessed | No remediation approved. |
| assertion-strategy-B1 | fail | Not assessed | No remediation approved. |
| assertion-strategy-B2 | fail | Not assessed | No remediation approved. |
| assertion-strategy-B3 | fail | Not assessed | No remediation approved. |
| assertion-strategy-B4 | fail | Not assessed | No remediation approved. |
| assertion-strategy-B5 | fail | Not assessed | No remediation approved. |
| assertion-strategy-B6 | fail | Not assessed | No remediation approved. |
| assertion-strategy-Q2 | fail | Not assessed | No remediation approved. |
| assertion-strategy-QM3 | not_met | Not assessed | No remediation approved. |

## Projected scores (not measured results)

P1-only proposal scenario: **74/100** · P1 + P2 proposal scenario: **87/100** · All score-recovering proposals scenario: **99/100**. These projections assume the score-recovering findings are resolved; F6 remains a warning unless policy owners determine a safe metadata treatment. These are not measured reassessment results.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
