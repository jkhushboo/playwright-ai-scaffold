import fs from "fs";
import path from "path";
import { clusterKey, dedupeRecords, loadPatterns, loadRecords } from "./aggregate";
import { loadConfig, LEARN_DIR } from "./config";
import { EfficacyConfig, Pattern } from "./types";
import { buildReport, loadRepoContext } from "../reviewer/reviewScripts";
import { HealReport } from "../healer/types";

/**
 * Does an approved pattern actually make AI output better? learn-efficacy measures each
 * approved pattern against evidence the scaffold already produces - nothing new to fill in:
 *
 *   exposure      AI-generated files (output/handoff/*.json + @generated specs) verified after approval
 *   recurrence    engineers' hand edits of the SAME kind on AI-generated files after approval
 *                 (the skill says it, the generator still gets it wrong, a person fixes it again)
 *   problems      reviewer findings, today, on AI-generated files for the rules that detect the
 *                 problem this pattern addresses (KIND_RULES)
 *   failures      healer failures in AI-generated files whose catalog entry the pattern resolves
 *   evals         eval runs (evals/results/) whose agent manifest carried this pattern, and their scores
 *   feedback      false-positive reports (npm run learn-feedback)
 *
 * Status: effective | watch | ineffective | disputed | insufficient-data. Written to
 * .learnings/efficacy.json (kept out of the published skill text, so skills don't change on
 * every run). learn-prune turns ineffective/disputed into retirement PROPOSALS; a named person
 * decides with learn-approve --retire.
 *
 *   npm run learn-efficacy [-- --heal-report heal-report.json ...] [--events-dir <dir> ...] [--json]
 */
export const DEFAULT_EFFICACY: EfficacyConfig = { minExposure: 5, maxRecurrenceRate: 0.2, maxFalsePositiveRate: 0.1 };

/** Reviewer rules that fire when the problem an edit kind fixes (or introduces) is present. */
export const KIND_RULES: Record<string, string[]> = {
  "locator-upgraded": ["LOC-001", "LOC-002", "LOC-003", "LOC-006"],
  "locator-downgraded": ["LOC-001", "LOC-002", "LOC-003"],
  "locator-scoped": ["LOC-004"],
  "sync-sleep-replaced": ["SYNC-001"],
  "sync-sleep-removed": ["SYNC-001"],
  "sync-sleep-added": ["SYNC-001"],
  "sync-wait-added": ["SYNC-006", "SYNC-008"],
  "sync-timeout-raised": ["SYNC-007"],
  "sync-force-added": ["SYNC-009"],
  "sync-force-removed": ["SYNC-009"],
  "assertion-added": ["VER-001", "VER-002"],
  "verification-added": ["SYNC-008", "VER-002"],
  "assertion-strengthened": ["VER-003", "VER-005"],
  "assertion-weakened": ["VER-003"],
  "assertion-removed": ["VER-001", "VER-002"],
  "data-externalized": ["DATA-001", "DATA-004"],
  "data-hardcoded": ["DATA-001", "DATA-004"],
  "data-guard-added": ["DATA-003"],
};

export type EfficacyStatus = "effective" | "watch" | "ineffective" | "disputed" | "insufficient-data";

export interface PatternEfficacy {
  id: string;
  type: Pattern["type"];
  area: string;
  approvedAt: string;
  exposure: { generatedFilesSince: number };
  recurrence: { onGeneratedFiles: number; total: number; rate: number | null };
  problems: { rules: string[]; generatedFilesWithFindings: number };
  failures: { onGeneratedFiles: number };
  evals: { runs: number; cases: number; meanScore: number | null };
  feedback: { falsePositive: number };
  status: EfficacyStatus;
  reasons: string[];
}

export interface EfficacyReport {
  generatedAt: string;
  config: EfficacyConfig;
  patterns: PatternEfficacy[];
}

