import { Page } from "@playwright/test";
import { BasePage } from "../core/BasePage";
import { LocatorRepository } from "../core/LocatorRepository";
import { loadSettings } from "../config/settings";
import loginLocators from "../locators/login.locators.json";

/**
 * Worked Page Object example - the shape every generated page follows:
 *   - extends BasePage, locators come from src/locators/<page>.locators.json
 *   - methods are business actions (login), expressed only as act()/verify()
 *   - navigation is relative to baseURL; no host, no credentials in code
 *
 * Also the page AuthScaffold uses for the login-once auth-setup project
 * (config/project.json ui.auth.loginPageObject).
 */
export class LoginPage extends BasePage {
  constructor(page: Page) {
    // LocatorRepository.load() validates the JSON shape at runtime - no `as any`.
    super(page, LocatorRepository.load(loginLocators));
  }

  async goto(): Promise<void> {
    await this.open(loadSettings().project.ui.auth.loginPath);
  }

  async login(username: string, password: string): Promise<void> {
    await this.act("Login_EditUsername", "fill", username);
    await this.act("Login_EditPassword", "fill", password);
    await this.act("Login_ButtonSignIn", "click");
  }

  /** Exact wording matters for an error message (assertion-strategy: toHaveText, not toContainText). */
  async expectLoginError(message: string): Promise<void> {
    await this.verify("Login_TextError", "assertText", message, { exact: true });
  }

  async expectAuthenticated(): Promise<void> {
    await this.verify("App_NavShell", "assertVisible");
  }
}
