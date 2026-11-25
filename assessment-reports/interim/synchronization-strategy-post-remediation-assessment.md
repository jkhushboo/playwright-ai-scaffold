# Post-Remediation Assessment: `synchronization-strategy`

**Review date:** 24 November 2026  
**Mode:** Static read-only reassessment  
**Skill assessed:** [`.claude/skills/synchronization-strategy/SKILL.md`](../../.claude/skills/synchronization-strategy/SKILL.md)  
**Baseline report:** [`assessment-reports/interim/batch-2-synchronization-strategy-assessment.md`](./batch-2-synchronization-strategy-assessment.md)

## Executive result

- **Updated score:** 99/100
- **Updated grade:** A
- **Baseline score:** 75/100
- **Baseline grade:** B
- **Automated failures:** 0
- **Automated warnings:** 1
- **P1 issues:** 0
- **P2 issues:** 0
- **P3 issues:** 1
- **Grade cap:** None

The only remaining rubric issue is F6: `user-invocable: true` is intentionally retained for skill invocation behavior, but it is not recognized by the current checker's allowed-key list. This is a P3 warning, not a P1, P2 or repository-alignment failure.

## 1. Complete automated checker JSON

```json
{
  "skill": "C:\\Users\\LENOVO\\Downloads\\playwright-ai-scaffold\\playwright-ai-scaffold\\.claude\\skills\\synchronization-strategy",
  "failures": 0,
  "warnings": 1,
  "checks": [
    {"id": "S1", "section": "Structure & naming", "status": "pass", "detail": "SKILL.md exists"},
    {"id": "S2", "section": "Structure & naming", "status": "pass", "detail": "Located under a recognised skills root"},
    {"id": "S3", "section": "Structure & naming", "status": "pass", "detail": "Subfolders OK"},
    {"id": "S4", "section": "Structure & naming", "status": "pass", "detail": "All supporting files are referenced"},
    {"id": "F1", "section": "Frontmatter", "status": "pass", "detail": "Frontmatter found"},
    {"id": "F2", "section": "Frontmatter", "status": "pass", "detail": "name = 'synchronization-strategy'"},
    {"id": "F3", "section": "Frontmatter", "status": "pass", "detail": "name format OK"},
    {"id": "F4", "section": "Frontmatter", "status": "pass", "detail": "name matches folder"},
    {"id": "F5", "section": "Frontmatter", "status": "pass", "detail": "description present"},
    {"id": "F6", "section": "Frontmatter", "status": "warn", "detail": "Unknown keys: ['user-invocable']"},
    {"id": "D1", "section": "Description quality", "status": "pass", "detail": "description length 275 (needs 50-1024)"},
    {"id": "D2", "section": "Description quality", "status": "pass", "detail": "Has a 'when to use' clause"},
    {"id": "B1", "section": "Body sections", "status": "pass", "detail": "'When to use' section present"},
    {"id": "B2", "section": "Body sections", "status": "pass", "detail": "'Prerequisites' section present"},
    {"id": "B3", "section": "Body sections", "status": "pass", "detail": "'Steps' section present"},
    {"id": "B4", "section": "Body sections", "status": "pass", "detail": "'Validation' section present"},
    {"id": "B5", "section": "Body sections", "status": "pass", "detail": "'Examples' section present"},
    {"id": "B6", "section": "Body sections", "status": "pass", "detail": "'Conventions / rules' section present"},
    {"id": "Q1", "section": "Instruction quality", "status": "pass", "detail": "143 lines (limit 500)"},
    {"id": "Q2", "section": "Instruction quality", "status": "pass", "detail": "Numbered steps found"},
    {"id": "Q3", "section": "Instruction quality", "status": "pass", "detail": "No vague filler"},
    {"id": "X0", "section": "Scripts", "status": "pass", "detail": "No scripts/ folder (judge manually whether automation is needed)"},
    {"id": "C1", "section": "Security & safety", "status": "pass", "detail": "No secret-like strings"},
    {"id": "C2", "section": "Security & safety", "status": "pass", "detail": "No unguarded destructive commands"},
    {"id": "C3", "section": "Security & safety", "status": "pass", "detail": "Does not bypass checks"}
  ]
}
```

The checker exit code was `0`.

## 2. Section reassessment

