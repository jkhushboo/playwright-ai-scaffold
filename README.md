# Playwright AI Automation Scaffold

A ready-to-adopt Playwright + TypeScript framework for **functional UI and API
automation** on any client project, with an AI layer that **Claude Code and
GitHub Copilot share**: one set of skills, one agent chain, one set of
deterministic tools, and one improvement loop.

Everything project-specific is configuration, so a new client starts by
filling in `config/`, not by editing framework code. It runs out of the box
against a bundled demo app, so the team can learn it before getting access
to the client's environments.

```
manual test case ─► step-parser ─► locator-strategist ─► script-generator ─► script-reviewer ─► stabilizer ─► PR
  (testcases/inbox)    (DSL JSON)     (locator repo)       (+ api-test-         (static rules)    (run, heal,
                                                            generator)                             report)
```

---

## 1. Quick start (10 minutes, no client access needed)

```bash
npm ci
npx playwright install --with-deps chromium   # or set QE_CHROMIUM_EXECUTABLE to an approved browser
npm run test:meta                             # 417 framework self-tests, no app needed
npm run test:all                              # smoke → api + ui against the bundled demo app
npm run report                                # open the HTML report
```

`TEST_ENV` defaults to `local`, which starts `demo-app/` automatically
(login page, dashboard, REST API, OpenAPI contract). Demo credentials are in
`config/environments/local.json`; real environments never hold credentials
in files.

Then try the AI chain on the one test case that isn't automated yet:

| Claude Code | Copilot Chat (VS Code, Agent mode) |
| --- | --- |
| `/convert-testcase TC-004-reject-zero-quantity.md local` | `/convert-testcase` → fileName `TC-004-reject-zero-quantity.md`, env `local` |

And `/generate-api-tests uncovered local` covers the one API operation
without tests (`createToken`). `npm run tc:coverage` and
`npm run api:inventory` show the before and after.

### OrangeHRM RCA POC

The separate `orangehrm` project profile runs only the two intentionally failing
RCA scenarios. Set `ORANGEHRM_USERNAME` and `ORANGEHRM_PASSWORD` in `.env`
(or CI secrets), then run:

```bash
npm run test:rca                 # expected to exit non-zero; both tests fail on purpose
npm run heal-analyze             # rule-based classification -> heal-report.json
```

The POC is excluded from the default regression UI project. Failure screenshots,
videos, and traces are retained under `test-results/`; the JSON report is
`test-results/results.json` and the HTML report is `playwright-report/`.
Use the existing `healer` agent to inspect the report and available artifacts
and produce `output/rca/orangehrm-rca-report.md`. The analyzer is rule-based;
the healer's evidence review is a separate AI step. It must state explicitly
whether it could inspect a screenshot, trace, or video rather than assuming
those artifacts were analyzed.

---

## 2. Onboard a client project

```bash
npm run qe:init -- --name acme-portal --display-name "ACME Portal" --env qa \
  --base-url https://qa.acme.example --api-base-url https://qa-api.acme.example \
  --auth ui-form --api-auth bearer-token --token-endpoint /oauth/token \
  --openapi specs/acme-openapi.json --id-pattern "^ACME-[0-9]+" --dry-run   # drop --dry-run to write
cp .env.example .env            # APP_USERNAME, APP_PASSWORD, API_TOKEN for qa
npm run test:smoke              # environment health gate
```

In Claude Code, `/onboard-project` walks through the same steps
interactively: it asks only what it can't discover, then runs the smoke gate
and sources the health-check page's locators.

Checklist:

1. **Config:** `config/project.json` (UI/API on or off, auth strategy,
   locator-source order, OpenAPI spec, test-case id pattern, browsers) and
   `config/environments/<env>.json` (URLs and timeouts only).
2. **Secrets:** `.env` locally, pipeline secrets in CI. Never in files or prompts.
3. **Auth:** `ui.auth.strategy` is one of:
   - `ui-form`: log in once through the login Page Object, then reuse the session.
   - `storage-state`: for SSO or MFA, where you record `.auth/<env>.json` once
     with `npx playwright codegen --save-storage=.auth/qa.json`.
   - `none`.

   API auth (`api.auth.strategy`) is `bearer-token`, `api-key`, `basic` or
   `none`; swap the token flow in `src/api/auth.ts` for OAuth if the client
   needs it.
