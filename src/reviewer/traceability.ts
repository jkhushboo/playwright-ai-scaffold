import fs from "fs";
import path from "path";
import { makeFinding } from "./reviewSource";
import { Finding } from "./types";

/**
 * DSL-side traceability (run by npm run dsl:validate):
 *
 *   TRC-001  every numbered step of the manual test case is covered - as a DSL step's
 *            sourceStep or a manualSteps entry. Counting steps would not work: one manual
 *            step routinely becomes several DSL steps (fill, fill, click).
 *   TRC-002  (stage "enriched") every act/verify locatorKey exists in src/locators/*.locators.json.
 */

/**
 * Step numbers of a manual test case: rows of a markdown table whose first cell is a
 * number ("| 3 | ..."), or numbered list lines ("3. ..." / "3) ...") - from the "Steps"
 * section when there is one, else the whole file. Returns [] when it can't tell.
 */
export function manualStepNumbers(text: string): number[] {
  const lines = text.split(/\r?\n/);
  const start = lines.findIndex((l) => /^#{1,6}\s*steps\b/i.test(l));
  let section = lines;
  if (start >= 0) {
    const rel = lines.slice(start + 1).findIndex((l) => /^#{1,6}\s/.test(l));
    section = lines.slice(start + 1, rel < 0 ? undefined : start + 1 + rel);
  }
  const nums = new Set<number>();
  for (const line of section) {
    const row = line.match(/^\s*\|\s*(\d{1,3})\s*\|/);
    const item = line.match(/^\s*(\d{1,3})[.)]\s+\S/);
    const n = row?.[1] ?? item?.[1];
    if (n) nums.add(Number(n));
  }
  return [...nums].sort((a, b) => a - b);
}

export interface DslForTrace {
  steps: Array<{ kind: string; locatorKey?: string; sourceStep?: number }>;
  manualSteps?: Array<{ sourceStep: number }>;
}

export function checkStepCoverage(relDsl: string, dsl: DslForTrace, manualText: string, manualFile: string): Finding[] {
  const wanted = manualStepNumbers(manualText);
  if (!wanted.length) return [];
  const covered = new Set<number>([
    ...dsl.steps.map((s) => s.sourceStep).filter((n): n is number => typeof n === "number"),
    ...(dsl.manualSteps ?? []).map((m) => m.sourceStep),
  ]);
  const missing = wanted.filter((n) => !covered.has(n));
  if (!missing.length) return [];
  return [
    makeFinding("TRC-001", relDsl, 1, `Manual step(s) ${missing.join(", ")} of ${manualFile} are not covered by any DSL step's sourceStep or by manualSteps.`,
      "Re-run step-parser for the missing steps, or record them in manualSteps with the reason they cannot be automated."),
  ];
}

/** Every element key across src/locators/*.locators.json. */
export function knownLocatorKeys(root: string): Set<string> {
  const dir = path.join(root, "src", "locators");
  const keys = new Set<string>();
  if (!fs.existsSync(dir)) return keys;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".locators.json"))) {
    try {
      const j = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as { elements?: Record<string, unknown> };
      for (const k of Object.keys(j.elements ?? {})) keys.add(k);
    } catch {
      // LocatorRepository.parseLocatorFile reports malformed files
    }
  }
  return keys;
}

export function checkLocatorKeys(relDsl: string, dsl: DslForTrace, keys: ReadonlySet<string>): Finding[] {
  const unknown = [...new Set(dsl.steps.filter((s) => (s.kind === "act" || s.kind === "verify") && s.locatorKey && !keys.has(s.locatorKey)).map((s) => s.locatorKey!))];
  if (!unknown.length) return [];
  return [
    makeFinding("TRC-002", relDsl, 1, `locatorKey(s) not found in src/locators/: ${unknown.join(", ")}.`,
      "locator-strategist must add each key to the screen's *.locators.json (sourced and probed), or stop the chain and report it as blocked - never leave a guessed key."),
  ];
}

/** The manual test case a DSL was parsed from: dsl.source.file, else the inbox file whose name starts with the testCaseId. */
export function findManualCase(root: string, inbox: string, dsl: { testCaseId?: string; source?: { file?: string } }): string | undefined {
  if (dsl.source?.file) {
    const p = path.isAbsolute(dsl.source.file) ? dsl.source.file : path.join(root, dsl.source.file);
    if (fs.existsSync(p)) return p;
    const inInbox = path.join(root, inbox, path.basename(dsl.source.file));
    if (fs.existsSync(inInbox)) return inInbox;
  }
  if (!dsl.testCaseId) return undefined;
  const dir = path.join(root, inbox);
  if (!fs.existsSync(dir)) return undefined;
  const hit = fs.readdirSync(dir).find((f) => f === dsl.testCaseId || f.startsWith(`${dsl.testCaseId}-`) || f.startsWith(`${dsl.testCaseId}.`) || f.startsWith(`${dsl.testCaseId}_`));
  return hit ? path.join(dir, hit) : undefined;
}
