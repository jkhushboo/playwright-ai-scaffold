# Continuous-Improvement Remediation Analysis

**Scope:** Findings CI-01–CI-05 from the interim findings register.  
**Baseline score:** 78/100, Grade B (provisional; unchanged).  
**Status:** Analysis only. No remediation has been implemented.

## CI-01 — `api-testing-strategy` is absent from the correction taxonomy

- **Severity / classification:** Medium; partial genuine taxonomy gap.
- **Applicability:** Repository API work.
- **Current issue and evidence:** The skill lists ten correction areas and has no API-specific category ([SKILL.md](../../.claude/skills/continuous-improvement/SKILL.md:15)). The valid list is centralized in `SKILL_AREAS` ([skillAreas.ts](../../src/utils/skillAreas.ts:7)); the logger rejects an unrecognized category and explicitly treats a genuine mismatch as a signal ([logCorrection.ts](../../src/utils/logCorrection.ts:57)). Some API findings can map to existing categories such as `script-review`, `assertion-strategy`, or `framework-scaffolding`; API-specific contract/client/auth issues do not always have an equally precise owner.
- **Impact:** A correction may be force-fit to a neighboring category or remain unlogged as a valid tagged signal. Current validation avoids silently accepting invalid tags.
- **Recommended remediation / how:** **Fix later, conditional on evidence.** First monitor actual unmatched API corrections. If recurring API-specific root causes cannot be accurately classified, add `api-testing-strategy` consistently to the taxonomy, skill table, and relevant routing guidance; do not create a category merely because the skill exists.
- **Affected components / cross-skill impact:** `skillAreas.ts`, `logCorrection.ts`, `analyzeSkillSignals.ts`, `continuous-improvement`, stabilizer routing, curator/reporting and tests. **Confirmed** multi-component impact if taxonomy changes; requires coordinated update.
- **Validation:** Add/adjust unit coverage for valid category acceptance and aggregation; confirm historical categories still parse and API signals rank under the new area. Before implementation, review actual unmatched correction evidence.
- **Priority / recommendation:** Low; **Fix later** only if the evidence threshold is met.

## CI-02 — Agent trigger list is narrower than the opening “every agent” wording

- **Severity / classification:** Low; maintainability wording concern, not a confirmed missing owner.
- **Applicability:** Repository agent workflow.
- **Current issue and evidence:** The logging paragraph names `step-parser`, `locator-strategist`, `script-generator`, and `stabilizer` ([SKILL.md](../../.claude/skills/continuous-improvement/SKILL.md:33)). `script-reviewer` has its own correction route ([script-reviewer.agent.md](../../.github/agents/script-reviewer.agent.md:52)); `stabilizer` also classifies and logs fixes ([stabilizer.agent.md](../../.github/agents/stabilizer.agent.md:70)); `api-test-generator` and `skill-curator` have their own applicable responsibilities.
- **Impact:** Readers might interpret the named four as an exhaustive list, although the skill's broader trigger and agent-specific rules cover other routes.
- **Recommended remediation / how:** **No change required.** The trigger list is an operational example for common corrections, not evidence that required agents are unable to log. If changed later, preserve agent-specific taxonomy routing rather than adding every agent name to a central list.
- **Affected components / cross-skill impact:** Script reviewer, stabilizer, API generator, curator. **None** currently; unnecessary enumeration could create duplication.
- **Validation:** During future agent edits, verify each actual correction-producing role has a valid routing instruction.
- **Priority / recommendation:** Low; **No change required**.

## CI-03 — Flaky retries receive heuristic synchronization/stabilization attribution

- **Severity / classification:** Low; intentional coarse signal, not a demonstrated misclassification.
- **Applicability:** Repository stabilization.
- **Current issue and evidence:** The analyzer increments synchronization and execution-stabilization signals from flaky-trend data ([analyzeSkillSignals.ts](../../src/utils/analyzeSkillSignals.ts:121)). The curator is instructed to investigate recurring root causes rather than treating raw counts as findings ([skill-curator.agent.md](../../.github/agents/skill-curator.agent.md:29)).
- **Impact:** Aggregated attention can over-rank these areas when retries have another cause, but the count is a prioritization heuristic followed by human review, not an automatic skill edit/classification.
- **Recommended remediation / how:** **No change required.** Preserve the heuristic and human-investigation step; do not redesign attribution absent evidence of incorrect curator decisions.
- **Affected components / cross-skill impact:** Analyzer, curator, flaky-trend reporting. **None** required.
- **Validation:** If reconsidered, compare trend-based ranking with curator-confirmed root causes across representative runs.
- **Priority / recommendation:** Low; **No change required**.

## CI-04 — No runnable end-to-end example is included

- **Severity / classification:** Low; optional usability improvement.
- **Applicability:** Repository use of the improvement loop.
- **Current issue and evidence:** The skill describes logging, aggregation, learning, efficacy, and approval in separate sections but has no single runnable end-to-end walkthrough ([SKILL.md](../../.claude/skills/continuous-improvement/SKILL.md:33)). Executable interfaces and curated decision steps are available in [logCorrection.ts](../../src/utils/logCorrection.ts:12) and [skill-curator.agent.md](../../.github/agents/skill-curator.agent.md:15).
- **Impact:** A new user must assemble the sequence from the skill and owner documents; the underlying workflow is implemented and specialist-owned.
- **Recommended remediation / how:** **Fix later.** If onboarding feedback shows confusion, add a compact worked sequence that links logging → analysis → curator proposal → named approval → efficacy review, and identifies which agent/script performs each operation. Do not reproduce full CLI help.
- **Affected components / cross-skill impact:** `fix-knowledge-base`, `skill-curator`, `learn-*` scripts, analyzer. **Possible** documentation drift; use links to implementation/owner docs.
- **Validation:** Walk through the sequence using current command names and verify no step implies automatic approval or skill modification.
- **Priority / recommendation:** Low; **Fix later**.

## CI-05 — Missing rubric body headings and numbered steps

- **Severity / classification:** Low; structural/rubric issue.
- **Applicability:** All modes.
- **Current issue and evidence:** The skill uses topic-oriented sections for taxonomy, logging, signal analysis, learning, efficacy, and governance, but lacks some rubric headings and numbered execution steps ([SKILL.md](../../.claude/skills/continuous-improvement/SKILL.md:15)). The checker reported `B1`–`B5` and `Q2` failures.
- **Impact:** Structural score/navigation only; the lifecycle is already described and backed by tools and agents.
- **Recommended remediation / how:** **No change required.** Do not restructure a functioning reference solely to satisfy rubric labels.
- **Affected components / cross-skill impact:** None. **None**.
- **Validation:** No functional validation required.
- **Priority / recommendation:** Low; **No change required**.

