import fs from "fs";
import path from "path";
import { ContractValidator } from "../src/api/contract";

/**
 * Coverage that matters to a client, from tags - no test run needed:
 *
 *   npm run api:inventory   OpenAPI operations vs @op:<operationId> tags in tests/
 *   npm run tc:coverage     manual test cases in the inbox vs @tc:<id> tags in tests/
 *
 * Both accept --json for machines (CI summary, an agent deciding what to
 * generate next). Agents run these before generating, to extend rather than
 * duplicate, and after, to report what changed.
 */
const ROOT = path.join(__dirname, "..");

function walk(dir: string): string[] {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === "node_modules" || e.name === "meta" || e.name === "fixtures" ? [] : walk(p);
    return [p];
  });
}

export function collectTags(prefix: "@op:" | "@tc:", testsDir = path.join(ROOT, "tests")): Map<string, string[]> {
  const re = new RegExp(`${prefix.replace(":", "\\:")}([A-Za-z0-9_.-]+)`, "g");
  const found = new Map<string, string[]>();
  for (const f of walk(testsDir).filter((x) => /\.spec\.ts$/.test(x))) {
    for (const m of fs.readFileSync(f, "utf-8").matchAll(re)) {
      const list = found.get(m[1]) ?? [];
      const rel = path.relative(ROOT, f);
      if (!list.includes(rel)) list.push(rel);
      found.set(m[1], list);
    }
  }
  return found;
}

export function apiInventory(specPath: string, schemaDir?: string, testsDir?: string) {
  const contract = new ContractValidator(specPath, schemaDir);
  const tags = collectTags("@op:", testsDir);
  const ops = contract.operations().map((o) => ({ operationId: o.operationId, method: o.method, path: o.path, covered: tags.has(o.operationId), specs: tags.get(o.operationId) ?? [] }));
  const known = new Set(ops.map((o) => o.operationId));
  const unknownTags = [...tags.keys()].filter((t) => !known.has(t));
  return { total: ops.length, covered: ops.filter((o) => o.covered).length, operations: ops, unknownTags };
}

export function testCaseCoverage(inbox: string, idPattern: string, testsDir?: string) {
  const re = new RegExp(idPattern.replace(/^\^/, ""));
  const ids = new Map<string, string>();
  for (const f of walk(path.join(ROOT, inbox))) {
    const base = path.basename(f);
    if (base.startsWith(".")) continue;
    const m = base.match(re) ?? fs.readFileSync(f, "utf-8").slice(0, 2000).match(re);
    if (m) ids.set(m[0], path.relative(ROOT, f));
  }
  const tags = collectTags("@tc:", testsDir);
  const cases = [...ids.entries()].map(([id, file]) => ({ id, file, automated: tags.has(id), specs: tags.get(id) ?? [] }));
  return { total: cases.length, automated: cases.filter((c) => c.automated).length, cases, taggedButNotInInbox: [...tags.keys()].filter((t) => !ids.has(t)) };
}

if (require.main === module) {
  const project = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "project.json"), "utf-8"));
  const json = process.argv.includes("--json");
  const mode = process.argv[2];
  if (mode === "api") {
    if (!project.api?.openApiSpec) {
      console.error("api:inventory: config/project.json api.openApiSpec is not set.");
      process.exit(1);
    }
    const r = apiInventory(project.api.openApiSpec, project.api.schemaDir);
    if (json) console.log(JSON.stringify(r, null, 2));
    else {
      console.log(`API coverage: ${r.covered}/${r.total} operations have tests (@op: tags)\n`);
      for (const o of r.operations) console.log(`${o.covered ? "✓" : "✗"} ${o.operationId.padEnd(24)} ${o.method.padEnd(6)} ${o.path}${o.covered ? "  ← " + o.specs.join(", ") : ""}`);
      if (r.unknownTags.length) console.log(`\n! @op tags with no matching operation in the spec: ${r.unknownTags.join(", ")}`);
    }
  } else if (mode === "tc") {
    const r = testCaseCoverage(project.testCaseSources.inbox, project.testCaseSources.idPattern ?? "TC-[0-9]+");
    if (json) console.log(JSON.stringify(r, null, 2));
    else {
      console.log(`Test case coverage: ${r.automated}/${r.total} manual cases in ${project.testCaseSources.inbox} are automated (@tc: tags)\n`);
      for (const c of r.cases) console.log(`${c.automated ? "✓" : "✗"} ${c.id.padEnd(12)} ${c.file}${c.automated ? "  ← " + c.specs.join(", ") : ""}`);
      if (r.taggedButNotInInbox.length) console.log(`\n· @tc tags without a source file in the inbox: ${r.taggedButNotInInbox.join(", ")}`);
    }
  } else {
    console.error("Usage: ts-node scripts/coverage.ts api|tc [--json]");
    process.exit(1);
  }
}
