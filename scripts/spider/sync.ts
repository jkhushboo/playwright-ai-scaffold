import fs from "fs";
import path from "path";

/**
 * Installs the vendored Spider team memory (vendor/spider/, see LOCAL-PATCHES.md) into this repo
 * for both assistants, and checks the installed copy hasn't drifted.
 *
 *   vendor/spider/skills/spider/**          -> .claude/skills/spider/**   (Copilot and Claude Code read it)
 *   vendor/spider/vscode/prompts/*.prompt.md -> .github/prompts/            (ai:sync makes the Claude commands)
 *   vendor/spider/vscode/instructions/...   -> .github/instructions/spider-memory.instructions.md
 *   MCP server "spider"                     -> .vscode/mcp.json and .mcp.json
 *
 * The pack builder and /new-pack are not installed: new tests go through the agent chain and
 * verify-generated (AGENTS.md). The memory itself (spider/) is created once with
 * `npm run spider -- init spider --role test-automation-engineer` and is never touched here.
 *
 *   npm run spider:sync              install / update
 *   npm run spider:sync -- --check   exit 1 if anything installed differs from vendor/spider (CI)
 */
export const ROOT = path.join(__dirname, "..", "..");
const SRC = "vendor/spider";
const SKILL_DST = ".claude/skills/spider";
const INSTALLED_BY = "installed by npm run spider:sync from vendor/spider";

/** Folders the Copilot instructions apply to - they must exist (a meta test checks). */
export const APPLY_TO = ["tests/**", "src/pages/**", "src/locators/**", "src/api/**", "src/fixtures/**", "src/utils/**", "src/core/**", "test-data/**"];

/** Read-only Spider tools the assistants may call without asking. Writes (add, done, import, export, harvest) ask first. */
export const READ_ONLY_TOOLS = ["spider_match", "spider_find", "spider_read", "spider_check", "spider_due"];

// node + scripts/spider/py.cjs picks python3 / python / py -3, so one config works on every OS.
export const vscodeServer = () => ({
  type: "stdio",
  command: "node",
  args: ["${workspaceFolder}/scripts/spider/py.cjs", "spider_mcp"],
  env: { SPIDER_WEB: "${workspaceFolder}/spider", SPIDER_ROOT: "${workspaceFolder}" },
});
// Claude Code starts project MCP servers from the project root, so relative paths work there.
export const claudeServer = () => ({
  command: "node",
  args: ["scripts/spider/py.cjs", "spider_mcp"],
  env: { SPIDER_WEB: "spider" },
});

const rewrite = (text: string) => text.replace(/\.github\/skills\/spider\//g, `${SKILL_DST}/`);
/** Docs and prompts: run Spider through npm / the node wrapper, so it works with any Python name on any OS. */
const rewriteDoc = (text: string) =>
  rewrite(text)
    .replace(/python3? \.claude\/skills\/spider\/scripts\/spider\.py/g, "npm run spider --")
    .replace(/python3? \.claude\/skills\/spider\/scripts\/harvest\.py/g, "node scripts/spider/py.cjs harvest")
    .replace(/python3? scripts\/spider\.py/g, "npm run spider --")
    .replace(/; `python` on Windows/g, "");

function walk(dir: string): string[] {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    if (e.name === "__pycache__" || e.name.endsWith(".pyc")) return [];
    const p = path.join(dir, e.name);
    return e.isDirectory() ? walk(p) : [p];
  });
}

const SKILL_FOOTER = `
## In this repository (playwright-ai-scaffold)

- The memory is \`spider/\` at the repo root, committed and reviewed in pull requests like code.
  One memory per client repo; never copy one client's memory into another's.
- Spider holds what the code can't: applications under test, environments (by name), test-data
  approach, people to ask, past packs, decisions, and the capability catalogue. Engineers' hand
  fixes to generated tests stay in the learning loop (\`npm run learn-capture\`, fix-knowledge-base
  skill), which has approval and efficacy tracking.
- New tests are generated only through the agent chain and are done when
  \`npm run verify-generated\` passes (AGENTS.md). There is no pack builder here.
- script-generator and api-test-generator run \`spider_match\` before writing any new page object
  method, helper, fixture or API client method.
- \`spider.py add\` refuses secrets and personal data, and \`npm run spider:check\` (CI) fails if
  any reach the memory. Store where a secret is kept, never the value.

## Changelog

- 2026-11-03 Vendored from upstream c527fc3 with local patches (vendor/spider/LOCAL-PATCHES.md):
  secret guard, MCP path confinement, harvest fixes, no pack builder.
`;

