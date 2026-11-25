# Batch 2 Assessment: `synchronization-strategy`

**Review date:** 23 November 2026  
**Mode:** Targeted final review of the existing Batch 2 assessment; read-only with respect to repository implementation.  
**Skill assessed:** [`.claude/skills/synchronization-strategy/SKILL.md`](../../.claude/skills/synchronization-strategy/SKILL.md)

## Corrected provisional score

**75/100 — Grade B** (provisional rubric score, not a certification)

| Rubric section | Score | Calculation / evidence |
|---|---:|---|
| Structure & naming | 10/10 | Structural checks passed; the referenced learned-patterns file exists and is referenced. |
| Frontmatter | 14/15 | F6 warning: `user-invocable` is not in the checker’s recognized key list; half of the 2-point warning deduction. |
| Description quality | 20/20 | D1/D2 passed; the skill states its timing purpose and its generator/stabilizer triggers. |
| Body sections | 0/20 | B1–B6 failed; all six heading deductions total 20. This is structural, not evidence that the skill has no usable guidance. |
| Instruction quality | 11/15 | Q2 fail: −3; Q3 warning: −1; Q1 passed. Manual criteria met: imperative prohibitions and directions (lines 15–50), concrete APIs/paths/commands (lines 22–35, 44–49), and explicit `Never` constraints (lines 40–50). |
| Scripts | 10/10 | No scripts folder; synchronization rules do not require skill-local automation. |
| Security & safety | 10/10 | C1–C3 passed. |
| **Total** | **75/100** | **10 + 14 + 20 + 0 + 11 + 10 + 10** |

The previous report stated 62 despite a displayed component sum of 72. Recalculation under the official rubric yields **75**, not 62 or 72: instruction quality is 15 − 3 for Q2 − 1 for the Q3 warning = 11. The previously reported 8/15 was not supported by an additional failed listed manual criterion, so it is not retained.

## Checker results — kept separate from qualitative findings

The checker was run in the prior Batch 2 assessment. Its recorded exit code was **1**, meaning rubric failures were present; this targeted review did not rerun it.

- **7 failures:** B1, B2, B3, B4, B5, B6, Q2.
- **2 warnings:** F6 (`user-invocable` unknown to checker), Q3 (vague phrase `etc.`).
- **Passed:** S1–S4, F1–F5, D1–D2, Q1, X0, C1–C3.

These are checker/rubric results. The missing body headings and lack of a numbered step list are structural findings; they are not automatically functional defects.

## Verified workflow findings and proposed remediation

### SS-1 — `networkidle` recommendation conflicts with repository policy

- **Classification:** Genuine instruction/workflow gap.
- **Severity:** High.
- **Evidence:** The skill recommends `waitForLoadState("networkidle")` after a navigation-triggering action ([lines 29–31](../../.claude/skills/synchronization-strategy/SKILL.md)). Repository policy prohibits `networkidle` ([`governance/ai-policy.md`, line 31](../../governance/ai-policy.md); [`AGENTS.md`, line 51](../../AGENTS.md)). The reviewer flags `networkidle` as SYNC-002 and recommends a visible landmark instead ([`src/reviewer/reviewSource.ts`, lines 27, 327–328, 437–438](../../src/reviewer/reviewSource.ts)). The script-generator agent also prohibits it ([`.github/agents/script-generator.agent.md`, line 85](../../.github/agents/script-generator.agent.md)).
- **What is established:** The skill’s advice contradicts binding project guidance and the static review rule. No generated script was run as part of this review.
- **Smallest effective change:** Remove `networkidle` as an allowed strategy and direct readers to wait for the destination URL or an observable page landmark using the repository-approved approach.
- **Priority:** **Fix Now**.
- **Files/components affected:** This skill; `governance/ai-policy.md`, `AGENTS.md`, script-generator, stabilizer, and `reviewSource.ts` are related enforcement/consumers but need not be changed if the skill is corrected.
- **Cross-skill impact:** Synchronize guidance with `execution-stabilization` and the stabilizer agent; do not duplicate ownership of test failure classification.
- **Regression validation:** Check that no skill recommendation conflicts with policy; feed a representative `networkidle` example to the static review rule and confirm it is rejected. This review did not run the reviewer or tests.

### SS-2 — `waitForURL` ordering is ambiguous