4. **Locators for the health-check page:** use the front-end repo or HTML
   exports (`ui.locatorSources.htmlSourcePath`, then `npm run extract-html`),
   or `npm run crawl -- /login`, and confirm through the Playwright MCP
   server. Put the result in `src/locators/<page>.locators.json`.
5. **Test cases:** drop exports into `testcases/inbox/` (md, txt, csv, xlsx,
   docx or feature files) and run `/convert-testcase`, or `/convert-batch`
   in Claude Code.
6. **CI:** set the `TEST_ENV` variable and the secrets
   (`.github/workflows/playwright.yml` or `Jenkinsfile`).
7. **Remove the demo app** when the client app is wired in (section 10).

---

## 3. Layout

```
config/project.json              the client project (single source of truth for people, code and AI)
config/environments/<env>.json   URLs + timeouts per environment (no secrets)
governance/ai-policy.md          binding AI rules · dsl-schema.json  test-case DSL
testcases/inbox/                 manual test cases to automate
output/dsl/testcases/            DSL produced by step-parser (intermediate); *.blocked.json = chain stopped
output/locators/                 locator probe results (committed with the locator files)
output/handoff/                  verify-generated handoffs for AI-generated tests (committed)
evals/                           agent eval cases, runners, harness, baseline
test-data/                       common.json + <env>.json, secrets as ${ENV:VAR}

src/config/settings.ts           loads config + env + .env, validates it
src/core/                        BasePage, LocatorRepository (primary+fallbacks), ElementTypes, Logger,
                                 AuthScaffold (auth-setup project), HealthCheck, FlakyQuarantineReporter
src/api/                         ApiClient, auth, contract (OpenAPI/JSON-Schema validation), clients/
src/fixtures/index.ts            the test/expect every spec imports (settings, api, contract, testData, matchers)
src/pages/  src/locators/        Page Objects + locator repositories
src/healer/  src/reviewer/  src/learning/   failure triage · static review · learning loop
scripts/                         qe:init, dsl:validate, coverage, verify-generated, locator-probe, ai/sync (+ manifests), ci/ gates

tests/meta/    framework self-tests      tests/smoke/  environment gate
tests/api/     API specs                 tests/ui/     UI specs (incl. UI+API hybrid)
demo-app/      bundled reference app + openapi.json (delete after onboarding)

AGENTS.md                        shared rulebook for every AI assistant
CLAUDE.md  .claude/              Claude Code: settings, generated subagents + commands, shared skills
.github/copilot-instructions.md  .github/agents|prompts|instructions/   Copilot (source of the agent chain)
.mcp.json  .vscode/mcp.json      Playwright MCP server for each tool
```

Playwright projects: `meta` → `smoke` → `api` and `ui` (`ui-<browser>`
when several browsers are configured). Quarantined titles
(`quarantine.json`) are excluded from the gating runs.

---

## 4. Writing tests

**UI** (`tests/ui/login.spec.ts`, `tests/ui/dashboard.spec.ts`):

```ts
import { test } from "../../src/fixtures";
import { DashboardPage } from "../../src/pages/DashboardPage";

test.describe("Dashboard items @ui @regression @tc:TC-002", () => {
  test("an item added in the UI is listed", async ({ page }) => {
    const dashboard = new DashboardPage(page);
    await dashboard.goto();
    await dashboard.addItem(uniqueName("ui-item"), 2);
    ...
```

Page Objects extend `BasePage` and use `act()`, `verify()` and `open()`.
Each element class guards which actions are valid, and
`LocatorRepository.resolveWithFallback` waits for the primary locator or any
fallback and logs when a fallback was used.

**API** (`tests/api/items.api.spec.ts`): resource clients in
`src/api/clients/`, and each test asserts status, then contract, then
business fields, then the side effect:

```ts
const created = await itemsApi.createItem({ name, quantity: 3 });
await expect(created).toHaveStatus(201);
expect(created).toMatchContract(contract, "createItem");
```

**Hybrid:** seed data through the API and verify it in the UI (and the other
way round). See `tests/ui/dashboard.spec.ts`.

