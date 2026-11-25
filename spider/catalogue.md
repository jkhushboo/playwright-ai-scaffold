# Capability catalogue

Generated 2026-11-03 from the code by harvest. 71 capabilities in 18 files.
Don't edit by hand: add doc comments in the code and re-run harvest. Search it with `spider.py match`.

## src/api/ApiClient.ts

- src/api/ApiClient.ts :: ApiResult
- src/api/ApiClient.ts :: ApiResult.text()
- src/api/ApiClient.ts :: ApiResult.json() :: Parsed JSON body. Throws a readable error (with the raw body) when the body is not JSON.
- src/api/ApiClient.ts :: ApiClient
- src/api/ApiClient.ts :: ApiClient.withHeaders(headers, string>) :: A client with extra default headers (e.g. a different token for a permissions test).
- src/api/ApiClient.ts :: ApiClient.anonymous() :: A client with no auth header - for 401 tests.
- src/api/ApiClient.ts :: ApiClient.get(path, opts?)
- src/api/ApiClient.ts :: ApiClient.post(path, opts?)
- src/api/ApiClient.ts :: ApiClient.put(path, opts?)
- src/api/ApiClient.ts :: ApiClient.patch(path, opts?)
- src/api/ApiClient.ts :: ApiClient.delete(path, opts?)

## src/api/auth.ts

- src/api/auth.ts :: resolveAuthHeaders(request, settings)

## src/api/clients/ItemsApi.ts

- src/api/clients/ItemsApi.ts :: ItemsApi
- src/api/clients/ItemsApi.ts :: ItemsApi.listItems() :: operationId: listItems
- src/api/clients/ItemsApi.ts :: ItemsApi.createItem(item) :: operationId: createItem
- src/api/clients/ItemsApi.ts :: ItemsApi.getItem(id) :: operationId: getItem
- src/api/clients/ItemsApi.ts :: ItemsApi.deleteItem(id) :: operationId: deleteItem

## src/api/contract.ts

- src/api/contract.ts :: ContractValidator
- src/api/contract.ts :: ContractValidator.operations()
- src/api/contract.ts :: ContractValidator.operation(operationId)
- src/api/contract.ts :: ContractValidator.validateResponse(operationId, status, body)
- src/api/contract.ts :: ContractValidator.validateSchema(name, body)

## src/core/AuthScaffold.ts

