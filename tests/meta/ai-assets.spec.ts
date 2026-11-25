import { test, expect } from "@playwright/test";
import fs from "fs";
import path from "path";
import { SKILL_AREAS } from "../../src/utils/skillAreas";
import { handoffTargets, parseFrontmatter } from "../../scripts/ai/sync";

/**
 * Structural checks on the AI assets both assistants use - Copilot agents and
 * prompts (.github/), shared skills (.claude/skills/), generated Claude Code
 * agents and commands (.claude/) - so a renamed agent, a broken link, a stale
 * generated file or an over-long description fails in CI instead of silently
 * making Copilot or Claude Code ignore the file. They check structure, not
 * whether the instructions are good - that needs a human (or skill-curator).
 */
const ROOT = path.join(__dirname, "..", "..");
const GH = path.join(ROOT, ".github");
const SKILLS = path.join(ROOT, ".claude", "skills");

function frontmatter(file: string): { data: Record<string, any>; body: string } {
  return parseFrontmatter(fs.readFileSync(file, "utf-8"), file);
}

const agentFiles = fs.readdirSync(path.join(GH, "agents")).filter((f) => f.endsWith(".agent.md"));
const agentNames = agentFiles.map((f) => f.replace(/\.agent\.md$/, ""));
const skillDirs = fs.readdirSync(SKILLS, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name);
const promptFiles = fs.readdirSync(path.join(GH, "prompts")).filter((f) => f.endsWith(".prompt.md"));

test.describe("agents @meta", () => {
  for (const file of agentFiles) {
    test(`${file}: name matches the file, has a description, handoffs exist`, () => {
      const { data } = frontmatter(path.join(GH, "agents", file));
      expect(data.name).toBe(file.replace(/\.agent\.md$/, ""));
      expect(data.description.length).toBeGreaterThan(20);
      for (const h of handoffTargets(data.handoffs)) expect(agentNames, `${file} hands off to unknown agent "${h}"`).toContain(h);
      // Copilot's format: a list of {label, agent, prompt, send} objects, not bare names.
      for (const h of data.handoffs ?? []) {
        expect(typeof h, `${file}: handoffs must be objects`).toBe("object");
        expect(h.label && h.agent && h.prompt, `${file}: each handoff needs label, agent and prompt`).toBeTruthy();
      }
    });
  }

  test("the handoff chain reaches stabilizer from step-parser with no cycles", () => {
    const next = (n: string) => handoffTargets(frontmatter(path.join(GH, "agents", `${n}.agent.md`)).data.handoffs);
    const seen: string[] = [];
    let cur = "step-parser";
    while (cur) {
      expect(seen, `cycle at ${cur}`).not.toContain(cur);
      seen.push(cur);
      cur = next(cur)[0];
    }
    expect(seen).toEqual(["step-parser", "locator-strategist", "script-generator", "script-reviewer", "stabilizer"]);
  });

  test("api-test-generator joins the chain at script-reviewer", () => {
    const { data } = frontmatter(path.join(GH, "agents", "api-test-generator.agent.md"));
    expect(handoffTargets(data.handoffs)).toEqual(["script-reviewer"]);
  });
});

