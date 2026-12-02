---
name: api-testing-strategy
description: How to design and write Playwright API tests in this repo - resource clients, status + contract + field assertions, negative and auth cases, data setup and cleanup, tagging by operationId. Use whenever writing, generating, reviewing or fixing anything under tests/api/ or src/api/, or API steps in a UI test.
argument-hint: operationId(s) or a resource name (e.g. createItem, items)
user-invocable: true
---

# API Testing Strategy

API tests use Playwright's request context - no browser - through the
framework in `src/api/` and the fixtures in `src/fixtures/index.ts`. The
contract is the OpenAPI document named in `config/project.json` →
`api.openApiSpec`. Copy the shape of `tests/api/items.api.spec.ts`.

## When to use
Use this skill when writing, generating, reviewing, or fixing API tests under
`tests/api/` or `src/api/`, or when adding API steps to a UI test. Use the OpenAPI
contract as the source of truth; report observed contract conflicts instead
of encoding undocumented behavior.

## Prerequisites
- In `config/project.json`, enable `api` and configure `api.openApiSpec` and `api.auth.strategy`.
- Select the environment with `TEST_ENV`; configure `config/environments/<env>.json` with `apiBaseUrl` or `baseUrl`. Keep authentication tokens in `.env` or CI secrets using the configured `api.auth.tokenEnv` (default `API_TOKEN`).
- Import `test` and `expect` from `src/fixtures/index.ts`; use the registered `api`, `contract`, `testData`, and resource-client fixtures. Shared and environment-specific test data lives in `test-data/*.json`.

## Steps

### 1. Start from the contract, not from guesses

1. Run `npm run api:inventory` to list every operation in the spec and which
   ones already have tests (`@op:<operationId>` tags).
2. For each operation you cover, read its request schema, documented
   responses and security from the spec. Don't invent fields, status codes
   or error shapes the spec doesn't document; if behaviour you observe
   differs from the spec, that is a finding to report, not something to
   encode in the test.

### 2. One resource client per resource

- `src/api/clients/<Resource>Api.ts`, one method per operationId, named
  after it (`createItem`, `getItem`), returning `ApiResult<T>` with typed
  bodies. Add a fixture for it in `src/fixtures/index.ts`.
- Paths are relative to `apiBaseUrl`; path params go through
  `encodeURIComponent`. Never build URLs in specs.
- Auth is resolved once per worker by `src/api/auth.ts` from
  `api.auth.strategy`; for a different identity use
  `api.withHeaders({...})`, for no identity `api.anonymous()`.

### 3. What every API test asserts

In this order, every time:

1. **Status** - `await expect(res).toHaveStatus(201)` (prints method, path
   and body on failure; don't use `expect(res.status).toBe(...)`).
2. **Contract** - `expect(res).toMatchContract(contract, "<operationId>")`
   for every documented response, including errors.
3. **Business fields** - the values that prove the behaviour:
   `toMatchObject` for the fields you sent, exact equality for a read-back
   after a write. Don't assert on generated values (ids, timestamps) beyond
   their format, which the contract already checks.
4. **Side effect** when the operation has one - read it back (GET after
   POST, 404 after DELETE). A 2xx alone is not proof.

### 4. Cases per operation

| Operation type | Minimum cases |
| --- | --- |
| Create (POST) | valid → 201 + read-back; each required field missing/invalid → 400; no auth → 401 |
| Read one (GET /{id}) | existing → 200; unknown id → 404 |
| List (GET) | 200 + contract; filters/paging if documented |
| Update (PUT/PATCH) | valid → 200 + read-back; invalid → 400; unknown id → 404 |
| Delete | existing → 204/200 + read-back 404; unknown → 404 |
| Any secured operation | no token → 401; wrong role → 403 when roles exist |

Use a data-driven loop (`for (const [label, data] of cases)`) for the
validation matrix rather than copy-pasted tests.

### 5. Data: isolated, unique, cleaned up

- Test data from the `testData` fixture (`test-data/*.json`); unique names
  via `uniqueName("prefix")` so parallel workers don't collide.
- Each test creates what it needs and deletes it at the end (or in
  `test.afterEach` when several tests share setup). Never depend on data
  another test created, or on pre-existing environment data you didn't seed.
- API setup is the default for UI tests too: seed through the API, verify
  through the UI (`tests/ui/dashboard.spec.ts`).

### 6. Tags and traceability

`@api` + a suite tag + one `@op:<operationId>` per operation the test
exercises (+ `@tc:<id>` when it automates a manual test case). The inventory
and coverage reports read these tags.

### 6b. What the gate checks

`@generated` API specs are reviewed with API-002 (encoded path params) and API-003
(status, contract and - for success - a business field) as errors, API-001 checks every
client method maps to an operationId, and `npm run verify-generated -- --op <id>` must
pass (type-check, review, run twice with retries off) before the PR. Deliberately invalid
credentials in a 401 case are suppressed explicitly:
`// review-ignore DATA-001: deliberately invalid credentials - this is the 401 case`.

## Examples

```ts
import { test, expect } from "../../src/fixtures";
import { uniqueName } from "../../src/data/testData";

test.describe("Items API @api @regression", () => {
  test("create, read and delete an item @op:createItem @op:getItem @op:deleteItem", async ({ itemsApi, contract, testData }) => {
    const name = uniqueName("item");
    const created = await itemsApi.createItem({ ...testData.items.valid, name });
    await expect(created).toHaveStatus(201);
    expect(created).toMatchContract(contract, "createItem");
    const item = created.json();
    expect(item).toMatchObject({ name, quantity: testData.items.valid.quantity });

    const fetched = await itemsApi.getItem(item.id);
    await expect(fetched).toHaveStatus(200);
    expect(fetched).toMatchContract(contract, "getItem");
    expect(fetched.json()).toEqual(item);

    const deleted = await itemsApi.deleteItem(item.id);
    await expect(deleted).toHaveStatus(204);
    await expect(await itemsApi.getItem(item.id)).toHaveStatus(404);
  });
});
```

## Conventions / rules

### Never

- Never disable TLS checks, hardcode tokens, or log full auth headers.
- Never retry a failing request in the test to make it pass, or loosen the
  contract (`additionalProperties`, removing `required`) to match a response.
- Never assert only `res.ok` / `status < 400`.

## Changelog

- 2026-10-22: Documented the API gate (API-001/002/003, verify-generated --op).
- 2026-10-21: Initial version (generic scaffold): contract-first API tests with resource clients, toHaveStatus / toMatchContract, case matrix, data isolation.
