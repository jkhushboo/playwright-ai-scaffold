---
description: Point this scaffold at a new client project - config, environment, auth, locator sources, first smoke run - asking only for what can't be discovered.
argument-hint: "client-name env base-url [api-base-url] [openapi-path]"
---

Hand-written, Claude Code only. Inputs: `$ARGUMENTS`.

1. Ask me (one question at a time, only if not in the arguments or discoverable): UI, API or
   both; UI login type (form / SSO-MFA → storage-state / none); API auth (bearer token
   endpoint / API key / basic / none); OpenAPI spec location; whether we have the front-end
   repo or HTML exports (→ `htmlSourcePath`); the test case id format and tool.
2. Run `npm run qe:init -- ...` with those answers (`--dry-run` first, show me the result).
3. Tell me which secrets to put in `.env` (never ask me to paste them into chat).
4. Run `npm run test:smoke`. If it fails, run `npm run heal-analyze` and explain whether it is
   reachability, auth, or the health-check page's placeholder locators.
5. For the health-check page, source locators (`npm run extract-html` or `npm run crawl`, then the
   Playwright MCP server to confirm), write `src/locators/<page>.locators.json`, re-run smoke.
6. If an OpenAPI spec was given: `npm run api:inventory` and propose the first resource to cover.
7. Summarize what changed, and list the demo-app removal steps from the README for later.