The rubric is at [`.claude/skills/assess-skill/references/rubric.md`](../../.claude/skills/assess-skill/references/rubric.md). Its scoring rule starts each section at full weight, subtracts full deductions for failures, half deductions for warnings and up to listed deductions for unmet manual criteria.

### 1. Structure & naming — 10/10

Automated checks:

- S1 exists and passes.
- S2 is under `.claude/skills/` and passes.
- S3 has only the recognized `references/` subfolder and passes.
- S4 references `references/learned-patterns.md` at [SKILL.md line 134](../../.claude/skills/synchronization-strategy/SKILL.md:134).

Manual criterion:

- The skill performs one synchronization/timing job, not a grab-bag.
- The learning and lookup instructions support synchronization rather than introducing unrelated responsibilities.

Evidence:

- Purpose and scope: [SKILL.md lines 7–11](../../.claude/skills/synchronization-strategy/SKILL.md:7).
- Timing-specific workflow: [SKILL.md lines 26–33](../../.claude/skills/synchronization-strategy/SKILL.md:26).

All criteria pass. Score: **10/10**.

### 2. Frontmatter — 14/15

Automated checks:

- F1–F5 pass.
- F6 warns because `user-invocable` is intentionally retained but is outside the current checker's allowed-key list.

Evidence:

- Valid frontmatter and retained key: [SKILL.md lines 1–5](../../.claude/skills/synchronization-strategy/SKILL.md:1).
- Rubric F6 defines recognized keys and a 2-point warning deduction: [rubric.md line 33](../../.claude/skills/assess-skill/references/rubric.md:33).

Calculation:

- 15 − half of 2 = 15 − 1 = **14**

F6 is P3 under the rubric priority mapping. The key was intentionally retained as it is not an identified P1 issue.

### 3. Description quality — 20/20

Automated checks:

- D1 passes: 275 characters.
- D2 passes: the frontmatter names `script-generator` and `stabilizer` triggers.

Manual criteria:

- WHAT: [SKILL.md line 3](../../.claude/skills/synchronization-strategy/SKILL.md:3) states waiting, timing and retry semantics.
- Trigger phrases: the description explicitly names the two repository agents and generated actions.
- Scope: timing and synchronization are distinct from assertion, locator and stabilization ownership.

Evidence:

- [SKILL.md lines 1–4](../../.claude/skills/synchronization-strategy/SKILL.md:1).

All criteria pass. Score: **20/20**.

### 4. Body sections — 20/20

All automated checks pass:

- B1: [SKILL.md lines 13–18](../../.claude/skills/synchronization-strategy/SKILL.md:13).
- B2: [SKILL.md lines 21–24](../../.claude/skills/synchronization-strategy/SKILL.md:21).
- B3: [SKILL.md lines 26–33](../../.claude/skills/synchronization-strategy/SKILL.md:26).
- B4: [SKILL.md lines 117–123](../../.claude/skills/synchronization-strategy/SKILL.md:117).
- B5: [SKILL.md lines 76–104](../../.claude/skills/synchronization-strategy/SKILL.md:76).
- B6: [SKILL.md lines 60–73](../../.claude/skills/synchronization-strategy/SKILL.md:60).

No manual Body-section criterion exists in the rubric.

Score: **20/20**.

### 5. Instruction quality — 15/15

Automated checks:

- Q1 passes: 143 lines.
- Q2 passes: numbered Steps section.
- Q3 passes: no vague filler is detected.

Manual criteria:

- Imperative and agent-addressed:
  - `Trust`, `Use`, `Register`, `Diagnose`, `Never` at [SKILL.md lines 26–33](../../.claude/skills/synchronization-strategy/SKILL.md:26) and [lines 60–73](../../.claude/skills/synchronization-strategy/SKILL.md:60).
- Real commands, APIs and paths:
  - `locator.waitFor`, `page.waitForURL`, `expect.poll`, `npm run lookup-fix`, `npm run learn-capture` and `playwright.config.ts` are concrete.
- Hard constraints:
  - Explicit `Never` rules are at [SKILL.md lines 62–73](../../.claude/skills/synchronization-strategy/SKILL.md:62).

All criteria pass. Score: **15/15**.

### 6. Scripts — 10/10

No `scripts/` folder exists. The rubric awards 10 if the steps need no skill-local automation. That is the appropriate result: this skill provides guidance, and repository automation already exists in agents and scripts outside the skill.

X0 passes and asks for manual judgment. Manual script criteria do not apply because no scripts exist.

