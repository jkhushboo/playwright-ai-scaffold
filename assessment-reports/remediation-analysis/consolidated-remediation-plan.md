# Consolidated Remediation Plan

**Scope:** All 26 findings (MTP-01–10, API-01–06, AS-01–05, CI-01–05) in the existing interim findings register.  
**Baseline scores preserved:** manual-to-playwright 92/A; api-testing-strategy 82/B; assertion-strategy 76/B; continuous-improvement 78/B. All remain provisional.  
**Status:** Planning only. No skill, agent, script, test, fixture, configuration, or existing assessment report was changed.

## Recommended disposition summary

| Disposition | Count | Findings |
|---|---:|---|
| Fix now | 6 | MTP-02, MTP-04, MTP-07, API-04, AS-01, AS-02 |
| Fix later | 9 | MTP-01, MTP-03, MTP-05, MTP-08, API-01, API-02, AS-04, CI-01, CI-04 |
| Document only | 1 | API-03 |
| No change required | 10 | MTP-06, MTP-09, MTP-10, API-05, API-06, AS-03, AS-05, CI-02, CI-03, CI-05 |

“Fix now” prioritizes concrete repository behavior and reliable test lifecycle, not score improvement. “Fix later” includes optional or evidence-conditioned work. Structural-only findings are not treated as functional defects.

## Consolidated register

| ID | Priority | Proposed action | Cross-skill impact | Dependency / suggested order |
|---|---|---|---|---|
| MTP-01 | Medium | Clarify when the specialist chain is the default versus single-pass conversion. | Possible: parser, locator strategist, generator, reviewer, stabilizer. | Later; agree mode boundary with `AGENTS.md`. |
| MTP-02 | High | Add the repository `verify-generated` gate and committed handoff to the generated-output verification flow. | Confirmed: governance policy, verification script, handoff artifact. | Immediate; coordinate with MTP-07. |
| MTP-03 | Medium | Add a short repository-only pointer to Spider reuse for new reusable methods/helpers. | Possible: `AGENTS.md`, script generator, Spider catalogue. | Later; link to central rule rather than duplicating it. |
| MTP-04 | High | Block unresolved locators in repository mode; route them to locator strategist; keep any plain-mode placeholder explicitly non-runnable. | Confirmed: locator strategist, DSL validation, locator probe. | Immediate; preserve locator-owner behavior. |
| MTP-05 | Medium | Explicitly read project and selected environment config in repository mode. | Possible: framework-scaffolding and generator conventions. | Later; coordinate with config owner. |
| MTP-06 | Low | Retain concise summaries and specialist references; no change. | None required. | Leave unchanged. |
| MTP-07 | Medium | Add gate/handoff evidence to the repository-mode quality checklist. | Confirmed shared gate with MTP-02. | Immediate after/with MTP-02. |
| MTP-08 | Low | Link the spec template for plain-mode users if it remains supported. | None expected. | Later; verify asset remains current. |
| MTP-09 | Low | No heading change solely for rubric. | None. | Leave unchanged. |
| MTP-10 | Low | Retain metadata absent demonstrated runtime incompatibility. | None currently. | Leave unchanged. |
| API-01 | Medium | Show client `params` and per-request header usage with a minimal example. | Possible: API client and generator patterns. | Later; match `RequestOptions` exactly. |
| API-02 | Medium | Explain justified per-request timeouts and contract-specific transient responses; retain no-retry rule. | Possible: client timeout and synchronization guidance. | Later; only after contract-specific examples are selected. |
| API-03 | Low | Document scenario-specific header/cookie assertions only when required by contract/criteria. | None for general API tests. | Document only; no blanket assertion. |
| API-04 | High | Make server-resource cleanup resilient to failures using `afterEach` or `finally`. | Possible: API generator and test structure; no fixture change implied. | Immediate; validate teardown on forced failure. |
| API-05 | Low | Do not restructure solely for rubric headings. | None. | Leave unchanged. |
| API-06 | Low | Keep frontmatter unless platform metadata contract establishes incompatibility. | None currently. | Leave unchanged. |
| AS-01 | High | State that web-first assertions must be awaited and show the canonical form. | Confirmed reviewer rule and generator usage. | Immediate; validate examples against `VER-004`. |
| AS-02 | High | Explicitly distinguish three DSL verification actions from native Playwright matcher use. | Confirmed: DSL types, `BasePage`, generator, verification skill. | Immediate; documentation-only boundary clarification. |
| AS-03 | Low | Preserve existing soft-assertion limits; no added restriction needed now. | None required. | Leave unchanged; reconsider only with correction evidence. |
| AS-04 | Low | Add one verified runnable example or direct link to an existing one if useful. | Possible duplication if code is copied. | Later; prefer a maintained example link. |
| AS-05 | Low | Do not add artificial steps/headings solely to satisfy the checker. | None. | Leave unchanged. |
| CI-01 | Low, conditional | Add API taxonomy category only if repeated real API corrections do not fit existing areas. | Confirmed: taxonomy, logger, analyzer, routing, tests and reports. | Later; first gather unmatched correction evidence; coordinate all consumers. |
| CI-02 | Low | Retain the existing trigger list; agent-specific routes already cover their responsibilities. | None required. | Leave unchanged. |
| CI-03 | Low | Retain heuristic and curator investigation; do not treat aggregation as final diagnosis. | None required. | Leave unchanged; assess only against confirmed root causes. |
| CI-04 | Low | Add a concise end-to-end example only if user/onboarding evidence shows confusion. | Possible: learning scripts, fixer/curator ownership. | Later; link to command/agent owners and preserve human approval. |
| CI-05 | Low | Do not restructure solely to satisfy rubric headings. | None. | Leave unchanged. |

