---
description: Run the full manual-to-automated pipeline for one test case, end to end.
argument-hint: fileName env (e.g. TC-1042.md qa)
---

Convert `${input:fileName}` into a stable, production-ready automated test.

Run this as a chain, in order, handing off between agents rather than doing
the work yourself:

1. `#step-parser` - parse `testcases/inbox/${input:fileName}` into
   `output/dsl/testcases/<name>.dsl.json` (`<name>` = the file name without its
   extension; validate with `npm run dsl:validate`).
2. `#locator-strategist` - enrich that DSL file with real, validated
   locators (sources in the order configured in `config/project.json`).
3. `#script-generator` - generate Page Objects, locator files, test data and
   the spec into the repo layout, for environment `${input:env}`. If the
   test case has API steps, `#api-test-generator` writes the API parts.
4. `#script-reviewer` - statically review the generated scripts (waits,
   verifications, test data, locators) and fix what is safe, before running.
5. `#stabilizer` - run it, diagnose failures with `heal-analyze`, fix
   anything that is the test's fault, and report the result.

Stop and report back if any step fails validation (schema, locator
resolution, or a test that can't be stabilized after a real fix attempt) -
don't silently continue to the next step on a known-bad artifact. In particular,
if `output/dsl/testcases/<name>.blocked.json` exists after step 2, the chain is
blocked: report its contents and stop.

Done means `npm run verify-generated -- --tc <testCaseId> --agent <agent>` passes
and wrote `output/handoff/<testCaseId>.json`; include its result and a
`Handoff-Note:` (see `.github/pull_request_template.md`) in the PR description.
