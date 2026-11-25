import crypto from "crypto";
import fs from "fs";
import path from "path";
import { spawnSync } from "child_process";
import { buildReport, loadRepoContext } from "../src/reviewer/reviewScripts";
import { listGeneratedTests, listTestFiles } from "../src/reviewer/generatedFiles";
import { validateDslObject, traceDsl } from "./validateDsl";
import { checkPages } from "./locatorProbe";

/**
 * The definition-of-done gate for AI-generated tests. Instructions in the agents say
 * "type-check, run, review"; this makes it a gate.
 *
 *   npm run verify-generated -- --tc TC-1042 --agent script-generator     verify one test case's files
 *   npm run verify-generated -- --op createItem --agent api-test-generator
 *   npm run verify-generated -- --files tests/ui/x.spec.ts ... --id my-change
 *     options: --no-run (skip executing the specs), --repeat <n> (default 2: run each test
 *              twice with retries off, so a test that only passes sometimes fails here)
 *
 *   npm run verify-generated -- --check        CI, no browser: every @generated spec in tests/ must be
 *                                              covered by a passing handoff whose file hashes match
 *                                              the files as they are now
 *
 * What it checks, for the spec(s) and the page objects, locator files and API clients
 * they import:
 *   typecheck  npx tsc --noEmit
 *   review     review-scripts rules (with the @generated gate) + API-001 / VER-006 - no errors
 *   dsl        the test case's DSL: schema, TRC-001 step coverage, TRC-002 locator keys
 *   probe      locator files: a current probe exists and every primary matches as declared
 *   run        npx playwright test <specs> --retries=0 --repeat-each=<n> - all pass
 *
 * It writes output/handoff/<id>.json (also when it fails, so the reason is visible) with the
 * result of each check and a hash of every file covered. Editing a covered file afterwards
 * makes the handoff stale: re-run verify-generated before merging.
 */
const ROOT = path.join(__dirname, "..");
export const HANDOFF_DIR = "output/handoff";

export interface CheckResult {
  ok: boolean;
  skipped?: string;
  details?: string[];
}

/** Suppressions (// review-ignore RULE: reason) in the covered files - recorded so a reviewer sees every exception. */
export function suppressions(root: string, files: string[]): string[] {
  return files.flatMap((f) => {
    if (!/\.(ts|tsx)$/.test(f) || !fs.existsSync(f)) return [];
    return fs.readFileSync(f, "utf-8").split("\n").flatMap((l, i) => {
      const m = l.match(/review-ignore\s+([A-Z]+-\d{3})\s*:\s*(\S.*)/);
      return m ? [`${rel(root, f)}:${i + 1} ${m[1]} - ${m[2].trim()}`] : [];
    });
  });
}

export function staticReview(root: string, tsFiles: string[]): CheckResult {
  const report = buildReport(tsFiles, "warning", loadRepoContext(root));
  const errors = report.findings.filter((f) => f.severity === "error");
  const supp = suppressions(root, tsFiles);
  return {
    ok: errors.length === 0,
    details: [
      ...report.findings.slice(0, 40).map((f) => `${f.severity} ${f.ruleId} ${f.file}:${f.line} ${f.message}`),
      ...supp.map((x) => `suppressed ${x}`),
    ],
  };
}

export interface Handoff {
  schema: 1;
  id: string;
  agent: string;
  promptVersion?: string;
  patternIds?: string[];
  env: string;
  verifiedAt: string;
  files: Record<string, string>;
  checks: Record<"typecheck" | "review" | "dsl" | "probe" | "run", CheckResult>;
  ok: boolean;
}

const rel = (root: string, f: string) => path.relative(root, f).split(path.sep).join("/");
export const sha = (text: string) => crypto.createHash("sha256").update(text.replace(/\r\n/g, "\n")).digest("hex").slice(0, 16);

/** Test files tagged @tc:<id> / @op:<id> (the same file set Playwright runs). */
export function specsForTag(root: string, tag: string): string[] {
  const re = new RegExp(`${tag.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![A-Za-z0-9_.-])`);
  return listTestFiles(root).filter((f) => re.test(fs.readFileSync(path.join(root, f), "utf-8"))).map((f) => path.join(root, f));
}

