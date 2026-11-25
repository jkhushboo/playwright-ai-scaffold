# Interim Playwright AI Scaffold Skill Assessment

## Executive summary

Four of the 15 repository skills have been assessed qualitatively:

| Skill | Provisional rubric score | Grade | Main assessment theme |
|---|---:|---|---|
| `manual-to-playwright` | 92/100 | A | Strong conversion workflow; repository-generated-output gate and team-memory integration need clearer ownership |
| `api-testing-strategy` | 82/100 | B | Mature core API assertions and data isolation; partial edge-case coverage gaps |
| `assertion-strategy` | 76/100 | B | Strong matcher rules; incomplete standalone execution structure and DSL capability boundary |
| `continuous-improvement` | 78/100 | B | Substantial implemented lifecycle; API taxonomy and structural coverage are incomplete |

These scores are **provisional rubric scores**, not official certifications. They combine automated structural checks with evidence-based qualitative review.

The strongest overall pattern is that repository-specific agents and framework implementations are generally more complete than the individual skill files. Specialist ownership must therefore be considered before labeling an omitted skill instruction as a defect.

## Assessment objective and scope

Establish an evidence-based interim baseline for the existing skill set, distinguish structural rubric findings from functional repository gaps, and identify evidence that should guide later work. This report does not certify any skill or recommend remediation.

Scope at this interim point:

- Total repository skills: 15
- Skills qualitatively assessed: 4
- Skills not assessed: 11
- Repository modes considered: scaffold mode, repository standalone mode, and plain mode

## Assessment methodology

The available assessments used:

1. Complete reading of each target `SKILL.md`.
2. Reading of supporting references and examples in the target folder.
3. Automated skill-checker output where available.
4. Comparison with repository agents, scripts, fixtures, tests, configuration, governance, and framework implementations.
5. Separation of:
   - genuine functional gaps;
   - repository-workflow alignment gaps;
   - maintainability or duplication concerns;
   - structural/rubric issues;
   - optional improvements.

No live browser/API execution or repository modification was performed as part of this interim report.

## Skills assessed and provisional scores

### `manual-to-playwright`

Provisional score: **92/100 — Grade A**

Confirmed automated checks:

- 2 failures: `S4`, `B1`
- 1 warning: `F6`

Verified functional observations:

- Repository `verify-generated` exists and is a real final gate.
- `spider:match` exists and is required by repository and agent guidance.
- `locator-probe` exists and is used for live and offline validation.
- `config/project.json` and `config/environments/` exist.
- DSL, locator, generation, review, and stabilization responsibilities are split among separate owners.

Remaining repository-aligned concerns include unclear agent-chain selection, omission of final handoff/gate wording in the standalone workflow, missing team-memory reuse instructions, and locator-placeholder guidance that conflicts with repository blocking behavior in scaffold mode.

### `api-testing-strategy`

Provisional score: **82/100 — Grade B**

Confirmed automated checks:

- 5 failures: `B1`, `B2`, `B3`, `B5`, `B6`
- 1 warning: `F6`

Key verified findings:

- Query parameters and custom headers are supported by `ApiClient` but not fully documented in the skill.
- Timeout support exists, while retry, 429, and 5xx guidance is narrow.
- Response headers are exposed but headers/cookies are not covered as a general assertion contract.
- Inline resource cleanup is not failure-safe; fixtures only dispose request contexts.

### `assertion-strategy`

Provisional score: **76/100 — Grade B**

Confirmed automated checks:

- 7 failures: `B1`, `B2`, `B3`, `B4`, `B5`, `B6`, `Q2`
- 1 warning: `F6`

Key verified findings:

- The repository explicitly rejects unawaited assertions through `VER-004`, while the skill does not state the await requirement directly.
- The DSL currently exposes only `assertText`, `assertVisible`, and `assertValue`; native Playwright matchers remain available outside the scaffold DSL.
- Soft assertion guidance is already broadly safe and the missing “independent/non-gating” wording is only an improvement opportunity.
- The skill has no executable assertion example, although repository examples exist elsewhere.

### `continuous-improvement`

Provisional score: **78/100 — Grade B**

Confirmed automated checks:

