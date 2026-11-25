import fs from "fs";
import path from "path";
import ts from "typescript";
import { listGeneratedTests } from "../../src/reviewer/generatedFiles";
import { HealReport } from "../../src/healer/types";

/**
 * npm run heal-gate [-- heal-report.json]   (after npm run heal-analyze, in CI)
 *
 * A failing test already fails the CI run. What slips through is an AI-generated spec
 * that passed only on retry (flaky) or that someone quarantined: both are merged as
 * "green" while the healer has a diagnosis for them. This gate blocks that:
 *
 *   - any failed or flaky test in an @generated spec            -> exit 1
 *   - any quarantine.json entry that would hide (part of) an @generated spec -> exit 1
 *     (runs even without a heal report: npm run heal-gate -- --quarantine-only)
 *
 * unless the spec carries `// heal-accepted: <reason>` - an explicit, reviewable
 * decision (e.g. a known product defect with a ticket), never a silent pass.
 */
const ROOT = path.join(__dirname, "..", "..");
const norm = (p: string) => p.split(path.sep).join("/").replace(/^\.\//, "");

export function generatedSpecs(root = ROOT): Map<string, string> {
  return listGeneratedTests(root);
}

/**
 * The title paths a spec declares ("Describe title > test title", each level, tags included),
 * read from the AST. quarantine.json entries are matched against these with the SAME escaped
 * regex playwright.config.ts uses for grepInvert, so a quarantine entry that hides a test from
 * the run always shows up here.
 */
export function declaredTitles(file: string, text: string): string[] {
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.ES2021, true, ts.ScriptKind.TS);
  const out: string[] = [];
  const walk = (n: ts.Node, stack: string[]) => {
    let next = stack;
    if (ts.isCallExpression(n)) {
      const callee = n.expression.getText(sf);
      const first = n.arguments[0];
      if (/^(test|it)(\.(describe|only|skip|fixme|fail|serial|parallel))*(\.describe(\.(only|skip|serial|parallel))?)?$/.test(callee) && first && (ts.isStringLiteral(first) || ts.isNoSubstitutionTemplateLiteral(first))) {
        next = [...stack, first.text];
        out.push(next.join(" "), next.join(" > "), first.text);
      }
    }
    ts.forEachChild(n, (c) => walk(c, next));
  };
  walk(sf, []);
  return [...new Set(out)];
}

export function quarantineRegex(titles: string[]): RegExp | undefined {
  return titles.length ? new RegExp(titles.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")) : undefined;
}

/** JSON-reporter files are relative to the project's testDir; disambiguate same-named specs by project. */
function matchSpec(file: string, project: string | undefined, specs: Map<string, string>): string[] {
  const f = norm(file);
  const hits = [...specs.keys()].filter((s) => s === f || s.endsWith(`/${f}`) || f.endsWith(`/${s}`));
  if (hits.length <= 1 || !project) return hits;
  const dir = `tests/${project.replace(/-.*$/, "")}/`;
  const narrowed = hits.filter((h) => h.startsWith(dir));
  return narrowed.length ? narrowed : hits;
}

export function healGate(reports: HealReport[], quarantined: string[], specs: Map<string, string>): string[] {
  const problems: string[] = [];
  const accepted = (spec: string) => /\/\/\s*heal-accepted:\s*\S/.test(specs.get(spec) ?? "");
  for (const r of reports) {
    for (const f of r.failures ?? []) {
      for (const spec of matchSpec(f.file, f.project, specs)) {
        if (accepted(spec)) continue;
        problems.push(`${spec}: "${f.title}" ${f.outcome === "flaky" ? "passed only on retry" : "failed"} (${String(f.errorSnippet ?? "").split("\n")[0].slice(0, 120)}) - fix it, or record // heal-accepted: <reason> in the spec`);
      }
    }
  }
  const re = quarantineRegex(quarantined);
  if (re) {
    for (const [spec, text] of specs) {
      if (accepted(spec)) continue;
      const hit = [spec, ...declaredTitles(spec, text)].find((t) => re.test(t));
      if (hit) problems.push(`${spec}: quarantine.json matches "${hit}" - an @generated spec cannot be merged quarantined without // heal-accepted: <reason>`);
    }
  }
  return [...new Set(problems)];
}

if (require.main === module) {
  const files = process.argv.slice(2).filter((a) => !a.startsWith("--"));
  const inputs = process.argv.includes("--quarantine-only") ? [] : files.length ? files : [path.join(ROOT, "heal-report.json")];
  const reports = inputs.filter((f) => fs.existsSync(f)).map((f) => JSON.parse(fs.readFileSync(f, "utf-8")) as HealReport);
  const qFile = path.join(ROOT, "quarantine.json");
  const quarantined: string[] = fs.existsSync(qFile) ? JSON.parse(fs.readFileSync(qFile, "utf-8")) : [];
  const problems = healGate(reports, quarantined, generatedSpecs());
  for (const p of problems) console.error(`✗ ${p}`);
  console.log(problems.length ? `heal-gate: ${problems.length} generated spec problem(s).` : `heal-gate: no failed, flaky or quarantined @generated specs (${reports.length} report(s) read).`);
  process.exit(problems.length ? 1 : 0);
}
