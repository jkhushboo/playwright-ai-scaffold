import { test, expect } from "@playwright/test";
import fs from "fs";
import os from "os";
import path from "path";
import { loadDotEnv, loadSettings, validateEnvironmentConfig, validateProjectConfig } from "../../src/config/settings";
import { ContractValidator } from "../../src/api/contract";
import { loadTestData, resolveEnvRefs, uniqueName } from "../../src/data/testData";
import { maskSecrets } from "../../src/core/Logger";
import { validateDslObject } from "../../scripts/validateDsl";
import { applyInit, parseArgs } from "../../scripts/initProject";
import { apiInventory, testCaseCoverage } from "../../scripts/coverage";
import { inputNames, parseFrontmatter, renderClaudeAgent, renderClaudeCommand, sync } from "../../scripts/ai/sync";
import { generateSpecSource } from "../../src/generator/generateSpec";

/**
 * Self-tests for the generic-scaffold layer: config, API contract, test data,
 * DSL schema, project init, coverage, and the Copilot -> Claude Code sync.
 * No app and no browser - they run in the "meta" project.
 */
const ROOT = path.join(__dirname, "..", "..");
/**
 * Frozen demo config/spec/test cases (tests/fixtures/demo/): these self-tests check the framework's
 * logic, so they must not depend on the live config/project.json - which a client project changes -
 * or on demo-app/ and testcases/inbox/, which a client project removes.
 */
const DEMO = path.join(ROOT, "tests", "fixtures", "demo");
const project = JSON.parse(fs.readFileSync(path.join(DEMO, "project.json"), "utf-8"));
const DEMO_SPEC = path.join(DEMO, "openapi.json");
const liveProject = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "project.json"), "utf-8"));
const orangeHrmProject = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "project.orangehrm.json"), "utf-8"));

function withEnv<T>(vars: Record<string, string | undefined>, fn: () => T): T {
  const prev: Record<string, string | undefined> = {};
  for (const k of Object.keys(vars)) {
    prev[k] = process.env[k];
    if (vars[k] === undefined) delete process.env[k];
    else process.env[k] = vars[k];
  }
  try {
    return fn();
  } finally {
    for (const k of Object.keys(prev)) {
      if (prev[k] === undefined) delete process.env[k];
      else process.env[k] = prev[k];
    }
  }
}

function tempRoot(projectOverride?: object, envs: Record<string, object> = { local: { baseUrl: "http://127.0.0.1:1" } }): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "qe-cfg-"));
  fs.mkdirSync(path.join(dir, "config", "environments"), { recursive: true });
  fs.writeFileSync(path.join(dir, "config", "project.json"), JSON.stringify(projectOverride ?? project));
  for (const [name, cfg] of Object.entries(envs)) fs.writeFileSync(path.join(dir, "config", "environments", `${name}.json`), JSON.stringify(cfg));
  return dir;
}

