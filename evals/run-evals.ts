import fs from "fs";
import os from "os";
import path from "path";
import { spawnSync } from "child_process";
import { buildReport, loadRepoContext } from "../src/reviewer/reviewScripts";
import { validateDslObject, traceDsl } from "../scripts/validateDsl";
import { checkPages } from "../scripts/locatorProbe";
import { readManifest } from "../scripts/verifyGenerated";

/**
 * Prompt-level evals: does the agent chain, as configured right now (agent text +
 * skills + learned patterns), produce production-ready output on known cases?
 *
 *   npm run evals -- --runner replay --candidate good          score recorded outputs (harness self-test, CI)
 *   npm run evals -- --runner claude                            run Claude Code headless on every case
 *   npm run evals -- --runner copilot --case tc004-ui           run the Copilot CLI on one case
 *   options: --skip run (no Playwright execution), --compare evals/baseline.json (exit 1 on any
 *            case scoring below baseline), --update-baseline, --out <file>
 *
 * Each case (evals/cases/<id>/case.json) names the agent, the prompt, input files copied into a
 * fresh copy of the repo, and deterministic checks - no model grades another model:
 *   required  typecheck · review (incl. the @generated gate) · dsl (schema + traceability) ·
 *             probe · run (Playwright against the demo app) · exists
 *   weighted  contains / not-contains (regex over the produced files)
 * Score = 0 if any required check fails, else the weighted share of passed weighted checks.
 *
 * Results record the agent's manifest (promptVersion, patternIds), so a score can be tied to
 * the exact skills and learned patterns that produced it - the input to learn-efficacy and to
 * the optional "publish requires eval" gate.
 */
const ROOT = path.join(__dirname, "..");
const CASES_DIR = path.join(__dirname, "cases");

export interface Check {
  type: "typecheck" | "review" | "dsl" | "probe" | "run" | "exists" | "contains" | "not-contains";
  /** glob-ish: a path relative to the repo, `*` allowed in the last segment */
  file?: string;
  pattern?: string;
  weight?: number;
  /** for dsl: also require TRC-002 (locator keys exist) */
  enriched?: boolean;
  /** only files whose content matches this regex (e.g. "@tc:TC-004": just the case's own spec) */
  scope?: string;
  /** for probe: page names */
  pages?: string[];
  /** for run: spec files to run (globs) */
  specs?: string[];
  /** for run: only tests whose title matches (e.g. "@tc:TC-004") */
  grep?: string;
  /** for run: projects (default: api for tests/api, else ui*) */
  projects?: string[];
  description?: string;
}

export interface EvalCase {
  id: string;
  agent: string;
  prompt: string;
  /** produced files to look at (relative paths, `*` allowed in the last segment) */
  outputs: string[];
  required: Check[];
  weighted: Check[];
}

export interface CheckOutcome {
  check: Check;
  ok: boolean;
  detail?: string;
}

export interface CaseResult {
  id: string;
  agent: string;
  promptVersion?: string;
  patternIds?: string[];
  runner: string;
  score: number;
  required: CheckOutcome[];
  weighted: CheckOutcome[];
  durationMs: number;
}

export interface EvalRun {
  generatedAt: string;
  runner: string;
  cases: CaseResult[];
  mean: number;
}

interface RunnerConfig {
  command: string;
  args: string[];
  timeoutMs?: number;
}

export function loadCases(filter?: string): Array<{ dir: string; spec: EvalCase }> {
  return fs
    .readdirSync(CASES_DIR, { withFileTypes: true })
    .filter((d) => d.isDirectory() && (!filter || d.name === filter))
    .map((d) => ({ dir: path.join(CASES_DIR, d.name), spec: JSON.parse(fs.readFileSync(path.join(CASES_DIR, d.name, "case.json"), "utf-8")) as EvalCase }));
}

function copyDir(src: string, dst: string): void {
  if (!fs.existsSync(src)) return;
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, e.name), d = path.join(dst, e.name);
    if (e.isSymbolicLink()) continue; // never follow links out of the repo
    if (e.isDirectory()) {
      fs.mkdirSync(d, { recursive: true });
      copyDir(s, d);
    } else {
      fs.mkdirSync(path.dirname(d), { recursive: true });
      fs.copyFileSync(s, d);
    }
  }
}

/** A throwaway copy of the repo (node_modules linked, run artefacts left out). */
export function makeWorkspace(root = ROOT): string {
  const ws = fs.mkdtempSync(path.join(os.tmpdir(), "qe-eval-"));
  const skip = new Set(["node_modules", ".git", "test-results", "playwright-report", "blob-report", "logs", ".auth"]);
  for (const e of fs.readdirSync(root, { withFileTypes: true })) {
    // never hand secrets or sessions to an agent under evaluation
    if (skip.has(e.name) || e.isSymbolicLink() || (e.name.startsWith(".env") && e.name !== ".env.example")) continue;
    const s = path.join(root, e.name), d = path.join(ws, e.name);
    if (e.isDirectory()) {
      fs.mkdirSync(d, { recursive: true });
      copyDir(s, d);
    } else fs.copyFileSync(s, d);
  }
  if (fs.existsSync(path.join(root, "node_modules"))) fs.symlinkSync(path.join(root, "node_modules"), path.join(ws, "node_modules"), process.platform === "win32" ? "junction" : "dir");
  return ws;
}

