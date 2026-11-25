# Manual-to-Playwright Remediation Analysis

**Scope:** Findings MTP-01–MTP-10 from the interim findings register.  
**Baseline score:** 92/100, Grade A (provisional; unchanged).  
**Status:** Analysis only. No remediation has been implemented.

## MTP-01 — Agent-chain ownership boundary is not explicit

- **Severity / classification:** High; repository-workflow alignment gap.
- **Applicability:** Scaffold and repository standalone.
- **Current issue and evidence:** The skill calls itself the single-pass alternative to `/convert-testcase` and says to use the chain for DSL-governed, reviewed conversions at scale, but leaves the decision boundary somewhat open ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:147)). The repository defines the chain and the generator-to-reviewer handoff ([AGENTS.md](../../AGENTS.md:89), [script-generator.agent.md](../../.github/agents/script-generator.agent.md:122)).
- **Impact:** A repository conversion could skip the DSL/locator ownership and review/stabilization handoffs. The skill already describes the chain, so the risk is ambiguity rather than a wholly absent workflow.
- **Recommended remediation / how:** **Fix later.** Add a short mode-selection rule: use the agent chain for repository DSL-governed or reviewed/generated work; use the single-pass skill for a deliberately standalone, one-off conversion. Point to the existing chain rather than restating specialist instructions.
- **Affected components / cross-skill impact:** `step-parser`, `locator-strategist`, `script-generator`, `script-reviewer`, `stabilizer`; possible overlap with `dsl-governance` and `locator-source-strategy`. **Possible** impact, limited to clarifying routing.
- **Validation:** Check the wording against `AGENTS.md`; verify each mode routes to its existing owner and no step duplicates an agent's detailed procedure.
- **Priority / recommendation:** Medium; **Fix later**.

## MTP-02 — Final `verify-generated` gate and handoff are absent from this skill's verification flow

- **Severity / classification:** High; genuine repository-workflow gap.
- **Applicability:** Scaffold and repository standalone; not plain mode.
- **Current issue and evidence:** The skill's verification list ends with type-check, discovery, static review, and conditional execution ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:103)). Repository policy requires generated output to pass `verify-generated` and have a current committed handoff ([ai-policy.md](../../governance/ai-policy.md:39)); the generator marks output `@generated` and requires the gate before merge ([script-generator.agent.md](../../.github/agents/script-generator.agent.md:71)).
- **Impact:** A repository user following only this standalone workflow could stop before the repository's definition of done.
- **Recommended remediation / how:** **Fix now.** Add a repository-only final step for generated output that runs the applicable `verify-generated --tc ... --agent ...` gate, commits its handoff artifact, and distinguishes that from plain-mode verification. Avoid requiring this gate for non-repository/plain-mode examples.
- **Affected components / cross-skill impact:** `governance/ai-policy.md`, `scripts/verifyGenerated.ts`, generated spec/handoff; overlaps with MTP-07. **Confirmed** shared gate; coordinate the skill step and checklist.
- **Validation:** For a generated repository spec, verify the documented command arguments, required handoff path, and that plain mode is not incorrectly presented as using the repository gate.
- **Priority / recommendation:** High; **Fix now**.

## MTP-03 — Spider team-memory reuse is not stated in this skill

- **Severity / classification:** High; repository-workflow alignment gap.
- **Applicability:** Scaffold and repository standalone.
- **Current issue and evidence:** The skill directs reuse of Page Objects and templates but does not mention team-memory lookup ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:64)). `AGENTS.md` requires checking Spider before writing reusable code ([AGENTS.md](../../AGENTS.md:77)); `script-generator` states the precise `spider_match`/`npm run spider:match` rule and handoff expectations ([script-generator.agent.md](../../.github/agents/script-generator.agent.md:40)).
- **Impact:** A single-pass conversion performed inside this repository could miss a known helper or duplicate a reusable implementation. The governed generator already owns this behavior.
- **Recommended remediation / how:** **Fix later.** Add a brief repository-mode pointer to the central Spider rule, limited to creating reusable Page Object methods/helpers/fixtures/API clients. Do not duplicate the full Spider procedure or impose it on plain mode.
- **Affected components / cross-skill impact:** `AGENTS.md`, `script-generator`, Spider catalogue and memory. **Possible** impact; a pointer should avoid conflicting sources of truth.
- **Validation:** Confirm repository mode directs reuse-sensitive work to Spider and plain mode remains unaffected.
- **Priority / recommendation:** Medium; **Fix later**.

