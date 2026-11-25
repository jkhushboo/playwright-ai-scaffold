import crypto from "crypto";
import fs from "fs";
import path from "path";
import { LEARN_DIR } from "./config";
import { validKey } from "./approve";
import { redact } from "./redact";

/**
 * npm run learn-feedback -- <key> --false-positive --why "<what it got wrong>" --by "<name>"
 *
 * Records that an approved pattern pushed the generator toward the WRONG thing in a real
 * case (e.g. "use toContainText" applied to a field whose exact text matters). Counts feed
 * learn-efficacy's "disputed" status and learn-prune's proposals. Committed like events,
 * reviewed in the pull request.
 */
export function recordFeedback(root: string, key: string, why: string, by: string, now = new Date()): string {
  if (!validKey(key)) throw new Error(`"${key}" is not a known pattern key`);
  const reason = redact(why.trim(), 300);
  const who = redact(by.trim(), 60);
  if (!reason) throw new Error('--why "<what it got wrong>" is required');
  if (!who) throw new Error('--by "<your name>" is required');
  const entry = { schema: 1, key, kind: "false-positive", why: reason, by: who, at: now.toISOString() };
  const dir = path.join(root, LEARN_DIR, "feedback");
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${entry.at.replace(/[:.]/g, "-")}-${crypto.createHash("sha1").update(JSON.stringify(entry)).digest("hex").slice(0, 6)}.json`);
  fs.writeFileSync(file, JSON.stringify(entry, null, 2) + "\n");
  return file;
}

if (require.main === module) {
  const args = process.argv.slice(2);
  const val = (n: string) => (args.indexOf(n) >= 0 ? args[args.indexOf(n) + 1] : undefined);
  const key = args.find((a, i) => !a.startsWith("--") && !["--why", "--by"].includes(args[i - 1] ?? ""));
  if (!key || !args.includes("--false-positive")) {
    console.error('Usage: npm run learn-feedback -- <key> --false-positive --why "<what it got wrong>" --by "<name>"');
    process.exit(2);
  }
  try {
    console.log(`learn-feedback: recorded ${path.relative(process.cwd(), recordFeedback(process.cwd(), key, val("--why") ?? "", val("--by") ?? ""))}`);
  } catch (e) {
    console.error(`learn-feedback: ${(e as Error).message}`);
    process.exit(1);
  }
}
