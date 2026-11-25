import { test, expect } from "@playwright/test";
import fs from "fs";
import path from "path";
import { spawnSync } from "child_process";
import { parseFrontmatter } from "../../scripts/ai/sync";
import { spiderSync, READ_ONLY_TOOLS } from "../../scripts/spider/sync";

/**
 * The Spider team memory integration (vendor/spider/LOCAL-PATCHES.md): installed for both
 * assistants, without the pack builder, with the generators checking the catalogue first and the
 * secret guard in force. Spider's own Python tests run separately (npm run spider:test).
 */
const ROOT = path.join(__dirname, "..", "..");
const read = (rel: string) => fs.readFileSync(path.join(ROOT, rel), "utf-8");
const py = (...args: string[]) => spawnSync("node", [path.join(ROOT, "scripts", "spider", "py.cjs"), ...args], { cwd: ROOT, encoding: "utf-8" });
const hasPython = spawnSync("node", [path.join(ROOT, "scripts", "spider", "py.cjs"), "spider", "roles"], { cwd: ROOT }).status === 0;

test.describe("Spider team memory @meta", () => {
  test("the installed copy matches vendor/spider (npm run spider:sync -- --check)", () => {
    expect(spiderSync({ check: true }).stale, "run: npm run spider:sync").toEqual([]);
  });

  test("no pack builder: new tests only come from the agent chain", () => {
    expect(fs.existsSync(path.join(ROOT, ".claude/skills/spider-pack-builder"))).toBe(false);
    expect(fs.existsSync(path.join(ROOT, ".github/skills/spider-pack-builder"))).toBe(false);
    expect(fs.existsSync(path.join(ROOT, ".github/prompts/new-pack.prompt.md"))).toBe(false);
    expect(fs.existsSync(path.join(ROOT, "vendor/spider/skills/spider-pack-builder"))).toBe(false);
    for (const f of [".claude/skills/spider/SKILL.md", ".claude/skills/spider/roles/test-automation-engineer.md", ".github/copilot-instructions.md", "AGENTS.md"]) {
      expect(read(f), f).not.toContain("spider-pack-builder");
    }
    expect(read(".claude/skills/spider/roles/test-automation-engineer.md")).toContain("/convert-testcase");
  });

  test("both assistants get the same spider MCP server, through the cross-platform wrapper", () => {
    const vscode = JSON.parse(read(".vscode/mcp.json")).servers.spider;
    const claude = JSON.parse(read(".mcp.json")).mcpServers.spider;
    expect(vscode.command).toBe("node");
    expect(claude.command).toBe("node");
    expect(vscode.args.at(-1)).toBe("spider_mcp");
    expect(claude.args).toEqual(["scripts/spider/py.cjs", "spider_mcp"]);
    expect(fs.existsSync(path.join(ROOT, "scripts/spider/py.cjs"))).toBe(true);
    expect(fs.existsSync(path.join(ROOT, ".claude/skills/spider/scripts/spider_mcp.py"))).toBe(true);
    const settings = JSON.parse(read(".claude/settings.json"));
    expect(settings.enabledMcpjsonServers).toContain("spider");
    // read tools are pre-approved; writes (add, done, import, export, harvest) are not
    for (const t of READ_ONLY_TOOLS) expect(settings.permissions.allow).toContain(`mcp__spider__${t}`);
    expect(settings.permissions.allow.filter((r: string) => /mcp__spider__(spider_add|spider_import|spider_export|spider_harvest|\*)/.test(r))).toEqual([]);
  });

  test("script-generator and api-test-generator check the catalogue before writing new code", () => {
    for (const name of ["script-generator", "api-test-generator"]) {
      const { data, body } = parseFrontmatter(read(`.github/agents/${name}.agent.md`), name);
      expect(data.tools, name).toContain("spider");
      expect(body, name).toContain("spider_match");
      expect(body, name).toContain("npm run spider:match");
      const claude = parseFrontmatter(read(`.claude/agents/${name}.md`), name).data;
      expect(String(claude.tools)).toContain("mcp__spider__*");
      expect(claude.skills).toContain("spider");
    }
  });

  test("the committed memory exists and has a catalogue", () => {
    expect(fs.existsSync(path.join(ROOT, "spider/profile.md"))).toBe(true);
    expect(read("spider/role.md")).not.toContain("spider-pack-builder");
    expect(read("spider/catalogue.md")).toMatch(/:: LoginPage\.login\(/);
  });

  test("the memory passes Spider's own check, including the secret guard (npm run spider:check)", () => {
    test.skip(!hasPython, "Python 3 not available on this machine");
    const r = py("spider", "check", "spider");
    expect(r.status, r.stdout + r.stderr).toBe(0);
    expect(r.stdout).toMatch(/0 errors/);
  });

  test("the guard refuses a secret through the same command the assistants use", () => {
    test.skip(!hasPython, "Python 3 not available on this machine");
    const tmp = fs.mkdtempSync(path.join(require("os").tmpdir(), "spider-"));
    expect(py("spider", "init", path.join(tmp, "web"), "--role", "test-automation-engineer").status).toBe(0);
    const bad = py("spider", "add", path.join(tmp, "web"), "claims", "env", "QA admin password: hunter22", "--type", "app", "--name", "Claims");
    expect(bad.status).not.toBe(0);
    expect(bad.stderr + bad.stdout).toContain("credential value");
    expect(bad.stderr + bad.stdout).not.toContain("hunter22");
    const good = py("spider", "add", path.join(tmp, "web"), "claims", "env", "QA admin credentials in the vault path qa/claims", "--type", "app", "--name", "Claims");
    expect(good.status, good.stderr).toBe(0);
  });
});