test.describe("settings @meta", () => {
  test("the live project.json, the frozen demo one and every environment file are valid", () => {
    expect(validateProjectConfig(liveProject)).toEqual([]);
    expect(validateProjectConfig(orangeHrmProject)).toEqual([]);
    expect(validateProjectConfig(project)).toEqual([]);
    for (const f of fs.readdirSync(path.join(ROOT, "config", "environments"))) {
      const env = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "environments", f), "utf-8"));
      expect(validateEnvironmentConfig(env, f), f).toEqual([]);
    }
  });

  test("invalid project config is reported field by field", () => {
    const bad = { ...project, ui: { ...project.ui, enabled: false }, api: { ...project.api, enabled: false } };
    expect(validateProjectConfig(bad).join()).toContain("at least one of ui.enabled / api.enabled");
    const badAuth = { ...project, ui: { ...project.ui, auth: { strategy: "magic" } } };
    expect(validateProjectConfig(badAuth).join()).toContain("ui.auth.strategy");
    const badOrder = { ...project, ui: { ...project.ui, locatorSources: { order: ["guess"] } } };
    expect(validateProjectConfig(badOrder).join()).toContain('unknown source "guess"');
    expect(validateEnvironmentConfig({ baseUrl: "qa.example.com" }, "qa").join()).toContain("absolute http(s) URL");
  });

  test("TEST_ENV picks the environment file and env vars override it", () => {
    const root = tempRoot(undefined, { local: { baseUrl: "http://127.0.0.1:1" }, qa: { baseUrl: "https://qa.example.com/", apiBaseUrl: "https://api.qa.example.com" } });
    const s = withEnv({ TEST_ENV: "qa", APP_BASE_URL: undefined, API_BASE_URL: undefined, APP_USERNAME: "u", APP_PASSWORD: "p", API_TOKEN: "t" }, () => loadSettings({ root }));
    expect(s.envName).toBe("qa");
    expect(s.baseUrl).toBe("https://qa.example.com");
    expect(s.apiBaseUrl).toBe("https://api.qa.example.com");
    expect(s.credentials).toEqual({ username: "u", password: "p" });
    expect(s.apiToken).toBe("t");
    const o = withEnv({ TEST_ENV: "qa", APP_BASE_URL: "https://override.example.com" }, () => loadSettings({ root }));
    expect(o.baseUrl).toBe("https://override.example.com");
  });

  test("TEST_PROJECT selects a separate profile and its credential environment variables", () => {
    const root = tempRoot(undefined, { orangehrm: { baseUrl: "https://orangehrm.example.com" } });
    const profile = {
      ...project,
      project: { name: "orangehrm", displayName: "OrangeHRM" },
      defaultEnvironment: "orangehrm",
      credentials: { usernameEnv: "ORANGEHRM_USERNAME", passwordEnv: "ORANGEHRM_PASSWORD" },
    };
    fs.writeFileSync(path.join(root, "config", "project.orangehrm.json"), JSON.stringify(profile));

    const s = withEnv(
      {
        TEST_PROJECT: "orangehrm",
        TEST_ENV: undefined,
        APP_BASE_URL: undefined,
        API_BASE_URL: undefined,
        APP_USERNAME: undefined,
        APP_PASSWORD: undefined,
        ORANGEHRM_USERNAME: "orange-user",
        ORANGEHRM_PASSWORD: "orange-password",
      },
      () => loadSettings({ root })
    );
    expect(s.project.project.name).toBe("orangehrm");
    expect(s.envName).toBe("orangehrm");
    expect(s.baseUrl).toBe("https://orangehrm.example.com");
    expect(s.credentials).toEqual({ username: "orange-user", password: "orange-password" });
  });

  test("a missing environment file and a bad TEST_ENV fail with a clear message", () => {
    const root = tempRoot();
    expect(() => withEnv({ TEST_ENV: "nope" }, () => loadSettings({ root }))).toThrow(/environments\/nope\.json/);
    expect(() => withEnv({ TEST_ENV: "../x" }, () => loadSettings({ root }))).toThrow(/not a valid environment name/);
  });

  test("credentials are null (not empty strings) when not configured for a real environment", () => {
    const root = tempRoot(undefined, { local: { baseUrl: "https://qa.example.com" } });
    const s = withEnv({ TEST_ENV: "local", APP_USERNAME: undefined, APP_PASSWORD: undefined }, () => loadSettings({ root }));
    expect(s.credentials).toBeNull();
  });

  test(".env is read but never overrides a real environment variable", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "qe-env-"));
    fs.writeFileSync(path.join(dir, ".env"), "# comment\nQE_META_A=from-file\nQE_META_B='quoted value'\nQE_META_C=file\n");
    withEnv({ QE_META_A: undefined, QE_META_B: undefined, QE_META_C: "real" }, () => {
      loadDotEnv(path.join(dir, ".env"));
      expect(process.env.QE_META_A).toBe("from-file");
      expect(process.env.QE_META_B).toBe("quoted value");
      expect(process.env.QE_META_C).toBe("real");
      delete process.env.QE_META_A;
      delete process.env.QE_META_B;
    });
  });
});

