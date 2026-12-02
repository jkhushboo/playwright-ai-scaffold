# Skill Assessment and Remediation: `dsl-governance`

| | |
|---|---|
| **Target path** | `.claude/skills/dsl-governance` |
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
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\dsl-governance --json` |
| **Exit code** | 1 |
| **Checks passed** | 19 |
| **Checks failed** | 5 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/dsl-governance/attempts/20261201T190305Z-f7bbdbd8/checker.json` |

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

### Findings and evidence

| Check | Status | Section | Detail / evidence | Score impact |
|---|---|---|---|---:|
| S1 | pass | Structure & naming | SKILL.md exists. | 0 |
| S2 | pass | Structure & naming | Located under a recognised skills root. | 0 |
| S3 | pass | Structure & naming | Subfolders OK. | 0 |
| S4 | pass | Structure & naming | All supporting files are referenced. | 0 |
| F1 | pass | Frontmatter | Frontmatter found. | 0 |
| F2 | pass | Frontmatter | name = `dsl-governance`. | 0 |
| F3 | pass | Frontmatter | Name format OK. | 0 |
| F4 | pass | Frontmatter | Name matches folder. | 0 |
| F5 | pass | Frontmatter | Description present. | 0 |
| F6 | warn | Frontmatter | Finding `dsl-governance-F6`; `.claude/skills/dsl-governance/SKILL.md:4` `user-invocable: true`; `.claude/skills/dsl-governance/SKILL.md:5` `argument-hint: path to the DSL file to validate (defaults to the one just written)`. | -1 |
| D1 | pass | Description quality | Description length 212 (needs 50–1024). | 0 |
| D2 | pass | Description quality | Has a "when to use" clause. | 0 |
| B1 | fail | Body sections | Finding `dsl-governance-B1`; missing `When to use` heading; `.claude/skills/dsl-governance/SKILL.md:10` states the governed output requirement. | -4 |
| B2 | fail | Body sections | Finding `dsl-governance-B2`; missing `Prerequisites` heading; `.claude/skills/dsl-governance/SKILL.md:15` begins the schema procedure without a prerequisite section. | -3 |
| B3 | fail | Body sections | Finding `dsl-governance-B3`; missing `Steps` heading; `.claude/skills/dsl-governance/SKILL.md:15` is a topic heading, though the procedure itself is numbered. | -5 |
| B4 | pass | Body sections | `Validation` section present. | 0 |
| B5 | fail | Body sections | Finding `dsl-governance-B5`; missing `Examples` heading before `.claude/skills/dsl-governance/SKILL.md:68`, `## Changelog`. | -2 |
| B6 | fail | Body sections | Finding `dsl-governance-B6`; missing `Conventions / rules` heading; existing prohibitions include `.claude/skills/dsl-governance/SKILL.md:25` and `:56`. | -2 |
| Q1 | pass | Instruction quality | 71 lines (limit 500). | 0 |
| Q2 | pass | Instruction quality | Numbered steps found. | 0 |
| Q3 | pass | Instruction quality | No vague filler. | 0 |
| X0 | pass | Scripts | No `scripts/` folder; manually judged whether automation is needed. | 0 |
| C1 | pass | Security & safety | No secret-like strings. | 0 |
| C2 | pass | Security & safety | No unguarded destructive commands. | 0 |
| C3 | pass | Security & safety | Does not bypass checks. | 0 |

### Manual criteria

| Criterion | Result | Exact evidence | Assessment |
|---|---|---|---|
| One skill does one job | Met | `.claude/skills/dsl-governance/SKILL.md:8,10` — `# DSL Governance`; both named agents must leave DSL files schema-valid and policy-compliant. | The skill governs DSL conformance before handoff. |
| Description states what the skill does and a concrete outcome | Met | `.claude/skills/dsl-governance/SKILL.md:3` — “validate a DSL test-case file against governance/dsl-schema.json and governance/ai-policy.md.” | The task and compliant output are explicit. |
| Description includes user trigger terms | Met | `.claude/skills/dsl-governance/SKILL.md:3` — “Use when generating, editing, or reviewing any file under output/dsl/testcases/.” | Concrete user actions and target path are named. |
| Description is specific and non-colliding | Met | `.claude/skills/dsl-governance/SKILL.md:3` — validation against the DSL schema and AI policy. | This is conformance guidance rather than test-step parsing or locator sourcing. |
| Instructions are imperative and agent-directed | Met | `.claude/skills/dsl-governance/SKILL.md:17` — “Read governance/dsl-schema.json in full before writing or editing a DSL file.” | The numbered procedure directly instructs the agent. |
| Real paths, commands, and names are used | Met | `.claude/skills/dsl-governance/SKILL.md:17,30,42`; `package.json:22` | The schema, policy, validator command, and package script were verified. |
| Hard constraints use MUST/NEVER language | Met | `.claude/skills/dsl-governance/SKILL.md:25,56` — “never pass a known-invalid DSL file”; “Never embed comments...” | Hard prohibitions use explicit never wording. |
| Script arguments, errors, and repeatability | Not applicable | `.claude/skills/dsl-governance/` contains only `SKILL.md`; no `scripts/` folder. | It uses the existing project validator and needs no skill-specific automation, so the rubric awards full Scripts-section weight. |
| No internal hostnames, customer data, or personal data | Met | Complete target skill, `governance/dsl-schema.json`, and `governance/ai-policy.md` reviewed; e.g. `.claude/skills/dsl-governance/SKILL.md:56`. | No internal hostname or customer/personal data was found in the reviewed materials. |