## Suggested implementation order

1. **Repository generated-output correctness:** MTP-02, then MTP-07. Define the scope of the `verify-generated` gate and handoff once, then reflect it in the checklist.
2. **Locator safety:** MTP-04. Preserve repository blocking behavior and state the separate plain-mode boundary.
3. **Assertion correctness:** AS-01 and AS-02. Coordinate with `script-reviewer`, generator, `BasePage`, DSL types, and verification guidance; no framework change is implied.
4. **API data hygiene:** API-04. Make resource teardown failure-safe and validate teardown behavior.
5. **Repository workflow clarity:** MTP-01, MTP-03, and MTP-05. Prefer references to central owners over duplicated procedures.
6. **Targeted usability/coverage:** MTP-08, API-01, API-02, AS-04, CI-04. Proceed when examples or observed use cases justify the added detail.
7. **Evidence-gated taxonomy decision:** CI-01 only after reviewing real unmatched API corrections; if adopted, update all taxonomy consumers and tests together.
8. **No action for structural-only/adequately-owned items:** retain the unchanged findings and rationale recorded above.

## Cross-skill dependencies requiring attention

- **Generated gate:** MTP-02 and MTP-07 describe one repository requirement at two points (workflow and checklist). Keep them consistent with `governance/ai-policy.md`, `verifyGenerated.ts`, and the generator's handoff.
- **Locator blocking:** MTP-04 must not conflict with `locator-strategist` or DSL validation. The plain-mode allowance must be isolated from repository/scaffold mode.
- **Assertion capabilities:** AS-01 and AS-02 should align with the script review rule, generator instructions, DSL action types, and `BasePage.verify()` while preserving direct native Playwright usage.
- **API cleanup:** API-04 concerns server-side resources; disposing the request context is not equivalent to deleting those resources. Do not change fixture disposal semantics as a substitute.
- **Correction taxonomy:** CI-01 is cross-cutting. An API category, if eventually justified, must be added to the single source of truth and remain aligned with the logger, analyzer, routing instructions, reports, and tests.
- **Central instructions versus skill duplication:** MTP-03/MTP-05 and CI-02 should rely on repository owner instructions where those already define behavior. Avoid creating competing copies.

## Findings to remain unchanged

The following should not be modified absent new evidence:

- **MTP-06:** Existing overlap is intentional summary plus links to specialist owners; no conflict was verified.
- **MTP-09, MTP-10, API-05, API-06, AS-05, CI-05:** Structural checker findings only; no proven runtime/functional defect. Do not change content merely to improve structural score.
- **AS-03:** Soft assertions already require independent checks and preserve test failure; no meaningful gap established.
- **CI-02:** Trigger paragraph does not establish a missing correction route; specialist agents own their respective paths.
- **CI-03:** Flaky attribution is a ranking heuristic followed by human investigation, not automatic classification.
- **API-06 and MTP-10:** Unknown checker metadata warnings do not establish platform incompatibility.

API-03 is **documentation-only**, not a blanket remediation: response headers/cookies should be asserted only when the operation's contract or acceptance requirement depends on them.

## Review totals and status

- **Total findings reviewed:** 26.
- **Recommended immediate remediation:** 6.
- **Recommended later/conditional improvement:** 9.
- **Document only:** 1.
- **No change required:** 10.
- **Implementation performed:** None.
- **Existing reports and provisional baseline scores:** Preserved unchanged.

