import crypto from "crypto";
import fs from "fs";
import path from "path";
import { chromium } from "@playwright/test";
import { LocatorRepository, LocatorFile, parseLocatorFile } from "../src/core/LocatorRepository";
import { authenticate, authStateFile } from "../src/core/AuthScaffold";
import { loadSettings } from "../src/config/settings";

/**
 * Locator runtime probe - checks a locator file against the live DOM, which the
 * AST reviewer and the healer cannot see.
 *
 *   npm run locator-probe -- login dashboard     open each file's "url" on the current TEST_ENV and
 *   npm run locator-probe -- --all               record, per key, how many elements each candidate
 *                                                matches -> output/locators/<page>.probe.json
 *   npm run locator-probe -- --check [pages]     no browser: validate the recorded probes against the
 *                                                CURRENT locator files (CI, verify-generated)
 *
 * Rules (validateProbe):
 *   error    probe is stale (the locator file changed after it was probed) or missing
 *   error    a non-dynamic primary matched 0 elements (never valid / stale) or >1 (ambiguous)
 *   error    a dynamic primary matched >1 element (ambiguous whenever it is present)
 *   warning  a fallback matched more than one element (it would act on the wrong one if used)
 *
 * locator-strategist runs the probe after writing or changing a locator file and hands
 * the probe file over with it; a primary that does not match exactly one element is fixed
 * before handoff, or the chain stops and reports it.
 */
const ROOT = path.join(__dirname, "..");
const LOCATOR_DIR = path.join(ROOT, "src", "locators");
const PROBE_DIR = path.join(ROOT, "output", "locators");

export interface ProbeFile {
  page: string;
  url: string;
  env: string;
  probedAt: string;
  locatorFileHash: string;
  results: Record<string, { dynamic: boolean; primary: { candidate: string; count: number; sample?: string }; fallbacks: Array<{ candidate: string; count: number }> }>;
}

export interface ProbeProblem {
  severity: "error" | "warning" | "info";
  page: string;
  key?: string;
  message: string;
}

export const hashText = (text: string) => crypto.createHash("sha256").update(text.replace(/\r\n/g, "\n")).digest("hex").slice(0, 16);

export function locatorFilePath(page: string): string {
  return path.join(LOCATOR_DIR, `${page}.locators.json`);
}

export function probeFilePath(page: string, dir = PROBE_DIR): string {
  return path.join(dir, `${page}.probe.json`);
}

export function validateProbe(fileText: string, probe: ProbeFile | undefined): ProbeProblem[] {
  const file = parseLocatorFile(JSON.parse(fileText)) as LocatorFile;
  const page = file.page;
  if (!probe) return [{ severity: "error", page, message: `no probe recorded - run: npm run locator-probe -- ${page}` }];
  const out: ProbeProblem[] = [];
  if (probe.locatorFileHash !== hashText(fileText)) {
    out.push({ severity: "error", page, message: `probe is stale: ${page}.locators.json changed after it was probed (${probe.probedAt}) - re-run: npm run locator-probe -- ${page}` });
  }
  for (const [key, entry] of Object.entries(file.elements)) {
    const r = probe.results[key];
    if (!r) {
      out.push({ severity: "error", page, key, message: `"${key}" was not probed - re-run the probe` });
      continue;
    }
    const n = r.primary.count;
    if (entry.expectedMissing) {
      out.push({ severity: "info", page, key, message: `"${key}" is intentionally expected to match nothing (${entry.expectedMissing})` });
      if (n !== 0) out.push({ severity: "error", page, key, message: `"${key}" was expected to match nothing but matched ${n} elements` });
    } else if (entry.dynamic) {
      out.push({ severity: "info", page, key, message: `"${key}" is dynamic (${entry.dynamicReason}) - not required on page load; reviewer: confirm the reason` });
      if (n > 1) out.push({ severity: "error", page, key, message: `"${key}" primary ${r.primary.candidate} matched ${n} elements - ambiguous whenever it is present` });
    } else if (n === 0) {
      out.push({ severity: "error", page, key, message: `"${key}" primary ${r.primary.candidate} matched nothing on ${probe.url} - wrong or stale selector (or mark the entry "dynamic": true if it only appears after an interaction)` });
    } else if (n > 1) {
      out.push({ severity: "error", page, key, message: `"${key}" primary ${r.primary.candidate} matched ${n} elements - scope it (container, name, filter) so it identifies exactly one` });
    }
    for (const f of r.fallbacks) {
      if (f.count > 1) out.push({ severity: "warning", page, key, message: `"${key}" fallback ${f.candidate} matched ${f.count} elements - it would act on the first one if the primary breaks` });
    }
  }
  return out;
}

