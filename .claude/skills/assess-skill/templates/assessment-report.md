# Skill Assessment: `{{skill_name}}`

| | |
|---|---|
| **Path** | `{{skill_path}}` |
| **Assessed on** | {{date}} |
| **Overall score** | **{{score}}/100** |
| **Grade** | **{{grade}}** |
| **P1 / P2 / P3 issues** | {{p1_count}} / {{p2_count}} / {{p3_count}} |

## Section scores

| # | Section | Score | Weight | Status |
|---|---------|------:|------:|--------|
| 1 | Structure & naming | {{s1}} | 10 | {{✅/⚠️/❌}} |
| 2 | Frontmatter | {{s2}} | 15 | |
| 3 | Description quality | {{s3}} | 20 | |
| 4 | Body sections | {{s4}} | 20 | |
| 5 | Instruction quality | {{s5}} | 15 | |
| 6 | Scripts | {{s6}} | 10 | |
| 7 | Security & safety | {{s7}} | 10 | |
| | **Total** | **{{score}}** | **100** | |

Status: ✅ ≥ 90% of the weight · ⚠️ 60–89% · ❌ < 60%

## Findings by section

<!-- Repeat this block for each of the 7 sections -->
### {{n}}. {{section_name}} ({{section_score}}/{{weight}})

| Check | Result | Evidence |
|-------|--------|----------|
| {{id or manual criterion}} | ✅ / ⚠️ / ❌ | {{quote, line number or script detail}} |

## Remediation plan

<!-- Order: all P1 first, then P2, then P3 -->
| # | Priority | Section | Issue | Fix | Points recovered |
|---|----------|---------|-------|-----|-----------------:|
| 1 | P1 | {{section}} | {{issue}} | {{exact change, file:line}} | {{+n}} |

### Suggested snippets
<!-- Corrected frontmatter, rewritten description, missing sections, and so on -->
```markdown
{{snippet}}
```

## Projected score after fixes
P1 only: **{{x}}/100** · P1 + P2: **{{y}}/100** · All fixes: **{{z}}/100**
