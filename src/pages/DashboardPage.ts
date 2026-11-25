import { Page } from "@playwright/test";
import { BasePage } from "../core/BasePage";
import { LocatorRepository } from "../core/LocatorRepository";
import dashboardLocators from "../locators/dashboard.locators.json";

/** Dashboard of the bundled demo app: add an item through the UI, verify it is listed. */
export class DashboardPage extends BasePage {
  constructor(page: Page) {
    super(page, LocatorRepository.load(dashboardLocators));
  }

  async goto(): Promise<void> {
    await this.open("/dashboard");
    await this.verify("Dashboard_Heading", "assertVisible");
  }

  async addItem(name: string, quantity: number): Promise<void> {
    await this.act("Dashboard_EditItemName", "fill", name);
    await this.act("Dashboard_EditItemQuantity", "fill", String(quantity));
    await this.act("Dashboard_ButtonAddItem", "click");
  }

  async expectNotice(text: string): Promise<void> {
    await this.verify("Dashboard_Notice", "assertText", text, { exact: true });
  }

  async expectItemListed(name: string): Promise<void> {
    await this.verify("Dashboard_ItemsTable", "assertText", name);
  }
}
