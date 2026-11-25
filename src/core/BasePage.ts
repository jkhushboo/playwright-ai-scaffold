import { Page, expect } from "@playwright/test";
import { LocatorRepository } from "./LocatorRepository";
import { ElementAction, assertActionAllowed } from "./ElementTypes";
import { Logger } from "./Logger";

/**
 * The standardized UI pattern, as one reusable base class:
 *   locate the object -> identify its element class -> the class determines
 *   valid actions -> perform the action -> verify the result.
 *
 * Every concrete page (see src/pages/LoginPage.ts) extends this, so the
 * pattern lives once here instead of being re-implemented per page, and is
 * what the AI agents (Claude Code and Copilot) generate against rather than
 * writing raw Playwright calls from scratch.
 */
export abstract class BasePage {
  protected readonly page: Page;
  protected readonly locators: LocatorRepository;
  protected readonly log: Logger;

  constructor(page: Page, locators: LocatorRepository) {
    this.page = page;
    this.locators = locators;
    this.log = Logger.for(this.constructor.name);
  }

  /** Navigate relative to baseURL (config/environments/<env>.json) - never hardcode a host in a page object. */
  async open(pathname = "/"): Promise<void> {
    this.log.info(`open ${pathname}`);
    await this.page.goto(pathname);
  }

  /** Step 1-2: locate the object, identify its element class. */
  protected async locate(key: string) {
    const locator = await this.locators.resolveWithFallback(this.page, key);
    const elementClass = this.locators.getElementClass(key);
    return { locator, elementClass };
  }

  /** Step 3-4: the class determines valid actions -> perform the action. */
  async act(key: string, action: ElementAction, value?: string): Promise<void> {
    const { locator, elementClass } = await this.locate(key);
    assertActionAllowed(elementClass, action);
    // Values are not logged for fill-like actions: they may be credentials.
    this.log.info(`act ${action} ${key}`);

    switch (action) {
      case "fill":
        await locator.fill(value ?? "");
        return;
      case "clear":
        await locator.fill("");
        return;
      case "pickDate":
        await locator.fill(value ?? "");
        return;
      case "selectOption":
        await locator.selectOption(value ?? "");
        return;
      case "check":
        await locator.check();
        return;
      case "uncheck":
        await locator.uncheck();
        return;
      case "click":
        await locator.click();
        return;
      default:
        throw new Error(`act() does not perform assertions - use verify() for "${action}"`);
    }
  }

  /**
   * Step 5: verify the result.
   *
   * Text-content default follows the **assertion-strategy** skill:
   * `toContainText` unless the DSL's expected result specifies exact
   * wording. When it does, pass `{ exact: true }` (or a `RegExp` as
   * `expected`) so the generated verify() opts into `toHaveText` instead of
   * silently accepting a substring match - the caller decides per step,
   * this method doesn't guess.
   */
  async verify(
    key: string,
    action: "assertText" | "assertVisible" | "assertValue",
    expected?: string | RegExp,
    options?: { exact?: boolean }
  ): Promise<void> {
    const { locator, elementClass } = await this.locate(key);
    assertActionAllowed(elementClass, action);
    this.log.info(`verify ${action} ${key}`, expected === undefined ? undefined : { expected: String(expected) });

    if (action === "assertVisible") {
      await expect(locator).toBeVisible();
    } else if (action === "assertValue") {
      await expect(locator).toHaveValue(typeof expected === "string" ? expected : "");
    } else if (expected instanceof RegExp) {
      await expect(locator).toHaveText(expected);
    } else if (options?.exact) {
      await expect(locator).toHaveText(expected ?? "");
    } else {
      await expect(locator).toContainText(expected ?? "");
    }
  }
}
