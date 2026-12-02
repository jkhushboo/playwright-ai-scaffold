# Skill Assessment and Remediation: `execution-stabilization`

| | |
|---|---|
| **Target path** | `.claude/skills/execution-stabilization` |
| **Assessed on** | 2026-12-01 |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | Not supplied |
| **Benchmark source** | Not supplied |
| **Workflow stage** | Baseline assessment / Awaiting SME decisions |

## Baseline assessment

| | |
|---|---:|
| **Baseline score** | **79/100** |
| **Baseline grade** | **B** |
| **P1 / P2 / P3 findings** | 0 / 3 / 4 |

### Baseline checker execution

| Detail | Result |
|---|---|
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\execution-stabilization --json` |
| **Exit code** | 1 |
| **Checks passed** | 18 |
| **Checks failed** | 6 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/execution-stabilization/attempts/20261201T192051Z-9a600c00/checker.json` |

### Baseline section scores

| # | Section | Score | Weight | Status |
|---|---|---:|---:|---|
| 1 | Structure & naming | 10 | 10 | Pass |
| 2 | Frontmatter | 14 | 15 | Warning deduction |
| 3 | Description quality | 20 | 20 | Pass |
| 4 | Body sections | 0 | 20 | Findings |
| 5 | Instruction quality | 15 | 15 | Pass |
| 6 | Scripts | 10 | 10 | Pass |
| 7 | Security & safety | 10 | 10 | Pass |
| | **Total** | **79** | **100** | |

### Findings and evidence

| Check | Status | Section | Detail / evidence | Score impact |
|---|---|---|---|---:|
| S1 | pass | Structure & naming | SKILL.md exists. | 0 |
| S2 | pass | Structure & naming | Located under a recognised skills root. | 0 |
| S3 | pass | Structure & naming | Subfolders OK. | 0 |
| S4 | pass | Structure & naming | All supporting files are referenced. | 0 |
| F1 | pass | Frontmatter | Frontmatter found. | 0 |
| F2 | pass | Frontmatter | name = `execution-stabilization`. | 0 |
| F3 | pass | Frontmatter | Name format OK. | 0 |
| F4 | pass | Frontmatter | Name matches folder. | 0 |
| F5 | pass | Frontmatter | Description present. | 0 |
| F6 | warn | Frontmatter | Finding `execution-stabilization-F6`; `.claude/skills/execution-stabilization/SKILL.md:4` — `user-invocable: true`, reported as an unknown key. | -1 |
| D1 | pass | Description quality | Description length 235 (needs 50–1024). | 0 |
| D2 | pass | Description quality | Has a 'when to use' clause. | 0 |
| B1 | fail | Body sections | Finding `execution-stabilization-B1`; missing `When to use`; the first body heading is `.claude/skills/execution-stabilization/SKILL.md:9`. | -4 |
| B2 | fail | Body sections | Finding `execution-stabilization-B2`; missing `Prerequisites`; the first body heading is `.claude/skills/execution-stabilization/SKILL.md:9`. | -3 |
| B3 | fail | Body sections | Finding `execution-stabilization-B3`; missing `Steps`; the numbered workflow begins under `.claude/skills/execution-stabilization/SKILL.md:9`. | -5 |
| B4 | fail | Body sections | Finding `execution-stabilization-B4`; missing `Validation`; existing headings are `Reporting` at `.claude/skills/execution-stabilization/SKILL.md:26` and `What "stable" means here` at line 38. | -4 |
| B5 | fail | Body sections | Finding `execution-stabilization-B5`; missing `Examples` before `.claude/skills/execution-stabilization/SKILL.md:45`, `## Changelog`. | -2 |
| B6 | fail | Body sections | Finding `execution-stabilization-B6`; missing `Conventions / rules`; current constraints include `.claude/skills/execution-stabilization/SKILL.md:17,21`. | -2 |
| Q1 | pass | Instruction quality | 47 lines (limit 500). | 0 |
| Q2 | pass | Instruction quality | Numbered steps found. | 0 |
| Q3 | pass | Instruction quality | No vague filler. | 0 |
| X0 | pass | Scripts | No `scripts/` folder; manually judged whether automation is needed. | 0 |
| C1 | pass | Security & safety | No secret-like strings. | 0 |
| C2 | pass | Security & safety | No unguarded destructive commands. | 0 |
| C3 | pass | Security & safety | Does not bypass checks. | 0 |

### Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/execution-stabilization/SKILL.md:7,9` — `# Execution Stabilization`; `## Order of operations for a failing test`. | The skill covers stabilizing failing tests and reporting execution outcomes. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/execution-stabilization/SKILL.md:3` — “decide between fixing, retrying, and quarantining” and “produce the configured execution report.” | The task and tangible report outcome are explicit. |
| Description includes user trigger terms | Met | `.claude/skills/execution-stabilization/SKILL.md:3` — “running or re-running UI or API specs” and “failing or flaky.” | Concrete use triggers are named. |
| Description is specific and non-colliding | Met | `.claude/skills/execution-stabilization/SKILL.md:3,7` — execution stabilization, retry/quarantine decisions, reporting. | This is distinct from failure diagnosis and test authoring. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/execution-stabilization/SKILL.md:11` — “Run it headed via the Playwright MCP server.” | The numbered procedure directly instructs the agent. |
| Real paths, commands, and names are used | Met | `.claude/skills/execution-stabilization/SKILL.md:11,17,28`; `.vscode/mcp.json:3`; `.github/agents/stabilizer.agent.md:2`; `config/project.json:53`. | Playwright MCP, stabilizer agent, and HTML/JSON/JUnit reporting settings were verified. |
| Hard constraints use MUST/NEVER language | Met | `.claude/skills/execution-stabilization/SKILL.md:17,21` — “never a partial diff”; “Only quarantine after repeated, confirmed flakiness.” | Hard limits are explicit and prohibitive. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/execution-stabilization/` contains only `SKILL.md`; no `scripts/` folder. | The workflow uses existing project tooling and needs no skill-specific automation; the rubric awards full Scripts-section weight. |
| No internal hostnames, customer data, or personal data | Met | Complete target skill reviewed; `.claude/skills/execution-stabilization/SKILL.md:34` — report contents are described generically. | No internal hostname or customer/personal data was found in the complete file. |