/** Where a test's behaviour lives besides the spec: these are hashed into the handoff. */
const COVERED = /^(tests\/|src\/(pages|locators|api\/clients|fixtures)\/|test-data\/)/;

function resolveImport(fromFile: string, spec: string): string | undefined {
  const base = path.resolve(path.dirname(fromFile), spec.replace(/\.js$/, ""));
  for (const c of [base, `${base}.ts`, `${base}.tsx`, `${base}.json`, path.join(base, "index.ts")]) {
    if (fs.existsSync(c) && fs.statSync(c).isFile()) return c;
  }
  return undefined;
}

/**
 * The spec plus everything it reaches through relative imports (any depth, through src/fixtures
 * to the API clients, through page objects to their locator JSON), keeping the files that hold
 * test behaviour (COVERED), plus the test data the fixtures load at run time. Framework code
 * (src/core, src/config...) is followed but not hashed: a framework change is reviewed on its own.
 */
export function relatedFiles(root: string, specs: string[]): string[] {
  const seen = new Set<string>();
  const queue = [...specs];
  while (queue.length) {
    const f = queue.shift()!;
    if (seen.has(f) || !fs.existsSync(f)) continue;
    seen.add(f);
    if (!/\.(ts|tsx|js|mjs)$/.test(f)) continue;
    const text = fs.readFileSync(f, "utf-8");
    for (const m of text.matchAll(/(?:from\s+|import\s*\(\s*|require\s*\(\s*)["'](\.{1,2}\/[^"']+)["']/g)) {
      const target = resolveImport(f, m[1]);
      if (target && !target.includes(`${path.sep}node_modules${path.sep}`)) queue.push(target);
    }
  }
  const dataDir = path.join(root, "test-data");
  if (fs.existsSync(dataDir)) for (const d of fs.readdirSync(dataDir).filter((x) => x.endsWith(".json"))) seen.add(path.join(dataDir, d));
  return [...seen].filter((f) => COVERED.test(rel(root, f))).sort();
}

function run(cmd: string, args: string[], root: string): { status: number; out: string } {
  const r = spawnSync(cmd, args, { cwd: root, encoding: "utf-8", shell: process.platform === "win32", env: process.env, maxBuffer: 32 * 1024 * 1024 });
  return { status: r.status ?? 1, out: `${r.stdout ?? ""}${r.stderr ?? ""}` };
}

function findDsl(root: string, dslDir: string, testCaseId: string): string | undefined {
  const dir = path.join(root, dslDir);
  if (!fs.existsSync(dir)) return undefined;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".dsl.json"))) {
    try {
      if (JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")).testCaseId === testCaseId) return path.join(dir, f);
    } catch {
      // reported by dsl:validate
    }
  }
  return undefined;
}

/**
 * locator-strategist's stop-and-report contract: when a locator cannot be sourced it writes
 * <dsl dir>/<name>.blocked.json and stops; nothing downstream may proceed on a guess.
 */
export function findBlocked(root: string, dslDir: string, testCaseId: string): { file: string; summary: string } | undefined {
  const dir = path.join(root, dslDir);
  if (!fs.existsSync(dir)) return undefined;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".blocked.json"))) {
    try {
      const b = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as { testCaseId?: string; unresolved?: Array<{ sourceStep?: number; element?: string; reason?: string }> };
      if (b.testCaseId !== testCaseId) continue;
      const items = (b.unresolved ?? []).map((u) => `step ${u.sourceStep ?? "?"} ${u.element ?? ""}: ${u.reason ?? "no reason given"}`.trim());
      return { file: path.join(dir, f), summary: items.join("; ") || "no details" };
    } catch {
      return { file: path.join(dir, f), summary: "unreadable blocked file" };
    }
  }
  return undefined;
}

