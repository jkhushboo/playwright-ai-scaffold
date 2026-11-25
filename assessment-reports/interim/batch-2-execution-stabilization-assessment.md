# Batch 2 Assessment: `execution-stabilization`

**Review date:** 23 November 2026  
**Mode:** Targeted final review of the existing Batch 2 assessment; read-only with respect to repository implementation.  
**Skill assessed:** [`.claude/skills/execution-stabilization/SKILL.md`](../../.claude/skills/execution-stabilization/SKILL.md)

## Corrected provisional score

**79/100 — Grade B** (provisional rubric score, not a certification)

| Rubric section | Score | Calculation / evidence |
|---|---:|---|
| Structure & naming | 10/10 | Structural checks passed; the skill has one coherent stabilization purpose. |
| Frontmatter | 14/15 | F6 warning: `user-invocable` is not in the checker’s recognized key list; half of the 2-point warning deduction. |
| Description quality | 20/20 | D1/D2 passed; the description states the task and UI/API failure triggers. |
| Body sections | 0/20 | B1–B6 failed; all six rubric heading deductions total 20. This is structural, not proof that the body lacks useful guidance. |
| Instruction quality | 15/15 | Q1–Q3 passed. The manual rubric criteria are met: imperative steps (lines 11–25), concrete repository names/paths (lines 11, 28), and a `never` constraint (lines 21–24). |
| Scripts | 10/10 | No `scripts/` folder; this decision runbook does not need automation. |
| Security & safety | 10/10 | C1–C3 passed. |
| **Total** | **79/100** | **10 + 14 + 20 + 0 + 15 + 10 + 10** |

The earlier 76 score used 12/15 for instruction quality without a deduction supported by one of that section’s listed manual criteria. The repository-alignment findings below are retained, but do not justify inventing an additional rubric deduction. Under the rubric’s stated criteria, 15/15 is the evidence-based section score.

## Checker results — kept separate from qualitative findings

The checker was run in the prior Batch 2 assessment. Its recorded exit code was **1**, meaning rubric failures were present; this targeted review did not rerun it.

- **6 failures:** B1, B2, B3, B4, B5, B6.
- **1 warning:** F6 (`user-invocable` unknown to checker).
- **Passed:** S1–S4, F1–F5, D1–D2, Q1–Q3, X0, C1–C3.

These are checker/rubric results. In particular, missing body headings are structural findings and are not, by themselves, functional defects.

## Verified workflow findings and proposed remediation

### ES-1 — Quarantine description does not match normal gated execution

- **Classification:** Workflow-alignment gap.
- **Severity:** Medium.
- **Evidence:** The skill says quarantined tests “still run” and are excluded from the pass/fail gate ([skill, lines 21–24](../../.claude/skills/execution-stabilization/SKILL.md)). The normal API project uses `grepInvert` ([`playwright.config.ts`, line 67](../../playwright.config.ts)); UI projects do too ([line 92](../../playwright.config.ts)). The config comments describe quarantine titles as excluded from gating UI/API runs ([line 22](../../playwright.config.ts)).
- **What is established:** In those configured gating projects, quarantined titles are filtered out rather than executed and merely ignored for pass/fail. They remain in source and may be run through a different invocation/configuration; this review did not verify such a run.
- **Smallest effective change:** Clarify that quarantined tests remain in the codebase but are excluded from the normal gated UI/API runs; only say they run when a separate invocation explicitly includes them.
- **Priority:** **Fix Now**.
- **Files/components affected:** This skill; `playwright.config.ts`, `quarantine.json`, gated UI/API projects, and the stabilizer agent’s quarantine guidance.
- **Cross-skill impact:** Align wording with `execution-stabilization`’s use by `stabilizer`; no change to synchronization ownership is needed.
- **Regression validation:** After any documentation edit, compare the wording with `grepInvert` configuration. In a separate validation task, use Playwright project test-listing for UI/API with a quarantined title to confirm normal selection excludes it. No such command was run in this review.