## MTP-04 — `LOCATOR-TODO` placeholder behavior conflicts with repository blocking

- **Severity / classification:** High; genuine workflow-alignment gap.
- **Applicability:** Scaffold/repository mode; placeholder behavior may remain valid in plain mode if clearly disclosed.
- **Current issue and evidence:** The skill says to emit a marked placeholder when no locator source is available ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:86)); its checklist accepts `LOCATOR-TODO` placeholders ([quality-checklist.md](../../.claude/skills/manual-to-playwright/references/quality-checklist.md:12)). The repository locator owner says unresolved locators block handoff, and repository policy requires a sourced/probed locator ([locator-strategist.agent.md](../../.github/agents/locator-strategist.agent.md:113), [AGENTS.md](../../AGENTS.md:66)).
- **Impact:** A repository conversion could treat an unresolved locator as acceptable output and bypass the blocker.
- **Recommended remediation / how:** **Fix now.** State that in repository/scaffold mode an unresolved locator must go to `locator-strategist` and remain blocked (including the designated blocked DSL output); it must not be emitted as runnable code. Keep any plain-mode placeholder explicitly non-runnable and disclosed.
- **Affected components / cross-skill impact:** `locator-strategist`, `dsl-governance`, `validateDsl.ts`, locator probe. **Confirmed** ownership boundary; preserve the specialist agent's blocking behavior.
- **Validation:** Review the two mode branches and confirm repository output cannot claim completion with a guessed or unresolved locator.
- **Priority / recommendation:** High; **Fix now**.

## MTP-05 — Project/environment configuration is not an explicit repository prerequisite

- **Severity / classification:** Medium; workflow-alignment gap.
- **Applicability:** Scaffold and repository standalone.
- **Current issue and evidence:** The skill asks users to inspect project conventions and settings, but does not explicitly identify `config/project.json` and the selected environment file as repository inputs ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:14)). The generator requires `config/project.json` and `config/environments/${env}.json` ([script-generator.agent.md](../../.github/agents/script-generator.agent.md:55)).
- **Impact:** Paths, tags, test-data format, and environment assumptions may be guessed or inferred from incomplete examples.
- **Recommended remediation / how:** **Fix later.** In repository mode, add an explicit prerequisite to read `config/project.json` and the chosen `config/environments/<env>.json`; ask for an environment choice when it cannot be determined. Do not ask for or embed credentials.
- **Affected components / cross-skill impact:** `framework-scaffolding`, project configuration, `script-generator`. **Possible** impact; reuse their conventions.
- **Validation:** Confirm repository output paths, environment selection, and data conventions derive from config, with no secret values copied into code.
- **Priority / recommendation:** Medium; **Fix later**.

## MTP-06 — Assertion, verification, synchronization, and locator guidance overlaps specialist skills

- **Severity / classification:** Medium; maintainability/duplication concern.
- **Applicability:** All modes.
- **Current issue and evidence:** The skill summarizes locator/assertion/wait rules and explicitly says to apply specialist skills ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:72), [SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:86)). The generator separately identifies `assertion-strategy`, `verification-strategy`, and `synchronization-strategy` as owners ([script-generator.agent.md](../../.github/agents/script-generator.agent.md:54)).
- **Impact:** Duplicated details can drift, but the current references establish the specialist ownership and the summary is useful for standalone conversion.
- **Recommended remediation / how:** **No change required.** Keep concise guardrails and continue linking the specialist skills; do not remove useful standalone context solely to eliminate all overlap.
- **Affected components / cross-skill impact:** Assertion, verification, synchronization, locator skills. **Possible** drift only; no confirmed conflict.
- **Validation:** During future specialist changes, check the short summary for contradictory requirements.
- **Priority / recommendation:** Low; **No change required**.