**Tags:** `@ui`/`@api`, `@smoke`/`@regression`, `@tc:<TestCaseId>`,
`@op:<operationId>`. Run them with `npx playwright test --grep @smoke`;
coverage reports read them.

VS Code snippets: `qe-page`, `qe-ui-spec`, `qe-api-spec` and `qe-locator`.

---

## 5. The AI layer: Claude Code + GitHub Copilot

### One source, two assistants

| Asset | Source of truth | Copilot reads | Claude Code reads |
| --- | --- | --- | --- |
| Rules | `AGENTS.md` + `governance/ai-policy.md` | via `.github/copilot-instructions.md` (+ path rules in `.github/instructions/`) | via `CLAUDE.md` (`@AGENTS.md` import) |
| Skills (14) | `.claude/skills/` | ✓ (Copilot discovers `.claude/skills`) | ✓ |
| Agents (8) | `.github/agents/*.agent.md` | ✓ | `.claude/agents/*.md`, **generated** by `npm run ai:sync` |
| Prompts / commands | `.github/prompts/*.prompt.md` | ✓ `/name` | `.claude/commands/*.md`, **generated** |
| Claude-only commands | `.claude/commands/{convert-batch,coverage-report,onboard-project}.md` | n/a | ✓ |
| Playwright MCP | same server | `.vscode/mcp.json` | `.mcp.json` |
| Deterministic tools | `npm run …` (review, heal, lookup-fix, learn-*, coverage, dsl:validate) | ✓ | ✓ |

`npm run ai:sync` turns Copilot tool groups into Claude Code tools, preloads
each subagent's skills (`scripts/ai/claude-agents.json`), rewrites
`${input:x}` placeholders, and turns `handoffs` into a handoff note, because
Claude subagents can't call each other and the main session runs the chain.
CI runs `ai:sync -- --check`, and `tests/meta/ai-assets.spec.ts` checks names,
descriptions, tools, skills, links, MCP parity and that every script exists.

### Who does what (lanes)

| Work | Default | Why |
| --- | --- | --- |
| Inline completion while hand-writing tests | **Copilot** | in-editor, instant |
| One test case interactively | **either** (`/convert-testcase`) | engineer's preference |
| Many test cases (`/convert-batch`) | **Claude Code** | parallel subagents, long runs, large context |
| API suite from OpenAPI (`/generate-api-tests uncovered`) | **Claude Code** | reads the whole contract and many files |
| Stabilizing/healing a red suite (`/heal-failures`) | **Claude Code** | runs, reads traces, iterates in the terminal |
| Framework refactors (`src/core`, `src/api`, config) | **Claude Code** | multi-file changes with tests |
| Issue → PR unattended | **Copilot coding agent** | native issue assignment (`copilot-setup-steps.yml`) |
| PR review | **Copilot code review** + `npm run review-scripts` | native on github.com; rules first |
| Skill curation, coverage reports | **Claude Code** | reads reports + skills, proposes diffs |

Guardrails for both: a person merges every change; agents never approve
learned patterns; `.claude/settings.json` denies reading `.env` and `.auth/`
and blocks `git push`. When one assistant hands work to the other, it
leaves a handoff note in the PR.

### Agents and skills

| Agent | Does | Key skills |
| --- | --- | --- |
| `step-parser` | manual case → DSL (`npm run dsl:validate`) | dsl-governance, verification-strategy |
| `locator-strategist` | DSL → validated locators (html-source → crawl → playwright-mcp, as configured) | locator-source-strategy, locator-naming-convention |
| `script-generator` | Page Objects, locator files, data, UI spec | framework-scaffolding, assertion-, synchronization-strategy |
| `api-test-generator` | resource clients + API specs from OpenAPI | api-testing-strategy |
| `script-reviewer` | static review + safe fixes (`npm run review-scripts`) | script-review |
| `stabilizer` | run, diagnose, fix, report | execution-stabilization, failure-healing |
| `healer` | triage a finished run (`npm run heal-analyze`) | failure-healing |
| `skill-curator` | propose SKILL.md changes from signals | continuous-improvement, fix-knowledge-base |

There is also `manual-to-playwright`, a single-pass alternative to the
chain for quick conversions.

---

## 6. Gates: from "the prompt says so" to "CI enforces it"

Everything an agent produces is checked by the same deterministic tools a person
would run, and AI output is held to a stricter bar than hand-written code.

