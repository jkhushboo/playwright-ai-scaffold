import { test, expect } from "../../../src/fixtures";
import { DashboardPage } from "../../../src/pages/DashboardPage";

test.describe("Reject zero quantity @ui @regression @generated @tc:TC-004", () => {
  test("adding an item with quantity 0 is rejected", async ({ page, itemsApi }) => {
    const dashboard = new DashboardPage(page);
    await dashboard.goto();
    await dashboard.addItem("Zero quantity check", 0);
    // the browser blocks the submit (min=1): still on the dashboard, nothing created
    await expect(page).toHaveURL(/\/dashboard$/);
    const list = await itemsApi.listItems();
    await expect(list).toHaveStatus(200);
    expect(list.json().items.map((i) => i.name)).not.toContain("Zero quantity check");
  });
});