- **Classification:** Workflow-alignment gap.
- **Severity:** Medium.
- **Evidence:** The skill lists `page.waitForURL()` “after an action that triggers navigation” ([lines 29–31](../../.claude/skills/synchronization-strategy/SKILL.md)). The reviewer explicitly recommends registering `page.waitForURL(...)` **before the click** ([`src/reviewer/reviewSource.ts`, line 335]); its SYNC-006 rule identifies event/response waits registered after the trigger as an error ([line 31]).
- **What is established:** The skill wording could be read as describing when to perform the wait rather than when to register it. The repository reviewer requires registration before the trigger. This does not establish that any particular generated test currently has the ordering bug.
- **Smallest effective change:** State explicitly that a URL wait must be created/awaited in coordination with the triggering action, with the wait registered before the click (for example via `Promise.all` or the repository’s approved pattern).
- **Priority:** **Fix Now**.
- **Files/components affected:** This skill, `src/reviewer/reviewSource.ts`, and any generated UI spec that uses navigation waits.
- **Cross-skill impact:** The script-generator and stabilizer consume the skill; no change to execution-stabilization’s quarantine/reporting responsibilities is needed.
- **Regression validation:** Add or use a focused reviewer fixture for a wait registered after a trigger and confirm SYNC-006; inspect a representative generated navigation action for correct ordering. No fixture or test was run here.

### SS-3 — Retry terminology differs from this repository’s configuration

- **Classification:** Maintainability / terminology concern.
- **Severity:** Low.
- **Evidence:** The skill refers to `test.retry` ([lines 48–49](../../.claude/skills/synchronization-strategy/SKILL.md)). This repository configures Playwright’s `retries` option ([`playwright.config.ts`, line 113](../../playwright.config.ts)); generated verification passes `--retries=0` ([`scripts/verifyGenerated.ts`, line 225](../../scripts/verifyGenerated.ts)). The stabilizer agent describes retry conventions as project behavior ([`.github/agents/stabilizer.agent.md`, lines 28–30](../../.github/agents/stabilizer.agent.md)).
- **What is established:** The cited repository controls use `retries`/`--retries`, not the skill’s `test.retry` wording. This finding does not claim that `test.retry` is an invalid Playwright API in every context.
- **Smallest effective change:** Replace the phrase with repository terminology, e.g. “a configured retry” or “Playwright’s `retries` setting.”
- **Priority:** **Fix Later**.
- **Files/components affected:** This skill and related retry wording in stabilization instructions if consistency work is undertaken.
- **Cross-skill impact:** Preserve the boundary: synchronization explains why retries are not timing fixes; execution-stabilization owns retry/quarantine decisions.
- **Regression validation:** Static consistency check against `playwright.config.ts` and `verifyGenerated.ts`; checker rerun after an eventual skill edit. No code or test execution is required for this wording correction.

## Existing guidance that is supported

- Trusting Playwright auto-waiting and avoiding sleeps/global timeout inflation is consistent with the repository’s policy and config comments ([`playwright.config.ts`, lines 17–20](../../playwright.config.ts)).
- Targeted `locator.waitFor`, `page.waitForURL`, and result-based polling are real Playwright mechanisms; the repository reviewer explicitly recognizes URL-wait and condition-based synchronization patterns ([`reviewSource.ts`, lines 31, 335](../../src/reviewer/reviewSource.ts)).
- Ownership is appropriately divided: this skill owns wait decisions; `execution-stabilization` owns fix/retry/quarantine/report decisions; `failure-healing` classifies root causes.

## Structural observations

The B1–B6 missing headings, Q2 absence of a numbered list, and Q3 `etc.` warning are checker findings. They do not establish that the overall synchronization guidance is absent. Any future structural editing should keep the existing topic and owner boundaries intact; score improvement alone is not a functional reason to change behavior.

## Evidence limitations

- The three separately named reference documents (“Guidelines for Writing Copilot Agent Skills,” “Copilot Skill Assessment: Implementation Guide,” and “Copilot Skill Assessment: User Guide”) were not located in the workspace.
- The checker output is from the prior Batch 2 execution; it was not rerun for this targeted review.
- No tests, static reviewer command, live browser run, or Playwright MCP interaction was performed here. Findings are static comparisons of repository instructions/configuration.
- All remediation above is proposed only. No skill, agent, script, test, configuration, or framework implementation file was modified.
