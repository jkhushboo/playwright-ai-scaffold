---
applyTo: "tests/ui/**/*.ts,src/pages/**/*.ts,src/locators/**/*.json"
---

# UI test rules

- `import { test, expect } from "../../src/fixtures";` (adjust depth) - never from `@playwright/test`.
- Specs use Page Objects only; no `page.locator()`, `page.$()`, `waitForTimeout()`, `force: true`, `networkidle`.
- Page Objects extend `BasePage`; methods are business actions built from `this.act(key, action, value)`,
  `this.verify(key, "assertText" | "assertVisible", expected, { exact })` and `this.open(path)`.
- Locator keys follow `[ScreenContext_][ActionOrElementType][ElementName]`, e.g. `Dashboard_ButtonAddItem`;
  each entry has a stable `primary` (id / data-testid / role) and `fallbacks` of different strategies.
- Credentials come from the `settings` fixture, expected texts and inputs from `testData`; unique values via `uniqueName()`.
- Every state-changing action is followed by a `verify` of its effect. Tags: `@ui`, a suite tag, `@tc:<id>`.
- Rules in detail: framework-scaffolding, locator-naming-convention, assertion-strategy, synchronization-strategy skills.
