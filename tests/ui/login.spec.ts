import { test } from "../../src/fixtures";
import { LoginPage } from "../../src/pages/LoginPage";

/**
 * Worked UI example - the shape generated specs follow:
 *   - import { test, expect } from src/fixtures (never straight from @playwright/test)
 *   - Page Objects only; no page.locator() in specs
 *   - credentials from settings (env vars), expected text from test data
 *   - tags: @ui + suite tag + @tc:<id> for traceability back to the manual case
 */
test.describe("Login @ui @regression @tc:TC-001", () => {
  // This spec IS the login flow, so it opts out of the saved session the ui project starts from.
  test.use({ storageState: { cookies: [], origins: [] } });

  test("valid credentials reach the authenticated app shell", async ({ page, settings }) => {
    test.skip(!settings.credentials, "APP_USERNAME / APP_PASSWORD not configured for this environment");
    const login = new LoginPage(page);
    await login.goto();
    await login.login(settings.credentials!.username, settings.credentials!.password);
    await login.expectAuthenticated();
  });

  test("invalid credentials show the login error banner", async ({ page, testData }) => {
    const login = new LoginPage(page);
    await login.goto();
    await login.login("invalid-user", "invalid-password");
    await login.expectLoginError(testData.messages.loginError);
  });
});