/** Minimal glob: `**` = any depth, `*` = within one path segment. Paths relative to the workspace. */
export function expand(ws: string, pattern: string): string[] {
  if (!pattern.includes("*")) return fs.existsSync(path.join(ws, pattern)) ? [path.join(ws, pattern)] : [];
  const staticPrefix = pattern.split("/").filter((seg, i, all) => !all.slice(0, i + 1).some((x) => x.includes("*"))).join("/");
  const re = new RegExp(`^${pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*\*\//g, "\u0000").replace(/\*/g, "[^/]*").replace(/\u0000/g, "(?:.*/)?")}$`);
  const out: string[] = [];
  const walk = (d: string) => {
    if (!fs.existsSync(d)) return;
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      if (e.isDirectory()) {
        if (e.name !== "node_modules") walk(p);
      } else if (re.test(path.relative(ws, p).split(path.sep).join("/"))) out.push(p);
    }
  };
  walk(path.join(ws, staticPrefix));
  return out.sort();
}

function sh(cmd: string, args: string[], cwd: string, timeoutMs = 600_000): { status: number; out: string } {
  const r = spawnSync(cmd, args, { cwd, encoding: "utf-8", timeout: timeoutMs, shell: process.platform === "win32", maxBuffer: 64 * 1024 * 1024, env: process.env });
  return { status: r.status ?? 1, out: `${r.stdout ?? ""}${r.stderr ?? ""}` };
}