function readProbe(page: string, dir = PROBE_DIR): ProbeFile | undefined {
  const f = probeFilePath(page, dir);
  if (!fs.existsSync(f)) return undefined;
  try {
    return JSON.parse(fs.readFileSync(f, "utf-8")) as ProbeFile;
  } catch {
    return undefined;
  }
}

export function checkPages(pages: string[], dir = PROBE_DIR): ProbeProblem[] {
  return pages.flatMap((p) => validateProbe(fs.readFileSync(locatorFilePath(p), "utf-8"), readProbe(p, dir)));
}

export function allPages(): string[] {
  return fs.existsSync(LOCATOR_DIR) ? fs.readdirSync(LOCATOR_DIR).filter((f) => f.endsWith(".locators.json")).map((f) => f.replace(/\.locators\.json$/, "")).sort() : [];
}

async function probePages(pages: string[]): Promise<ProbeFile[]> {
  const settings = loadSettings();
  const texts = pages.map((p) => ({ page: p, text: fs.readFileSync(locatorFilePath(p), "utf-8") }));
  const needsAuth = texts.some((t) => (JSON.parse(t.text) as LocatorFile).requiresAuth);
  if (needsAuth) await authenticate(settings);
  const browser = await chromium.launch(process.env.QE_CHROMIUM_EXECUTABLE ? { executablePath: process.env.QE_CHROMIUM_EXECUTABLE } : {});
  const out: ProbeFile[] = [];
  try {
    for (const { page: name, text } of texts) {
      const repo = LocatorRepository.load(JSON.parse(text));
      const def = repo.definition;
      if (!def.url) throw new Error(`${name}.locators.json has no "url" - add the page path so the probe knows where to look`);
      const state = def.requiresAuth && fs.existsSync(authStateFile(settings.envName)) ? authStateFile(settings.envName) : undefined;
      const context = await browser.newContext({ baseURL: settings.baseUrl, storageState: state });
      const page = await context.newPage();
      await page.goto(def.url, { waitUntil: "load", timeout: settings.timeouts.navigation });
      if (def.requiresAuth && !state) console.warn(`[probe] ${name}: requiresAuth but no session for ${settings.envName} - results reflect the logged-out page`);
      // Give client-rendered pages a chance: wait until at least one non-dynamic primary is attached.
      const firstStatic = Object.entries(def.elements).find(([, e]) => !e.dynamic && !e.expectedMissing);
      if (firstStatic) await repo.resolveWithFallback(page, firstStatic[0]).catch(() => undefined);
      const results: ProbeFile["results"] = {};
      for (const [key, entry] of Object.entries(def.elements)) results[key] = { dynamic: Boolean(entry.dynamic), ...(await repo.probe(page, key)) };
      out.push({ page: name, url: def.url, env: settings.envName, probedAt: new Date().toISOString(), locatorFileHash: hashText(text), results });
      await context.close();
    }
  } finally {
    await browser.close();
  }
  return out;
}

function print(problems: ProbeProblem[]): void {
  for (const p of problems) console.log(`${p.severity === "error" ? "✗" : p.severity === "warning" ? "!" : "·"} ${p.page}${p.key ? `.${p.key}` : ""}: ${p.message}`);
}

if (require.main === module) {
  (async () => {
    const args = process.argv.slice(2);
    const named = args.filter((a) => !a.startsWith("--"));
    const pages = args.includes("--all") || !named.length ? allPages() : named;
    for (const p of pages) if (!fs.existsSync(locatorFilePath(p))) throw new Error(`no src/locators/${p}.locators.json`);
    if (!args.includes("--check")) {
      fs.mkdirSync(PROBE_DIR, { recursive: true });
      for (const probe of await probePages(pages)) {
        fs.writeFileSync(probeFilePath(probe.page), JSON.stringify(probe, null, 2) + "\n");
        console.log(`[probe] ${probe.page}: ${Object.keys(probe.results).length} key(s) probed on ${probe.env} ${probe.url} -> output/locators/${probe.page}.probe.json`);
      }
    }
    const problems = checkPages(pages);
    print(problems);
    const errors = problems.filter((p) => p.severity === "error").length;
    const warnings = problems.filter((p) => p.severity === "warning").length;
    console.log(`[probe] ${pages.length} page(s): ${errors} error(s), ${warnings} warning(s), ${problems.length - errors - warnings} dynamic entr(y/ies) to confirm.`);
    process.exit(errors ? 1 : 0);
  })().catch((e) => {
    console.error(`[probe] ${(e as Error).message}`);
    process.exit(1);
  });
}