test.describe("API contract validator @meta", () => {
  const contract = new ContractValidator(DEMO_SPEC);
  const item = { id: "0b5c4f1e-9a3d-4d2c-8f61-2a7e1c3b9d10", name: "x", quantity: 1, createdAt: "2026-10-21T10:00:00.000Z" };

  test("lists every operation in the spec", () => {
    expect(contract.operations().map((o) => o.operationId).sort()).toEqual(["createItem", "createToken", "deleteItem", "getHealth", "getItem", "listItems"]);
  });

  test("accepts a body that matches the documented response and rejects one that doesn't", () => {
    expect(contract.validateResponse("createItem", 201, item).valid).toBe(true);
    const r = contract.validateResponse("createItem", 201, { ...item, quantity: 0, extra: true });
    expect(r.valid).toBe(false);
    expect(r.errors.join()).toMatch(/quantity|additional/);
    expect(contract.validateResponse("listItems", 200, { items: [item] }).valid).toBe(true);
    expect(contract.validateResponse("listItems", 200, { items: [{ id: "not-a-uuid" }] }).valid).toBe(false);
  });

  test("an undocumented status is a contract failure, a documented empty body passes", () => {
    expect(contract.validateResponse("getItem", 500, {}).errors.join()).toContain("not documented");
    expect(contract.validateResponse("deleteItem", 204, undefined).valid).toBe(true);
  });

  test("named component schemas are addressable; unknown names and operations throw", () => {
    expect(contract.validateSchema("Item", item).valid).toBe(true);
    expect(() => contract.validateSchema("Nope", {})).toThrow(/No schema named/);
    expect(() => contract.validateResponse("nope", 200, {})).toThrow(/Unknown operationId/);
  });
});

test.describe("test data @meta", () => {
  test("common + environment files merge, ${ENV:VAR} resolves, a missing var throws", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "qe-data-"));
    fs.writeFileSync(path.join(dir, "common.json"), JSON.stringify({ user: { name: "base", pw: "${ENV:QE_META_PW}" }, list: [1] }));
    fs.writeFileSync(path.join(dir, "qa.json"), JSON.stringify({ user: { name: "qa" } }));
    const data = withEnv({ QE_META_PW: "s3cret" }, () => loadTestData("qa", dir));
    expect(data).toEqual({ user: { name: "qa", pw: "s3cret" }, list: [1] });
    expect(() => withEnv({ QE_META_PW: undefined }, () => loadTestData("qa", dir))).toThrow(/QE_META_PW/);
    expect(resolveEnvRefs("plain")).toBe("plain");
  });

  test("the shipped test data loads for every environment and contains no literal secrets", () => {
    for (const f of fs.readdirSync(path.join(ROOT, "config", "environments"))) {
      const env = f.replace(/\.json$/, "");
      expect(() => loadTestData(env)).not.toThrow();
    }
    const raw = fs.readdirSync(path.join(ROOT, "test-data")).map((f) => fs.readFileSync(path.join(ROOT, "test-data", f), "utf-8")).join("\n");
    expect(raw).not.toMatch(/"(password|token|secret)"\s*:\s*"(?!\$\{ENV:)/i);
  });

  test("uniqueName never repeats", () => {
    const names = new Set(Array.from({ length: 50 }, () => uniqueName("x")));
    expect(names.size).toBe(50);
  });

  test("the logger masks secret-looking keys at any depth", () => {
    expect(maskSecrets({ user: "a", password: "p", nested: { Authorization: "Bearer x", ok: 1 } })).toEqual({ user: "a", password: "***", nested: { Authorization: "***", ok: 1 } });
  });
});

test.describe("DSL schema @meta", () => {
  test("the golden fixture validates", () => {
    const dsl = JSON.parse(fs.readFileSync(path.join(ROOT, "tests", "fixtures", "login.dsl.json"), "utf-8"));
    expect(validateDslObject(dsl, "^TC-[0-9]+")).toEqual([]);
  });

  test("schema rejects unknown actions, UI steps without a page object and a bad id", () => {
    const base = { testCaseId: "TC-9", name: "abc", tag: "@x", pageObject: "LoginPage", steps: [{ kind: "goto" }] };
    expect(validateDslObject({ ...base, steps: [{ kind: "act", locatorKey: "k", action: "hover" }] }).length).toBeGreaterThan(0);
    const { pageObject: _p, ...noPage } = base;
    expect(validateDslObject(noPage).join()).toContain("no pageObject");
    expect(validateDslObject({ ...base, testCaseId: "JIRA-1" }, "^TC-[0-9]+").join()).toContain("idPattern");
    expect(validateDslObject({ name: "api only", tag: "@api", steps: [{ kind: "request", operationId: "getHealth" }, { kind: "expectResponse", status: 200, contract: true }] })).toEqual([]);
  });

  test("every UI action the schema allows is one the reference generator can render", () => {
    const schema = JSON.parse(fs.readFileSync(path.join(ROOT, "governance", "dsl-schema.json"), "utf-8"));
    const variants = schema.properties.steps.items.oneOf;
    const act = variants.find((v: any) => v.properties.kind.const === "act").properties.action.enum as string[];
    const verify = variants.find((v: any) => v.properties.kind.const === "verify").properties.action.enum as string[];
    const steps = [...act.map((a) => ({ kind: "act", locatorKey: "k", action: a, value: "v" })), ...verify.map((a) => ({ kind: "verify", locatorKey: "k", action: a, expected: "e" }))];
    const src = generateSpecSource({ name: "all", tag: "@x", pageObject: "LoginPage", steps: steps as never });
    for (const a of [...act, ...verify]) expect(src).toContain(`"${a}"`);
  });
});