## MTP-07 — Quality checklist omits generated gate/handoff evidence

- **Severity / classification:** Medium; repository-workflow alignment gap.
- **Applicability:** Scaffold and repository standalone.
- **Current issue and evidence:** The checklist verifies type-checking, discovery, and execution, but does not list the generated gate or handoff ([quality-checklist.md](../../.claude/skills/manual-to-playwright/references/quality-checklist.md:27)). Policy requires a passing, current handoff for generated specs ([ai-policy.md](../../governance/ai-policy.md:39)).
- **Impact:** The checklist can report verification complete while the repository's generated-output gate remains unmet.
- **Recommended remediation / how:** **Fix now.** Add a clearly mode-gated checklist item that generated repository output has a passing `verify-generated` result and current handoff. This should complement—not replace—the workflow step in MTP-02.
- **Affected components / cross-skill impact:** Same gate and handoff as MTP-02; `verifyGenerated.ts`. **Confirmed** dependency on MTP-02's exact scope and terminology.
- **Validation:** Confirm checklist status is false until generated repository output has both gate and handoff evidence; plain mode is not gated.
- **Priority / recommendation:** Medium; **Fix now**.

## MTP-08 — `spec.template.ts` is not named directly

- **Severity / classification:** Low; structural/discoverability issue.
- **Applicability:** Plain mode primarily.
- **Current issue and evidence:** The skill says to use the assets templates and gives a direct link to the Page Object template, but does not name the spec template ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:103)); the spec template exists at [spec.template.ts](../../.claude/skills/manual-to-playwright/assets/spec.template.ts).
- **Impact:** A plain-mode user may not discover the starter spec template. The skill already points to the asset folder generally, so this is not a functional blocker.
- **Recommended remediation / how:** **Fix later.** If the template remains supported, link it directly in the plain-mode template instructions; no scaffold-mode change is needed.
- **Affected components / cross-skill impact:** Skill asset only. **None** expected.
- **Validation:** Confirm the linked template matches the plain-mode workflow and remains maintained.
- **Priority / recommendation:** Low; **Fix later**.

## MTP-09 — Missing explicit “When to use” body heading

- **Severity / classification:** Low; structural/rubric issue.
- **Applicability:** All modes.
- **Current issue and evidence:** The body starts with “Before you start” rather than a “When to use” heading ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:7)); the frontmatter description already states the trigger.
- **Impact:** Rubric navigation/discoverability only; no verified triggering failure.
- **Recommended remediation / how:** **No change required.** Do not add a heading solely to satisfy the structural checker.
- **Affected components / cross-skill impact:** None. **None**.
- **Validation:** No implementation validation required; retain the current clear frontmatter trigger.
- **Priority / recommendation:** Low; **No change required**.

## MTP-10 — `user-invocable` is an unknown checker frontmatter key

- **Severity / classification:** Low; structural/rubric warning.
- **Applicability:** All modes.
- **Current issue and evidence:** The skill includes `user-invocable: true` ([SKILL.md](../../.claude/skills/manual-to-playwright/SKILL.md:5)); the checker warned that it does not recognize the key.
- **Impact:** No runtime conflict or functional failure was established by the assessment evidence.
- **Recommended remediation / how:** **No change required.** Do not remove supported skill metadata solely to eliminate a checker warning; revisit only if the platform's metadata contract changes.
- **Affected components / cross-skill impact:** Skill metadata/checker only. **None** currently.
- **Validation:** Revisit if the supported frontmatter schema changes; no functional test is indicated now.
- **Priority / recommendation:** Low; **No change required**.