All manual criteria are met or not applicable; no manual-criterion deductions were applied.

## Remediation proposals

These are proposals only. No target-skill changes have been authorized or made.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| execution-stabilization-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation. | No safe target-only edit is recommended on current evidence. Preserve the Copilot `user-invocable` metadata and seek a rubric/checker-owner decision on its treatment; do not remove it unless the SME confirms that changing skill invocation behavior is acceptable. | Avoid breaking Copilot skill invocation. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| execution-stabilization-B1 | P2 | The body lacks an explicit use-boundary heading. | Add `## When to use` naming the existing triggers: running or rerunning UI/API specs and deciding how to handle failing or flaky tests. | A discoverable body-level trigger boundary is added and checker B1 passes. | +4 |
| execution-stabilization-B2 | P3 | Required evidence and configuration are not grouped under a prerequisite heading. | Add `## Prerequisites` identifying the failing test/run evidence and the repository's `config/project.json` reporting configuration needed to follow the current workflow. | Required input evidence and configuration are explicit before the workflow begins, and checker B2 passes. | +3 |
| execution-stabilization-B3 | P2 | The numbered procedure lacks the expected Steps heading. | Add `## Steps` and organize the existing five numbered stabilization actions under it without changing their order or technical guidance. | The existing operational sequence is grouped under the expected heading, and checker B3 passes. | +5 |
| execution-stabilization-B4 | P2 | Stability and report requirements are not discoverable under a Validation heading. | Add `## Validation` to group the existing stability definition and report-completeness requirements; preserve the current two-consecutive-headed-pass criterion and required report contents. | The existing validation criteria are discoverable under a Validation heading and checker B4 passes. | +4 |
| execution-stabilization-B5 | P3 | The skill has no Examples section. | Add `## Examples` with a repository-grounded walkthrough using the existing `config/project.json` reporting settings and the skill's established fix/re-run/report sequence; do not invent commands or execution behavior. | A discoverable example illustrates the existing configured reporting workflow, and checker B5 passes. | +2 |
| execution-stabilization-B6 | P3 | Existing safety and quarantine constraints are not grouped under the expected heading. | Add `## Conventions / rules` and group the existing no-partial-diff, repeat-confirmation, and quarantine constraints beneath it without weakening them. | Hard constraints are easy to find and checker B6 passes while the existing quarantine safeguards remain intact. | +2 |

### Proposed snippets

No snippet is authorized or prepared at baseline; proposals require the SME's decision and a separately approved exact plan set.

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---|---|---|---|
| execution-stabilization-F6 | Undecided | Not provided | N/A |
| execution-stabilization-B1 | Undecided | Not provided | N/A |
| execution-stabilization-B2 | Undecided | Not provided | N/A |
| execution-stabilization-B3 | Undecided | Not provided | N/A |
| execution-stabilization-B4 | Undecided | Not provided | N/A |
| execution-stabilization-B5 | Undecided | Not provided | N/A |
| execution-stabilization-B6 | Undecided | Not provided | N/A |

Only individually approved findings may be implemented. A custom solution requires separate explicit approval of its exact text.

## Approved implementation

None. No finding has been approved or applied.

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| execution-stabilization-F6 | Undecided | No SME decision recorded. |
| execution-stabilization-B1 | Undecided | No SME decision recorded. |
| execution-stabilization-B2 | Undecided | No SME decision recorded. |
| execution-stabilization-B3 | Undecided | No SME decision recorded. |
| execution-stabilization-B4 | Undecided | No SME decision recorded. |
| execution-stabilization-B5 | Undecided | No SME decision recorded. |
| execution-stabilization-B6 | Undecided | No SME decision recorded. |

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
| 5 | Instruction quality | 15 | Not run | Not run |
| 6 | Scripts | 10 | Not run | Not run |
| 7 | Security & safety | 10 | Not run | Not run |
| | **Total** | **79** | **Not run** | **Not run** |
| | **Grade** | **B** | **Not run** | |

### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| execution-stabilization-F6 | warn | Not assessed | No remediation approved. |
| execution-stabilization-B1 | fail | Not assessed | No remediation approved. |
| execution-stabilization-B2 | fail | Not assessed | No remediation approved. |
| execution-stabilization-B3 | fail | Not assessed | No remediation approved. |
| execution-stabilization-B4 | fail | Not assessed | No remediation approved. |
| execution-stabilization-B5 | fail | Not assessed | No remediation approved. |
| execution-stabilization-B6 | fail | Not assessed | No remediation approved. |

## Projected scores (not measured results)

P1-only proposal scenario: **79/100** · P1 + P2 proposal scenario: **92/100** · All score-recovering proposals scenario: **99/100**. These projections assume the score-recovering findings are resolved; F6 remains a warning unless policy owners determine a safe metadata treatment. They are not measured results.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
