---
id: playwright-ai-scaffold
type: framework
name: playwright-ai-scaffold framework
aliases: []
tags: []
status: active
links: []
---
- 2026-11-03 [convention] Stack: Playwright. Main language: TypeScript src:harvest
- 2026-11-03 [convention] Config files: package.json, playwright.config.ts, tsconfig.json src:harvest
- 2026-11-03 [convention] 5 test files. Main folders: tests/api (2), tests/ui (2), tests/smoke (1). Naming: *.spec.ts, *.api.spec.ts src:harvest
- 2026-11-03 [asset] Page objects (3): src/core/BasePage.ts, src/pages/DashboardPage.ts, src/pages/LoginPage.ts src:harvest
- 2026-11-03 [asset] Helpers (12): src/core/AuthScaffold.ts, src/core/ElementTypes.ts, src/core/FlakyQuarantineReporter.ts, src/core/HealthCheck.ts, src/core/LocatorRepository.ts, src/core/Logger.ts, src/utils/analyzeSkillSignals.ts, src/utils/crawlOnce.ts, src/utils/htmlRepoLocatorExtractor.ts, src/utils/locatorCandidate.ts, src/utils/logCorrection.ts, src/utils/skillAreas.ts src:harvest
- 2026-11-03 [asset] Fixtures (1): src/fixtures/index.ts src:harvest
- 2026-11-03 [asset] API clients (4): src/api/ApiClient.ts, src/api/auth.ts, src/api/clients/ItemsApi.ts, src/api/contract.ts src:harvest
- 2026-11-03 [data] Test data folders: src/data, test-data src:harvest
- 2026-11-03 [convention] Tags in use: @api (3), @smoke (3), @regression (3), @ui (3) src:harvest
- 2026-11-03 [decision] Retries configured in playwright.config.ts: 1 src:harvest
- 2026-11-03 [gotcha] 4 skipped, fixme or disabled test(s), check why: tests/smoke/health-check.spec.ts:14, tests/smoke/health-check.spec.ts:9, tests/ui/dashboard.spec.ts:14, tests/ui/login.spec.ts:16 src:harvest
- 2026-11-03 [env] CI: .github/workflows/ai-pr.yml, .github/workflows/copilot-setup-steps.yml, .github/workflows/evals.yml, .github/workflows/learning.yml, .github/workflows/playwright.yml, Jenkinsfile src:harvest
- 2026-11-03 [convention] Specs import test/expect from src/fixtures; UI goes through Page Objects that extend BasePage and use act()/verify()/open() only src:AGENTS.md
- 2026-11-03 [convention] Locators live in src/locators/<page>.locators.json (primary + fallbacks), proven by npm run locator-probe; never guessed src:AGENTS.md
- 2026-11-03 [convention] API: one client method per operationId in src/api/clients; assert toHaveStatus, then toMatchContract, then fields, then the side effect src:AGENTS.md
- 2026-11-03 [convention] Tags: @ui/@api, @smoke/@regression, @tc:<TestCaseId>, @op:<operationId>; AI-written specs also carry @generated src:AGENTS.md
- 2026-11-03 [decision] New tests are generated only through the agent chain (/convert-testcase, /convert-batch, /generate-api-tests) and are done when npm run verify-generated passes; no pack builder src:AGENTS.md
- 2026-11-03 [convention] Test data comes from test-data/ via the testData fixture; unique values via uniqueName(); tests clean up what they create src:AGENTS.md