export function readManifest(root: string, agent: string): { promptVersion?: string; patternIds?: string[] } {
  const f = path.join(root, ".claude", "agents", `${agent}.manifest.json`);
  if (!fs.existsSync(f)) return {};
  try {
    const m = JSON.parse(fs.readFileSync(f, "utf-8"));
    return { promptVersion: m.promptVersion, patternIds: m.patternIds };
  } catch {
    return {};
  }
}

export interface VerifyOptions {
  root?: string;
  id: string;
  agent: string;
  specs: string[];
  extraFiles?: string[];
  testCaseId?: string;
  run?: boolean;
  repeat?: number;
}

export function verify(opts: VerifyOptions): Handoff {
  const root = opts.root ?? ROOT;
  const project = JSON.parse(fs.readFileSync(path.join(root, "config", "project.json"), "utf-8"));
  const files = [...new Set([...relatedFiles(root, opts.specs), ...(opts.extraFiles ?? []).map((f) => path.resolve(root, f))])].sort();
  const tsFiles = files.filter((f) => f.endsWith(".ts"));
  const checks = {} as Handoff["checks"];

  const tsc = run("npx", ["tsc", "--noEmit"], root);
  checks.typecheck = { ok: tsc.status === 0, details: tsc.status === 0 ? undefined : tsc.out.split("\n").filter(Boolean).slice(0, 20) };

  const review = staticReview(root, tsFiles);
  checks.review = review;

  if (opts.testCaseId) {
    const dslDir = project.layout?.dsl ?? "output/dsl/testcases";
    const dslFile = findDsl(root, dslDir, opts.testCaseId);
    const blocked = findBlocked(root, dslDir, opts.testCaseId);
    if (blocked) checks.dsl = { ok: false, details: [`${rel(root, blocked.file)}: locator-strategist reported the chain as blocked - ${blocked.summary}`] };
    else if (!dslFile) checks.dsl = { ok: false, details: [`no DSL with testCaseId ${opts.testCaseId} in ${project.layout?.dsl ?? "output/dsl/testcases"} - the chain starts with step-parser`] };
    else {
      const dsl = JSON.parse(fs.readFileSync(dslFile, "utf-8"));
      const errs = validateDslObject(dsl, project.testCaseSources?.idPattern);
      const all = errs.length ? errs : traceDsl(rel(root, dslFile), dsl, { root, inbox: project.testCaseSources?.inbox, enriched: true });
      checks.dsl = { ok: all.length === 0, details: all.length ? all : [rel(root, dslFile)] };
    }
  } else checks.dsl = { ok: true, skipped: "no test case id (API-only or --files change)" };

  const pages = files.filter((f) => /src\/locators\/[^/]+\.locators\.json$/.test(f)).map((f) => path.basename(f).replace(/\.locators\.json$/, ""));
  if (pages.length) {
    const problems = checkPages(pages, path.join(root, "output", "locators"));
    checks.probe = { ok: !problems.some((p) => p.severity === "error"), details: problems.map((p) => `${p.severity} ${p.page}${p.key ? `.${p.key}` : ""}: ${p.message}`) };
  } else checks.probe = { ok: true, skipped: "no locator files involved" };

  if (opts.run === false) checks.run = { ok: true, skipped: "--no-run" };
  else {
    const specs = opts.specs.map((f) => rel(root, f));
    const projects = new Set<string>();
    for (const s of specs) projects.add(s.startsWith("tests/api/") ? "api" : "ui*");
    const args = ["playwright", "test", ...specs, ...[...projects].flatMap((p) => ["--project", p]), "--retries=0", `--repeat-each=${opts.repeat ?? 2}`, "--reporter=line"];
    const r = run("npx", args, root);
    const summary = r.out.split("\n").filter((l) => /\b(passed|failed|flaky|skipped|did not run)\b/.test(l) && !/^\s*\[/.test(l)).map((l) => l.trim());
    checks.run = { ok: r.status === 0, details: [`npx ${args.join(" ")}`, ...summary.slice(-6), ...(r.status === 0 ? [] : r.out.split("\n").filter((l) => /Error:|✘|failed/.test(l)).slice(0, 10))] };
  }

  const manifest = readManifest(root, opts.agent);
  const handoff: Handoff = {
    schema: 1,
    id: opts.id,
    agent: opts.agent,
    ...manifest,
    env: process.env.TEST_ENV || project.defaultEnvironment,
    verifiedAt: new Date().toISOString(),
    files: Object.fromEntries(files.map((f) => [rel(root, f), sha(fs.readFileSync(f, "utf-8"))])),
    checks,
    ok: Object.values(checks).every((c) => c.ok),
  };
  const dir = path.join(root, HANDOFF_DIR);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `${opts.id.replace(/[^A-Za-z0-9_.-]/g, "_")}.json`), JSON.stringify(handoff, null, 2) + "\n");
  return handoff;
}

