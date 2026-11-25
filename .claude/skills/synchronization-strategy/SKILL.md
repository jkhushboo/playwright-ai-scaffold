---
name: synchronization-strategy
description: Waiting, timing, and retry semantics for generated Playwright code - when to trust auto-waiting, when an explicit wait is justified, and what never to do. Use whenever script-generator writes an action/verification, and whenever stabilizer diagnoses a timing-related failure.
user-invocable: true
---

# Synchronization Strategy

Most flakiness in UI automation traces back to timing, not logic. This skill is
the standard every generated action and verification follows, so
`stabilizer` isn't repeatedly hand-fixing the same category of problem.

## When to use

Use this skill whenever `script-generator` writes or validates an action or
verification, and whenever `stabilizer` diagnoses a timing-related failure.
Use it when deciding whether Playwright auto-waiting is enough, whether an
explicit condition is justified, or whether a failing wait needs a more precise
diagnosis.

## Prerequisites

- The relevant Playwright action or assertion must have a real readiness signal:
  a locator state, destination URL, visible result, or network/event outcome.
- Treat repository policy as authoritative: never use fixed sleeps, networkidle,
  force, raised global timeouts, or swallowed errors as synchronization fixes.

## Steps

1. **Prefer Playwright's auto-waiting.** Its built-in actionability checks
   (visible, stable, enabled, receives events) already wait before `click`,
   `fill`, `check`, `select`, `hover`, and `press`. Never add a manual
   `waitForTimeout()`/`sleep()` before an ordinary action.
2. **Identify the readiness signal.** Choose a specific locator state, destination
   URL, web-first assertion, or the eventual result of an async side effect.
3. **Add only a targeted wait when justified.** Use a locator-specific wait or
   web-first assertion rather than a global timeout increase.
4. **Register URL, response, request, popup, or event waits before the action
   that triggers them.** Await navigation or the promise and verify the
   destination state afterward.
5. **Capture evidence before changing the wait.** Use the trace, video, and
   relevant request/response timing for a timing-related failure. Distinguish
   a locally reproducible timing issue from server load or environment timing.
6. **Verify the result, not merely elapsed time.** Follow state-changing actions
   with an assertion for the visible or data outcome they produce.

## Default: trust Playwright's auto-waiting

Playwright's built-in actionability checks (visible, stable, enabled,
receives events) already wait before `click`, `fill`, `check`, `select`,
`hover`, and `press`. **Do not** add a manual `waitForTimeout()`/`sleep()` before
a normal action - that is the single most common timing issue to strip out of a
generated script during stabilization, and it should not have been there to
begin with.

## When an explicit wait is justified

- **A known-slow element.** When an element is known to render slowly
  under load (longer than the default expect timeout), use
  a **targeted** `locator.waitFor({ state: "visible", timeout: ... })` on
  that specific element, not a global timeout increase - a global increase
  hides slow-render regressions everywhere instead of surfacing them where
  they actually happen.
- **A navigation or full page load** - register `page.waitForURL()` before the
  action that triggers navigation, and pair it with a web-first assertion on a
  visible landmark in the destination state.
- **An async side effect with no visible loading indicator** - if the UI
  gives no signal that something is in flight (no spinner, no disabled
  button), wait on the *result* becoming true (`expect.poll` or
  `locator.waitFor` on the eventual state), never a fixed delay guessed to
  be "long enough."
- **A response, request, popup, download, or event** - register the wait before
  the triggering action. Then await the promise and verify the observable result.

URL and event waits must be registered before the action that may produce
them. If the event arrives first, a wait registered afterward may race or
time out even though the application behaved correctly.

## Conventions / rules

- Never `page.waitForTimeout(n)` as a fix for a flaky step - it is
  a guess that either wastes time (n too large) or does not fix the real
  problem (n too small, intermittently).
- Never use `waitForLoadState("networkidle")` or a
  `waitUntil: "networkidle"` navigation option. Network idle may never settle
  on apps with polling, websockets, or analytics, and it does not prove that
  the user can see the result.
