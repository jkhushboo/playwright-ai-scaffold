import fs from "fs";
import path from "path";
import Ajv from "ajv";
import { checkLocatorKeys, checkStepCoverage, DslForTrace, findManualCase, knownLocatorKeys } from "../src/reviewer/traceability";

/**
 * npm run dsl:validate [-- <file-or-dir> ...]   (default: output/dsl/testcases/)
 *
 * Validates DSL files against governance/dsl-schema.json, plus two rules the
 * schema can't express: a test case with UI steps names a pageObject, and
 * testCaseId matches config/project.json testCaseSources.idPattern.
 * Exit 1 on any invalid file - step-parser must not hand off until this passes.
 *
 * Traceability (src/reviewer/traceability.ts):
 *   TRC-001  every numbered manual step is covered by a sourceStep or manualSteps (always,
 *            when the source test case can be found in the inbox)
 *   TRC-002  with --enriched (after locator-strategist): every locatorKey exists in src/locators/
 */
const ROOT = path.join(__dirname, "..");

/** Traceability checks for one DSL file; messages formatted like the schema errors. */
export function traceDsl(rel: string, dsl: unknown, opts: { root?: string; inbox?: string; enriched?: boolean } = {}): string[] {
  const root = opts.root ?? ROOT;
  const d = dsl as DslForTrace & { testCaseId?: string; source?: { file?: string } };
  const out: string[] = [];
  const manual = findManualCase(root, opts.inbox ?? "testcases/inbox", d);
  if (!manual && (d.testCaseId || d.source?.file)) {
    // a DSL that names a test case must be traceable to it - otherwise TRC-001 would be skipped silently
    out.push(`TRC-001 source test case for ${d.testCaseId ?? d.source?.file} not found (source.file, or ${opts.inbox ?? "testcases/inbox"}/${d.testCaseId ?? ""}*)`);
  }
  if (manual) {
    for (const f of checkStepCoverage(rel, d, fs.readFileSync(manual, "utf-8"), path.relative(root, manual))) out.push(`${f.ruleId} ${f.message}`);
  }
  if (opts.enriched) for (const f of checkLocatorKeys(rel, d, knownLocatorKeys(root))) out.push(`${f.ruleId} ${f.message}`);
  return out;
}

export function validateDslObject(dsl: unknown, idPattern?: string): string[] {
  const schema = JSON.parse(fs.readFileSync(path.join(ROOT, "governance", "dsl-schema.json"), "utf-8"));
  const ajv = new Ajv({ allErrors: true, strict: false });
  const validate = ajv.compile(schema);
  const errors: string[] = [];
  if (!validate(dsl)) {
    for (const e of validate.errors ?? []) errors.push(`${e.instancePath || "(root)"} ${e.message}`);
    return errors;
  }
  const d = dsl as { pageObject?: string; testCaseId?: string; steps: Array<{ kind: string }> };
  if (d.steps.some((s) => ["goto", "act", "verify"].includes(s.kind)) && !d.pageObject) {
    errors.push("(root) has UI steps (goto/act/verify) but no pageObject");
  }
  if (idPattern && d.testCaseId && !new RegExp(idPattern).test(d.testCaseId)) {
    errors.push(`/testCaseId "${d.testCaseId}" does not match testCaseSources.idPattern ${idPattern}`);
  }
  return errors;
}

function collect(target: string): string[] {
  if (!fs.existsSync(target)) return [];
  if (fs.statSync(target).isDirectory()) {
    return fs.readdirSync(target).flatMap((f) => collect(path.join(target, f)));
  }
  return target.endsWith(".dsl.json") || target.endsWith(".blocked.json") ? [target] : [];
}

if (require.main === module) {
  const project = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "project.json"), "utf-8"));
  const enriched = process.argv.includes("--enriched");
  const args = process.argv.slice(2).filter((a) => !a.startsWith("--"));
  const files = (args.length ? args : [path.join(ROOT, project.layout?.dsl ?? "output/dsl/testcases")]).flatMap((a) => collect(path.resolve(a)));
  if (!files.length) {
    console.log("dsl:validate: no .dsl.json files found.");
    process.exit(0);
  }
  let bad = 0;
  for (const f of files) {
    let errors: string[];
    if (f.endsWith(".blocked.json")) {
      // locator-strategist stopped the chain: report it as a failure until resolved and the file deleted.
      bad++;
      console.error(`✗ ${path.relative(ROOT, f)}\n  - BLOCKED: ${fs.readFileSync(f, "utf-8").replace(/\s+/g, " ").slice(0, 300)}`);
      continue;
    }
    try {
      const dsl = JSON.parse(fs.readFileSync(f, "utf-8"));
      errors = validateDslObject(dsl, project.testCaseSources?.idPattern);
      if (!errors.length) errors = traceDsl(path.relative(ROOT, f), dsl, { inbox: project.testCaseSources?.inbox, enriched });
    } catch (e) {
      errors = [`not valid JSON: ${(e as Error).message}`];
    }
    const rel = path.relative(ROOT, f);
    if (errors.length) {
      bad++;
      console.error(`✗ ${rel}\n  - ${errors.join("\n  - ")}`);
    } else console.log(`✓ ${rel}`);
  }
  process.exit(bad ? 1 : 0);
}
