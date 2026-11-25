# Assertion-Strategy Remediation Analysis

**Scope:** Findings AS-01–AS-05 from the interim findings register.  
**Baseline score:** 76/100, Grade B (provisional; unchanged).  
**Status:** Analysis only. No remediation has been implemented.

## AS-01 — Await requirement is not stated directly

- **Severity / classification:** Medium; genuine functional gap.
- **Applicability:** UI and API assertions in generated/custom repository tests.
- **Current issue and evidence:** The matcher guidance describes web-first assertions without explicitly saying every assertion call must be awaited ([SKILL.md](../../.claude/skills/assertion-strategy/SKILL.md:14)). The static reviewer rejects unawaited web-first assertions as `VER-004` ([rules.md](../../.claude/skills/script-review/references/rules.md:22)); `BasePage.verify()` awaits its matcher calls ([BasePage.ts](../../src/core/BasePage.ts:94)).
- **Impact:** A generated assertion may not wait for the condition and can let a test finish before the assertion is evaluated.
- **Recommended remediation / how:** **Fix now.** Add a direct rule and concise form such as `await expect(locator).toBeVisible()` for web-first assertions. Clarify separately which custom API matchers return synchronous assertion results if relevant; do not overgeneralize.
- **Affected components / cross-skill impact:** `script-generator`, `script-review`, UI/API assertion examples. **Confirmed** reviewer alignment; no framework change needed.
- **Validation:** Confirm the instruction matches `VER-004`, examples await all web-first matchers, and the static review still flags an intentionally unawaited example.
- **Priority / recommendation:** High; **Fix now**.

## AS-02 — Scaffold DSL and native Playwright matcher boundaries are unclear

- **Severity / classification:** Medium; genuine framework-coverage/documentation gap.
- **Applicability:** Scaffold UI code; native matcher guidance also applies to direct specs and Page Objects.
- **Current issue and evidence:** The skill discusses matchers such as count/state/text but does not distinguish DSL verification actions from direct Playwright assertions ([SKILL.md](../../.claude/skills/assertion-strategy/SKILL.md:30)). The DSL accepts only `assertText`, `assertVisible`, and `assertValue` ([dslTypes.ts](../../src/generator/dslTypes.ts:18)); `BasePage.verify()` implements those actions ([BasePage.ts](../../src/core/BasePage.ts:84)). Native Playwright matchers remain available in code through repository fixtures ([fixtures/index.ts](../../src/fixtures/index.ts:18)).
- **Impact:** A generator could incorrectly assume a native matcher is a DSL action, or avoid a valid native assertion because it is not exposed by `BasePage.verify()`.
- **Recommended remediation / how:** **Fix now.** Add a short boundary note: DSL `verify()` has its current three actions; use native `expect()` in the Page Object/spec for other supported matcher needs, following repository conventions. Do not describe native capabilities as unsupported.
- **Affected components / cross-skill impact:** `dslTypes`, `BasePage`, `script-generator`, `verification-strategy`, DSL governance. **Confirmed** documentation boundary; implementation need not change.
- **Validation:** Check the wording against `dslTypes.ts` and `BasePage.ts`; confirm no matcher supported directly by Playwright is labeled unavailable.
- **Priority / recommendation:** High; **Fix now**.

## AS-03 — Soft assertions lack explicit independent/non-gating wording

- **Severity / classification:** Low; optional improvement, no confirmed functional risk.
- **Applicability:** UI assertions.
- **Current issue and evidence:** The skill limits `expect.soft()` to multiple independent checks where one should not hide others and requires a final hard check or Playwright's end-of-test summary ([SKILL.md](../../.claude/skills/assertion-strategy/SKILL.md:35)). The reviewer flags absence-only assertions and weak verification but does not impose a separate soft-assert rule ([rules.md](../../.claude/skills/script-review/references/rules.md:19)).
- **Impact:** Adding an explicit phrase could reinforce appropriate usage, but current guidance already makes soft failures fail the test and restricts their use to independent checks.
- **Recommended remediation / how:** **No change required.** The current guidance is functionally adequate; do not add more wording solely for completeness.
- **Affected components / cross-skill impact:** `script-review`. **None** required.
- **Validation:** None required. Revisit only if actual corrections show soft assertions being used for dependent/gating checks.
- **Priority / recommendation:** Low; **No change required**.

## AS-04 — No executable assertion example is embedded in the skill

- **Severity / classification:** Low; usability improvement.
- **Applicability:** All modes, particularly users applying the skill outside the full repository context.
- **Current issue and evidence:** The skill provides matcher guidance but no self-contained executable example in its own content ([SKILL.md](../../.claude/skills/assertion-strategy/SKILL.md:14)). Repository examples are available in [LoginPage.ts](../../src/pages/LoginPage.ts:32) and [items.api.spec.ts](../../tests/api/items.api.spec.ts:14).
- **Impact:** A reader must navigate elsewhere to see the guidance in runnable code. This is reduced by the repository's existing examples and the skill's direct link to learned patterns.
- **Recommended remediation / how:** **Fix later.** Add one short, verified UI example or direct link to a representative existing example. Keep the example minimal and avoid duplicating a second broad assertion catalog.
- **Affected components / cross-skill impact:** Assertion skill and possibly its `learned-patterns` reference. **Possible** drift if code is copied rather than linked.
- **Validation:** Type-check/run the referenced example if changed; confirm the example demonstrates an awaited, meaningful assertion consistent with the relevant Page Object/fixture conventions.
- **Priority / recommendation:** Low; **Fix later**.

## AS-05 — Missing rubric body headings and numbered execution steps

- **Severity / classification:** Low; structural/rubric issue.
- **Applicability:** All modes.
- **Current issue and evidence:** The skill is organized by matcher choice, soft/hard assertions, anti-patterns, and learned patterns rather than rubric headings/numbered procedure ([SKILL.md](../../.claude/skills/assertion-strategy/SKILL.md:14)). The checker reported `B1`–`B6` and `Q2` failures.
- **Impact:** Structural checker score/navigation only; assertion rules themselves are actionable and accurately aligned with repository patterns.
- **Recommended remediation / how:** **No change required.** Do not introduce artificial numbered steps or headings solely to satisfy structural checks.
- **Affected components / cross-skill impact:** None. **None**.
- **Validation:** No functional validation required.
- **Priority / recommendation:** Low; **No change required**.