export function runCheck(ws: string, c: Check, outputs: string[], skip: Set<string>): CheckOutcome {
  if (skip.has(c.type)) return { check: c, ok: true, detail: "skipped" };
  const scoped = (list: string[]) => (c.scope ? list.filter((f) => new RegExp(c.scope!, "m").test(fs.readFileSync(f, "utf-8"))) : list);
  const files = scoped(c.file ? expand(ws, c.file) : outputs);
  switch (c.type) {
    case "exists":
      return { check: c, ok: files.length > 0, detail: files.length ? files.map((f) => path.relative(ws, f)).join(", ") : `nothing matches ${c.file}` };
    case "typecheck": {
      const r = sh("npx", ["tsc", "--noEmit"], ws);
      return { check: c, ok: r.status === 0, detail: r.status ? r.out.split("\n").slice(0, 5).join(" | ") : undefined };
    }
    case "review": {
      const ts = files.filter((f) => f.endsWith(".ts"));
      if (!ts.length) return { check: c, ok: false, detail: "no .ts output to review" };
      const report = buildReport(ts, "warning", loadRepoContext(ws));
      const errors = report.findings.filter((f) => f.severity === "error");
      return { check: c, ok: errors.length === 0, detail: errors.slice(0, 5).map((f) => `${f.ruleId} ${path.basename(f.file)}:${f.line}`).join(", ") || undefined };
    }
    case "dsl": {
      const dsls = files.filter((f) => f.endsWith(".dsl.json"));
      if (!dsls.length) return { check: c, ok: false, detail: "no DSL output" };
      const project = JSON.parse(fs.readFileSync(path.join(ws, "config", "project.json"), "utf-8"));
      const problems = dsls.flatMap((f) => {
        const d = JSON.parse(fs.readFileSync(f, "utf-8"));
        const e = validateDslObject(d, project.testCaseSources?.idPattern);
        return e.length ? e : traceDsl(path.relative(ws, f), d, { root: ws, inbox: project.testCaseSources?.inbox, enriched: c.enriched });
      });
      return { check: c, ok: problems.length === 0, detail: problems.slice(0, 5).join(" | ") || undefined };
    }
    case "probe": {
      const problems = checkPages(c.pages ?? [], path.join(ws, "output", "locators")).filter((p) => p.severity === "error");
      return { check: c, ok: problems.length === 0, detail: problems.map((p) => p.message).slice(0, 3).join(" | ") || undefined };
    }
    case "run": {
      const specs = (c.specs ?? []).flatMap((s) => expand(ws, s)).map((f) => path.relative(ws, f));
      if (!specs.length && !c.grep) return { check: c, ok: false, detail: "no spec to run" };
      const projects = (c.projects ?? [...new Set(specs.map((s) => (s.startsWith("tests/api/") ? "api" : "ui*")))]).flatMap((p) => ["--project", p]);
      const r = sh("npx", ["playwright", "test", ...specs, ...projects, ...(c.grep ? ["--grep", c.grep] : []), "--retries=0", "--reporter=line"], ws);
      return { check: c, ok: r.status === 0, detail: r.out.split("\n").filter((l) => /passed|failed|flaky/.test(l) && !/^\s*\[/.test(l)).slice(-2).join(" | ") };
    }
    case "contains":
    case "not-contains": {
      const re = new RegExp(c.pattern ?? "", "m");
      const hit = files.some((f) => re.test(fs.readFileSync(f, "utf-8")));
      const ok = c.type === "contains" ? hit : !hit && files.length > 0;
      return { check: c, ok, detail: c.description };
    }
    default:
      return { check: c, ok: false, detail: `unknown check type ${(c as Check).type}` };
  }
}

export function score(required: CheckOutcome[], weighted: CheckOutcome[]): number {
  if (required.some((r) => !r.ok)) return 0;
  const total = weighted.reduce((n, w) => n + (w.check.weight ?? 1), 0);
  if (!total) return 1;
  return Math.round((weighted.filter((w) => w.ok).reduce((n, w) => n + (w.check.weight ?? 1), 0) / total) * 1000) / 1000;
}

export function runCase(dir: string, c: EvalCase, runner: string, opts: { candidate?: string; config?: Record<string, RunnerConfig>; skip?: Set<string>; keep?: boolean } = {}): CaseResult {
  const started = Date.now();
  const ws = makeWorkspace();
  try {
    copyDir(path.join(dir, "input"), ws);
    if (runner === "replay") {
      const cand = path.join(dir, "candidates", opts.candidate ?? "good");
      if (!fs.existsSync(cand)) throw new Error(`no recorded candidate ${path.relative(ROOT, cand)}`);
      copyDir(cand, ws);
    } else {
      const rc = opts.config?.[runner];
      if (!rc) throw new Error(`no runner "${runner}" in evals/config.json`);
      const args = rc.args.map((a) => a.split("{prompt}").join(c.prompt).split("{agent}").join(c.agent)); // no $-pattern surprises
      const r = sh(rc.command, args, ws, rc.timeoutMs ?? 1_800_000);
      if (r.status !== 0) console.warn(`[evals] ${c.id}: runner exited ${r.status}: ${r.out.slice(-400)}`);
    }
    const outputs = c.outputs.flatMap((o) => expand(ws, o));
    const skip = opts.skip ?? new Set<string>();
    const required = c.required.map((k) => runCheck(ws, k, outputs, skip));
    const weighted = c.weighted.map((k) => runCheck(ws, k, outputs, skip));
    const m = readManifest(ROOT, c.agent);
    return { id: c.id, agent: c.agent, ...m, runner: runner === "replay" ? `replay:${opts.candidate ?? "good"}` : runner, score: score(required, weighted), required, weighted, durationMs: Date.now() - started };
  } finally {
    if (!opts.keep) fs.rmSync(ws, { recursive: true, force: true });
  }
}

export function compare(run: EvalRun, baseline: EvalRun): string[] {
  if (baseline.runner && run.runner !== baseline.runner) return [`baseline was recorded with runner "${baseline.runner}", this run used "${run.runner}" - record a baseline per runner (--update-baseline)`];
  const base = new Map((baseline.cases ?? []).map((c) => [c.id, c.score]));
  return run.cases.filter((c) => base.has(c.id) && c.score < base.get(c.id)!).map((c) => `${c.id}: ${c.score} < baseline ${base.get(c.id)}`);
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const val = (n: string) => (args.indexOf(n) >= 0 ? args[args.indexOf(n) + 1] : undefined);
  const runner = val("--runner") ?? "replay";
  const config = JSON.parse(fs.readFileSync(path.join(__dirname, "config.json"), "utf-8")).runners as Record<string, RunnerConfig>;
  const skip = new Set((val("--skip") ?? "").split(",").filter(Boolean));
  const cases = loadCases(val("--case"));
  const results = cases.map(({ dir, spec }) => {
    const r = runCase(dir, spec, runner, { candidate: val("--candidate"), config, skip, keep: args.includes("--keep") });
    console.log(`${r.score === 0 ? "✗" : "✓"} ${r.id} (${r.agent}) score ${r.score}${r.required.filter((x) => !x.ok).map((x) => `  [required ${x.check.type} failed: ${x.detail ?? ""}]`).join("")}`);
    return r;
  });
  const run: EvalRun = { generatedAt: new Date().toISOString(), runner, cases: results, mean: results.length ? Math.round((results.reduce((n, r) => n + r.score, 0) / results.length) * 1000) / 1000 : 0 };
  const out = val("--out") ?? path.join(__dirname, "results", `${runner}-${run.generatedAt.replace(/[:.]/g, "-")}.json`);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, JSON.stringify(run, null, 2) + "\n");
  console.log(`[evals] ${results.length} case(s), mean score ${run.mean} -> ${path.relative(ROOT, out)}`);
  const basePath = val("--compare");
  if (args.includes("--update-baseline")) fs.writeFileSync(path.join(__dirname, "baseline.json"), JSON.stringify(run, null, 2) + "\n");
  if (basePath) {
    const baseline = JSON.parse(fs.readFileSync(basePath, "utf-8")) as EvalRun;
    if (!baseline.cases?.length) console.warn(`[evals] ${basePath} has no cases yet - nothing to compare against. Record one with --update-baseline after reviewing this run.`);
    const regressions = compare(run, baseline);
    for (const r of regressions) console.error(`✗ regression ${r}`);
    process.exit(regressions.length ? 1 : 0);
  }
}