- 6 failures: `B1`, `B2`, `B3`, `B4`, `B5`, `Q2`
- 1 warning: `F6`

Key verified findings:

- The loop has strong implemented logging, aggregation, approval, publication, efficacy, and pruning components.
- `api-testing-strategy` has no dedicated correction category, but other categories can classify many API corrections and the validator deliberately permits unmatched corrections to be raised rather than force-fitted.
- The correction-trigger paragraph is illustrative rather than evidence of omitted required agents.
- Flaky trend aggregation only increases synchronization and stabilization attention heuristically; curator investigation is the required classification step.

## Key strengths

- Clear repository-specific API assertion order: status, contract, business fields, and side effects.
- Strong anti-pattern guidance for weak assertions, sleeps, force, global timeouts, and hiding failures.
- Explicit separation of verification signals and matcher implementation.
- Generated-test gates, handoff artifacts, static review, and repeat verification are implemented and documented.
- Human approval is mandatory for learned patterns and skill changes.
- Learned patterns and flaky signals are measured rather than published automatically.
- The repository has specialized agents for parsing, locator sourcing, generation, review, stabilization, healing, and curation.

## Verified findings and risks

### Repository workflow risks

1. Manual conversions inside the repository need an explicit and consistent rule for choosing the governed agent chain versus the standalone skill.
2. The manual skill should clearly include the `@generated` and `verify-generated` final gate for generated repository output.
3. Repository Page Object/API client creation should use the Spider memory lookup; the script agent owns this responsibility.
4. Locator placeholders are unsuitable as repository scaffold output unless routed through locator ownership and blocking behavior.
5. API test guidance can improve query/header, timeout/transient, header/cookie, and failure-safe cleanup coverage.
6. Assertion guidance should explicitly explain awaiting assertions and the distinction between the three-action scaffold DSL and native Playwright assertions.

### Structural versus functional risks

- `F6` unknown-key warnings are structural rubric warnings, not proven runtime defects.
- Missing “When to use,” “Prerequisites,” “Steps,” “Validation,” “Examples,” and “Conventions” headings are structural findings unless the missing content is also absent functionally.
- Missing examples in the skill folder may be a usability gap, but are not evidence of incorrect assertion or governance behavior.
- The absence of an API correction category is a possible taxonomy weakness, not proof that existing correction classification is unusable.
- The flawed flaky heuristic is not a final classification mechanism; human curation is explicitly required.

## Structural issues versus functional/workflow gaps

The available assessments show strong functional foundations with weaker skill discoverability:

| Category | Evidence |
|---|---|
| Strong functional alignment | Existing BasePage, fixtures, API matchers, traceability, verification gate, approval process |
| Functional gaps | Await instruction, API edge cases, failure-safe cleanup, final gate visibility, locator placeholder conflict |
| Workflow alignment gaps | Agent-chain boundary, team-memory lookup, repository configuration prerequisites |
| Maintainability concerns | Repeated specialized rules, narrow correction taxonomy, missing direct examples |
| Structural/rubric issues | Missing headings, unrecognized frontmatter keys, missing numbered steps in two skills |

## Assessment limitations

- Eleven of 15 skills remain unassessed.
- No live application execution or live API run was performed.
- No test-suite run was performed solely to validate the assessments.
- Some worked examples show planned or example behavior, not a complete client implementation.
- The four provisional scores are rubric-based estimates and should not be treated as official certifications.
- The no-patterns approved state of several learned-pattern references limits historical evidence.
- The external Playbook reference cited by some skills was not found as a repository file.

## Missing evidence

- Complete checker output for 11 unassessed skills.
- Official review decisions or accepted severities for the 11 unassessed skills.
- Live execution data for API timeout/header/cookie scenarios.
- Actual recurring correction, learning, and handoff records sufficient to confirm some improvement-loop trends.
- An official overall 15-skill scoring table.

## Next steps

At this interim stage, no remediation is recommended or performed. The next evidence activity should be:

1. Continue qualitative assessment of the remaining 11 skills.
2. Preserve any later findings in the same register format.
3. Re-run structural checkers for all 15 skills.
4. Consolidate duplicate or competing findings after all skills are assessed.
5. Only then establish ranked remediation priorities.

