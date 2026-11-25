# Local patches to Spider

Vendored from Spider (MIT, Abhilash Giridharan), upstream commit `c527fc3`
("Add memory kits"), into playwright-ai-scaffold. This folder is the **source**;
`npm run spider:sync` copies the skill into `.claude/skills/spider/` and the
prompts into `.github/prompts/`, and `npm run spider:sync -- --check` (CI) fails
if the installed copy drifts. Edit here, never in `.claude/skills/spider/`.

Every changed line in the Python is marked `[local patch]`. Tests for the
patches are in `tests/test_local_patches.py`; the upstream tests still run
(`npm run spider:test`).

| # | Change | Why |
| --- | --- | --- |
| 1 | Removed `skills/spider-pack-builder/` and `vscode/prompts/new-pack.prompt.md` | It generated tests outside the agent chain, so they skipped `@generated` and `verify-generated`. New tests go through `/convert-testcase`, `/convert-batch`, `/generate-api-tests`. |
| 2 | Removed `install_vscode.py`, `tests/test_vscode.py`, `.github/` | Replaced by `scripts/spider/sync.ts`, which installs into `.claude/skills/` (read by Copilot and Claude Code), registers the MCP server in both `.vscode/mcp.json` and `.mcp.json`, and is checked in CI. |
| 3 | `scripts/guard.py` (new); used by `spider.py add`, `check`, `kit.py` export/import, `catalogue.py` | "Never store" was enforced only by the LLM's instructions. Now `add` refuses secrets and personal data (keys, tokens, JWTs, private keys, connection strings, `password: value`, URLs with credentials, e-mail, card and phone numbers), `check` reports any already stored (CI fails), kits leave such lines out, and the catalogue drops such doc comments. |
| 4 | `spider_mcp.py`: `spider_harvest`, `spider_export`, `spider_import` only accept paths inside the workspace (`SPIDER_ROOT`, else the working folder) | An agent could otherwise read or write anywhere on the machine through the MCP tools. |
| 5 | `spider.py parse_value`: only ` #` starts a comment | A name such as "C# API tests" was saved as "C". |
| 6 | `harvest.py`: skips `.claude/` and `vendor/`; reads `<web>/harvest-ignore`; prunes skipped folders while walking; specs in `api/`, `utils/` etc. are tests, not clients/helpers; a refused strand is reported, not fatal | Harvest listed our `tests/api/*.spec.ts` as API clients, counted eval samples as tests, and walked all of `node_modules`. |
| 7 | `roles/test-automation-engineer.md`: "Start a new pack" points at the agent chain | Follows from 1. |
| 8 | `tests/test_kit.py`: the legacy e-mail line is written to the file directly | `add` now refuses it (3); export must still scrub it. |

Updating Spider: copy the new upstream over this folder, re-apply the patches
(search for `[local patch]` in the old copy), run `npm run spider:test`, then
`npm run spider:sync`.
