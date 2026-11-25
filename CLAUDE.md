# CLAUDE.md

@AGENTS.md
@governance/ai-policy.md

## Claude Code specifics

- **Subagents** are in `.claude/agents/` (generated from `.github/agents/` by
  `npm run ai:sync` - edit the `.github` source, never the generated file).
  Subagents can't start other subagents: you, the main session, run the chain
  by delegating each step in order and passing along each handoff note.
- **Run independent work in parallel.** Converting several test cases, or
  generating API tests for several resources, is one subagent per item in a
  single message. Steps of one test case stay sequential.
- **Slash commands** are in `.claude/commands/`: the generated ones mirror the
  Copilot prompts (`/convert-testcase`, `/generate-api-tests`, `/heal-failures`,
  `/review-scripts`, `/lookup-fix`, `/capture-fix`, `/curate-skills`,
  `/generate-docs`); `/convert-batch`, `/coverage-report` and `/onboard-project`
  are Claude-only.
- **Playwright MCP** is configured in `.mcp.json` (server `playwright`); tools
  appear as `mcp__playwright__*`.
- **Spider team memory** is the `spider` server in `.mcp.json` (`mcp__spider__*`; read tools
  are pre-approved, writes ask). Start `claude` from the repo root so it finds `spider/`.
  Commands: `/recall`, `/remember`, `/log-gotcha`, `/spider-harvest`, `/spider-export`,
  `/spider-import`.
- **Done = the gate passes.** For generated tests: `npm run verify-generated -- --tc <id> --agent <agent>`
  (or `--op <operationId>`). It writes `output/handoff/<id>.json`; commit it with the change and put a
  `Handoff-Note:` in the PR description. For other changes: `npm run typecheck`, the specs you
  touched, and `npm run review-scripts -- <files>`. Report what you ran and the result.
- **When you fix a test by hand**, record it for the learning loop:
  `npm run learn-capture -- --worktree --write --why "<what was wrong>"`.
- **After editing anything in `.github/agents/` or `.github/prompts/`**, run
  `npm run ai:sync` and commit both sides.
