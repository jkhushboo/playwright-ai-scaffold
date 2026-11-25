import { APIRequestContext, Page, expect } from "@playwright/test";
import fs from "fs";
import path from "path";
import { LocatorRepository } from "./LocatorRepository";
import { Settings } from "../config/settings";

/**
 * Environment health checks, run as the "smoke" project ahead of everything
 * else. A failure here means "the environment is down or misconfigured", not
 * "the product has a defect" - so the main suites don't produce a wall of
 * unrelated red.
 *
 * Driven by config/project.json:
 *   ui.healthCheck  { path, locatorFile, locatorKey } - the page must render that element
 *   api.healthPath  - must answer < 500 (and 2xx unless it is an auth-protected endpoint)
 *
 * Placeholder locators (values starting "REPLACE_") fail with a specific,
 * actionable message instead of a generic "no selector matched".
 */
const LOCATOR_DIR = path.join(__dirname, "..", "locators");

export function loadLocatorFile(name: string): unknown {
  const file = path.join(LOCATOR_DIR, `${name}.locators.json`);
  if (!fs.existsSync(file)) throw new Error(`[health] src/locators/${name}.locators.json not found (config/project.json ui.healthCheck.locatorFile)`);
  return JSON.parse(fs.readFileSync(file, "utf-8"));
}

export async function checkUiHealthy(page: Page, settings: Settings): Promise<void> {
  const hc = settings.project.ui.healthCheck ?? { path: "/", locatorFile: "", locatorKey: "" };
  const response = await page.goto(hc.path, { waitUntil: "domcontentloaded", timeout: settings.timeouts.navigation });
  expect(response, `No response from ${settings.baseUrl}${hc.path} - environment may be down`).not.toBeNull();
  expect(response!.status(), `Unexpected status from ${settings.baseUrl}${hc.path}`).toBeLessThan(500);
  if (!hc.locatorFile) return;

  const raw = loadLocatorFile(hc.locatorFile);
  if (JSON.stringify(raw).includes('"REPLACE_')) {
    throw new Error(
      `src/locators/${hc.locatorFile}.locators.json still has placeholder selectors (REPLACE_...). ` +
        `Fill in real, validated selectors (npm run crawl / npm run extract-html / Playwright MCP) - expected on a fresh client setup, not a bug.`
    );
  }
  const repo = LocatorRepository.load(raw);
  const el = await repo.resolveWithFallback(page, hc.locatorKey);
  await expect(
    el,
    `${hc.path} did not render "${hc.locatorKey}" - deployment/outage, or the page changed (update src/locators/${hc.locatorFile}.locators.json, don't just retry)`
  ).toBeVisible();
}

export async function checkApiHealthy(request: APIRequestContext, settings: Settings): Promise<void> {
  const p = settings.project.api.healthPath;
  if (!p) return;
  const res = await request.get(p, { failOnStatusCode: false, timeout: settings.timeouts.navigation });
  expect(res.status(), `API health ${settings.apiBaseUrl}${p} returned ${res.status()}`).toBeLessThan(500);
  expect([401, 403].includes(res.status()) || res.ok(), `API health ${p} returned ${res.status()}`).toBe(true);
}
