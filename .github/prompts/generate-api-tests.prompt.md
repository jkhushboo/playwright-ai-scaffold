---
description: Generate or extend Playwright API tests for operations in the OpenAPI contract, then review and run them.
argument-hint: operations env (e.g. "createItem getItem" qa, or "uncovered" for every operation without tests)
---

Cover `${input:operations}` with API tests.

1. Run `npm run api:inventory`. If `${input:operations}` is `uncovered`, take
   every operation the inventory lists as not covered.
2. `#api-test-generator` - write or extend the resource clients and
   `tests/api/` specs for those operations, per the api-testing-strategy
   skill, and run them against environment `${input:env}`.
3. `#script-reviewer` - review the new and changed files.
4. Re-run `npm run api:inventory` and report coverage before and after,
   plus any response that contradicted the contract (a probable defect).
