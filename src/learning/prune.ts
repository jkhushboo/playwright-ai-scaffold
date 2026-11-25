import fs from "fs";
import path from "path";
import { computeEfficacy, EfficacyReport } from "./efficacy";
import { LEARN_DIR } from "./config";

/**
 * npm run learn-prune
 *
 * PROPOSES retirement of approved patterns that the evidence says are not helping
 * (status ineffective or disputed in learn-efficacy). It never changes a pattern: guidance
 * that both Claude Code and Copilot read is retired only by a named person -
 *
 *   npm run learn-approve -- <key> --retire --by "<name>"   then   npm run learn-publish
 *
 * Writes .learnings/prune-candidates.json. skill-curator reads it alongside the learning
 * report and may propose a SKILL.md wording change instead of retirement.
 */
export interface PruneCandidate {
  key: string;
  status: string;
  reasons: string[];
  command: string;
}

export function pruneCandidates(report: EfficacyReport): PruneCandidate[] {
  return report.patterns
    .filter((p) => p.status === "ineffective" || p.status === "disputed")
    .map((p) => ({ key: p.id, status: p.status, reasons: p.reasons, command: `npm run learn-approve -- ${p.id} --retire --by "<your name>"` }));
}

if (require.main === module) {
  const root = process.cwd();
  const effFile = path.join(root, LEARN_DIR, "efficacy.json");
  const report: EfficacyReport = fs.existsSync(effFile) ? JSON.parse(fs.readFileSync(effFile, "utf-8")) : computeEfficacy(root);
  const cands = pruneCandidates(report);
  fs.writeFileSync(path.join(root, LEARN_DIR, "prune-candidates.json"), JSON.stringify({ generatedAt: new Date().toISOString(), basedOn: report.generatedAt, candidates: cands }, null, 2) + "\n");
  if (!cands.length) console.log("learn-prune: no retirement proposals - every approved pattern is effective, on watch, or lacks data.");
  for (const c of cands) console.log(`propose retire ${c.key} (${c.status}): ${c.reasons.join("; ")}\n  decide: ${c.command}`);
  console.log(`learn-prune: ${cands.length} proposal(s) in ${LEARN_DIR}/prune-candidates.json. Nothing was retired - that is a person's decision.`);
}
