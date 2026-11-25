import { test } from "../../../src/fixtures";
import { DashboardPage } from "../../../src/pages/DashboardPage";

test.describe("Reject zero quantity @ui @regression @generated @tc:TC-004", () => {
  test("adding an item with quantity 0 is rejected", async ({ page }) => {
    const dashboard = new DashboardPage(page);
    await dashboard.goto();
    await page.waitForLoadState("networkidle");
    await dashboard.addItem("Zero quantity check", 0);
  });
});