export function loadHandoffs(root: string): Handoff[] {
  const dir = path.join(root, HANDOFF_DIR);
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .flatMap((f) => {
      try {
        return [JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as Handoff];
      } catch {
        return [];
      }
    });
}

/**
 * CI check - the handoff file is evidence, not proof, so nothing in it is taken on trust:
 *   - the NEWEST handoff covering a spec decides (re-running with a new --id can't shop for a pass)
 *   - its file list must include every file the spec reaches NOW (recomputed), with matching hashes
 *   - every check must have run: no --no-run, and a @tc-tagged spec needs its DSL check
 *   - the static checks (review, DSL, probe) are re-run here against the current files
 * Running the specs is not repeated here: the CI suites run every spec, and heal-gate blocks
 * a generated spec that only passed on retry.
 */
export function checkHandoffs(root = ROOT, opts: { rerun?: boolean } = {}): string[] {
  const generated = [...listGeneratedTests(root).keys()];
  const handoffs = loadHandoffs(root);
  const problems: string[] = [];
  const project = fs.existsSync(path.join(root, "config", "project.json")) ? JSON.parse(fs.readFileSync(path.join(root, "config", "project.json"), "utf-8")) : {};
  for (const spec of generated) {
    const covering = handoffs.filter((h) => h.files && spec in h.files).sort((a, b) => String(b.verifiedAt).localeCompare(String(a.verifiedAt)));
    if (!covering.length) {
      problems.push(`${spec}: @generated but no handoff in ${HANDOFF_DIR}/ - run npm run verify-generated for it`);
      continue;
    }
    const h = covering[0];
    const checks = h.checks ?? ({} as Handoff["checks"]);
    const failed = (["typecheck", "review", "dsl", "probe", "run"] as const).filter((k) => !checks[k]?.ok);
    if (failed.length) {
      problems.push(`${spec}: newest handoff ${h.id} failed or is incomplete (${failed.join(", ")}) - fix and re-run npm run verify-generated`);
      continue;
    }
    if (checks.run.skipped) {
      problems.push(`${spec}: handoff ${h.id} was made with the run skipped (${checks.run.skipped}) - a handoff must include running the specs`);
      continue;
    }
    const text = fs.readFileSync(path.join(root, spec), "utf-8");
    const tc = text.match(/@tc:([A-Za-z0-9_.-]+)/)?.[1];
    if (tc && checks.dsl.skipped) {
      problems.push(`${spec}: tagged @tc:${tc} but handoff ${h.id} skipped the DSL check - verify with --tc ${tc}`);
      continue;
    }
    const now = relatedFiles(root, [path.join(root, spec)]).map((f) => rel(root, f));
    const missing = now.filter((f) => !(f in h.files));
    const changed = Object.entries(h.files).filter(([f, hash]) => !fs.existsSync(path.join(root, f)) || sha(fs.readFileSync(path.join(root, f), "utf-8")) !== hash).map(([f]) => f);
    if (missing.length || changed.length) {
      problems.push(`${spec}: handoff ${h.id} is stale - ${[changed.length ? `changed since verification: ${changed.join(", ")}` : "", missing.length ? `not covered: ${missing.join(", ")}` : ""].filter(Boolean).join("; ")} - re-run npm run verify-generated`);
      continue;
    }
    if (opts.rerun !== false) {
      const abs = now.map((f) => path.join(root, f));
      const review = staticReview(root, abs.filter((f) => /\.(ts|tsx)$/.test(f)));
      if (!review.ok) problems.push(`${spec}: review fails now: ${(review.details ?? []).filter((d) => d.startsWith("error")).slice(0, 3).join(" | ")}`);
      if (tc) {
        const dslDir = project.layout?.dsl ?? "output/dsl/testcases";
        if (findBlocked(root, dslDir, tc)) problems.push(`${spec}: the chain for ${tc} is blocked (${dslDir}/*.blocked.json)`);
        const dslFile = findDsl(root, dslDir, tc);
        if (!dslFile) problems.push(`${spec}: no DSL with testCaseId ${tc}`);
        else {
          const d = JSON.parse(fs.readFileSync(dslFile, "utf-8"));
          const errs = validateDslObject(d, project.testCaseSources?.idPattern);
          const all = errs.length ? errs : traceDsl(rel(root, dslFile), d, { root, inbox: project.testCaseSources?.inbox, enriched: true });
          if (all.length) problems.push(`${spec}: DSL fails now: ${all.slice(0, 2).join(" | ")}`);
        }
      }
      const pages = now.filter((f) => /^src\/locators\/[^/]+\.locators\.json$/.test(f)).map((f) => path.basename(f).replace(/\.locators\.json$/, ""));
      const probeErrors = pages.length ? checkPages(pages, path.join(root, "output", "locators")).filter((p) => p.severity === "error") : [];
      if (probeErrors.length) problems.push(`${spec}: locator probe fails now: ${probeErrors.slice(0, 2).map((p) => p.message).join(" | ")}`);
    }
  }
  return problems;
}

