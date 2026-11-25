# Copilot instructions

The full rulebook for every AI assistant in this repo is [AGENTS.md](../AGENTS.md) -
read it; this file only adds what is specific to GitHub Copilot. The binding AI
policy is [governance/ai-policy.md](../governance/ai-policy.md).

- **Agents** are in `.github/agents/` and **prompt files** in `.github/prompts/` -
  these are the source of truth for both assistants. After changing one, run
  `npm run ai:sync` so the Claude Code copies in `.claude/agents/` and
  `.claude/commands/` stay identical (CI fails otherwise).
- **Skills** are in `.claude/skills/` (Copilot discovers this folder too). Load the
  skill an agent names instead of re-deriving its rules.
- **Playwright MCP** is configured in `.vscode/mcp.json` (server `playwright`).
- **Spider team memory** (`spider/`) is the `spider` server in `.vscode/mcp.json`. Before
  answering about past work, apps under test, flaky tests or reusable code, use `spider_match` /
  `spider_find` / `spider_read`; before writing a new helper, run `spider_match` and reuse what
  exists. Offer once at the end of a task to remember what's worth keeping (`/remember`,
  `/log-gotcha`), and write only after confirmation. Never store credentials, tokens or personal
  data. Spider does not generate tests - use the agent chain (AGENTS.md).
- **Inline suggestions** in `tests/**` and `src/pages/**` must follow the path rules in
  `.github/instructions/` - fixtures import, Page Objects only, no sleeps, no
  hardcoded data.
- **Coding agent (issues → PRs):** the environment is prepared by
  `.github/workflows/copilot-setup-steps.yml`. Tests you generate carry `@generated` and
  are done only when `npm run verify-generated -- --tc <id> --agent <agent>` passes; commit
  `output/handoff/<id>.json` and fill the `Handoff-Note:` block of the PR template
  (`ai-pr.yml` checks both).
- For long multi-file jobs (batch conversion, whole API suites, stabilizing a red
  suite) the team's default is Claude Code - see the lanes table in AGENTS.md.