### ES-2 — Headed stability criterion is applied to API tests

- **Classification:** Workflow-alignment gap.
- **Severity:** Medium.
- **Evidence:** The skill applies headed runs in its failure sequence ([line 11](../../.claude/skills/execution-stabilization/SKILL.md)) and defines stability as two headed passes ([lines 38–42](../../.claude/skills/execution-stabilization/SKILL.md)); its description explicitly covers UI and API specs (line 3). The Playwright config defines the API project as “request context only, no browser” ([`playwright.config.ts`, line 12](../../playwright.config.ts)) and configures it without browser devices ([lines 64–67](../../playwright.config.ts)). The stabilizer agent distinguishes UI browser reproduction from other checks ([`.github/agents/stabilizer.agent.md`, lines 14–17](../../.github/agents/stabilizer.agent.md)).
- **What is established:** API project tests do not use a browser in the configured project. This review did not execute API tests.
- **Smallest effective change:** Scope headed/browser observation to UI failures. State a separate, browser-independent repeat-pass criterion for API tests, consistent with the project’s API request-context runner.
- **Priority:** **Fix Now**.
- **Files/components affected:** This skill, stabilizer agent, API/UI Playwright projects, and potentially generated-test verification.
- **Cross-skill impact:** Keep failure classification with `failure-healing`; timing decisions still belong to `synchronization-strategy`. Do not add a competing wait strategy here.
- **Regression validation:** Review the revised steps against project definitions. In a future execution validation, confirm the UI diagnostic path can be headed and the API repeat path runs with `--project=api` without requiring a browser. No test execution was performed here.

### ES-3 — Report-format guidance overstates `config/project.json` control

- **Classification:** Workflow-alignment gap.
- **Severity:** Low.
- **Evidence:** The skill says the configured format in `config/project.json` is authoritative ([lines 26–31](../../.claude/skills/execution-stabilization/SKILL.md)). The config contains HTML/JSON/JUnit flags ([`config/project.json`, line 53](../../config/project.json)). Playwright configuration always registers list, JSON, HTML, and the quarantine reporter ([`playwright.config.ts`, lines 99–104]); it consults `project.reporting?.junit` only for JUnit ([line 105]).
- **What is established:** HTML and JSON flags do not control whether those reporters are registered in the current Playwright configuration; JUnit is conditional. The current config sets all three flags true, so the discrepancy does not prove that the current default run omits a configured report.
- **Smallest effective change:** Describe the actual mapping: HTML/JSON are registered by the runner, while the project’s JUnit flag conditionally enables JUnit. Avoid implying every format flag controls the reporter list.
- **Priority:** **Fix Later**.
- **Files/components affected:** This skill, `config/project.json`, `playwright.config.ts`, and the stabilizer agent’s report instructions.
- **Cross-skill impact:** Update the agent’s corresponding reporter explanation in the same documentation pass to avoid inconsistent guidance.
- **Regression validation:** Static-check the documented mapping against the reporter array and config condition. If behavior is changed later, run a controlled reporter configuration test and inspect output files; this assessment did not run it.

## Structural observations

The six failed body-heading checks (B1–B6) are structural rubric failures. The skill nevertheless has a concrete ordered workflow, reporting requirements, and a stability definition. No finding here proposes changing quarantine or stabilization behavior merely to satisfy headings; any structural adjustment should preserve the existing runbook and ownership boundaries.

## Evidence limitations

- The three separately named reference documents (“Guidelines for Writing Copilot Agent Skills,” “Copilot Skill Assessment: Implementation Guide,” and “Copilot Skill Assessment: User Guide”) were not located in the workspace.
- The checker output is from the prior Batch 2 execution; it was not rerun for this targeted review.
- No tests, live browser/API runs, or Playwright MCP interactions were performed. Claims about configured selection/reporting are static-analysis findings from repository files.
- All remediation above is proposed only. No skill, agent, script, test, configuration, or framework implementation file was modified.
