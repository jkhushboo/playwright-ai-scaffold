# Skill Assessment and Remediation: `dsl-governance`

| | |
|---|---|
| **Target path** | `.claude/skills/dsl-governance` |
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
| **Command** | `python .claude\skills\assess-skill\scripts\check_skill.py .claude\skills\dsl-governance --json` |
| **Exit code** | 1 |
| **Checks passed** | 19 |
| **Checks failed** | 5 |
| **Checks warned** | 1 |
| **Preserved JSON output** | `skills/dsl-governance/attempts/20261201T190305Z-f7bbdbd8/checker.json` |

## Reassessment

| | |
|---|---:|
| **Revised measured score** | **99/100** |
| **Revised measured grade** | **A** |
| **Checker result** | Exit code 0; 0 failures; 1 warning |

The same checker and rubric were used for reassessment. It reported 24 checks passed, 0 failed, and 1 warning. F6 remains warned because `argument-hint` and `user-invocable` are preserved as directed.

### Post-assessment checker results

| Check | Status | Detail |
|---|---|---|
| S1 | pass | SKILL.md exists |
| S2 | pass | Located under a recognised skills root |
| S3 | pass | Subfolders OK |
| S4 | pass | All supporting files are referenced |
| F1 | pass | Frontmatter found |
| F2 | pass | name = 'dsl-governance' |
| F3 | pass | Name format OK |
| F4 | pass | name matches folder |
| F5 | pass | Description present |
| F6 | warn | Unknown keys: `argument-hint`, `user-invocable` |
| D1 | pass | Description length 212 (needs 50–1024) |
| D2 | pass | Has a 'when to use' clause |
| B1 | pass | 'When to use' section present |
| B2 | pass | 'Prerequisites' section present |
| B3 | pass | 'Steps' section present |
| B4 | pass | 'Validation' section present |
| B5 | pass | 'Examples' section present |
| B6 | pass | 'Conventions / rules' section present |
| Q1 | pass | 97 lines (limit 500) |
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
| 4 | Body sections | 4 | 20 | +16 |
| 5 | Instruction quality | 15 | 15 | 0 |
| 6 | Scripts | 10 | 10 | 0 |
| 7 | Security & safety | 10 | 10 | 0 |
| | **Total** | **83** | **99** | **+16** |
| | **Grade** | **B** | **A** | |

### Findings and evidence

| Check | Status | Evidence | Score impact |
|---|---|---|---:|
| F6 | warn | `.claude/skills/dsl-governance/SKILL.md:4` — `user-invocable: true`; line 5 — `argument-hint: path to the DSL file to validate (defaults to the one just written)`; both metadata keys remain preserved. | -1 |

#### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---|---|---|---|
| dsl-governance-F6 | warn | Unresolved / skipped | Copilot metadata was preserved; warning remains. |
| dsl-governance-B1 | fail | Resolved | `## When to use` added; checker B1 passes. |
| dsl-governance-B2 | fail | Resolved | `## Prerequisites` added; checker B2 passes. |
| dsl-governance-B3 | fail | Resolved | Existing procedure is organized under `## Steps`; checker B3 passes. |
| dsl-governance-B5 | fail | Resolved | `## Examples` added with the existing validation command and source paths; checker B5 passes. |
| dsl-governance-B6 | fail | Resolved | Existing traceability, policy, and pure-JSON guidance is grouped under `### Conventions / rules`; checker B6 passes. |

## Remediation proposals

These are the preserved baseline proposals; reassessment created no new findings.

| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---|---|---|---|---|---:|
| dsl-governance-F6 | P3 | The checker warns on Copilot metadata; removing it could impair invocation or its argument prompt. | No safe target-only edit is recommended on current evidence. Preserve the Copilot `user-invocable` and `argument-hint` metadata and seek a rubric/checker-owner decision on their treatment; do not remove them unless the SME confirms that changing invocation behavior is acceptable. | Avoid breaking Copilot skill invocation or its argument prompt. The F6 warning remains pending policy/checker alignment, so no score improvement is projected. | +0 |
| dsl-governance-B1 | P2 | The body lacks an explicit use boundary. | Add `## When to use` to state that this skill applies when generating, editing, or reviewing a file under `output/dsl/testcases/`, before the DSL is handed to the next agent. | The skill's use boundary is explicit in the body and checker B1 passes. | +4 |
| dsl-governance-B2 | P3 | Required inputs are not grouped under a prerequisite heading. | Add `## Prerequisites` identifying the DSL file under review and the current `governance/dsl-schema.json` and `governance/ai-policy.md` that must be consulted. | Required inputs and governing sources are explicit before the workflow begins, and checker B2 passes. | +3 |
| dsl-governance-B3 | P2 | The numbered procedure lacks the expected Steps heading. | Add `## Steps` and organize the existing schema, traceability, policy, and JSON-validity procedure under it, preserving the current three-step validation order and all rules. | The current validation sequence is grouped under a discoverable Steps heading without changing its order, and checker B3 passes. | +5 |
| dsl-governance-B5 | P3 | The body has no Examples section. | Add `## Examples` with repository-grounded examples using the existing `npm run dsl:validate` command and existing schema/policy paths; do not invent DSL fields or sample behavior. | Examples demonstrate the documented validation workflow using existing project artifacts, and checker B5 passes. | +2 |
| dsl-governance-B6 | P3 | Existing constraints are not grouped under the expected heading. | Add `## Conventions / rules` and group the existing policy, traceability, and pure-JSON prohibitions beneath it without weakening or changing them. | The existing hard rules are discoverable under the expected heading and checker B6 passes. | +2 |

## SME decisions

| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---|---|---|---|
| dsl-governance-F6 | Skip | Not provided | N/A |
| dsl-governance-B1 | Approve | Not provided | N/A |
| dsl-governance-B2 | Approve | Not provided | N/A |
| dsl-governance-B3 | Approve | Not provided | N/A |
| dsl-governance-B5 | Approve | Not provided | N/A |
| dsl-governance-B6 | Approve | Not provided | N/A |

## Approved implementation

| Finding | Approved solution | SME approval recorded | Changed path(s) | Implementation result |
|---|---|---|---|---|
| dsl-governance-B1 | Add `## When to use` with the approved DSL authoring/review triggers. | Individual decision and exact plan-set hash approved. | `.claude/skills/dsl-governance/SKILL.md` | Applied. |
| dsl-governance-B2 | Add prerequisites for the DSL file, schema, and policy. | Individual decision and exact plan-set hash approved. | `.claude/skills/dsl-governance/SKILL.md` | Applied. |
| dsl-governance-B3 | Organize the existing validation workflow under `## Steps`. | Individual decision and exact plan-set hash approved. | `.claude/skills/dsl-governance/SKILL.md` | Applied. |
| dsl-governance-B5 | Add examples using existing commands and repository paths. | Individual decision and exact plan-set hash approved. | `.claude/skills/dsl-governance/SKILL.md` | Applied. |
| dsl-governance-B6 | Group existing policy, traceability, and JSON rules under `Conventions / rules`. | Individual decision and exact plan-set hash approved. | `.claude/skills/dsl-governance/SKILL.md` | Applied. |

### Not implemented

| Finding | Status | Reason left unchanged |
|---|---|---|
| dsl-governance-F6 | Skipped | The SME directed preserving Copilot metadata; no metadata change was authorized. |

## Projected scores (not measured results)

Historical baseline scenarios: P1-only **83/100** · P1 + P2 **92/100** · All score-recovering proposals **99/100**. The revised measured score is **99/100**; the projections are not substituted for the measured result.

## Acceptance

- **SME-supplied benchmark:** Not supplied
- **Acceptance status:** Pending - no benchmark supplied
- **Basis:** No acceptance benchmark was provided. The score and grade do not establish acceptance.
