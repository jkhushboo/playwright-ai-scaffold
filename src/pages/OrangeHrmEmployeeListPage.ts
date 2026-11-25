import { Page } from "@playwright/test";
import { BasePage } from "../core/BasePage";
import { LocatorRepository } from "../core/LocatorRepository";
import employeeListLocators from "../locators/orangehrm-employee-list.locators.json";

export class OrangeHrmEmployeeListPage extends BasePage {
  constructor(page: Page) {
    super(page, LocatorRepository.load(employeeListLocators));
  }

  async openEmployeeList(): Promise<void> {
    await this.act("OrangeHrmPim_MenuPim", "click");
    await this.verify("OrangeHrmEmployeeList_LinkEmployeeList", "assertVisible");
    await this.act("OrangeHrmEmployeeList_LinkEmployeeList", "click");
    await this.verify("OrangeHrmEmployeeList_Heading", "assertVisible");
  }

  async searchWithIntentionallyMissingLocator(): Promise<void> {
    await this.act("OrangeHrmEmployeeList_InputSearchRcaInvalid", "fill", "RCA POC");
  }
}