**Marking AI output.** A spec an agent writes carries `@generated` in its describe
title (a person removes it only when taking ownership). For those files:

| Check | What it enforces | Command |
| --- | --- | --- |
| Review gate | 21 warning rules become errors (networkidle, unverified triggers, force, missing or trivial assertions, fragile locators, placeholder data, unencoded path params, incomplete API assertions...); VER-007 needs `@tc:` / `@op:`; VER-006 needs one `// MANUAL:` per manual step; API-001 maps client methods to operationIds | `npm run review-scripts -- --strict` |
| DSL traceability | TRC-001 every manual step is covered by a `sourceStep` or `manualSteps`; TRC-002 every `locatorKey` exists; a `*.blocked.json` stops the chain | `npm run dsl:validate -- --enriched` |
| Locator probe | every non-dynamic primary matches exactly one element on the live page; `dynamic` entries need a `dynamicReason` and are listed for the reviewer; the probe goes stale when the locator file changes | `npm run locator-probe -- <page>` / `--check` |
| **Definition of done** | all of the above + typecheck + the specs run twice with retries off; writes `output/handoff/<id>.json` with a hash of every file the spec reaches (page objects, locator JSON, API clients via `src/fixtures`, test data) and every `review-ignore` used | `npm run verify-generated -- --tc <id> --agent <agent>` |
| Handoff check (CI) | trusts nothing in the handoff: the **newest** one decides, it must cover every file the spec reaches *now* with matching hashes, no check may have been skipped, and review / DSL / probe are re-run | `npm run verify-generated -- --check` |
| Heal gate (CI) | a generated spec that failed, was flaky or is hidden by any `quarantine.json` entry (matched the way `playwright.config.ts` applies it) blocks the merge unless `// heal-accepted: <reason>` | `npm run heal-gate` |
| PR rules (CI) | a PR changing generated tests carries a `Handoff-Note:` consistent with its handoffs (agent, date, no placeholders); a PR that declares AI work or comes from a bot cannot change a test without `@generated` | `npm run pr-handoff-check` (ai-pr.yml) |
| Gate ownership | the gate code, policy, agents, skills and workflows need the automation lead's review | `.github/CODEOWNERS` |

"Test file" means the same thing for every gate and for Playwright: `*.spec.*` and `*.test.*` under
`tests/`, except the framework's own `tests/meta` and `tests/fixtures`. The marker counts anywhere in
the file, comments included.

**All CI gates:**

| Gate | Command | Where |
| --- | --- | --- |
| Types | `npm run typecheck` | playwright.yml meta job |
| Framework self-tests | `npm run test:meta` | meta job |
| Claude/Copilot asset + manifest drift | `npm run ai:sync -- --check` | meta job |
| DSL validity + traceability | `npm run dsl:validate` | meta job |
| Generated specs have current, passing handoffs | `npm run verify-generated -- --check` | meta job, ai-pr.yml |
| Locator probes current and clean | `npm run locator-probe -- --check --all` | meta job, ai-pr.yml |
| Static review (stricter for @generated) | `npm run review-scripts -- --strict` | meta job, ai-pr.yml |
| Learned patterns current | `npm run learn-publish -- --check` | meta job |
| Environment health | `npm run test:smoke` | gates ui + api |
| Triage (advisory) + heal gate (blocking for @generated) | `npm run heal-analyze` → `npm run heal-gate` | after the suites |
| PR handoff note for generated changes | `npm run pr-handoff-check` | ai-pr.yml |
| Agent evals (when agents, prompts, skills or patterns change) | `npm run evals` | evals.yml |

The `ui` and `api` jobs are sharded; blob reports are merged; flaky trends
and healer reports are uploaded as artifacts.

**Agent evals** (`evals/`, details in `evals/README.md`): known cases per agent,
scored deterministically. The required checks are typecheck, review, DSL, probe and
run; weighted checks are regex expectations. The runners are Claude Code headless, the
Copilot CLI, or replay of recorded outputs, which is the harness self-test: the
reference output scores 1 and a shortcut-ridden one scores 0. Results carry the agent
manifest's `promptVersion` and `patternIds` (written by `ai:sync`), so a score is tied
to the exact skills and learned patterns behind it. The first live run sets
`evals/baseline.json`; after that, `--compare` fails a PR that makes any case worse.

