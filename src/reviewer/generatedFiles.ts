import fs from "fs";
import path from "path";
import { isGeneratedSource } from "./reviewSource";

/**
 * ONE definition of "a test file" and "an AI-generated test file", shared by every gate
 * (verify-generated --check, heal-gate, pr-handoff-check, learn-efficacy) so none of them
 * can disagree with what Playwright actually runs.
 *
 * Test file = what the ui/api/smoke projects pick up with Playwright's default testMatch:
 * *.spec.ts / *.test.ts (also .tsx/.js/.mjs) anywhere under tests/, except the framework's own
 * top-level tests/meta and tests/fixtures (a nested "fixtures" folder inside tests/ui still runs,
 * so it is still gated).
 */
export const TEST_FILE = /\.(spec|test)\.(ts|tsx|js|mjs|cjs)$/;

const norm = (p: string) => p.split(path.sep).join("/");

export function listTestFiles(root: string): string[] {
  const out: string[] = [];
  const walk = (d: string) => {
    if (!fs.existsSync(d)) return;
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      const rel = norm(path.relative(root, p));
      if (e.isDirectory()) {
        if (e.name === "node_modules" || rel === "tests/meta" || rel === "tests/fixtures") continue;
        walk(p);
      } else if (e.isFile() && TEST_FILE.test(e.name)) out.push(rel);
    }
  };
  walk(path.join(root, "tests"));
  return out.sort();
}

/** Test files carrying the @generated marker, with their text. */
export function listGeneratedTests(root: string): Map<string, string> {
  const out = new Map<string, string>();
  for (const rel of listTestFiles(root)) {
    const text = fs.readFileSync(path.join(root, rel), "utf-8");
    if (isGeneratedSource(text)) out.set(rel, text);
  }
  return out;
}