test.describe("qe:init @meta", () => {
  test("parses flags, rewires the project, and drops credentials from real environments", () => {
    const args = parseArgs(["--name", "acme-portal", "--env", "qa", "--base-url", "https://qa.acme.example/", "--no-api", "--auth", "storage-state", "--browsers", "chromium,firefox"]);
    const r = applyInit(project, { credentialsDefault: { username: "x", password: "y" } }, args);
    expect(r.errors).toEqual([]);
    expect(r.project.project.name).toBe("acme-portal");
    expect(r.project.defaultEnvironment).toBe("qa");
    expect(r.project.api.enabled).toBe(false);
    expect(r.project.ui.auth.strategy).toBe("storage-state");
    expect(r.project.ui.browsers).toEqual(["chromium", "firefox"]);
    expect(r.env).toMatchObject({ baseUrl: "https://qa.acme.example", startDemoApp: false });
    expect(r.env.credentialsDefault).toBeUndefined();
    expect(project.project.name).toBe("demo-app"); // input not mutated
  });

  test("warns about demo-app values that would leak into a client project, and moves the health check with the login path", () => {
    const r = applyInit(project, {}, parseArgs(["--env", "qa", "--base-url", "https://qa.acme.example", "--login-path", "/signin"]));
    expect(r.warnings.join()).toContain("openApiSpec");
    expect(r.warnings.join()).toContain("tokenEndpoint");
    expect(r.warnings.join()).toContain("project.name");
    expect(r.project.ui.healthCheck.path).toBe("/signin");
    expect(r.project.ui.locatorSources.crawlStartPaths).toEqual(["/signin"]);
  });

  test("refuses an invalid result instead of writing it", () => {
    expect(applyInit(project, {}, parseArgs(["--env", "qa", "--base-url", "qa.acme"])).errors.join()).toContain("absolute");
    expect(() => applyInit(project, {}, parseArgs(["--name", "Bad Name"]))).toThrow(/lowercase/);
  });
});

test.describe("coverage tools @meta", () => {
  const testsDir = () => {
    const d = fs.mkdtempSync(path.join(os.tmpdir(), "qe-cov-"));
    fs.mkdirSync(path.join(d, "api"), { recursive: true });
    fs.writeFileSync(path.join(d, "api", "items.api.spec.ts"), "test.describe('Items @api @op:createItem @op:getItem', () => {});\ntest.describe('Login @ui @tc:TC-001', () => {});\ntest.describe('x @op:noSuchOp', () => {});\n");
    return d;
  };

  test("api inventory maps @op tags to spec operations and reports unknown tags", () => {
    const r = apiInventory(DEMO_SPEC, undefined, testsDir());
    expect(r.total).toBe(6);
    expect(r.operations.filter((o) => o.covered).map((o) => o.operationId).sort()).toEqual(["createItem", "getItem"]);
    expect(r.unknownTags).toEqual(["noSuchOp"]);
  });

  test("test case coverage links inbox files to @tc tags", () => {
    const r = testCaseCoverage(path.relative(ROOT, path.join(DEMO, "inbox")), "^TC-[0-9]+", testsDir());
    expect(r.total).toBe(4);
    expect(r.cases.find((c) => c.id === "TC-001")!.automated).toBe(true);
    expect(r.cases.find((c) => c.id === "TC-004")!.automated).toBe(false);
  });
});

