# Playwright AI Scaffold Skills — Management Summary

**Status:** Proposed remediation only; no changes have been implemented.  
**Baseline:** Four skill scores remain provisional and unchanged.

## Team-meeting summary

The assessment reviewed 26 findings across four skills. Six recommendations are prioritized for immediate action because they address repository workflow compliance, locator safety, assertion correctness, or test-data cleanup. The remaining items are either lower-priority improvements, conditional on future evidence, already adequately covered, or structural checker observations that do not justify changes by themselves.

## Six immediate recommendations

| Recommendation | Why it matters | Expected benefit | Other components affected |
|---|---|---|---|
| **1. Add the generated-output verification gate and handoff to the manual conversion workflow (MTP-02).** | Repository-generated tests must pass `verify-generated` and have a current handoff; the skill's current verification list does not make that final requirement clear. | Fewer generated tests reach review or merge without satisfying the repository definition of done. | `governance/ai-policy.md`, `scripts/verifyGenerated.ts`, generated specs and handoff artifacts, `script-generator`. |
| **2. Make unresolved locators block repository-mode completion (MTP-04).** | A `LOCATOR-TODO` placeholder may be acceptable as a disclosed note in plain mode, but repository locator policy requires real, sourced and validated locators. | Prevents guessed or unresolved selectors from being mistaken for runnable repository tests. | `locator-strategist`, DSL validation, locator probe, `dsl-governance`; keep plain-mode behavior separate. |
| **3. Add the same gate and handoff evidence to the quality checklist (MTP-07).** | A checklist should not mark repository-generated work complete when the required gate or handoff is missing. | Makes the completion checklist consistent with policy and the workflow. | Same gate and handoff as MTP-02; coordinate both changes so they use the same terminology and scope. |
| **4. Make API-created test resources clean up after failures (API-04).** | Inline deletion may not run if setup or an assertion fails; disposing the request context does not delete server-side resources. | Reduces leftover data, test contamination, and confusing failures in later runs. | API test examples, resource clients and `api-test-generator`; no fixture disposal change is implied. |
| **5. Explicitly require awaiting web-first assertions (AS-01).** | Unawaited web-first assertions may not complete before a test ends, and repository review rejects this pattern. | Reduces false passes and makes generated assertions follow repository review rules. | `script-generator`, `script-reviewer`, and UI/API assertion examples. |
| **6. Explain DSL verification actions versus native Playwright matchers (AS-02).** | The scaffold DSL exposes a limited set of verification actions, while native Playwright matchers remain available in code. These are different capability layers. | Prevents generators from treating native matchers as DSL actions or mistakenly avoiding supported native assertions. | DSL types, `BasePage`, `script-generator`, `verification-strategy`, `dsl-governance`; documentation clarification only, no framework change proposed. |

## Recommended implementation order

1. **Generated-output definition of done:** align MTP-02 with repository policy, then reflect the same requirement in MTP-07's checklist.
2. **Locator safety:** clarify repository blocking and plain-mode placeholder boundaries in MTP-04.
3. **Assertion correctness:** address AS-01 and AS-02 together with the reviewer and generator owners.
4. **API data hygiene:** address API-04, ensuring cleanup runs after a failure that occurs after resource creation.

This order puts merge-gate and selector safety first, then assertion reliability and test isolation. The changes should remain narrowly scoped to the skill guidance/checklist and relevant API test pattern; no broad framework refactor is recommended.

## Validation and regression testing

- **Generated gate/handoff:** Follow the documented repository workflow for a generated spec; confirm the correct gate command, a current handoff artifact, and no implication that plain-mode work uses this repository gate.
- **Locator behavior:** Review both repository and plain-mode branches; ensure unresolved repository locators remain blocked and are not represented as runnable tests.
- **Assertions:** Confirm examples await web-first assertions and align with the reviewer's unawaited-assertion rule. Check the DSL description against its current action types and `BasePage`, while preserving native Playwright assertions in code.
- **API cleanup:** Intentionally fail a test after successful resource creation and verify teardown still attempts cleanup; also verify no cleanup request is made when creation did not succeed. Cleanup failures must remain visible rather than being swallowed.
- **General regression:** Run the repository's targeted checker/review and type-check or test commands for any executable examples or test changes. Re-run generated verification if a generated spec or its handoff is affected. Since the immediate proposals primarily change guidance, validate the exact workflow text and applicable examples rather than treating a documentation edit as proof of runtime behavior.
- **Scope control:** Do not change the original assessment reports or provisional baseline scores as part of implementation.

## Recommendations that can safely remain unchanged

The consolidated plan recommends no change for these findings because no meaningful functional defect was established, ownership already exists elsewhere, or the issue is structural-only:

- **MTP-06:** Keep concise summaries that point to specialist skills; monitor for actual conflicts rather than removing all overlap.
- **MTP-09, MTP-10, API-05, API-06, AS-05, CI-05:** Do not restructure content or remove metadata solely to improve automated structural-checker results.
- **AS-03:** Existing soft-assertion guidance already limits use to independent checks and ensures failures still fail the test.
- **CI-02:** Existing agents have their own correction routes; the illustrative trigger list does not prove a missing owner.
- **CI-03:** Flaky aggregation is a prioritization heuristic followed by curator investigation, not an automatic final diagnosis.

**API-03 is documentation-only:** response-header or cookie assertions should be added for a scenario only when its contract or acceptance criteria require them; no blanket rule is recommended.

## Decisions and approvals requested from the lead

1. **Approve or defer the six immediate recommendations** and confirm that the next step is implementation planning—not automatic remediation.
2. **Confirm mode boundaries:** repository/scaffold output must follow the generated gate and locator blocking policy; plain-mode guidance may use clearly non-runnable placeholders and should not inherit repository-only gates.
3. **Confirm cross-owner coordination:** the generated gate with the generator/policy owners; locator handling with locator strategist/DSL governance; assertion boundary with generator/reviewer/verification owners.
4. **Approve the API cleanup pattern** for resource-creating tests, including how teardown failures should be surfaced and how cleanup is guarded when creation fails.
5. **Confirm validation expectations** for any later code/example changes, including targeted checks and generated verification where applicable.
6. **Keep the remaining items deferred or unchanged** unless new operational evidence justifies revisiting them. In particular, the API correction-category proposal remains conditional on recurring API corrections that do not fit existing categories.

## Conclusion

The six immediate items are focused safeguards for repository completion, locator integrity, assertions, and test isolation. The rest of the register does not require blanket remediation: several items are optional or evidence-gated, and structural checker findings are not confirmed functional defects. No implementation or change to existing reports or scores is part of this summary.

