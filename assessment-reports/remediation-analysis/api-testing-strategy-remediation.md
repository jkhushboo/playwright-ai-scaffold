# API-Testing-Strategy Remediation Analysis

**Scope:** Findings API-01–API-06 from the interim findings register.  
**Baseline score:** 82/100, Grade B (provisional; unchanged).  
**Status:** Analysis only. No remediation has been implemented.

## API-01 — Query parameters and custom request headers are not fully explained

- **Severity / classification:** Medium; genuine functional-coverage gap.
- **Applicability:** API repository scenarios using filters, pagination, or custom headers.
- **Current issue and evidence:** The skill covers path parameters and a client with default headers, but does not explain per-request query parameters or headers ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:25), [SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:53)). `ApiClient` supports both `params` and `headers` ([ApiClient.ts](../../src/api/ApiClient.ts:18), [ApiClient.ts](../../src/api/ApiClient.ts:90)).
- **Impact:** A generated list/filter test may omit a documented query input or apply an operation-specific header inconsistently.
- **Recommended remediation / how:** **Fix later.** Add a compact resource-client example showing contract-defined query values passed through `params` and operation-specific headers passed through `headers`/`withHeaders`. Keep authentication and secrets in the existing auth/config path.
- **Affected components / cross-skill impact:** `ApiClient`, resource clients, `api-test-generator`. **Possible** impact; use the existing request option shape and avoid changing auth ownership.
- **Validation:** Type-check the example against `RequestOptions`; verify documented filters/headers are exercised without hardcoded secrets or URL construction in specs.
- **Priority / recommendation:** Medium; **Fix later**.

## API-02 — Timeout and documented transient-response behavior are incomplete

- **Severity / classification:** Medium; narrow genuine functional gap.
- **Applicability:** API operations whose contract or environment specifies a timeout or transient response behavior.
- **Current issue and evidence:** The skill rejects test-level retries but does not explain the client timeout option or how to handle documented 429/5xx responses ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:38), [SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:92)). The client exposes a per-request timeout ([ApiClient.ts](../../src/api/ApiClient.ts:22), [ApiClient.ts](../../src/api/ApiClient.ts:97)).
- **Impact:** Tests may miss a documented timeout behavior or incorrectly introduce retry logic to mask failures.
- **Recommended remediation / how:** **Fix later.** Explain that operation-specific timeout values may be supplied when justified, and assert documented transient/error responses as contract cases. Retain the prohibition on retrying a failed test request; do not invent a generic retry policy.
- **Affected components / cross-skill impact:** `ApiClient`, API clients, synchronization guidance, `api-test-generator`. **Possible** impact; preserve the existing no-retry rule.
- **Validation:** Review any added cases against the OpenAPI contract and verify no retry loop or broadened timeout is introduced without a documented need.
- **Priority / recommendation:** Medium; **Fix later**.

## API-03 — Response-header and cookie validation is not described as an assertion path

- **Severity / classification:** Low; optional coverage improvement.
- **Applicability:** Only API scenarios whose documented behavior depends on response headers or cookies.
- **Current issue and evidence:** The skill's assertion sequence focuses on status, body contract, business fields, and side effects ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:38)). `ApiResult` exposes response headers ([ApiClient.ts](../../src/api/ApiClient.ts:34)).
- **Impact:** A header-dependent behavior could be overlooked in a scenario that requires it; most API operations do not need a separate header/cookie assertion.
- **Recommended remediation / how:** **Document only.** Retain the current general assertion order. In future scenario-specific guidance, assert headers/cookies only where the contract or acceptance criteria make them observable requirements; no generic mandatory assertion is warranted.
- **Affected components / cross-skill impact:** API clients and contract tests. **None** unless a scenario explicitly requires it.
- **Validation:** For applicable operations, compare required response headers/cookies with the OpenAPI/acceptance contract; otherwise no action.
- **Priority / recommendation:** Low; **Document only**.

## API-04 — Inline cleanup may not run after setup or assertion failure

- **Severity / classification:** Medium; genuine functional reliability gap.
- **Applicability:** Mutable API tests that create server-side resources.
- **Current issue and evidence:** The skill allows deleting data at the end of each test and mentions `test.afterEach` for shared setup ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:63)). The example performs create/read/delete inline ([items.api.spec.ts](../../tests/api/items.api.spec.ts:14), [items.api.spec.ts](../../tests/api/items.api.spec.ts:32)); the fixture disposes its Playwright request context but does not delete server resources ([index.ts](../../src/fixtures/index.ts:70)).
- **Impact:** If an assertion or intermediate operation fails before inline deletion, server-side test data can remain and contaminate later runs.
- **Recommended remediation / how:** **Fix now.** For tests that create persistent resources, register cleanup in `test.afterEach` or use `try/finally` after capturing the created identifier. Make cleanup conditional on successful creation and surface cleanup failures; do not swallow them.
- **Affected components / cross-skill impact:** API test example, resource clients, `api-test-generator`; no request-context fixture change is implied. **Possible** impact on test structure and teardown.
- **Validation:** Force a test failure after successful creation and verify teardown still attempts deletion; verify tests that fail before creation do not make an invalid cleanup request.
- **Priority / recommendation:** High; **Fix now**.

## API-05 — Missing rubric body headings

- **Severity / classification:** Low; structural/rubric issue.
- **Applicability:** All modes.
- **Current issue and evidence:** The skill is organized as numbered contract/client/assertion/case/data sections but lacks several rubric-named headings; the checker reported `B1`, `B2`, `B3`, `B5`, and `B6` as failures. The content is present in those existing sections ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:3)).
- **Impact:** Structural score and navigation only; no independent functional defect is established by the checker result.
- **Recommended remediation / how:** **No change required.** Do not restructure correct, findable workflow content solely to improve the rubric score.
- **Affected components / cross-skill impact:** None. **None**.
- **Validation:** No functional validation required; if the skill is materially reorganized later, reassess discoverability.
- **Priority / recommendation:** Low; **No change required**.

## API-06 — Frontmatter key warning

- **Severity / classification:** Low; structural/rubric warning.
- **Applicability:** All modes.
- **Current issue and evidence:** `argument-hint` and `user-invocable` are present in frontmatter ([SKILL.md](../../.claude/skills/api-testing-strategy/SKILL.md:4)); the checker warned that these keys are unknown to its schema.
- **Impact:** No runtime conflict was verified; removing the metadata could reduce usability without fixing an observed behavior.
- **Recommended remediation / how:** **No change required.** Keep unless the supported platform metadata contract changes.
- **Affected components / cross-skill impact:** Skill metadata/checker only. **None** currently.
- **Validation:** Revisit only if platform documentation or runtime behavior establishes incompatibility.
- **Priority / recommendation:** Low; **No change required**.
