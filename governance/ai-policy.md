# AI usage policy for test automation

Applies to every AI assistant working in this repository - Claude Code, GitHub
Copilot (IDE chat, inline, cloud agent, code review) and any future tool. The
agents, skills and prompts reference this file; keep it short and binding.

## 1. Humans approve, AI proposes

- Every AI-generated or AI-modified test reaches `main` only through a pull
  request reviewed by a named engineer. No auto-merge of generated tests.
- Only a person approves learned patterns (`npm run learn-approve`) and skill
  changes (`.claude/skills/**`). Agents may propose, never approve.

## 2. Data handling

- Never paste production data, customer PII, real credentials or tokens into a
  prompt, a test case, a DSL file, test data or a learning record.
- Secrets live in `.env` (git-ignored) or CI secrets; test data refers to them
  as `${ENV:VAR}`. Generated code reads them through `src/config/settings.ts`.
- The same applies to the team memory in `spider/`: it holds pointers ("token in the CI secret
  API_TOKEN"), never values, and no personal data beyond names and roles. `spider add` refuses
  secret- and PII-shaped text and `npm run spider:check` fails CI on any that gets in.
- Use only AI tools and accounts approved by the client for this repository.
  Respect the client's data-residency and retention rules for each tool.

## 3. Tests must stay honest

- Do not weaken, delete or skip an assertion to make a test pass. A failing
  test is either a product defect (report it), an environment problem (report
  it) or a test defect (fix the cause).
- No `waitForTimeout`/sleeps, `force: true`, `networkidle`, raised global
  timeouts or swallowed errors as fixes (synchronization-strategy skill).
- No invented locators: every selector comes from an HTML source, a validated
  crawl or the live DOM via the Playwright MCP server.
- Steps that cannot be automated are kept as `// MANUAL:` notes, not faked.

## 4. Gates, not just instructions

- Every file an AI assistant generates carries `@generated` and must pass
  `npm run verify-generated`. That runs type-checking, the stricter review, DSL
  traceability, locator probes and two runs with retries off. The resulting
  handoff artifact is committed. CI rejects generated specs without a passing,
  current handoff, as well as generated specs that are flaky or quarantined
  without `// heal-accepted: <reason>`.
- Agent definitions and skills change only with a measured effect. The eval
  suite (`evals/`) runs on PRs that touch them, and learned patterns are
  measured after approval (`learn-efficacy`). Retiring a pattern is a named
  person's decision.

## 5. Traceability

- Every generated spec carries `@tc:<TestCaseId>` (UI) and/or
  `@op:<operationId>` (API) so coverage can be reported back to the source.
- The AI assistant names what it changed and why in the PR description.

## 6. Scope

- Assistants edit only the files the task needs. Framework code under
  `src/core/`, `src/config/`, `src/learning/`, `src/healer/`,
  `src/reviewer/` changes only when the task is a framework change, and those
  PRs need the automation lead's review.
