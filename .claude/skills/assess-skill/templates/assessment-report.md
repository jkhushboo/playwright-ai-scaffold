# Skill Assessment and Remediation: `{{skill_name}}`

| | |
|---|---|
| **Target path** | `{{skill_path}}` |
| **Assessed on** | {{date}} |
| **Checker / rubric** | `check_skill.py` / `references/rubric.md` |
| **Acceptance benchmark** | {{SME-supplied value and scope, or "Not supplied"}} |
| **Benchmark source** | {{SME / approved source, or "Not supplied"}} |
| **Workflow stage** | {{Baseline assessment / Awaiting SME decisions / Approved implementation / Reassessment complete / Acceptance pending}} |

## Baseline assessment

| | |
|---|---:|
| **Baseline score** | **{{baseline_score}}/100** |
| **Baseline grade** | **{{baseline_grade}}** |
| **P1 / P2 / P3 findings** | {{baseline_p1_count}} / {{baseline_p2_count}} / {{baseline_p3_count}} |

### Baseline checker execution

| Detail | Result |
|--------|--------|
| **Command** | `{{baseline_checker_command}}` |
| **Exit code** | {{baseline_checker_exit_code}} |
| **Checks passed** | {{baseline_pass_count}} |
| **Checks failed** | {{baseline_fail_count}} |
| **Checks warned** | {{baseline_warning_count}} |
| **Preserved JSON output** | {{baseline_json_output_reference}} |

### Baseline section scores

| # | Section | Score | Weight | Status |
|---|---------|------:|------:|--------|
| 1 | Structure & naming | {{baseline_s1}} | 10 | {{status}} |
| 2 | Frontmatter | {{baseline_s2}} | 15 | {{status}} |
| 3 | Description quality | {{baseline_s3}} | 20 | {{status}} |
| 4 | Body sections | {{baseline_s4}} | 20 | {{status}} |
| 5 | Instruction quality | {{baseline_s5}} | 15 | {{status}} |
| 6 | Scripts | {{baseline_s6}} | 10 | {{status}} |
| 7 | Security & safety | {{baseline_s7}} | 10 | {{status}} |
| | **Total** | **{{baseline_score}}** | **100** | |

Status: ✅ ≥ 90% of the weight · ⚠️ 60–89% · ❌ < 60%

### Findings and evidence

<!-- Repeat for each rubric section. Include automated and unmet manual criteria. -->
#### {{n}}. {{section_name}} ({{baseline_section_score}}/{{weight}})

| Finding ID / check | Result | Evidence | Score impact |
|--------------------|--------|----------|-------------:|
| {{id_or_manual_criterion}} | {{pass/fail/warn/partial}} | {{exact quote, file and line}} | {{-n or 0}} |

## Remediation proposals

<!-- Include a proposal for every failed or partial finding. Proposals do not authorize edits. -->
| Finding | Priority | Reason | Proposed change | Expected outcome | Projected score effect |
|---------|----------|--------|-----------------|------------------|-----------------------:|
| {{finding_id}} | {{P1/P2/P3}} | {{why this finding matters}} | {{exact file and section to change}} | {{observable improvement expected}} | {{projected +n, if applicable}} |

### Proposed snippets

<!-- Keep proposed snippets separate from applied changes. Repeat per finding when useful. -->
#### {{finding_id}}

```markdown
{{proposed_snippet}}
```

## SME decisions

<!-- Record one explicit SME decision for every proposal. Use only these decisions:
     Approve, Reject, or Custom remediation - awaiting explicit approval. -->
| Finding | Decision | SME rationale / custom solution | Explicit approval of custom solution |
|---------|----------|----------------------------------|-------------------------------------|
| {{finding_id}} | {{Approve / Reject / Custom remediation - awaiting explicit approval / Undecided}} | {{decision rationale or exact override}} | {{Approved / Not approved / N/A}} |

Only findings marked **Approve**, or custom solutions with explicit approval recorded above, may be implemented. Rejected and undecided findings remain unchanged.

## Approved implementation

| Finding | Approved solution | SME approval recorded | Changed path(s) | Implementation result |
|---------|-------------------|-----------------------|-----------------|-----------------------|
| {{finding_id}} | {{exact approved solution}} | {{decision reference}} | {{path(s)}} | {{applied / not applied, with reason}} |

### Not implemented

| Finding | Status | Reason left unchanged |
|---------|--------|-----------------------|
| {{finding_id}} | {{Rejected / Undecided / Custom solution not approved}} | {{reason}} |

## Reassessment

<!-- Complete only after approved changes. Use the same checker and rubric as the baseline. -->
| | |
|---|---:|
| **Revised measured score** | **{{revised_score_or_not_run}}** |
| **Revised measured grade** | **{{revised_grade_or_not_run}}** |
| **Checker result** | {{exit code and failure/warning counts, or not run}} |

### Baseline versus revised section scores

| # | Section | Baseline | Revised | Change |
|---|---------|---------:|--------:|-------:|
| 1 | Structure & naming | {{baseline_s1}} | {{revised_s1}} | {{delta}} |
| 2 | Frontmatter | {{baseline_s2}} | {{revised_s2}} | {{delta}} |
| 3 | Description quality | {{baseline_s3}} | {{revised_s3}} | {{delta}} |
| 4 | Body sections | {{baseline_s4}} | {{revised_s4}} | {{delta}} |
| 5 | Instruction quality | {{baseline_s5}} | {{revised_s5}} | {{delta}} |
| 6 | Scripts | {{baseline_s6}} | {{revised_s6}} | {{delta}} |
| 7 | Security & safety | {{baseline_s7}} | {{revised_s7}} | {{delta}} |
| | **Total** | **{{baseline_score}}** | **{{revised_score}}** | **{{delta}}** |
| | **Grade** | **{{baseline_grade}}** | **{{revised_grade}}** | |

### Finding comparison

| Finding | Baseline status | Revised status | Notes |
|---------|-----------------|----------------|-------|
| {{finding_id}} | {{baseline result}} | {{Resolved / Unresolved / Rejected / Undecided / New}} | {{evidence and explanation}} |

## Projected scores (not measured results)

<!-- Projections are estimates from proposals only; replace nothing in the measured sections with these values. -->
P1-only proposal scenario: **{{projected_p1_score}}/100** · P1 + P2 proposal scenario: **{{projected_p1_p2_score}}/100** · All proposals scenario: **{{projected_all_score}}/100**

## Acceptance

- **SME-supplied benchmark:** {{value, scope and source, or "Not supplied"}}
- **Acceptance status:** {{Pending - no benchmark supplied / Pending - benchmark unclear / Meets supplied benchmark / Does not meet supplied benchmark / Not assessed}}
- **Basis:** {{comparison with the supplied benchmark; do not infer a benchmark from the rubric grade}}

If no clear benchmark was supplied, acceptance remains **Pending**. The rubric score and grade are reported separately and do not establish acceptance.
