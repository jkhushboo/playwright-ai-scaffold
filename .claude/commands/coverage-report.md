---
description: Report what is and isn't automated - manual test cases, API operations, last run health - and recommend what to automate next.
---

Hand-written, Claude Code only.

1. Run `npm run tc:coverage -- --json` and `npm run api:inventory -- --json`.
2. If `test-results/results.json` exists, run `npm run heal-analyze` for the last run's health.
3. Write `docs/coverage-report.md` with: totals, uncovered test cases (with their priority
   from the source file, if stated), uncovered API operations, tags that point at nothing
   (`taggedButNotInInbox`, `unknownTags`), and the last run's verdict.
4. Recommend the next 5 items to automate, highest value first, and say which command
   would do each (`/convert-testcase`, `/convert-batch`, `/generate-api-tests`).