- src/core/AuthScaffold.ts :: authStateFile(envName = loadSettings()
- src/core/AuthScaffold.ts :: authStateExpected(settings= loadSettings() :: Whether specs should start from a saved session this run (read by playwright.config.ts at parse time).
- src/core/AuthScaffold.ts :: ensureAuthenticated(settings)
- src/core/AuthScaffold.ts :: authenticate(settings= loadSettings() :: Called by tests/setup/auth.setup.ts. Returns a reason when there is nothing to do (the setup test is then skipped).

## src/core/BasePage.ts

- src/core/BasePage.ts :: BasePage :: The standardized UI pattern, as one reusable base class:
- src/core/BasePage.ts :: BasePage.open(pathname = "/") :: Navigate relative to baseURL (config/environments/<env>.json) - never hardcode a host in a page object.
- src/core/BasePage.ts :: BasePage.act(key, action, value?) :: Step 3-4: the class determines valid actions -> perform the action.

## src/core/ElementTypes.ts

- src/core/ElementTypes.ts :: assertActionAllowed(elementClass, action)

## src/core/FlakyQuarantineReporter.ts

- src/core/FlakyQuarantineReporter.ts :: pruneOldShards(dir = TREND_DIR, now = Date.now() :: Prunes at most once a day (marker file .flaky-trend/.last-prune): reporters run once per run in
- src/core/FlakyQuarantineReporter.ts :: FlakyQuarantineReporter
- src/core/FlakyQuarantineReporter.ts :: FlakyQuarantineReporter.onTestEnd(test, result)
- src/core/FlakyQuarantineReporter.ts :: FlakyQuarantineReporter.onEnd(_result)

## src/core/HealthCheck.ts

- src/core/HealthCheck.ts :: loadLocatorFile(name)
- src/core/HealthCheck.ts :: checkUiHealthy(page, settings)
- src/core/HealthCheck.ts :: checkApiHealthy(request, settings)

## src/core/LocatorRepository.ts

- src/core/LocatorRepository.ts :: defaultResolveTimeoutMs() :: How long resolveWithFallback waits for any candidate to appear. Read at call time, so QE_RESOLVE_TIMEOUT_MS set later (a fixture, a config) is respected.
- src/core/LocatorRepository.ts :: describeCandidate(candidate)
- src/core/LocatorRepository.ts :: parseLocatorFile(raw) :: The real enforcement point for the LocatorRef shape (see the block
- src/core/LocatorRepository.ts :: LocatorRepository :: A shared, validated locator repository: label -> id / test id / role,
- src/core/LocatorRepository.ts :: LocatorRepository.load(raw) :: Takes `unknown`, not `LocatorFile` - the caller should never need (or
- src/core/LocatorRepository.ts :: LocatorRepository.getElementClass(key)
- src/core/LocatorRepository.ts :: LocatorRepository.resolvePrimary(page, key) :: Builds a Locator from the PRIMARY strategy only - no fallback is tried,
- src/core/LocatorRepository.ts :: LocatorRepository.probe(page, key) :: Counts how many elements each candidate of `key` matches on the page as it is now -

## src/core/Logger.ts

- src/core/Logger.ts :: maskSecrets(value, depth = 0)
- src/core/Logger.ts :: Logger
- src/core/Logger.ts :: Logger.debug(msg, data?)
- src/core/Logger.ts :: Logger.info(msg, data?)
- src/core/Logger.ts :: Logger.warn(msg, data?)
- src/core/Logger.ts :: Logger.error(msg, data?)

## src/fixtures/index.ts

- src/fixtures/index.ts :: fixture log
- src/fixtures/index.ts :: fixture api
- src/fixtures/index.ts :: fixture itemsApi
- src/fixtures/index.ts :: fixture testData

## src/pages/DashboardPage.ts

- src/pages/DashboardPage.ts :: DashboardPage :: Dashboard of the bundled demo app: add an item through the UI, verify it is listed.
- src/pages/DashboardPage.ts :: DashboardPage.goto()
- src/pages/DashboardPage.ts :: DashboardPage.addItem(name, quantity)
- src/pages/DashboardPage.ts :: DashboardPage.expectNotice(text)
- src/pages/DashboardPage.ts :: DashboardPage.expectItemListed(name)

## src/pages/LoginPage.ts

- src/pages/LoginPage.ts :: LoginPage :: Worked Page Object example - the shape every generated page follows:
- src/pages/LoginPage.ts :: LoginPage.goto()
- src/pages/LoginPage.ts :: LoginPage.login(username, password)
- src/pages/LoginPage.ts :: LoginPage.expectLoginError(message) :: Exact wording matters for an error message (assertion-strategy: toHaveText, not toContainText).
- src/pages/LoginPage.ts :: LoginPage.expectAuthenticated()

## src/utils/analyzeSkillSignals.ts

- src/utils/analyzeSkillSignals.ts :: withinWindow(iso, days) :: Exported for tests/meta/unit.spec.ts.
- src/utils/analyzeSkillSignals.ts :: capToMostRecent(sortedOldestFirst, max) :: Caps a chronologically-sortable list to its most recent `max` entries.

## src/utils/locatorCandidate.ts

- src/utils/locatorCandidate.ts :: classifyElement(attrs) :: Pure function, no DOM/browser dependency, so it runs identically inside
- src/utils/locatorCandidate.ts :: toCandidate(attrs, source)

## src/utils/logCorrection.ts

- src/utils/logCorrection.ts :: isSafeFileRef(file) :: Exported for tests/meta/unit.spec.ts - this is the actual security boundary, worth covering directly.

## src/utils/skillAreas.ts

- src/utils/skillAreas.ts :: isSkillArea(value)