---

## 7. Learning loop (from engineers' own fixes)

Every hand fix to a test, Page Object, locator file or API client is
captured as a redacted, classified event: by an opt-in pre-commit hook
(`npm run learn-install-hook`), by CI on pull requests, by
`/capture-fix`, or after a Claude or Copilot session with
`npm run learn-capture -- --worktree --write --why "..."`. A fix that
recurs (3 edits, 2 files, 2 engineers by default) becomes a candidate. A
named person approves it (`npm run learn-approve`), and `npm run learn-publish`
writes it into the owning skill's `references/learned-patterns.md`, which
both assistants then read. Shortcuts such as sleeps, `force`, raised
timeouts or weakened assertions are recognised as regressions and are never
published as guidance.

Approval is not the end: `npm run learn-efficacy` measures each approved
pattern. It looks at exposure (AI-generated files since approval), at whether
engineers still make the same hand fix on AI output, at reviewer findings and
healer failures of the kind it addresses, at eval scores of runs that carried it,
and at false-positive reports (`npm run learn-feedback`). Each pattern gets a
status: effective, watch, ineffective, disputed or insufficient-data.
`npm run learn-prune` turns ineffective and disputed patterns into retirement
*proposals*; a named person decides with `learn-approve --retire`. With
`"publishRequiresEval": true` in `.learnings/config.json`, a pattern is
published only with eval evidence that it did not make any case worse.
Details are in the `continuous-improvement` and `fix-knowledge-base` skills.

---

## 7a. Team memory (Spider)

`spider/` is the team's shared memory: applications under test, environments (by name),
test-data approach, people to ask, past packs, decisions, and `catalogue.md`, a list of every
reusable function, page object and fixture generated from the code. It is plain markdown,
committed and reviewed in pull requests. Spider is vendored in `vendor/spider/` (MIT) with the
local patches listed in `vendor/spider/LOCAL-PATCHES.md`; `npm run spider:sync` installs it.

| Task | Command (Copilot or Claude Code) | Terminal |
| --- | --- | --- |
| What already covers this scenario? | `spider_match` tool, `/recall` | `npm run spider:match -- "<scenario>"` |
| Remember what we just did | `/remember`, `/log-gotcha` | `npm run spider -- add spider <thread> <kind> "<text>"` |
| Refresh the catalogue after changing reusable code | `/spider-harvest` | `npm run spider:harvest -- --write` |
| Validate (CI does this) | `spider_check` | `npm run spider:check` |
| Move reusable memory to another project | `/spider-export`, `/spider-import` | `npm run spider -- export ...` |

- script-generator and api-test-generator run `spider_match` before writing a new helper.
- Spider does not generate tests here (no pack builder): use the agent chain.
- `spider add` refuses secrets and personal data; `npm run spider:check` fails CI if any get in.
- Needs Python 3.8+ (`python3`, `python` or `py -3`; `scripts/spider/py.cjs` finds it).
- On a client project: delete the demo threads, re-run `npm run spider:harvest -- --write`, and
  add the client's app thread. Folders harvest should skip are listed in `spider/harvest-ignore`.

## 8. Configuration reference

| Variable | Purpose |
| --- | --- |
| `TEST_ENV` | which `config/environments/<env>.json` (default: `defaultEnvironment`) |
| `APP_BASE_URL`, `API_BASE_URL` | override the environment file's URLs |
| `APP_USERNAME`, `APP_PASSWORD` | UI login (and token exchange) |
| `API_TOKEN` (or `api.auth.tokenEnv`) | API token / key |
| `QE_CHROMIUM_EXECUTABLE` | use a pre-installed browser where downloads are blocked |
| `QE_RESULTS_FILE` | JSON report path (one per shard in a shared workspace) |
| `QE_LOG_LEVEL`, `QE_LOG_CONSOLE=1` | logging (`logs/qe-<date>.log`) |
| `QE_AUTH_MAX_AGE_MIN` | reuse a saved UI session for this long (default 60) |
| `QE_RESOLVE_TIMEOUT_MS` | how long a locator waits for primary/fallbacks (default 10000) |
| `QE_HTML_EXPORT_DIR`, `QE_CRAWL_WAIT_FOR` | locator sourcing |
| `QE_LEARN=0`, `QE_LEARN_SALT` | skip the learning hook once; private author-hash salt |

