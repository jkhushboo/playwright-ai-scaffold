import fs from "fs";
import path from "path";
import ts from "typescript";
import { makeFinding } from "./reviewSource";
import { Finding } from "./types";

/**
 * Checks that need more than one file - the OpenAPI contract, the DSL - and so
 * cannot live in the per-file AST reviewer (reviewSource.ts stays pure):
 *
 *   API-001  every public method of src/api/clients/*.ts maps to an operationId in the spec
 *   VER-006  an @generated spec carries one "// MANUAL:" note per manual step of its test case's DSL
 *
 * review-scripts runs both on the files it reviews; dsl:validate runs the DSL-side
 * checks (TRC-001 / TRC-002, see src/reviewer/traceability.ts).
 */

/** Public methods of exported classes, with the operationId they claim (name, or an "operationId: x" comment). */
export function clientMethods(file: string, text: string): Array<{ name: string; claimed: string; line: number }> {
  const sf = ts.createSourceFile(file, text, ts.ScriptTarget.ES2021, true, ts.ScriptKind.TS);
  const out: Array<{ name: string; claimed: string; line: number }> = [];
  const visit = (n: ts.Node) => {
    if (ts.isClassDeclaration(n)) {
      for (const m of n.members) {
        if (!ts.isMethodDeclaration(m) || !m.name || !ts.isIdentifier(m.name)) continue;
        const mods = ts.getCombinedModifierFlags(m);
        if (mods & (ts.ModifierFlags.Private | ts.ModifierFlags.Protected | ts.ModifierFlags.Static)) continue;
        const comments = (ts.getLeadingCommentRanges(text, m.getFullStart()) ?? []).map((r) => text.slice(r.pos, r.end)).join("\n");
        const claimed = comments.match(/operationId:\s*([A-Za-z0-9_.-]+)/)?.[1] ?? m.name.text;
        out.push({ name: m.name.text, claimed, line: sf.getLineAndCharacterOfPosition(m.getStart(sf)).line + 1 });
      }
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  return out;
}

export function checkApiClient(relFile: string, text: string, operationIds: ReadonlySet<string>): Finding[] {
  return clientMethods(relFile, text)
    .filter((m) => !operationIds.has(m.claimed))
    .map((m) =>
      makeFinding("API-001", relFile, m.line, `${m.name}() claims operationId "${m.claimed}", which is not in the OpenAPI spec.`,
        `Name the method after a real operationId, or document it with /** operationId: <id> */. Known: ${[...operationIds].slice(0, 12).join(", ")}${operationIds.size > 12 ? ", ..." : ""}.`)
    );
}

export interface DslLite {
  testCaseId?: string;
  manualSteps?: Array<{ sourceStep: number; reason: string }>;
}

/** DSL files under the configured DSL folder, keyed by testCaseId. */
export function loadDslsById(root: string, dslDir: string): Map<string, DslLite> {
  const dir = path.join(root, dslDir);
  const out = new Map<string, DslLite>();
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".dsl.json"))) {
    try {
      const d = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as DslLite;
      if (d.testCaseId) out.set(d.testCaseId, d);
    } catch {
      // dsl:validate reports unparseable DSL files
    }
  }
  return out;
}

export function checkManualNotes(relFile: string, text: string, dsls: Map<string, DslLite>): Finding[] {
  const ids = [...new Set([...text.matchAll(/@tc:([A-Za-z0-9_.-]+)/g)].map((m) => m[1]))];
  const expected = ids.reduce((n, id) => n + (dsls.get(id)?.manualSteps?.length ?? 0), 0);
  if (!expected) return [];
  const found = (text.match(/\/\/\s*MANUAL:/g) ?? []).length;
  if (found >= expected) return [];
  return [
    makeFinding("VER-006", relFile, 1, `The DSL for ${ids.join(", ")} lists ${expected} manual step(s), but the spec has ${found} "// MANUAL:" note(s).`,
      "Add one `// MANUAL: step <n> - <reason>` comment per manualSteps entry, at the place in the flow where that step happens."),
  ];
}
