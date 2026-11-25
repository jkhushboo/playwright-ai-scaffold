# AGENTS.md - rules for every AI assistant in this repository

This is the shared rulebook for **Claude Code** (via `CLAUDE.md`) and **GitHub
Copilot** (via `.github/copilot-instructions.md`, and read directly by Copilot's
coding agent). Keep it short; detail lives in the skills.

## What this repo is

A Playwright + TypeScript functional automation framework for UI and API
testing. Everything project-specific is data:

- `config/project.json` - the client project: UI/API on/off, auth strategy,
  locator-source order, OpenAPI spec, layout, tags.
- `config/environments/<env>.json` - URLs and timeouts (no secrets). `TEST_ENV` picks one.
- `.env` / CI secrets - `APP_USERNAME`, `APP_PASSWORD`, `API_TOKEN`.
- `governance/ai-policy.md` - binding AI rules. `governance/dsl-schema.json` - the test-case DSL.

## Commands

| Task | Command |
| --- | --- |
| Type-check | `npm run typecheck` |
| Framework self-tests | `npm run test:meta` |
| Environment health gate | `npm run test:smoke` |
| API / UI suites | `npm run test:api` · `npm run test:ui` (add `-- <file>` for one spec) |
| Validate DSL | `npm run dsl:validate -- <file>` |
| API coverage vs OpenAPI | `npm run api:inventory` |
| Manual test case coverage | `npm run tc:coverage` |
| Static script review | `npm run review-scripts -- <paths>` |
| Triage a failed run | `npm run heal-analyze` |
| Known fix for an error | `npm run lookup-fix -- "<error text>"` |
| Record a hand fix | `npm run learn-capture -- --worktree --write --why "<what was wrong>"` |
| Source locators | `npm run extract-html -- <page>.html` · `npm run crawl -- <route>` · Playwright MCP |
| Regenerate Claude agents/commands + manifests | `npm run ai:sync` |
| **Definition of done for AI output** | `npm run verify-generated -- --tc <id> --agent <agent>` (or `--op <operationId>`) |
| Prove locators on the live page | `npm run locator-probe -- <page>` (`--check` offline) |
| Agent evals | `npm run evals -- --runner <claude\|copilot\|replay>` |
| Is a learned pattern helping? | `npm run learn-efficacy` · `npm run learn-prune` · `npm run learn-feedback` |
| Team memory: what already covers this? | `npm run spider:match -- "<scenario>"` (or the `spider_match` MCP tool) |
| Team memory: refresh from the code / validate | `npm run spider:harvest -- --write` · `npm run spider:check` |

## Code conventions (non-negotiable)

1. Specs import `test` / `expect` from `src/fixtures`, never from `@playwright/test`.
2. UI: Page Objects extend `BasePage` and use only `act()` / `verify()` / `open()`;
   locators live in `src/locators/<page>.locators.json` (primary + fallbacks);
   specs never call `page.locator()`.
3. API: resource clients in `src/api/clients/` (one method per operationId);
   assert `toHaveStatus` → `toMatchContract` → business fields → side effect.
4. No hardcoded hosts, credentials or tokens; navigation and API paths are relative.
5. No `waitForTimeout`/sleeps, `force: true`, `networkidle`, raised global
   timeouts, swallowed errors, weakened or deleted assertions.
6. Every action that changes state is followed by a verification of its effect.
7. Tags: `@ui`/`@api`, `@smoke`/`@regression`, `@tc:<TestCaseId>`, `@op:<operationId>`.
8. Test data from `test-data/` via the `testData` fixture; unique values via
   `uniqueName()`; tests clean up what they create.
9. Don't edit generated files: `.claude/agents/*` (and their `.manifest.json`) and
   `.claude/commands/*` that carry a GENERATED marker, and `references/learned-patterns.md` in skills.
10. **AI output is marked and gated.** A spec an agent writes carries `@generated` in its
    describe title. Its review is stricter (warning rules become errors), and it is done only
    when `npm run verify-generated` passes. That gate type-checks, reviews, checks DSL
    traceability and the locator probes, and runs the spec twice with retries off. It also
    writes `output/handoff/<id>.json`, which is committed with the change and goes stale if
    the files are edited afterwards. A person removes `@generated` only when taking ownership
    of the file.
11. **Never guess a locator.** If one can't be sourced and proven by the probe,
    locator-strategist writes `output/dsl/testcases/<name>.blocked.json` and the chain stops.

## Team memory (Spider)

`spider/` is the team's shared memory, kept as markdown and reviewed in PRs: the applications
under test, environments (by name), test-data approach, people to ask, past packs, decisions,
and `catalogue.md` - every reusable function, page object and fixture, generated from the code.
Both assistants reach it through the `spider` MCP server or `npm run spider -- <command>`
(skill: `.claude/skills/spider`, source and local patches: `vendor/spider/`).

- **Before writing a new page object method, helper, fixture or API client method**, run
  `spider_match` and reuse what exists. script-generator and api-test-generator must.
- **At the end of a task**, offer once to remember what's worth keeping (`/remember`,
  `/log-gotcha`); write only after the person confirms.
- **Never store secrets or personal data** - `spider add` refuses them and `npm run spider:check`
  fails CI if any get in. Store where a secret is kept, not the value.
- Spider does not generate tests: new tests go through the agent chain below. Engineers' hand
  fixes to generated tests still go to the learning loop (`learn-capture`), not to Spider.
- After changing reusable code, refresh the catalogue: `npm run spider:harvest -- --write`.

## The agent chain

`step-parser → locator-strategist → script-generator (+ api-test-generator)
→ script-reviewer → stabilizer`, plus `healer` (failure triage) and
`skill-curator` (improvement loop). Definitions live once in `.github/agents/`;
Claude Code gets generated copies in `.claude/agents/`. Skills live once in
`.claude/skills/` and both assistants load them.

## Who does what - Claude Code and Copilot lanes

Both assistants can run every agent. Use each where it is strongest:

| Work | Default lane | Why |
| --- | --- | --- |
| Inline completion while hand-writing a spec or page object | Copilot | In-editor, instant |
| One test case, interactively, inside VS Code | Copilot Chat (`/convert-testcase`) or Claude Code | Engineer's preference |
| Batch conversion of many test cases (`/convert-batch`) | Claude Code | Long-running, parallel subagents, large context |
| API suite from an OpenAPI spec (`/generate-api-tests uncovered`) | Claude Code | Reads the whole contract and many files at once |
| Stabilizing a red suite / healing many failures | Claude Code | Runs the suite, reads traces, iterates in the terminal |
| Framework changes across `src/core`, `src/api`, config | Claude Code | Multi-file refactors with tests |
| Issue → pull request without a person in the IDE | Copilot coding agent | Native GitHub issue assignment |
| PR review comments | Copilot code review, plus `/review-scripts` | Native on github.com; deterministic rules first |
| Skill curation (`/curate-skills`), coverage reports (`/coverage-report`) | Claude Code | Reads reports + skills, proposes diffs |

Rule for both: a person reviews and merges every change (`governance/ai-policy.md`).
A PR that adds or changes `@generated` specs carries a `Handoff-Note:` block (agent,
verified date, tests run, unresolved). The PR template has it and `ai-pr.yml` checks
it. The same note is used when one assistant hands work to the other.