test.describe("skills @meta", () => {
  for (const dir of skillDirs) {
    test(`${dir}: SKILL.md is valid and its links resolve`, () => {
      const file = path.join(SKILLS, dir, "SKILL.md");
      const { data, body } = frontmatter(file);
      expect(data.name).toBe(dir);
      expect(data.description.length).toBeGreaterThan(40);
      expect(data.description.length, "description limit is 1024 chars").toBeLessThanOrEqual(1024);
      expect(fs.readFileSync(file, "utf-8").split("\n").length, "keep SKILL.md under ~500 lines; move detail to references/").toBeLessThanOrEqual(500);
      expect(body).toContain("## Changelog");
      for (const m of body.matchAll(/\]\((\.\/[^)#]+)(?:#[^)]*)?\)/g)) {
        expect(fs.existsSync(path.join(SKILLS, dir, m[1])), `${dir}: broken link ${m[1]}`).toBe(true);
      }
    });
  }

  test("a skill that keeps its changelog in references/ links to a file that exists and has entries", () => {
    for (const dir of skillDirs) {
      const body = fs.readFileSync(path.join(SKILLS, dir, "SKILL.md"), "utf-8");
      const link = body.split("## Changelog")[1]?.match(/\]\((\.\/references\/changelog\.md)\)/);
      if (!link) continue;
      const file = path.join(SKILLS, dir, link[1]);
      expect(fs.existsSync(file), `${dir}: ${link[1]} missing`).toBe(true);
      expect(fs.readFileSync(file, "utf-8"), `${dir}: changelog has no dated entries`).toMatch(/^- \d{4}-\d{2}-\d{2}/m);
    }
  });

  test("failure-healing documents every verdict the healer can emit, in the stated priority order", () => {
    const types = fs.readFileSync(path.join(ROOT, "src", "healer", "types.ts"), "utf-8");
    const union = types.match(/export type Verdict =([^;]+);/)![1];
    const verdicts = [...union.matchAll(/"([a-z-]+)"/g)].map((m) => m[1]);
    expect(verdicts.length).toBeGreaterThan(3);
    const body = fs.readFileSync(path.join(SKILLS, "failure-healing", "SKILL.md"), "utf-8");
    for (const v of verdicts) expect(body, `verdict "${v}" is not in the skill's table`).toContain(`| \`${v}\` |`);
    const priority = body.match(/\*\*Priority\.\*\*[^\n]*\n?[^\n]*\n/)?.[0] ?? "";
    const stated = [...priority.matchAll(/`([a-z-]+)`/g)].map((m) => m[1]).filter((v) => verdicts.includes(v));
    expect(stated, "priority line must list every verdict exactly once").toEqual(["broken-run", "no-results", "environment-suspect", "heal-tests", "flaky-only", "healthy"]);
    expect([...stated].sort()).toEqual([...verdicts].sort());
  });

  test("the verdict priority matches the code: a run that died before any test beats everything, a clean run is last", async () => {
    const { analyzeReport } = await import("../../src/healer/analyzeResults");
    const run = (r: object) => analyzeReport(r as never).verdict;
    expect(run({ errors: [{ message: "boom" }] })).toBe("broken-run");
    expect(run({})).toBe("no-results");
    const ok = { suites: [{ title: "a.ts", file: "a.ts", specs: [{ title: "t", file: "a.ts", tests: [{ status: "expected", results: [{ status: "passed" }] }] }] }] };
    expect(run(ok)).toBe("healthy");
    expect(run({ ...ok, errors: [{ message: "teardown failed" }] })).toBe("broken-run");
  });

  test("skills the user can invoke give an argument-hint when they take arguments", () => {
    for (const dir of ["failure-healing", "script-review"]) {
      expect(frontmatter(path.join(SKILLS, dir, "SKILL.md")).data["argument-hint"], dir).toBeTruthy();
    }
  });

  test("every continuous-improvement skill area has a skill folder, except none are orphaned", () => {
    for (const area of SKILL_AREAS) expect(skillDirs, `no skill folder for area "${area}"`).toContain(area);
  });

  test("every skill area appears in the continuous-improvement skill's table", () => {
    const body = fs.readFileSync(path.join(SKILLS, "continuous-improvement", "SKILL.md"), "utf-8");
    for (const area of SKILL_AREAS) expect(body, `area "${area}" missing from the table`).toContain(`\`${area}\``);
  });
});

test.describe("prompts @meta", () => {
  for (const file of promptFiles) {
    test(`${file}: has a description and refers only to agents that exist`, () => {
      const { data, body } = frontmatter(path.join(GH, "prompts", file));
      expect(data.description.length).toBeGreaterThan(20);
      for (const m of body.matchAll(/`#([a-z-]+)`/g)) expect(agentNames, `${file} refers to unknown agent #${m[1]}`).toContain(m[1]);
    });
  }
});

test.describe("scripts referenced by the assets exist in package.json @meta", () => {
  test("every `npm run <script>` mentioned in .github, .claude, AGENTS.md and CLAUDE.md exists", () => {
    const scripts = Object.keys(JSON.parse(fs.readFileSync(path.join(ROOT, "package.json"), "utf-8")).scripts);
    const walk = (d: string): string[] =>
      fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]));
    const files = [...walk(GH), ...walk(path.join(ROOT, ".claude")), path.join(ROOT, "AGENTS.md"), path.join(ROOT, "CLAUDE.md")];
    for (const f of files.filter((x) => /\.(md|yml)$/.test(x))) {
      for (const m of fs.readFileSync(f, "utf-8").matchAll(/npm run ([a-z][a-z:-]*)/g)) {
        expect(scripts, `${path.relative(ROOT, f)} mentions "npm run ${m[1]}", which is not in package.json`).toContain(m[1]);
      }
    }
  });
});