function argValue(args: string[], name: string): string | undefined {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
}

if (require.main === module) {
  const args = process.argv.slice(2);
  if (args.includes("--check")) {
    const problems = checkHandoffs();
    for (const p of problems) console.error(`✗ ${p}`);
    console.log(problems.length ? `verify-generated --check: ${problems.length} problem(s).` : "verify-generated --check: every @generated spec has a passing, current handoff.");
    process.exit(problems.length ? 1 : 0);
  }
  const tc = argValue(args, "--tc");
  const op = argValue(args, "--op");
  const filesIdx = args.indexOf("--files");
  const listed = filesIdx >= 0 ? args.slice(filesIdx + 1).filter((a, i, all) => !a.startsWith("--") && all.slice(0, i).every((x) => !x.startsWith("--"))) : [];
  const specs = tc ? specsForTag(ROOT, `@tc:${tc}`) : op ? specsForTag(ROOT, `@op:${op}`) : listed.filter((f) => f.endsWith(".spec.ts")).map((f) => path.resolve(ROOT, f));
  if (!specs.length) {
    console.error(`verify-generated: no spec found for ${tc ? `@tc:${tc}` : op ? `@op:${op}` : "--files"}.`);
    process.exit(2);
  }
  const repeat = Number(argValue(args, "--repeat") ?? 2);
  const h = verify({
    id: argValue(args, "--id") ?? tc ?? op ?? `change-${Date.now()}`,
    agent: argValue(args, "--agent") ?? "unknown",
    specs,
    extraFiles: listed.filter((f) => !f.endsWith(".spec.ts")),
    testCaseId: tc,
    run: !args.includes("--no-run"),
    repeat: Number.isFinite(repeat) && repeat > 0 ? repeat : 2,
  });
  for (const [name, c] of Object.entries(h.checks)) {
    console.log(`${c.ok ? "✓" : "✗"} ${name}${c.skipped ? ` (skipped: ${c.skipped})` : ""}`);
    if (!c.ok || name === "run") for (const d of c.details ?? []) console.log(`    ${d}`);
  }
  console.log(`verify-generated: ${h.ok ? "PASS" : "FAIL"} - wrote ${HANDOFF_DIR}/${h.id}.json covering ${Object.keys(h.files).length} file(s).`);
  process.exit(h.ok ? 0 : 1);
}
