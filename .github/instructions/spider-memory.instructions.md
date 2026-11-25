---
description: 'Spider: reuse team memory whenever tests or test helpers are written or changed'
applyTo: 'tests/**,src/pages/**,src/locators/**,src/api/**,src/fixtures/**,src/utils/**,src/core/**,test-data/**'
---
<!-- installed by npm run spider:sync from vendor/spider - edit there, then re-run. -->
This repo has a Spider team memory in `spider/`. Use it every time you write or change a test, page object, fixture or helper, whether or not a slash command was used.

Before writing code:

1. Describe the scenario in plain words and run `spider_match` (or `npm run spider -- match spider "<scenario>"`). Read what it returns: patterns, gotchas, and existing functions, page objects and fixtures from the capability catalogue.
2. Use what exists. Extend an existing page object, fixture or helper rather than writing a new one. Only write a new helper when nothing in the catalogue fits, and say so.
3. Follow the conventions on the framework thread (locators, waits, assertions, tags, naming, folder layout), and apply known gotcha fixes instead of rediscovering them.
4. Tell the engineer which existing code you reused, in one short line.

After the task, offer once to remember anything new: helpers or page objects you created or changed, fixes for failing or flaky tests, workarounds, and techniques that took several attempts. Add doc comments to new functions so harvest can catalogue them.

Never put credentials, tokens or real customer data in tests or memory.

This does not replace the repo's rules: generated tests still go through the agent chain, carry `@generated` and are done only when `npm run verify-generated` passes (AGENTS.md).