test.describe("Copilot -> Claude Code sync @meta", () => {
  const map = { toolMap: { edit: ["Read", "Write", "Edit"], search: ["Read", "Grep"], runCommands: ["Bash"], playwright: ["mcp__playwright__*"] }, defaults: { model: "inherit" }, agents: { a: { skills: ["s1"] } } };
  const agent = `---\nname: a\ndescription: "Does a thing: carefully."\ntools: ['edit', 'search', 'runCommands', 'playwright']\nargument-hint: "[fileName] env"\nhandoffs:\n  - label: Next\n    agent: b\n    prompt: Go on.\n    send: false\n---\n\nRead \${input:fileName} for \${input:env}.\n`;

  test("agents: tools mapped and de-duplicated, inputs rewritten, handoff becomes a note", () => {
    const out = renderClaudeAgent("a", agent, map);
    expect(out).toContain("tools: Read, Write, Edit, Grep, Bash, mcp__playwright__*");
    const fm = parseFrontmatter(out).data;
    expect(fm.description).toBe("Does a thing: carefully.");
    expect(fm.model).toBe("inherit");
    expect(fm.skills).toEqual(["s1"]);
    expect(out).toContain("([fileName] env)");
    expect(out).toContain("Read <fileName> for <env>.");
    expect(out).toContain("next step is the **b** subagent");
    expect(out).not.toContain("${input:");
  });

  test("inputs with an example (${input:name:example}) are rewritten too, keeping the example", () => {
    const cmd = renderClaudeCommand("p", "---\ndescription: example input prompt\n---\nLog ${input:gotcha:Upload times out. Fix: wait for the event}.\n");
    expect(cmd).not.toContain("${input:");
    expect(cmd).toContain("$ARGUMENTS (e.g. Upload times out. Fix: wait for the event)");
    const agt = renderClaudeAgent("a", "---\nname: a\ndescription: d\n---\nUse ${input:app:Claims portal} and ${input:env}.\n", { defaults: {}, agents: {}, toolMap: {} } as never);
    expect(agt).toContain("<app> (e.g. Claims portal) and <env>");
    expect(inputNames("${input:a:x y} ${input:b} ${input:a}")).toEqual(["a", "b"]);
  });

  test("commands: one input -> $ARGUMENTS, several -> $1 $2, #agent -> subagent", () => {
    const one = renderClaudeCommand("p", "---\ndescription: one input prompt here\n---\nRun `#a` on ${input:paths}.\n");
    expect(one).toContain("Run the `a` subagent on $ARGUMENTS.");
    const two = renderClaudeCommand("p", "---\ndescription: two input prompt here\nargument-hint: x y\n---\n${input:x} then ${input:y} then ${input:x}\n");
    expect(two).toContain("$1 then $2 then $1");
    expect(parseFrontmatter(two).data["argument-hint"]).toBe("x y");
    const tricky = renderClaudeCommand("p", "---\ndescription: >\n  folded description\n  over two lines\nargument-hint: \"[file] env\"\n---\nx\n");
    const fm = parseFrontmatter(tricky).data;
    expect(fm.description).toBe("folded description over two lines\n");
    expect(fm["argument-hint"]).toBe("[file] env");
  });

  test("sync writes into a fresh tree, is idempotent, removes orphans and refuses to overwrite hand-written files", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "qe-sync-"));
    for (const d of [".github/agents", ".github/prompts", "scripts/ai", ".claude/commands"]) fs.mkdirSync(path.join(dir, d), { recursive: true });
    fs.writeFileSync(path.join(dir, "scripts/ai/claude-agents.json"), JSON.stringify(map));
    fs.writeFileSync(path.join(dir, ".github/agents/a.agent.md"), agent);
    fs.writeFileSync(path.join(dir, ".github/prompts/p.prompt.md"), "---\ndescription: a prompt for testing sync\n---\nhi\n");
    fs.writeFileSync(path.join(dir, ".claude/commands/mine.md"), "---\ndescription: hand written command\n---\nmine\n");
    expect(sync({ check: false, root: dir }).written.length).toBe(3); // agent + its manifest + command
    expect(sync({ check: true, root: dir }).stale).toEqual([]);
    fs.unlinkSync(path.join(dir, ".github/prompts/p.prompt.md"));
    expect(sync({ check: true, root: dir }).stale).toEqual([path.join(".claude", "commands", "p.md")]);
    expect(sync({ check: false, root: dir }).removed.length).toBe(1);
    expect(fs.existsSync(path.join(dir, ".claude/commands/mine.md"))).toBe(true);
    fs.writeFileSync(path.join(dir, ".github/prompts/mine.prompt.md"), "---\ndescription: collides with a hand-written one\n---\nx\n");
    expect(() => sync({ check: false, root: dir })).toThrow(/hand-written/);
  });
});
