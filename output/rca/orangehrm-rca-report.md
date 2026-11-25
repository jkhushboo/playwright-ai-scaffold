# OrangeHRM RCA POC Run

## Run summary

- **Run:** `tests/ui/orangehrm-rca.spec.ts` — `OrangeHRM RCA POC @ui @rca-poc`
- **Run start:** 2026-11-17 11:48:09.747 UTC (from `test-results/results.json`)
- **Result:** 2 failed, 0 passed, 0 flaky, 0 skipped; both failures are tagged `@rca-poc`.
- **Rule-based catalog verdict:** `heal-tests` (2 tests, 2 failures; no `runErrors`). This is the deterministic result of `npm run heal-analyze`, not the final evidence-based RCA.

## TC-9001 — intentionally wrong Dashboard heading assertion

- **Test:** `Test case 1: intentionally wrong Dashboard heading assertion @tc:TC-9001 @rca-poc`
- **Status/time:** failed, retry 0; started `2026-11-17T11:48:09.747Z`; duration 31.096 s.
- **Exact failure:** `expect(locator).toHaveText(expected) failed`; locator `getByRole('heading', { name: 'Dashboard' })`; expected `"Employee Dashboard"`; received `"Dashboard"`; timeout 15000 ms.
- **Rule-based cluster:** `Text differs from the expected result`, classification `product-defect-suspect`, one test.
- **Evidence:** `test-results/results.json`; `test-results/orangehrm-rca-OrangeHRM-RC-2db12-ssertion-tc-TC-9001-rca-poc-orangehrm-rca/error-context.md` records the same expected/actual text and 33 resolutions of the heading as `Dashboard`. The stack ends at `OrangeHrmDashboardPage.verify` / `expectHeading`. `test-results/orangehrm-rca-OrangeHRM-RC-2db12-ssertion-tc-TC-9001-rca-poc-orangehrm-rca/trace.zip` contains `test.trace`, `1-trace.trace`, and `0-trace.trace`; `1-trace.trace` records navigation (`Frame.goto` twice), selector waits/counts, login fills/click, and expectations leading to the heading check. No input arguments or values are reproduced here.
- **Screenshot:** `test-results/orangehrm-rca-OrangeHRM-RC-2db12-ssertion-tc-TC-9001-rca-poc-orangehrm-rca/test-failed-1.png`. The requester reports this screenshot was previously inspected and visibly showed the authenticated Dashboard heading `Dashboard`. I did not independently render the image in this session.
- **Video:** `test-results/orangehrm-rca-OrangeHRM-RC-2db12-ssertion-tc-TC-9001-rca-poc-orangehrm-rca/video.webm` was retained; it was not inspected because no available tool exposed video playback or frames.
- **Evidence-based RCA / owner:** **Test expectation issue (test owner), not a demonstrated application defect.** The scenario deliberately expects the wrong heading; the observed heading is `Dashboard`. This explains why the rule-based catalog's product-defect-suspect label does not represent the RCA conclusion.
- **Recommendation:** Preserve the deliberately failing POC assertion and its flow. For a non-POC acceptance test, establish the approved expected heading from the manual requirement before asserting it; do not change this POC to make it pass.
- **Confidence:** High for the immediate cause and the POC intent (test title, `@rca-poc` tag, assertion, error context, trace, and supplied screenshot observation agree). Assumes the supplied screenshot observation corresponds to this run.

## TC-9002 — intentionally missing employee search locator

- **Test:** `Test case 2: intentionally missing employee search locator @tc:TC-9002 @rca-poc`
- **Status/time:** failed, retry 0; started `2026-11-17T11:48:09.757Z`; duration 29.825 s.
- **Exact failure:** `No selector matched for "OrangeHrmEmployeeList_InputSearchRcaInvalid" (Intentionally invalid employee search locator for the RCA POC) on page "orangehrm-employee-list" within 10000 ms. Tried: getByRole=textbox:name=Employee Search Missing. Re-validate this entry (npm run crawl / npm run extract-html, or the Playwright MCP server).`
- **Rule-based cluster:** `No locator repository candidate matched`, classification `locator`, one test.
- **Evidence:** `test-results/results.json`; `test-results/orangehrm-rca-OrangeHRM-RC-1ddbf--locator-tc-TC-9002-rca-poc-orangehrm-rca/error-context.md` contains the exact error and a page snapshot with `Employee Information`. Its stack identifies `LocatorRepository.resolveWithFallback` and the deliberately missing locator call. `test-results/orangehrm-rca-OrangeHRM-RC-1ddbf--locator-tc-TC-9002-rca-poc-orangehrm-rca/trace.zip` contains `test.trace`, `1-trace.trace`, and `0-trace.trace`; `1-trace.trace` records navigation, selector waits/counts, fills/clicks, and expectations before the lookup failure. No form values or credentials are reproduced.
- **Screenshot:** `test-results/orangehrm-rca-OrangeHRM-RC-1ddbf--locator-tc-TC-9002-rca-poc-orangehrm-rca/test-failed-1.png`. The requester reports this screenshot was previously inspected and showed the loaded Employee Information search form, including distinct Employee Name and Supervisor Name fields sharing a placeholder. The existing production locators scope by label rather than relying on that shared placeholder. I did not independently render the image in this session.
- **Video:** `test-results/orangehrm-rca-OrangeHRM-RC-1ddbf--locator-tc-TC-9002-rca-poc-orangehrm-rca/video.webm` was retained; it was not inspected because no available tool exposed video playback or frames.
- **Evidence-based RCA / owner:** **Intentional test locator issue (test owner), not an application defect.** The Employee Information page loaded; the test then requested a named locator that is intentionally absent. The missing candidate—not page load or the two similarly-placeholdered fields—caused the failure.
- **Recommendation:** Keep the intentionally invalid POC locator unchanged. In a separate non-POC test, resolve the intended field by its accessible label (with a uniqueness check); do not substitute the shared placeholder or broaden the selector.
- **Confidence:** High for the immediate cause (explicit error, stack, page snapshot, trace sequence, and supplied screenshot observation agree). Assumes the supplied screenshot observation corresponds to this run.

## Overall conclusion

**Final verdict:** Both failures are intentional POC test-design failures. The catalog deterministically returned `heal-tests` and labeled TC-9001 `product-defect-suspect`; independent evidence review shows TC-9001's expectation was deliberately wrong and TC-9002's locator was deliberately missing. Neither provides evidence of a product defect, environment failure, or framework failure. No test, locator, assertion, or flow was changed.

Evidence reviewed: `test-results/results.json`, both per-test `error-context.md` files, both trace archives (including their `test.trace`, `1-trace.trace`, and `0-trace.trace` members), and the screenshot observations supplied with the request. Screenshot pixels were not independently rendered in this session. Both videos were retained but not inspected. No credentials or form values are included in this report.
