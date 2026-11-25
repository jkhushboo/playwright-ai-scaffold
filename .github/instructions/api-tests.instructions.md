---
applyTo: "tests/api/**/*.ts,src/api/**/*.ts"
---

# API test rules

- `import { test, expect } from "../../src/fixtures";` - use the `api`, `contract`, `testData` and resource-client fixtures.
- Resource clients live in `src/api/clients/<Resource>Api.ts`, one method per OpenAPI operationId, relative paths only.
- Each test asserts, in order: `await expect(res).toHaveStatus(n)`, `expect(res).toMatchContract(contract, "<operationId>")`,
  the business fields, and the side effect (read-back).
- Cover negative cases (400 validation, 401 no auth via `api.anonymous()`, 404 unknown id); clean up created data.
- Tags: `@api`, a suite tag, one `@op:<operationId>` per operation exercised. Rules: api-testing-strategy skill.