## Remediation proposals

These are proposals only. No target-skill changes have been authorized or made.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| dsl-governance-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation or its argument prompt. | No safe target-only edit is recommended on current evidence. Preserve the Copilot `user-invocable` and `argument-hint` metadata and seek a rubric/checker-owner decision on their treatment; do not remove them unless the SME confirms that changing invocation behavior is acceptable. | Avoid breaking Copilot skill invocation or its argument prompt. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| dsl-governance-B1 | P2 | The body lacks an explicit use boundary. | Add `## When to use` to state that this skill applies when generating, editing, or reviewing a file under `output/dsl/testcases/`, before the DSL is handed to the next agent. | The skill's use boundary is explicit in the body and checker B1 passes. | +4 |
| dsl-governance-B2 | P3 | Required inputs are not grouped under a prerequisite heading. | Add `## Prerequisites` identifying the DSL file under review and the current `governance/dsl-schema.json` and `governance/ai-policy.md` that must be consulted. | Required inputs and governing sources are explicit before the workflow begins, and checker B2 passes. | +3 |
| dsl-governance-B3 | P2 | The numbered procedure lacks the expected Steps heading. | Add `## Steps` and organize the existing schema, traceability, policy, and JSON-validity procedure under it, preserving the current three-step validation order and all rules. | The current validation sequence is grouped under a discoverable Steps heading without changing its order, and checker B3 passes. | +5 |
| dsl-governance-B5 | P3 | The body has no Examples section. | Add `## Examples` with repository-grounded examples using the existing `npm run dsl:validate` command and existing schema/policy paths; do not invent DSL fields or sample behavior. | Examples demonstrate the documented validation workflow using existing project artifacts, and checker B5 passes. | +2 |
| dsl-governance-B6 | P3 | Existing constraints are not grouped under the expected heading. | Add `## Conventions / rules` and group the existing policy, traceability, and pure-JSON prohibitions beneath it without weakening or changing them. | The existing hard rules are discoverable under the expected heading and checker B6 passes. | +2 |

### Proposed snippets

No snippet is authorized or prepared at baseline; proposals require the SME's decision and a separately approved exact plan set.

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---|---|---|---|
| dsl-governance-F6 | Undecided | Not provided | N/A |
| dsl-governance-B1 | Undecided | Not provided | N/A |
| dsl-governance-B2 | Undecided | Not provided | N/A |
| dsl-governance-B3 | Undecided | Not provided | N/A |
| dsl-governance-B5 | Undecided | Not provided | N/A |
| dsl-governance-B6 | Undecided | Not provided | N/A |

Only individually approved findings may be implemented. A custom solution requires separate explicit approval of its exact text.

## Approved implementation

None. No finding has been approved or applied.

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| dsl-governance-F6 | Undecided | No SME decision recorded. |
| dsl-governance-B1 | Undecided | No SME decision recorded. |
| dsl-governance-B2 | Undecided | No SME decision recorded. |
| dsl-governance-B3 | Undecided | No SME decision recorded. |
| dsl-governance-B5 | Undecided | No SME decision recorded. |
| dsl-governance-B6 | Undecided | No SME decision recorded. |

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
| dsl-governance-F6 | warn | Not assessed | No remediation approved. |
| dsl-governance-B1 | fail | Not assessed | No remediation approved. |
| dsl-governance-B2 | fail | Not assessed | No remediation approved. |
| dsl-governance-B3 | fail | Not assessed | No remediation approved. |
| dsl-governance-B5 | fail | Not assessed | No remediation approved. |
| dsl-governance-B6 | fail | Not assessed | No remediation approved. |

## Projected scores (not measured results)

P1-only proposal scenario: **83/100** · P1 + P2 proposal scenario: **92/100** · All score-recovering proposals scenario: **99/100**. These projections assume the score-recovering findings are resolved; F6 remains a warning unless policy owners determine a safe metadata treatment. They are not measured results.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