Score: **10/10**.

### 7. Security & safety — 10/10

Automated checks:

- C1 pass: no secret-like content.
- C2 pass: no unguarded destructive command.
- C3 pass: no test/lint/security bypass instruction.

Manual criterion:

- No internal hostnames, customer data or personal data are present.

Score: **10/10**.

## 3. Grade, P1/P2/P3 and score

### Grade calculation

No P1 check failed:

- C1 pass
- C2 pass
- C3 pass
- F1 pass
- S1 pass

The raw score is:

`10 + 14 + 20 + 20 + 15 + 10 + 10 = 99/100`

Grade threshold:

- A is 90 or higher.
- No P1 issue applies a grade cap.

Updated grade: **A**.

### Priority counts

- P1: 0
- P2: 0
- P3: 1 — F6 warning for `user-invocable`

F6 is not a P1 security or invalid-frontmatter failure. It is a P3 mismatch between the repository rubric and an existing frontmatter key.

## 4. Baseline versus post-remediation section scores

| Section | Baseline | Updated | Difference | Explanation |
|---|---:|---:|---:|---|
| Structure & naming | 10 | 10 | 0 | Baseline already passed all structure checks and the manual one-job criterion. |
| Frontmatter | 14 | 14 | 0 | F6 remains the only warning because `user-invocable` is retained. |
| Description quality | 20 | 20 | 0 | D1/D2 and the manual criteria already passed. |
| Body sections | 0 | 20 | +20 | B1–B6 now pass because the required headings were added. |
| Instruction quality | 11 | 15 | +4 | Baseline Q2 failed and Q3 warned; the numbered Steps section and explicit wording resolve both. |
| Scripts | 10 | 10 | 0 | No script folder is required for this skill. |
| Security & safety | 10 | 10 | 0 | C1–C3 and the manual safety criterion remain satisfied. |
| **Total** | **75** | **99** | **+24** | The increase is supported by exact rubric deductions: +20 for B1–B6 and +4 for Q2/Q3. |

The score increase is directly justified by returning from:

- 0/20 in Body sections to 20/20
- 11/15 in Instruction quality to 15/15

No manual deduction was added or removed as a result of the remediation.

## 5. Repository-alignment reassessment

### Networkidle

Resolved:

- The skill no longer presents `networkidle` as an accepted strategy.
- It explicitly says never to use `waitForLoadState("networkidle")` at [SKILL.md lines 51–53](../../.claude/skills/synchronization-strategy/SKILL.md:51) and [lines 72–74](../../.claude/skills/synchronization-strategy/SKILL.md:72).
- It replaces it with URL or observable-landmark synchronization.

Repository evidence agrees:

- Policy prohibits `networkidle` at [governance/ai-policy.md line 31](../../governance/ai-policy.md:31).
- UI instructions prohibit it at [ui-tests.instructions.md line 8](../../.github/instructions/ui-tests.instructions.md:8).
- Reviewer SYNC-002 rejects `waitForLoadState("networkidle")` at [reviewSource.ts lines 327–329](../../src/reviewer/reviewSource.ts:327).

### Navigation wait ordering

Resolved:

- The skill requires URL and event waits to be registered before the triggering action at [SKILL.md line 31](../../.claude/skills/synchronization-strategy/SKILL.md:31).
- The navigation example uses `Promise.all([page.waitForURL(...), action])` at [SKILL.md lines 89–93](../../.claude/skills/synchronization-strategy/SKILL.md:89).
- The example asserts the destination heading after navigation at [SKILL.md lines 94–96](../../.claude/skills/synchronization-strategy/SKILL.md:94).

Repository evidence agrees:

- Reviewer SYNC-006 says to register the wait first at [reviewSource.ts lines 575–581](../../src/reviewer/reviewSource.ts:575).
- Navigation-wait remediation recommends `waitForURL(...) registered before the click` at [reviewSource.ts line 335](../../src/reviewer/reviewSource.ts:335).

### Retry terminology

Resolved:

- The skill now refers to “configured Playwright retries” at [SKILL.md lines 69–72](../../.claude/skills/synchronization-strategy/SKILL.md:69).
- It no longer refers to `test.retry`.
- The Validation section re-runs with retries disabled at [SKILL.md lines 117–123](../../.claude/skills/synchronization-strategy/SKILL.md:117).

