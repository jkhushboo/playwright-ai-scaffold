import { test } from "../../src/fixtures";
import { checkApiHealthy, checkUiHealthy } from "../../src/core/HealthCheck";

/**
 * Runs in the "smoke" project, gating ui + api. If this fails, suspect the
 * environment or configuration, not the product - stop here.
 */
test("UI environment is reachable and renders its health-check page @smoke", async ({ page, settings }) => {
  test.skip(!settings.project.ui.enabled, "ui disabled in config/project.json");
  await checkUiHealthy(page, settings);
});

test("API environment answers its health endpoint @smoke", async ({ playwright, settings }) => {
  test.skip(!settings.project.api.enabled || !settings.project.api.healthPath, "api disabled or no api.healthPath");
  const request = await playwright.request.newContext({ baseURL: settings.apiBaseUrl });
  try {
    await checkApiHealthy(request, settings);
  } finally {
    await request.dispose();
  }
});
