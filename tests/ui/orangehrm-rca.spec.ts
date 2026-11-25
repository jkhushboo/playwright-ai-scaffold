import { test } from "../../src/fixtures";
import { OrangeHrmDashboardPage } from "../../src/pages/OrangeHrmDashboardPage";
import { OrangeHrmEmployeeListPage } from "../../src/pages/OrangeHrmEmployeeListPage";
import { OrangeHrmLoginPage } from "../../src/pages/OrangeHrmLoginPage";

test.describe("OrangeHRM RCA POC @ui @rca-poc", () => {
  test("Test case 1: intentionally wrong Dashboard heading assertion @tc:TC-9001 @rca-poc", async ({ page, settings }) => {
    const credentials = settings.credentials;
    if (!credentials) {
      test.skip(
        true,
        `Set ${settings.project.credentials?.usernameEnv ?? "APP_USERNAME"} and ${settings.project.credentials?.passwordEnv ?? "APP_PASSWORD"} to run OrangeHRM tests.`
      );
      return;
    }

    const login = new OrangeHrmLoginPage(page);
    await login.goto();
    await login.login(credentials.username, credentials.password);
    await login.expectAuthenticated();

    const dashboard = new OrangeHrmDashboardPage(page);
    await dashboard.goto();
    await dashboard.expectHeading("Employee Dashboard");
  });

  test("Test case 2: intentionally missing employee search locator @tc:TC-9002 @rca-poc", async ({ page, settings }) => {
    const credentials = settings.credentials;
    if (!credentials) {
      test.skip(
        true,
        `Set ${settings.project.credentials?.usernameEnv ?? "APP_USERNAME"} and ${settings.project.credentials?.passwordEnv ?? "APP_PASSWORD"} to run OrangeHRM tests.`
      );
      return;
    }

    const login = new OrangeHrmLoginPage(page);
    await login.goto();
    await login.login(credentials.username, credentials.password);
    await login.expectAuthenticated();

    const employeeList = new OrangeHrmEmployeeListPage(page);
    await employeeList.openEmployeeList();
    // review-ignore VER-002: The intentionally missing locator must fail before an action can be verified.
    await employeeList.searchWithIntentionallyMissingLocator();
  });
});
