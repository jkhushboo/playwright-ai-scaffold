import { test, expect } from "../../src/fixtures";

test.describe("Health @api @smoke @op:getHealth", () => {
  test("service reports ok and matches its contract", async ({ api, contract }) => {
    const res = await api.get("/api/health");
    await expect(res).toHaveStatus(200);
    expect(res).toMatchContract(contract, "getHealth");
    expect(res.json<{ status: string }>().status).toBe("ok");
  });
});