---

## 9. Adapting the framework

- **More element types** (grids, trees, uploads): add them to `ElementTypes.ts`
  (class + valid actions) and `locatorCandidate.ts` (classifier).
- **A richer DSL:** extend `governance/dsl-schema.json`,
  `src/generator/dslTypes.ts` and `generateSpec.ts` together. The meta tests
  keep them aligned.
- **A different test management tool:** add an exporter that writes into
  `testcases/inbox/`. Agents only need the text and an id that matches
  `testCaseSources.idPattern`.
- **A model per subagent** (Claude): `scripts/ai/claude-agents.json`, then
  `npm run ai:sync`. For Copilot, add `model:` to the `.agent.md`
  frontmatter if your organisation's policy pins one.

## 10. Removing the demo app

Once the client's environments work:

1. Delete `demo-app/`, `tests/ui/dashboard.spec.ts`, `tests/api/items.api.spec.ts`,
   `src/pages/DashboardPage.ts`, `src/locators/dashboard.locators.json`,
   `src/api/clients/ItemsApi.ts` and the `itemsApi` fixture.
2. Delete `config/environments/local.json`, or point it at a local build of
   the client app with `startDemoApp: false`.
3. Replace the sample test cases in `testcases/inbox/` and the data in
   `test-data/common.json`.
4. Keep `LoginPage`, its locator file and `tests/ui/login.spec.ts`, rewired
   to the client's login page: AuthScaffold and the health check use them.
5. Delete `output/locators/dashboard.probe.json`, and replace the eval cases in
   `evals/cases/` with ones for the client app (the shipped ones target the demo).
6. Run `npm run typecheck`, `npm run test:meta` and `npm run review-scripts -- --strict`.
   The meta tests use frozen copies of the demo config, spec and test cases in
   `tests/fixtures/demo/`, so they pass with any client config and with the demo removed
   (two demo-only tests report as skipped). Leave that folder alone.

Do the API part of this (`ItemsApi`, its fixture and `items.api.spec.ts`) at the same
time as you point `api.openApiSpec` at the client's spec: from then on the reviewer
correctly flags the demo client's operationIds as API-001 errors, because they are not
in the client's contract.

## 11. Known limits

- The `meta` suite and the bundled demo were verified end to end. The
  client-environment paths (SSO, real OpenAPI documents, Jenkins agents)
  still need to be proven on the first project.
- Copilot tool-group names (`edit`, `search`, `runCommands`, `playwright`)
  vary between VS Code releases. Check them in the `/agents` tool picker.
- The edit classifier behind the learning loop is heuristic. Read a
  candidate's examples before approving it.
- Coverage is tag-based: it shows that a test exists for a case or
  operation, not that the test is good. The gates in section 6 and the evals
  cover quality.
- The eval harness, scoring and runners are tested with recorded outputs.
  Live runs need Claude Code / Copilot CLI seats in CI, and the runner flags
  in `evals/config.json` must match the CLI versions installed there.
- Efficacy needs data: expect "insufficient-data" for the first weeks.
  `maxRecurrenceRate` and `minExposure` (`.learnings/config.json` →
  `efficacy`) should be tuned on real history before pruning on them.

## Lineage

Generalised from the BAT AI Automation scaffold: the core engine is carried
over intact (BasePage, LocatorRepository, the healer with its error catalog,
the AST script reviewer, the learning loop, and 13 of the 14 skills).
Changes from that scaffold:

- Configuration-driven instead of client-specific.
- In-repo code generation.
- A new API layer (client, auth, OpenAPI contract, matchers, an agent and a skill).
- The bundled demo app.
- The Claude Code layer and the Copilot→Claude sync.
- Fixes for two latent bugs: a locator-resolution race after navigation, and
  the crawler's `networkidle` wait.
- An enforcement layer, added after a production-readiness assessment:
    - the `@generated` gate;
    - API and traceability rules;
    - the locator probe;
    - `verify-generated` with handoffs;
    - the heal gate and the PR-note gate;
    - agent manifests;
    - agent evals;
    - learned-pattern efficacy and prune proposals.
