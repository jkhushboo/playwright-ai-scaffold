import { test as base, expect as baseExpect, request as pwRequest } from "@playwright/test";
import { loadSettings, Settings } from "../config/settings";
import { ApiClient, ApiResult } from "../api/ApiClient";
import { resolveAuthHeaders } from "../api/auth";
import { ContractValidator } from "../api/contract";
import { ItemsApi } from "../api/clients/ItemsApi";
import { Logger } from "../core/Logger";
import { loadTestData } from "../data/testData";

/**
 * The single import every spec uses:  import { test, expect } from "../../src/fixtures";
 *
 * Fixtures
 *   settings     resolved project + environment config (src/config/settings.ts)
 *   log          a Logger named after the test
 *   api          authenticated ApiClient against apiBaseUrl (per test, auth resolved once per worker)
 *   contract     OpenAPI contract validator (worker-scoped)
 *   itemsApi     example resource client - add one fixture per client you generate
 *   testData     JSON test data for the current environment (test-data/)
 *
 * Matchers (in addition to Playwright's)
 *   await expect(res).toHaveStatus(201)               - prints method, path and body on failure
 *   expect(res).toMatchContract(contract, "createItem") - response body matches the spec for its status
 *   expect(body).toMatchSchema(contract, "Item")      - body matches a named schema
 */

interface TestFixtures {
  log: Logger;
  api: ApiClient;
  itemsApi: ItemsApi;
  testData: Record<string, any>;
}

interface WorkerFixtures {
  settings: Settings;
  apiAuthHeaders: Record<string, string>;
  contract: ContractValidator;
}

export const test = base.extend<TestFixtures, WorkerFixtures>({
  settings: [async ({}, use) => use(loadSettings()), { scope: "worker" }],

  apiAuthHeaders: [
    async ({ settings }, use) => {
      if (!settings.project.api.enabled) return use({});
      const ctx = await pwRequest.newContext({ baseURL: settings.apiBaseUrl });
      try {
        await use(await resolveAuthHeaders(ctx, settings));
      } finally {
        await ctx.dispose();
      }
    },
    { scope: "worker" },
  ],

  contract: [
    async ({ settings }, use) => {
      const spec = settings.project.api.openApiSpec;
      if (!spec) throw new Error("contract fixture needs config/project.json api.openApiSpec");
      await use(new ContractValidator(spec, settings.project.api.schemaDir));
    },
    { scope: "worker" },
  ],

  log: async ({}, use, testInfo) => use(Logger.for(testInfo.titlePath.slice(1).join(" > "))),

  api: async ({ playwright, settings, apiAuthHeaders }, use) => {
    const ctx = await playwright.request.newContext({ baseURL: settings.apiBaseUrl, extraHTTPHeaders: { Accept: "application/json" } });
    await use(new ApiClient(ctx, apiAuthHeaders));
    await ctx.dispose();
  },

  itemsApi: async ({ api }, use) => use(new ItemsApi(api)),

  testData: async ({ settings }, use) => use(loadTestData(settings.envName)),
});

export const expect = baseExpect.extend({
  async toHaveStatus(received: ApiResult, expected: number) {
    const pass = received.status === expected;
    return {
      pass,
      name: "toHaveStatus",
      message: () =>
        `${received.method} ${received.path}: expected status ${this.isNot ? "not " : ""}${expected}, got ${received.status}\n` +
        `Body: ${received.text().slice(0, 500)}`,
    };
  },

  toMatchContract(received: ApiResult, contract: ContractValidator, operationId: string) {
    const body = received.text() ? safeJson(received.text()) : undefined;
    const result = contract.validateResponse(operationId, received.status, body);
    return {
      pass: result.valid,
      name: "toMatchContract",
      message: () =>
        result.valid
          ? `${received.method} ${received.path} unexpectedly matched the ${operationId} contract`
          : `${received.method} ${received.path} -> ${received.status} does not match the ${operationId} contract:\n  - ${result.errors.join("\n  - ")}`,
    };
  },

  toMatchSchema(received: unknown, contract: ContractValidator, schemaName: string) {
    const result = contract.validateSchema(schemaName, received);
    return {
      pass: result.valid,
      name: "toMatchSchema",
      message: () => (result.valid ? `value unexpectedly matched schema ${schemaName}` : `value does not match schema ${schemaName}:\n  - ${result.errors.join("\n  - ")}`),
    };
  },
});

function safeJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}
