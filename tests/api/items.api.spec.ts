import { test, expect } from "../../src/fixtures";
import { uniqueName } from "../../src/data/testData";

/**
 * Worked API example - the shape the api-test-generator agent follows:
 *   - one describe per resource, one test per behaviour, tag @api + @op:<operationId>
 *   - resource client (src/api/clients/) instead of hand-built paths
 *   - status + contract (OpenAPI schema) + the business fields that matter
 *   - negative cases: validation (400), auth (401), not found (404)
 *   - every test cleans up what it created
 */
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

  test("list includes a newly created item and matches the contract @op:listItems", async ({ itemsApi, contract }) => {
    const created = await itemsApi.createItem({ name: uniqueName("listed"), quantity: 1 });
    await expect(created).toHaveStatus(201);

    const res = await itemsApi.listItems();
    await expect(res).toHaveStatus(200);
    expect(res).toMatchContract(contract, "listItems");
    expect(res.json().items.map((i) => i.id)).toContain(created.json().id);

    await itemsApi.deleteItem(created.json().id);
  });

  for (const [label, key] of [["an empty name", "emptyName"], ["a zero quantity", "zeroQuantity"]] as const) {
    test(`rejects ${label} with 400 @op:createItem`, async ({ itemsApi, contract, testData }) => {
      const res = await itemsApi.createItem(testData.items.invalid[key]);
      await expect(res).toHaveStatus(400);
      expect(res).toMatchContract(contract, "createItem");
    });
  }

  test("rejects requests without a token with 401 @op:listItems", async ({ api, contract }) => {
    const res = await api.anonymous().get("/api/items");
    await expect(res).toHaveStatus(401);
    expect(res).toMatchContract(contract, "listItems");
  });

  test("returns 404 for an unknown id @op:getItem", async ({ itemsApi, contract }) => {
    const res = await itemsApi.getItem("00000000-0000-4000-8000-000000000000");
    await expect(res).toHaveStatus(404);
    expect(res).toMatchContract(contract, "getItem");
  });
});
