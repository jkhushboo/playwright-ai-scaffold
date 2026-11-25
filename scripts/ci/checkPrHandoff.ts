import fs from "fs";
import path from "path";
import { isGeneratedSource } from "../../src/reviewer/reviewSource";
import { TEST_FILE } from "../../src/reviewer/generatedFiles";

/**
 * npm run pr-handoff-check -- --body-file pr-body.md --changed changed-files.txt
 *
 * Makes the AGENTS.md handoff rule mechanical. A pull request that adds or changes
 * @generated specs or handoff artifacts must carry a handoff note in its description:
 *
 *   Handoff-Note:
 *   agent: script-generator (Claude Code)      <- who produced it
 *   verified: 2026-10-22                       <- when npm run verify-generated passed
 *   tests-run: npm run verify-generated -- --tc TC-1042
 *   unresolved: none                           <- optional
 *
 * Hand-written changes need no note, so the rule costs nothing for normal work.
 *
 * And the other direction - AI work that hides the marker: when the PR declares AI work (it has a
 * Handoff-Note) or comes from a bot account (--bot, e.g. the Copilot coding agent), EVERY test
 * file it changes must carry @generated (and so falls under verify-generated --check). The note
 * must also match the handoffs it ships: its agent names each handoff's agent, its date is not
 * before their verification, and no template placeholder is left in it.
 */
const ROOT = path.join(__dirname, "..", "..");

export interface HandoffNote {
  agent: string;
  verified: string;
  testsRun: string;
}

export function parseHandoffNote(body: string): { note?: HandoffNote; problems: string[] } {
  const start = body.search(/^\s*Handoff-Note:\s*$/im);
  if (start < 0) return { problems: ["no 'Handoff-Note:' block in the PR description"] };
  const block = body.slice(start).split(/\r?\n/).slice(1, 12).join("\n");
  const field = (k: string) => block.match(new RegExp(`^\\s*${k}\\s*:\\s*(\\S.*)$`, "im"))?.[1].trim();
  const agent = field("agent"), verified = field("verified"), testsRun = field("tests-run");
  const problems: string[] = [];
  for (const [k, v] of [["agent", agent], ["verified", verified], ["tests-run", testsRun]] as const) {
    if (v && /<[^>]+>/.test(v)) problems.push(`Handoff-Note '${k}' still has a template placeholder: ${v}`);
  }
  if (!agent) problems.push("Handoff-Note is missing 'agent: <name>'");
  if (!verified || !/^\d{4}-\d{2}-\d{2}/.test(verified)) problems.push("Handoff-Note is missing 'verified: <YYYY-MM-DD>'");
  if (!testsRun) problems.push("Handoff-Note is missing 'tests-run: <command>'");
  return problems.length ? { problems } : { note: { agent: agent!, verified: verified!, testsRun: testsRun! }, problems };
}

const isTestFile = (f: string) => f.startsWith("tests/") && !f.startsWith("tests/meta/") && !f.startsWith("tests/fixtures/") && TEST_FILE.test(f);

export function needsHandoffNote(changed: string[], root = ROOT): string[] {
  return changed.filter((f) => {
    if (/^output\/handoff\/.+\.json$/.test(f)) return true;
    if (!isTestFile(f)) return false;
    const p = path.join(root, f);
    return fs.existsSync(p) && isGeneratedSource(fs.readFileSync(p, "utf-8"));
  });
}

/** In a PR that declares AI work (or comes from a bot), changed test files without @generated. */
export function unmarkedTestsInAiPr(changed: string[], root = ROOT): string[] {
  return changed.filter((f) => isTestFile(f) && fs.existsSync(path.join(root, f)) && !isGeneratedSource(fs.readFileSync(path.join(root, f), "utf-8")));
}

/** The note must agree with the handoffs the PR ships. */
export function noteMatchesHandoffs(note: HandoffNote, handoffFiles: string[], root = ROOT): string[] {
  const problems: string[] = [];
  for (const f of handoffFiles) {
    const p = path.join(root, f);
    if (!fs.existsSync(p)) continue;
    let h: { agent?: string; verifiedAt?: string; id?: string };
    try { h = JSON.parse(fs.readFileSync(p, "utf-8")); } catch { problems.push(`${f} is not valid JSON`); continue; }
    if (h.agent && !note.agent.toLowerCase().includes(h.agent.toLowerCase())) problems.push(`Handoff-Note agent "${note.agent}" does not name ${f}'s agent "${h.agent}"`);
    if (h.verifiedAt && note.verified.slice(0, 10) < h.verifiedAt.slice(0, 10)) problems.push(`Handoff-Note verified ${note.verified} is before ${f} was verified (${h.verifiedAt.slice(0, 10)})`);
  }
  return problems;
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const val = (n: string) => (args.indexOf(n) >= 0 ? args[args.indexOf(n) + 1] : undefined);
  const body = (val("--body-file") ? fs.readFileSync(val("--body-file")!, "utf-8") : process.env.PR_BODY ?? "").replace(/\r\n/g, "\n");
  const changed = (val("--changed") ? fs.readFileSync(val("--changed")!, "utf-8") : process.env.CHANGED_FILES ?? "").split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  const bot = args.includes("--bot");
  const declaresAi = /^\s*Handoff-Note:\s*$/im.test(body);
  const problems: string[] = [];
  if (bot || declaresAi) {
    for (const f of unmarkedTestsInAiPr(changed)) problems.push(`${f}: changed in a PR ${bot ? "from a bot account" : "that declares AI work"} but has no @generated marker - AI-written or AI-modified tests are marked and verified (npm run verify-generated)`);
  }
  const relevant = needsHandoffNote(changed);
  if (relevant.length || bot) {
    const { note, problems: noteProblems } = parseHandoffNote(body);
    problems.push(...noteProblems);
    if (note) problems.push(...noteMatchesHandoffs(note, changed.filter((f) => /^output\/handoff\/.+\.json$/.test(f))));
  }
  for (const p of problems) console.error(`✗ ${p}`);
  if (!relevant.length && !bot && !declaresAi) console.log("pr-handoff-check: no @generated tests or handoffs changed and no AI work declared - nothing to check.");
  else if (!problems.length) console.log(`pr-handoff-check: ok - ${relevant.length} generated file(s)/handoff(s), note consistent.`);
  process.exit(problems.length ? 1 : 0);
}
