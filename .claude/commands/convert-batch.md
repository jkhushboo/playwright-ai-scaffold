---
description: Convert many manual test cases in parallel - one agent chain per test case - then review and stabilize the batch.
argument-hint: "env [glob] (e.g. qa, or qa TC-10*)"
---

Hand-written, Claude Code only (no Copilot equivalent: it relies on parallel subagents).

Arguments: environment and optional file glob from `$ARGUMENTS` (default glob: every
file in `testcases/inbox/` that `npm run tc:coverage -- --json` reports as not automated).

1. Run `npm run tc:coverage -- --json` and build the list of test cases to convert.
   Show me the list and the count before starting; if more than 10, propose batches of 10.
2. For each test case, **in parallel** (one message, several Agent calls), run the
   `step-parser` subagent, then for each DSL that validates (`npm run dsl:validate`),
   the `locator-strategist` subagent. Group test cases that touch the same screen so one
   locator-strategist pass serves them (avoids two agents editing one locator file).
3. Run `script-generator` (and `api-test-generator` for API steps) per test case - in
   parallel only for test cases that don't share a Page Object or locator file.
4. One `script-reviewer` pass over everything generated, then one `stabilizer` pass
   running the new specs together.
5. Gate each test case: `npm run verify-generated -- --tc <id> --agent script-generator`. A
   test case is done only when it passes. Any `*.blocked.json` from locator-strategist stops
   that test case; report it and do not work around it.
6. Report a table: test case → spec file → verify-generated result (pass / fail and why /
   blocked), plus `npm run tc:coverage` before and after. Draft the PR description's
   `Handoff-Note:` block. Don't commit; leave the diff for review.
