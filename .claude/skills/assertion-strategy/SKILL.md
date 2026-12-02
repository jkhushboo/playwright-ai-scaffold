---
name: assertion-strategy
description: How to turn a verified expected result into the right Playwright expect() call - matcher choice, soft vs. hard assertions, and what not to assert on. Use whenever script-generator writes the verify step of a Page Object action.
user-invocable: true
---

# Assertion Strategy

This is the code-level half of checking a step's outcome. The
**verification-strategy** skill decides *what counts as proof* a step
succeeded; this skill decides *how to write that proof as an assertion*.
Apply both - a well-chosen matcher on the wrong signal is still a bad test.

## When to use

Use this skill when writing or reviewing a Page Object verify step. Pair it with `verification-strategy`: that skill determines what proves the expected result; this skill determines how to express that proof as an assertion.

## Prerequisites

- Start with an expected result that `verification-strategy` has confirmed is checkable.
- Use the existing Page Object `verify()` contract and consult `references/learned-patterns.md` before writing an assertion.

## Steps

1. **Choose a matcher.**

   - **Visibility** (`toBeVisible`) for "did the right element appear" - the
     default for anything the DSL's expected result describes as "X is shown."
   - **Text content** (`toContainText`, not `toHaveText`) unless the DSL result
     specifies exact wording - `toContainText` tolerates surrounding
     whitespace/punctuation changes that aren't the point of the test;
     `toHaveText` is for when exact wording genuinely matters (a specific error
     code, a formatted total). In this scaffold, `BasePage.verify()` defaults
     to `toContainText` for exactly this reason - pass `{ exact: true }`, or a
     `RegExp` as `expected`, to opt a specific step into `toHaveText` instead.
     Choose per step, not per page: two verify() calls on the same page can
     legitimately want different matchers.
   - **Value** (`toHaveValue`) for form fields after a fill/select, not text
     content - this also implicitly verifies the field accepted the input, not
     just that you called `.fill()`.
   - **Count** (`toHaveCount`) for list/table row assertions - assert the
     number of results, then assert content on a specific row, not both loosely.
   - **State** (`toBeEnabled`, `toBeChecked`, `toBeDisabled`) for anything the
     DSL result frames as a state change rather than new content appearing.

2. **Choose hard or soft assertions.**

   Use a hard assertion (the default `expect()`, which stops the test) for
   anything that makes the rest of the test meaningless if it's wrong - for
   example, failing to reach the expected page. Use `expect.soft()` only when
   multiple independent things are being checked in one step and a failure in
   one shouldn't hide failures in the others (for example: checking three
   summary fields on a confirmation page) - and always follow a block of soft
   assertions with a final hard check (or rely on Playwright's end-of-test soft
   assertion summary) so a soft failure still fails the run.

3. **Apply the validation checks and conventions below.** Use the positive-signal and non-redundancy checks in `## Validation` and preserve the prohibitions in `## Conventions / rules`.

## Examples

The following calls are verified in `src/pages/LoginPage.ts`, `src/pages/OrangeHrmLoginPage.ts`, and `src/pages/DashboardPage.ts`; they illustrate separate Page Object assertions:

```ts
await this.verify("App_NavShell", "assertVisible");
await this.verify("Login_TextError", "assertText", message, { exact: true });
await this.verify("Dashboard_ItemsTable", "assertText", name);
```

`BasePage.verify()` maps these calls to `toBeVisible`, `toHaveText` for exact wording, and `toContainText` by default; `assertValue` maps to `toHaveValue`. For collection size and control state, select the matching Playwright matcher:

| Assertion goal | Matcher |
|---|---|
| Collection size | `toHaveCount(n)` |
| Enabled state | `toBeEnabled()` |
| Disabled state | `toBeDisabled()` |
| Checked state | `toBeChecked()` |

## Validation

- Confirm a positive-path assertion checks the actual expected outcome, not just the absence of an error.
- Confirm an action's result is asserted rather than redundantly checking that the clicked element exists.
- Follow a block of soft assertions with a final hard check or rely on Playwright's end-of-test soft assertion summary so a soft failure still fails the run.

## Conventions / rules

- NEVER assert "no error is shown" as the only check for a positive-path step; pair it with a positive assertion of the actual expected outcome (see `verification-strategy`).
- NEVER re-assert something locator resolution already guarantees; assert the result of the action, not the element just clicked.
- NEVER assert on exact pixel positions, computed CSS values, or class names that are implementation detail rather than what the DSL result actually describes; these break on refactor and tell a reviewer nothing about product correctness.

## When this needs to change

If `analyze-skills` shows repeated `assertion-strategy` corrections
clustering around one matcher (for example, `toHaveText` failing on minor
whitespace differences across environments), that's a signal to change the
default guidance here, not to keep patching individual generated tests -
log the correction, and let `skill-curator` propose the update with the
pattern that kept recurring.

## Learned patterns

Read [references/learned-patterns.md](./references/learned-patterns.md) when writing an assertion. It holds assertions engineers added or strengthened by hand - fixes that recurred across several files and engineers and were approved by a reviewer (generated by `npm run learn-publish`; do not edit it by hand). Treat it as part of this skill.

If you hit a problem it does not cover, run `npm run lookup-fix -- "<problem>"`. After you fix it by hand, record the fix with `npm run learn-capture -- --worktree --write --why "<what was wrong>"` so it can become a pattern (see the **fix-knowledge-base** skill).

## Changelog

- 2026-10-12: Added a Learned patterns section pointing to the generated references/learned-patterns.md (fix-knowledge-base loop).
- 2026-09-22: `BasePage.verify()` gained an `{ exact: true }` option (and
  RegExp support) so a step can opt into `toHaveText` without changing the
  default - added after an architecture review flagged that the default
  had no escape hatch for exact-wording cases.
- 2026-09-22: Initial version.
