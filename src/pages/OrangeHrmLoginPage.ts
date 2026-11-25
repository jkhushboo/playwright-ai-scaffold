import { Page } from "@playwright/test";
import { BasePage } from "../core/BasePage";
import { LocatorRepository } from "../core/LocatorRepository";
import { loadSettings } from "../config/settings";
import loginLocators from "../locators/orangehrm-login.locators.json";

export class OrangeHrmLoginPage extends BasePage {
  constructor(page: Page) {
    super(page, LocatorRepository.load(loginLocators));
  }

  async goto(): Promise<void> {
    await this.open(loadSettings().project.ui.auth.loginPath);
  }

  async login(username: string, password: string): Promise<void> {
    await this.act("OrangeHrmLogin_InputUsername", "fill", username);
    await this.act("OrangeHrmLogin_InputPassword", "fill", password);
    await this.act("OrangeHrmLogin_ButtonSubmit", "click");
  }

  async expectAuthenticated(): Promise<void> {
    await this.verify("OrangeHrmLogin_LinkPim", "assertVisible");
  }
}