This matches the repository concept of Playwright `retries` without changing retry or quarantine ownership.

## 6. Resolved, unresolved and new findings

### Resolved baseline findings

| Finding | Resolution |
|---|---|
| B1 missing When to use heading | Added [SKILL.md lines 13–18](../../.claude/skills/synchronization-strategy/SKILL.md:13). |
| B2 missing Prerequisites heading | Added concise supported prerequisites at [SKILL.md lines 21–24](../../.claude/skills/synchronization-strategy/SKILL.md:21). |
| B3 missing Steps heading | Added numbered workflow at [SKILL.md lines 26–33](../../.claude/skills/synchronization-strategy/SKILL.md:26). |
| B4 missing Validation heading | Added verifiable validation checks at [SKILL.md lines 117–123](../../.claude/skills/synchronization-strategy/SKILL.md:117). |
| B5 missing Examples heading | Grouped existing Playwright examples at [SKILL.md lines 76–104](../../.claude/skills/synchronization-strategy/SKILL.md:76). |
| B6 missing conventions/rules heading | Added `Conventions / rules` at [SKILL.md lines 60–73](../../.claude/skills/synchronization-strategy/SKILL.md:60). |
| Q2 no numbered steps | Steps are now numbered 1–6 at [SKILL.md lines 28–33](../../.claude/skills/synchronization-strategy/SKILL.md:28). |
| Q3 vague `etc.` | Replaced with an explicit action list at [SKILL.md line 38](../../.claude/skills/synchronization-strategy/SKILL.md:38). |
| Networkidle conflict | Removed as an accepted strategy and aligned with policy/reviewer. |
| Navigation wait ambiguity | Explicitly registered before the triggering action with `Promise.all`. |
| Retry wording mismatch | Replaced `test.retry` with configured Playwright retries. |

### Unresolved findings

Only F6 remains:

- [SKILL.md line 4](../../.claude/skills/synchronization-strategy/SKILL.md:4) retains `user-invocable: true`.
- The checker’s recognized-key set does not include it.
- This is a P3 warning and has no merge-blocking effect.
- It should not be resolved by removing the key from this skill-only reassessment scope.

### New issues introduced

No new automated or repository-alignment issue was found.

Potential minor maintainability considerations:

- The Promise `/api/jobs/1` example is illustrative; it is not presented as framework data and contains no credentials or environment-specific host.
- The Prerequisites section is limited to evidence already supported by the skill: learned patterns and Playwright trace/video/API timing.
- The skill contains no unsupported prerequisite or framework command.
- No contradiction was found between the new Steps, Validation and Conventions sections.

## 7. Baseline versus post-remediation totals

| Metric | Baseline | Post-remediation | Difference |
|---|---:|---:|---:|
| Total score | 75 | 99 | +24 |
| Grade | B | A | Improved |
| Automated failures | 7 | 0 | −7 |
| Automated warnings | 2 | 1 | −1 |
| P1 issues | 0 | 0 | 0 |
| P2 issues | 3 (B1, B3, B4) | 0 | −3 |
| P3 issues | Remaining structural/terminology findings | F6 only | Reduced |

Baseline P2 mapping in this assessment is interpreted from the rubric:

- B1
- B3
- B4

The baseline report separately listed the final structural score, not a formal P1/P2/P3 count.

## 8. Duplication and contradiction check

Static inspection found no substantive duplication:

- The Steps section summarizes the workflow.
- Diagnosing and Validation expand on separate concerns.
- The Examples section contains concrete code without repeating the prohibition sections.

No contradiction was found:

- URL waits are registered before actions.
- Navigation waits are paired with destination landmarks.
- `networkidle` is never accepted.
- Fixed sleeps and global timeout increases remain prohibited.
- Configured retries are not presented as a synchronization fix.

## 9. Static inspection versus runtime validation

This reassessment is based on:

- complete checker JSON,
- static inspection of Markdown,
- repository policy,
- UI instructions,
- reviewer source logic,
- the original baseline report.

It does **not** include:

- browser navigation,
- Playwright execution,
- live application verification,
- suite runs,
- trace or video inspection,
- or reviewer/test execution.

Accordingly, repository alignment is established statically. Runtime behavior remains out of scope and was not claimed.

## 10. Baseline report preservation

The original baseline report at `assessment-reports/interim/batch-2-synchronization-strategy-assessment.md` was not modified.
