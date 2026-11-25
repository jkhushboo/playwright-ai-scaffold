import { Page } from "@playwright/test";
import { BasePage } from "../core/BasePage";
import { LocatorRepository } from "../core/LocatorRepository";
import dashboardLocators from "../locators/orangehrm-dashboard.locators.json";

export class OrangeHrmDashboardPage extends BasePage {
  constructor(page: Page) {
    super(page, LocatorRepository.load(dashboardLocators));
  }

  async goto(): Promise<void> {
    await this.open("/web/index.php/dashboard/index");
    await this.verify("OrangeHrmDashboard_Heading", "assertVisible");
  }

  async expectHeading(text: string): Promise<void> {
    await this.verify("OrangeHrmDashboard_Heading", "assertText", text, { exact: true });
  }
}
