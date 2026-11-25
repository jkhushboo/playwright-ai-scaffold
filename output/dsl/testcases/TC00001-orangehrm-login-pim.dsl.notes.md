# Parsing Notes

- The source test case's ID is preserved exactly as `TC00001`. The repository validator also enforces `config/project.json`'s `^TC-[0-9]+` pattern, so this exact source ID is expected to fail that additional project-level check until the project configuration is reconciled.
- The source names OrangeHRM, but `config/project.json` currently identifies the target as `demo-app`; its configured `LoginPage` and existing locators belong to the bundled demo app. `OrangeHrmLoginPage` is therefore provisional DSL metadata, not a claim that the page object exists.
- Locator keys are semantic references only. No selectors were created or inferred. The target application and locator evidence must be reconciled before locator enrichment.
- The DSL schema and Page Object verifier now support `assertValue`; step 2 asserts the username against `${ENV:APP_USERNAME}`. This shared-framework change must receive automation-lead review.
- For step 4, visibility of the PIM menu is used as the observable signal that the authenticated landing page is displayed. The source does not specify a landing-page title or route.
- Step 1 uses OrangeHRM's login route. The environment base URL will be configured separately from the bundled demo-app environment.