export function plan(root: string): Array<{ target: string; content: string }> {
  const out: Array<{ target: string; content: string }> = [];
  const skillSrc = path.join(root, SRC, "skills", "spider");
  for (const f of walk(skillSrc).sort()) {
    const rel = path.relative(skillSrc, f).split(path.sep).join("/");
    let content = (f.endsWith(".md") ? rewriteDoc : rewrite)(fs.readFileSync(f, "utf-8"));
    if (rel === "SKILL.md") content = content.trimEnd() + "\n" + SKILL_FOOTER;
    out.push({ target: path.join(root, SKILL_DST, rel), content });
  }
  for (const f of walk(path.join(root, SRC, "vscode", "prompts")).filter((x) => x.endsWith(".prompt.md")).sort()) {
    const text = rewriteDoc(fs.readFileSync(f, "utf-8"));
    const end = text.indexOf("\n---", 3) + 4;
    out.push({ target: path.join(root, ".github", "prompts", path.basename(f)), content: `${text.slice(0, end)}\n<!-- ${INSTALLED_BY} - edit there, then re-run. -->\n${text.slice(end)}` });
  }
  const instr = rewriteDoc(fs.readFileSync(path.join(root, SRC, "vscode", "instructions", "spider-tests.instructions.md"), "utf-8"))
    .replace(/^applyTo: .*$/m, `applyTo: '${APPLY_TO.join(",")}'`)
    .replace(/^---\n([\s\S]*?)\n---\n/, (m) => `${m}<!-- ${INSTALLED_BY} - edit there, then re-run. -->\n`)
    .trimEnd() +
    "\n\nThis does not replace the repo's rules: generated tests still go through the agent chain, carry `@generated` and are done only when `npm run verify-generated` passes (AGENTS.md).\n";
  out.push({ target: path.join(root, ".github", "instructions", "spider-memory.instructions.md"), content: instr });

  const vscodeFile = path.join(root, ".vscode", "mcp.json");
  const vscode = JSON.parse(fs.readFileSync(vscodeFile, "utf-8"));
  vscode.servers = { ...vscode.servers, spider: vscodeServer() };
  out.push({ target: vscodeFile, content: JSON.stringify(vscode, null, 2) + "\n" });
  const claudeFile = path.join(root, ".mcp.json");
  const claude = JSON.parse(fs.readFileSync(claudeFile, "utf-8"));
  claude.mcpServers = { ...claude.mcpServers, spider: claudeServer() };
  out.push({ target: claudeFile, content: JSON.stringify(claude, null, 2) + "\n" });

  const settingsFile = path.join(root, ".claude", "settings.json");
  const settings = JSON.parse(fs.readFileSync(settingsFile, "utf-8"));
  const allow: string[] = settings.permissions.allow;
  for (const rule of ["Bash(node scripts/spider/py.cjs *)", ...READ_ONLY_TOOLS.map((t) => `mcp__spider__${t}`)]) if (!allow.includes(rule)) allow.push(rule);
  settings.enabledMcpjsonServers = [...new Set([...(settings.enabledMcpjsonServers ?? []), "spider"])];
  out.push({ target: settingsFile, content: JSON.stringify(settings, null, 2) + "\n" });
  return out;
}

/** Installed skill files that no longer exist in vendor/spider. */
function orphans(root: string, planned: Set<string>): string[] {
  return walk(path.join(root, SKILL_DST)).filter((f) => !planned.has(f));
}

export function spiderSync(opts: { check: boolean; root?: string }) {
  const root = opts.root ?? ROOT;
  const items = plan(root);
  const stale: string[] = [];
  const written: string[] = [];
  for (const { target, content } of items) {
    const current = fs.existsSync(target) ? fs.readFileSync(target, "utf-8").replace(/\r\n/g, "\n") : null;
    if (current === content) continue;
    if (opts.check) stale.push(path.relative(root, target));
    else {
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, content);
      written.push(path.relative(root, target));
    }
  }
  const extra = orphans(root, new Set(items.map((i) => i.target)));
  if (opts.check) stale.push(...extra.map((f) => path.relative(root, f)));
  else for (const f of extra) fs.rmSync(f);
  return { stale, written, removed: opts.check ? [] : extra.map((f) => path.relative(root, f)) };
}

if (require.main === module) {
  const check = process.argv.includes("--check");
  const r = spiderSync({ check });
  if (check) {
    if (r.stale.length) {
      console.error(`spider:sync --check: ${r.stale.length} installed file(s) differ from vendor/spider:\n${r.stale.map((s) => `  ${s}`).join("\n")}\nRun: npm run spider:sync`);
      process.exit(1);
    }
    console.log("spider:sync --check: the installed Spider matches vendor/spider.");
  } else {
    console.log(`spider:sync: ${r.written.length} file(s) written, ${r.removed.length} removed.${r.written.some((w) => w.includes("prompts")) ? " Now run: npm run ai:sync" : ""}`);
    for (const w of r.written) console.log(`  ${w}`);
  }
}