interface Handoff { verifiedAt: string; files: Record<string, string> }
interface EvalRunLite { runner?: string; cases: Array<{ id: string; score: number; patternIds?: string[]; runner?: string }> }
interface Feedback { key: string; kind: string; at: string }

const readJsonDir = <T>(dir: string): T[] =>
  fs.existsSync(dir)
    ? fs.readdirSync(dir).filter((f) => f.endsWith(".json")).sort().flatMap((f) => {
        try {
          return [JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8")) as T];
        } catch {
          return [];
        }
      })
    : [];

/**
 * AI-generated files and when each was (last) verified - from handoffs only. (File times are
 * useless here: a CI checkout gives every file "now".) A @generated spec without a handoff
 * cannot be merged (verify-generated --check), so handoffs are the complete record.
 */
export function generatedFiles(root: string): Map<string, string> {
  const out = new Map<string, string>();
  for (const h of readJsonDir<Handoff>(path.join(root, "output", "handoff"))) {
    if (typeof h.verifiedAt !== "string" || !/^\d{4}-\d{2}-\d{2}T/.test(h.verifiedAt)) continue;
    for (const f of Object.keys(h.files ?? {})) if (!out.has(f) || out.get(f)! < h.verifiedAt) out.set(f, h.verifiedAt);
  }
  return out;
}

export function computeEfficacy(root: string, opts: { healReports?: HealReport[]; now?: Date; extraDirs?: string[] } = {}): EfficacyReport {
  const cfg = loadConfig(root);
  const ec: EfficacyConfig = { ...DEFAULT_EFFICACY, ...(cfg.efficacy ?? {}) };
  const patterns = loadPatterns(root).filter((p) => p.status === "approved");
  const records = dedupeRecords(loadRecords(root, opts.extraDirs ?? []));
  const generated = generatedFiles(root);
  const genList = [...generated.keys()];
  const existing = genList.filter((f) => fs.existsSync(path.join(root, f)) && f.endsWith(".ts"));
  const review = existing.length ? buildReport(existing.map((f) => path.join(root, f)), "info", loadRepoContext(root)) : undefined;
  // replay runs score recorded outputs, not the agents: they say nothing about a pattern
  const evalRuns = readJsonDir<EvalRunLite>(path.join(root, "evals", "results")).filter((r) => !String(r.runner ?? "").startsWith("replay"));
  const feedback = readJsonDir<Feedback>(path.join(root, LEARN_DIR, "feedback"));
  const isGen = (file: string) => generated.has(file.split(path.sep).join("/"));

  const out: PatternEfficacy[] = patterns.map((p) => {
    const since = p.approvedAt;
    const exposure = genList.filter((f) => generated.get(f)! > since).length;
    const after = records.filter((r) => r.capturedAt > since).flatMap((r) => r.events.filter((e) => clusterKey(e) === p.id));
    const onGen = after.filter((e) => isGen(e.file)).length;
    const rules = KIND_RULES[p.kind] ?? [];
    const sinceFiles = new Set(genList.filter((f) => generated.get(f)! > since));
    const withFindings = new Set((review?.findings ?? []).filter((f) => rules.includes(f.ruleId) && sinceFiles.has(f.file)).map((f) => f.file)).size;
    const resolved = new Set(Object.keys(p.resolves));
    const failures = (opts.healReports ?? []).flatMap((h) => h.failures).filter((f) => resolved.has(f.diagnosis.entryId) && genList.some((g) => { const ff = f.file.split(path.sep).join("/"); return g === ff || g.endsWith(`/${ff}`); })).length;
    const evalCases = evalRuns.flatMap((r) => r.cases.filter((c) => (c.patternIds ?? []).includes(p.id)));
    const meanScore = evalCases.length ? Math.round((evalCases.reduce((n, c) => n + c.score, 0) / evalCases.length) * 1000) / 1000 : null;
    const fp = feedback.filter((f) => f.key === p.id && f.kind === "false-positive" && f.at > since).length;
    const rate = exposure ? Math.round((onGen / exposure) * 1000) / 1000 : null;

    const reasons: string[] = [];
    let status: EfficacyStatus;
    if (fp >= 2 && fp / Math.max(exposure, 1) > ec.maxFalsePositiveRate) {
      status = "disputed";
      reasons.push(`${fp} false-positive report(s) against ${exposure} generated file(s)`);
    } else if (exposure < ec.minExposure && !evalCases.length) {
      status = "insufficient-data";
      reasons.push(`${exposure} generated file(s) since approval (needs ${ec.minExposure}) and no eval run`);
    } else if ((rate !== null && rate > ec.maxRecurrenceRate) || (meanScore !== null && meanScore < 1 && evalCases.some((c) => c.score === 0))) {
      status = "ineffective";
      if (rate !== null && rate > ec.maxRecurrenceRate) reasons.push(`engineers still hand-fix this on ${onGen} of ${exposure} generated file(s) (${Math.round(rate * 100)}%)`);
      if (meanScore !== null && evalCases.some((c) => c.score === 0)) reasons.push(`eval cases with this pattern scored 0 (${evalCases.filter((c) => c.score === 0).map((c) => c.id).join(", ")})`);
    } else if (withFindings > 0 || failures > 0 || onGen > 0) {
      status = "watch";
      if (withFindings) reasons.push(`${withFindings} generated file(s) still have reviewer findings for ${rules.join("/")}`);
      if (failures) reasons.push(`${failures} failure(s) of a type it resolves in generated files`);
      if (onGen) reasons.push(`${onGen} hand fix(es) on generated files since approval`);
    } else {
      status = "effective";
      reasons.push(`no recurrence on ${exposure} generated file(s)${evalCases.length ? `; eval mean ${meanScore}` : ""}`);
    }
    return {
      id: p.id, type: p.type, area: p.area, approvedAt: since,
      exposure: { generatedFilesSince: exposure },
      recurrence: { onGeneratedFiles: onGen, total: after.length, rate },
      problems: { rules, generatedFilesWithFindings: withFindings },
      failures: { onGeneratedFiles: failures },
      evals: { runs: evalRuns.filter((r) => r.cases.some((c) => (c.patternIds ?? []).includes(p.id))).length, cases: evalCases.length, meanScore },
      feedback: { falsePositive: fp },
      status, reasons,
    };
  });
  return { generatedAt: (opts.now ?? new Date()).toISOString(), config: ec, patterns: out.sort((a, b) => a.id.localeCompare(b.id)) };
}

if (require.main === module) {
  const root = process.cwd();
  const args = process.argv.slice(2);
  const healFiles = args.flatMap((a, i) => (args[i - 1] === "--heal-report" ? [a] : []));
  if (!healFiles.length && fs.existsSync(path.join(root, "heal-report.json"))) healFiles.push("heal-report.json");
  const healReports = healFiles.filter((f) => fs.existsSync(f)).map((f) => JSON.parse(fs.readFileSync(f, "utf-8")) as HealReport);
  const extraDirs = args.flatMap((a, i) => (args[i - 1] === "--events-dir" ? [a] : []));
  const report = computeEfficacy(root, { healReports, extraDirs });
  fs.writeFileSync(path.join(root, LEARN_DIR, "efficacy.json"), JSON.stringify(report, null, 2) + "\n");
  if (args.includes("--json")) console.log(JSON.stringify(report, null, 2));
  else {
    if (!report.patterns.length) console.log("learn-efficacy: no approved patterns yet.");
    for (const p of report.patterns) console.log(`${p.status.padEnd(17)} ${p.id}  - ${p.reasons.join("; ")}`);
    console.log(`learn-efficacy: wrote ${LEARN_DIR}/efficacy.json (${report.patterns.length} approved pattern(s)).`);
  }
}
