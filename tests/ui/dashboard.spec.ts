import { test, expect } from "../../src/fixtures";
import { DashboardPage } from "../../src/pages/DashboardPage";
import { uniqueName } from "../../src/data/testData";

/**
 * UI + API together: the UI test starts authenticated (AuthScaffold session),
 * creates data through the UI, and uses the API to check it was really
 * persisted - and the hybrid test seeds data through the API (fast, no UI
 * clicks) and verifies the UI shows it. Prefer API setup over UI setup
 * whenever the UI path is not what the test is about.
 */
test.describe("Dashboard items @ui @regression @tc:TC-002", () => {
  test.beforeEach(({ settings }) => {
    test.skip(!settings.project.api.enabled, "hybrid UI + API test - needs api.enabled in config/project.json");
  });

  test("an item added in the UI is listed and persisted", async ({ page, itemsApi }) => {
    const dashboard = new DashboardPage(page);
    const name = uniqueName("ui-item");

    await dashboard.goto();
    await dashboard.addItem(name, 2);
    await dashboard.expectNotice(`Added ${name}`);
    await dashboard.expectItemListed(name);

    // Persistence check through the API, not just what the page shows.
    const list = await itemsApi.listItems();
    await expect(list).toHaveStatus(200);
    expect(list.json().items.map((i) => i.name)).toContain(name);
  });

  test("an item created through the API appears on the dashboard @tc:TC-003", async ({ page, itemsApi }) => {
    const name = uniqueName("api-seeded");
    const created = await itemsApi.createItem({ name, quantity: 5 });
    await expect(created).toHaveStatus(201);

    const dashboard = new DashboardPage(page);
    await dashboard.goto();
    await dashboard.expectItemListed(name);

    await itemsApi.deleteItem(created.json().id); // clean up what this test created
  });
});