- Never widen `expect.timeout` or the global test `timeout` in
  `playwright.config.ts` to make a specific flaky step pass - that is a
  synchronization-strategy violation masquerading as configuration; fix the
  specific wait.
- Never assume a configured Playwright retry fixes a synchronization problem -
  a retry that passes on attempt two without any code change is an
  `execution-stabilization` quarantine candidate, not evidence the
  synchronization was fine.
- Never use `{ force: true }` to skip readiness checks. Find and wait for the
  real actionability condition instead.
- Never branch on a one-time `await locator.isVisible()` check as if it were a
  retrying assertion. Make setup deterministic or explicitly wait for the
  optional state with a justified targeted timeout.
- Never use `waitForSelector` or `waitForNavigation` when a locator wait,
  web-first assertion, or destination URL can express the expected state.
- Never start a response, request, popup, download, or event wait after the
  triggering action.

## Diagnosing a timing failure

When `stabilizer` sees a failure that looks timing-related (element not
found/not actionable, intermittent across runs, passes on manual re-run),
capture the evidence Playwright already gives you before guessing at a fix:
trace, video, and request/response timing on the relevant API call.
Check whether failures cluster by time of day or load - a locally-reproducible timing issue and a
server-load timing issue need different fixes, and treating one as the
other wastes a stabilization cycle.

## When this needs to change

If `analyze-skills` shows `synchronization-strategy` corrections
clustering around one page, one component type (e.g. a specific dropdown
that's always slow), or one time-of-day window, that is a signal for a more
specific rule here - not a one-off wait bolted onto a single test. Log it,
and let `skill-curator` fold the pattern back into this skill.

## Learned patterns

Read [references/learned-patterns.md](./references/learned-patterns.md) when writing a wait or diagnosing a timing failure. It holds waits engineers put in by hand: sleeps replaced by conditions, response and URL waits - fixes that recurred across several files and engineers and were approved by a reviewer (generated by `npm run learn-publish`; do not edit it by hand). Treat it as part of this skill.

If you hit a problem it does not cover, run `npm run lookup-fix -- "<problem>"`. After you fix it by hand, record the fix with `npm run learn-capture -- --worktree --write --why "<what was wrong>"` so it can become a pattern (see the **fix-knowledge-base** skill).

## Validation

Before considering a synchronization fix complete, verify that:

- No fixed sleep or timeout is used to guess when the application is ready.
- No networkidle wait or option remains in the generated UI code.
- No global or per-step timeout was raised merely to conceal a flaky wait.
- No `{ force: true }`, legacy selector/navigation wait, or one-time visibility
  branch remains without a documented justified use.
- URL, response, request, popup, download, or event waits are registered before
  the triggering action.
- Every navigation or state-changing action is followed by an assertion on the
  destination state or visible outcome.
- The relevant static review passes, and the test passes repeatedly with
  retries disabled.

## Examples

**Normal action:**

```ts
await page.getByRole("button", { name: "Save" }).click();
await expect(page.getByText("Saved")).toBeVisible();
```

**Navigation:**

```ts
await Promise.all([
  page.waitForURL("/dashboard"),
  page.getByRole("link", { name: "Dashboard" }).click(),
]);
await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
```

**Asynchronous response:**

```ts
const response = page.waitForResponse((request) =>
  request.url().includes("/api/save") && request.request().method() === "POST");
await page.getByRole("button", { name: "Save" }).click();
await response;
await expect(page.getByText("Saved")).toBeVisible();
```

This response example starts the promise before the click. If the visible result
is also sufficient, prefer the landmark assertion over an extra API wait.

## Changelog

- 2026-11-25: Removed networkidle as an accepted wait, added the repository
  workflow and validation checks, and covered wait registration and reviewer rules.
- 2026-10-12: Added a Learned patterns section pointing to the generated references/learned-patterns.md (fix-knowledge-base loop).
- 2026-09-22: Initial version.