test.describe("Claude Code assets @meta", () => {
  const CLAUDE = path.join(ROOT, ".claude");

  test("generated agents and commands are in sync with their Copilot sources (npm run ai:sync -- --check)", async () => {
    const { sync } = await import("../../scripts/ai/sync");
    const r = sync({ check: true });
    expect(r.stale, "run: npm run ai:sync").toEqual([]);
  });

  test("every Copilot agent has a Claude Code subagent with the same name and description", () => {
    for (const name of agentNames) {
      const file = path.join(CLAUDE, "agents", `${name}.md`);
      expect(fs.existsSync(file), `missing .claude/agents/${name}.md`).toBe(true);
      const claude = frontmatter(file).data;
      const copilot = frontmatter(path.join(GH, "agents", `${name}.agent.md`)).data;
      expect(claude.name).toBe(name);
      expect(claude.description).toBe(copilot.description);
    }
  });

  test("subagent tool lists only use known Claude Code tools", () => {
    const known = new Set(["Read", "Write", "Edit", "Grep", "Glob", "Bash", "WebFetch", "WebSearch", "Skill", "TodoWrite"]);
    for (const name of agentNames) {
      const tools = String(frontmatter(path.join(CLAUDE, "agents", `${name}.md`)).data.tools ?? "").split(",").map((t) => t.trim()).filter(Boolean);
      for (const t of tools) expect(known.has(t) || /^mcp__[a-z0-9_-]+__\*$/.test(t), `${name}: unknown tool ${t}`).toBe(true);
    }
  });

  test("subagents preload only skills that exist", () => {
    for (const name of agentNames) {
      const skills: string[] = frontmatter(path.join(CLAUDE, "agents", `${name}.md`)).data.skills ?? [];
      expect(Array.isArray(skills), `${name}: skills must be a YAML list`).toBe(true);
      for (const sk of skills) expect(skillDirs, `${name} preloads unknown skill ${sk}`).toContain(sk);
    }
  });

  test("every Copilot prompt has a Claude Code command, and hand-written commands don't collide", () => {
    const commands = fs.readdirSync(path.join(CLAUDE, "commands")).filter((f) => f.endsWith(".md"));
    for (const p of promptFiles) expect(commands).toContain(p.replace(/\.prompt\.md$/, ".md"));
    for (const c of commands) {
      const { data, body } = frontmatter(path.join(CLAUDE, "commands", c));
      expect(data.description?.length ?? 0, `${c} needs a description`).toBeGreaterThan(20);
      expect(body, `${c} still has a Copilot \${input:} placeholder`).not.toMatch(/\$\{input:/);
      for (const m of body.matchAll(/the `([a-z-]+)` subagent/g)) expect(agentNames, `${c} refers to unknown subagent ${m[1]}`).toContain(m[1]);
    }
  });

  test("both MCP configs define the same Playwright server", () => {
    const vscode = JSON.parse(fs.readFileSync(path.join(ROOT, ".vscode", "mcp.json"), "utf-8")).servers.playwright;
    const claude = JSON.parse(fs.readFileSync(path.join(ROOT, ".mcp.json"), "utf-8")).mcpServers.playwright;
    expect(claude).toEqual(vscode);
  });

  test("CLAUDE.md imports the shared rulebook and copilot-instructions links to it", () => {
    expect(fs.readFileSync(path.join(ROOT, "CLAUDE.md"), "utf-8")).toMatch(/^@AGENTS\.md$/m);
    expect(fs.readFileSync(path.join(GH, "copilot-instructions.md"), "utf-8")).toContain("AGENTS.md");
  });

  test("Claude Code settings deny reading secrets", () => {
    const settings = JSON.parse(fs.readFileSync(path.join(CLAUDE, "settings.json"), "utf-8"));
    expect(settings.permissions.deny).toEqual(expect.arrayContaining(["Read(./.env)", "Read(./.env.local)", "Read(./.auth/**)"]));
  });

  test("path-scoped Copilot instructions target folders that exist", () => {
    const dir = path.join(GH, "instructions");
    for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".instructions.md"))) {
      const applyTo = String(frontmatter(path.join(dir, f)).data.applyTo);
      for (const glob of applyTo.split(",")) {
        const base = glob.split("/**")[0];
        expect(fs.existsSync(path.join(ROOT, base)), `${f}: ${base} does not exist`).toBe(true);
      }
    }
  });
});
