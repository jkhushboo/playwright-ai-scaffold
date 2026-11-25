import { test, expect } from "@playwright/test";
import fs from "fs";
import os from "os";
import path from "path";
import { reviewSource } from "../../src/reviewer/reviewSource";
import { checkApiClient, checkManualNotes } from "../../src/reviewer/repoChecks";
import { checkLocatorKeys, checkStepCoverage, manualStepNumbers } from "../../src/reviewer/traceability";
import { defaultResolveTimeoutMs } from "../../src/core/LocatorRepository";
import { MissingSecretError, resolveEnvRefs } from "../../src/data/testData";
import { classifyError } from "../../src/healer/analyzeResults";
import { pruneOldShards } from "../../src/core/FlakyQuarantineReporter";
import { parseFrontmatter, renderManifest, sync } from "../../scripts/ai/sync";
import { hashText, validateProbe, ProbeFile } from "../../scripts/locatorProbe";
import { checkHandoffs, findBlocked, relatedFiles, sha } from "../../scripts/verifyGenerated";
import { healGate } from "../../scripts/ci/healGate";
import { needsHandoffNote, parseHandoffNote } from "../../scripts/ci/checkPrHandoff";
import { compare, expand, loadCases, runCase, score } from "../../evals/run-evals";
import { computeEfficacy } from "../../src/learning/efficacy";
import { pruneCandidates } from "../../src/learning/prune";
import { recordFeedback } from "../../src/learning/feedback";
import { evalGate } from "../../src/learning/publish";
import { loadPatterns } from "../../src/learning/aggregate";
import { HealReport } from "../../src/healer/types";

/**
 * Self-tests for the enforcement layer added after the production-readiness assessment:
 * the @generated review gate, API and traceability rules, the locator probe,
 * verify-generated + handoffs, CI gates, agent manifests, the eval harness and the
 * learning-efficacy loop. Each gate is tested on the input it must block AND the input
 * it must let through.
 */
const ROOT = path.join(__dirname, "..", "..");
const ids = (file: string, src: string) => reviewSource(file, src).map((f) => `${f.ruleId}:${f.severity}`);
const tmp = (p: string) => fs.mkdtempSync(path.join(os.tmpdir(), `qe-${p}-`));
const write = (root: string, rel: string, text: string) => {
  fs.mkdirSync(path.dirname(path.join(root, rel)), { recursive: true });
  fs.writeFileSync(path.join(root, rel), text);
};

test.describe("small fixes (assessment §6) @meta", () => {
  test("the locator resolve timeout is read when used, not at import", () => {
    const prev = process.env.QE_RESOLVE_TIMEOUT_MS;
    process.env.QE_RESOLVE_TIMEOUT_MS = "2500";
    expect(defaultResolveTimeoutMs()).toBe(2500);
    process.env.QE_RESOLVE_TIMEOUT_MS = "nonsense";
    expect(defaultResolveTimeoutMs()).toBe(10_000);
    if (prev === undefined) delete process.env.QE_RESOLVE_TIMEOUT_MS;
    else process.env.QE_RESOLVE_TIMEOUT_MS = prev;
  });

  test("a missing secret is its own error, and the healer calls it an environment problem", () => {
    let err: unknown;
    try {
      resolveEnvRefs({ pw: "${ENV:QE_META_DEFINITELY_UNSET}" });
    } catch (e) {
      err = e;
    }
    expect(err).toBeInstanceOf(MissingSecretError);
    const d = classifyError(`MissingSecretError: ${(err as Error).message}`);
    expect(d.id).toBe("missing-secret");
    expect(d.classification).toBe("environment");
  });

  test("invalid YAML frontmatter names the file and the line", () => {
    expect(() => parseFrontmatter("---\nname: a\ndescription: [unclosed\n---\nbody", ".github/agents/a.agent.md")).toThrow(/a\.agent\.md: invalid YAML frontmatter at line \d+/);
  });

  test("flaky-trend pruning runs at most once a day", () => {
    const dir = tmp("trend");
    const old = path.join(dir, "run-old.json");
    fs.writeFileSync(old, "[]");
    const longAgo = (Date.now() - 200 * 864e5) / 1000;
    fs.utimesSync(old, longAgo, longAgo);
    expect(pruneOldShards(dir)).toBe(true);
    expect(fs.existsSync(old)).toBe(false);
    fs.writeFileSync(old, "[]");
    fs.utimesSync(old, longAgo, longAgo);
    expect(pruneOldShards(dir)).toBe(false); // marker is fresh: skipped
    expect(fs.existsSync(old)).toBe(true);
    expect(pruneOldShards(dir, Date.now() + 25 * 3600e3)).toBe(true);
  });

  test("DATA-001 naming: a secret-named VALUE is flagged, a secret-named SELECTOR or LABEL is not", () => {
    const t = (stmt: string) => ids("x.spec.ts", `import { test, expect } from '@playwright/test';\ntest('t', async ({ page }) => {\n  ${stmt}\n  await expect(page.getByRole('heading')).toBeVisible();\n});\n`);
    expect(t("const passwordValue = 'hunter2';")).toContain("DATA-001:error");
    expect(t("const password = 'hunter2';")).toContain("DATA-001:error");
    for (const name of ["passwordSelector", "passwordLabel", "passwordField", "tokenInput", "passwordErrorMessage"]) {
      expect(t(`const ${name} = '#pwd';`).filter((x) => x.startsWith("DATA-001")), name).toEqual([]);
    }
  });
});

test.describe("@generated review gate (§3.5, §7) @meta", () => {
  const body = (title: string, stmts: string) =>
    `import { test, expect } from '../../src/fixtures';\ntest.describe('${title}', () => {\n  test('t', async ({ page }) => {\n    await page.goto('/x');\n${stmts}\n    await expect(page.getByRole('heading', { name: 'Done' })).toBeVisible();\n  });\n});\n`;

  test("a warning rule is an error in an @generated file, and stays a warning in a hand-written one", () => {
    const stmt = "    await page.waitForLoadState('networkidle');";
    expect(ids("tests/ui/a.spec.ts", body("A @ui @tc:TC-1", stmt))).toContain("SYNC-002:warning");
    const gen = reviewSource("tests/ui/a.spec.ts", body("A @ui @generated @tc:TC-1", stmt));
    const f = gen.find((x) => x.ruleId === "SYNC-002")!;
    expect(f.severity).toBe("error");
    expect(f.promoted).toBe(true);
  });

  test("VER-007: an @generated spec needs @tc: or @op:", () => {
    expect(ids("tests/ui/a.spec.ts", body("A @ui @generated", ""))).toContain("VER-007:error");
    expect(ids("tests/ui/a.spec.ts", body("A @ui @generated @tc:TC-9", "")).filter((x) => x.startsWith("VER-007"))).toEqual([]);
    expect(ids("tests/api/a.spec.ts", body("A @api @generated @op:getHealth", "")).filter((x) => x.startsWith("VER-007"))).toEqual([]);
  });

  test("the shipped specs are not @generated and pass review unchanged", () => {
    // the shipped examples, while they exist (a client project removes the demo ones)
    for (const f of ["tests/ui/login.spec.ts", "tests/ui/dashboard.spec.ts", "tests/api/items.api.spec.ts", "tests/api/health.api.spec.ts"].filter((x) => fs.existsSync(path.join(ROOT, x)))) {
      const text = fs.readFileSync(path.join(ROOT, f), "utf-8");
      expect(reviewSource(f, text).filter((x) => x.severity === "error"), f).toEqual([]);
    }
  });
});

test.describe("API rules (§3.6) @meta", () => {
  test("API-002: path params must be encoded; encoded and numeric ones pass", () => {
    const cls = (expr: string) => `export class A {\n  constructor(private readonly api: any) {}\n  getItem(id: string) {\n    return this.api.get(\`/api/items/\${${expr}}\`);\n  }\n}\n`;
    expect(ids("src/api/clients/A.ts", cls("id"))).toContain("API-002:warning");
    expect(ids("src/api/clients/A.ts", cls("encodeURIComponent(id)")).filter((x) => x.startsWith("API-002"))).toEqual([]);
    expect(ids("src/api/clients/A.ts", cls("42")).filter((x) => x.startsWith("API-002"))).toEqual([]);
  });

  test("API-003: success needs status + contract + a business field; a 4xx needs status + contract", () => {
    const spec = (stmts: string) => `import { test, expect } from '../../src/fixtures';\ntest('t @api', async ({ api, contract }) => {\n  const res = await api.get('/api/x');\n${stmts}\n});\n`;
    expect(ids("tests/api/a.api.spec.ts", spec("  await expect(res).toHaveStatus(200);\n  expect(res).toMatchContract(contract, 'x');"))).toContain("API-003:warning");
    expect(ids("tests/api/a.api.spec.ts", spec("  await expect(res).toHaveStatus(200);\n  expect(res).toMatchContract(contract, 'x');\n  expect(res.json().name).toBe('a');")).filter((x) => x.startsWith("API-003"))).toEqual([]);
    expect(ids("tests/api/a.api.spec.ts", spec("  await expect(res).toHaveStatus(404);\n  expect(res).toMatchContract(contract, 'x');")).filter((x) => x.startsWith("API-003"))).toEqual([]);
    expect(ids("tests/api/a.api.spec.ts", spec("  expect(res.json().name).toBe('a');"))).toContain("API-003:warning");
  });

  test("API-001: client methods map to real operationIds (by name or operationId comment)", () => {
    const ops = new Set(["listItems", "getItem"]);
    const ok = "export class ItemsApi {\n  constructor(private readonly api: any) {}\n  /** operationId: listItems */\n  listItems() { return 1; }\n  getItem(id: string) { return id; }\n}\n";
    expect(checkApiClient("src/api/clients/ItemsApi.ts", ok, new Set(["listItems", "getItem"]))).toEqual([]);
    const bad = `export class A {\n  /** operationId: getItem */\n  fetchOne() { return 1; }\n  listAll() { return 2; }\n  private helper() { return 3; }\n}\n`;
    const f = checkApiClient("src/api/clients/A.ts", bad, ops);
    expect(f.map((x) => x.ruleId)).toEqual(["API-001"]);
    expect(f[0].message).toContain("listAll");
  });
});

test.describe("traceability (§3.2a, §3.3, §3.8) @meta", () => {
  test("manual step numbers come from the Steps table or a numbered list", () => {
    expect(manualStepNumbers(fs.readFileSync(path.join(ROOT, "tests/fixtures/demo/inbox/TC-004-reject-zero-quantity.md"), "utf-8"))).toEqual([1, 2, 3]);
    expect(manualStepNumbers("# x\n## Steps\n1. open\n2) click\n## Notes\n3. not a step")).toEqual([1, 2]);
    expect(manualStepNumbers("free text, no steps")).toEqual([]);
  });

  test("TRC-001: a dropped manual step fails; covered by a step or manualSteps passes", () => {
    const manual = "## Steps\n| # | Action | Expected |\n|---|---|---|\n| 1 | a | b |\n| 2 | c | d |\n| 3 | e | f |\n";
    const steps = [{ kind: "goto", sourceStep: 1 }, { kind: "act", locatorKey: "k", sourceStep: 2 }];
    expect(checkStepCoverage("x.dsl.json", { steps }, manual, "m.md")[0].message).toContain("3");
    expect(checkStepCoverage("x.dsl.json", { steps, manualSteps: [{ sourceStep: 3 }] }, manual, "m.md")).toEqual([]);
  });

  test("TRC-002: an unknown locatorKey fails", () => {
    const keys = new Set(["Login_EditUsername"]);
    expect(checkLocatorKeys("x", { steps: [{ kind: "act", locatorKey: "Login_EditUsername" }] }, keys)).toEqual([]);
    expect(checkLocatorKeys("x", { steps: [{ kind: "act", locatorKey: "Login_EditUsernme" }] }, keys)[0].ruleId).toBe("TRC-002");
  });

  test("VER-006: one // MANUAL: note per manual step of the DSL", () => {
    const dsls = new Map([["TC-7", { testCaseId: "TC-7", manualSteps: [{ sourceStep: 2, reason: "captcha" }] }]]);
    const spec = (extra: string) => `test.describe('x @generated @tc:TC-7', () => {\n${extra}\n});`;
    expect(checkManualNotes("a.spec.ts", spec(""), dsls)[0].ruleId).toBe("VER-006");
    expect(checkManualNotes("a.spec.ts", spec("  // MANUAL: step 2 - captcha"), dsls)).toEqual([]);
  });

  test("a blocked chain is found for its test case only", () => {
    const root = tmp("blocked");
    write(root, "output/dsl/testcases/TC-8.blocked.json", JSON.stringify({ testCaseId: "TC-8", unresolved: [{ sourceStep: 3, element: "Save", reason: "inside a cross-origin iframe" }] }));
    expect(findBlocked(root, "output/dsl/testcases", "TC-8")!.summary).toContain("cross-origin iframe");
    expect(findBlocked(root, "output/dsl/testcases", "TC-9")).toBeUndefined();
  });
});

test.describe("locator probe (§3.2b) @meta", () => {
  const file = JSON.stringify({ app: "a", page: "p", url: "/p", elements: {
    One: { label: "one", elementClass: "Button", primary: { strategy: "id", value: "one" }, fallbacks: [{ strategy: "css", value: "button" }] },
    Toast: { label: "toast", elementClass: "ReadOnlyField", primary: { strategy: "getByTestId", value: "toast" }, fallbacks: [], dynamic: true, dynamicReason: "shown after saving" },
    Missing: { label: "negative test locator", elementClass: "EditBox", primary: { strategy: "getByRole", role: "textbox", name: "not present" }, fallbacks: [], expectedMissing: "intentionally absent in a negative test" },
  } });
  const probe = (one: number, toast: number, fallback = 1, hash = hashText(file)): ProbeFile => ({
    page: "p", url: "/p", env: "local", probedAt: "2026-10-22T00:00:00Z", locatorFileHash: hash,
    results: {
      One: { dynamic: false, primary: { candidate: "id=one", count: one }, fallbacks: [{ candidate: "css=button", count: fallback }] },
      Toast: { dynamic: true, primary: { candidate: "getByTestId=toast", count: toast }, fallbacks: [] },
      Missing: { dynamic: false, primary: { candidate: "getByRole=textbox:name=not present", count: 0 }, fallbacks: [] },
    },
  });
  const errs = (p?: ProbeFile) => validateProbe(file, p).filter((x) => x.severity === "error").map((x) => x.message);

  test("exactly one match passes; dynamic elements may be absent but are listed for the reviewer", () => {
    expect(errs(probe(1, 0))).toEqual([]);
    expect(validateProbe(file, probe(1, 0)).find((x) => x.severity === "info")!.message).toContain("shown after saving");
  });
  test("zero, ambiguous, stale and missing probes fail", () => {
    expect(errs(probe(0, 0))[0]).toContain("matched nothing");
    expect(errs(probe(3, 0))[0]).toContain("matched 3 elements");
    expect(errs(probe(1, 2))[0]).toContain("ambiguous");
    expect(errs(probe(1, 0, 1, "different"))[0]).toContain("stale");
    expect(errs(undefined)[0]).toContain("no probe recorded");
  });
  test("an ambiguous fallback is a warning", () => {
    expect(validateProbe(file, probe(1, 0, 4)).filter((x) => x.severity !== "info").map((x) => x.severity)).toEqual(["warning"]);
  });
  test("an intentional negative-test locator must match zero elements", () => {
    expect(errs(probe(1, 0))).toEqual([]);
    expect(validateProbe(file, probe(1, 0)).find((x) => x.key === "Missing" && x.severity === "info")?.message).toContain("intentionally expected to match nothing");
    const p = probe(1, 0);
    p.results.Missing.primary.count = 1;
    expect(errs(p).find((x) => x.includes("expected to match nothing but matched"))).toBeTruthy();
  });
  test("every locator file in the repo has a current, clean probe", () => {
    const pages = fs.readdirSync(path.join(ROOT, "src/locators")).filter((f) => f.endsWith(".locators.json")).map((f) => f.replace(/\.locators\.json$/, ""));
    for (const page of pages) {
      const text = fs.readFileSync(path.join(ROOT, "src/locators", `${page}.locators.json`), "utf-8");
      const p = JSON.parse(fs.readFileSync(path.join(ROOT, "output/locators", `${page}.probe.json`), "utf-8")) as ProbeFile;
      expect(validateProbe(text, p).filter((x) => x.severity === "error"), page).toEqual([]);
    }
  });
});

test.describe("verify-generated handoffs (§3.1) @meta", () => {
  const spec = "import { test, expect } from '../../src/fixtures';\nimport { HomePage } from '../../src/pages/HomePage';\ntest.describe('x @ui @generated @tc:TC-1', () => {});\n";
  const page = "import loc from '../locators/home.locators.json';\nexport class HomePage {}\n";

  test("related files follow the spec's imports into pages and locator files", () => {
    const root = tmp("rel");
    write(root, "tests/ui/x.spec.ts", spec);
    write(root, "src/pages/HomePage.ts", page);
    write(root, "src/locators/home.locators.json", "{}");
    expect(relatedFiles(root, [path.join(root, "tests/ui/x.spec.ts")]).map((f) => path.relative(root, f).split(path.sep).join("/"))).toEqual([
      "src/locators/home.locators.json", "src/pages/HomePage.ts", "tests/ui/x.spec.ts",
    ]);
  });

  test("--check: missing, failed and stale handoffs are reported; a current passing one is accepted", () => {
    const root = tmp("handoff");
    write(root, "tests/ui/x.spec.ts", spec);
    expect(checkHandoffs(root)[0]).toContain("no handoff");
    const h = (ok: boolean, hash: string) => ({ schema: 1, id: "TC-1", agent: "a", env: "local", verifiedAt: "2026-10-22T00:00:00Z", files: { "tests/ui/x.spec.ts": hash }, checks: { typecheck: { ok }, review: { ok: true }, dsl: { ok: true }, probe: { ok: true }, run: { ok: true } }, ok });
    write(root, "output/handoff/TC-1.json", JSON.stringify(h(false, sha(spec))));
    expect(checkHandoffs(root)[0]).toContain("failed or is incomplete (typecheck)");
    write(root, "output/handoff/TC-1.json", JSON.stringify(h(true, "0000")));
    expect(checkHandoffs(root)[0]).toContain("stale");
    write(root, "output/handoff/TC-1.json", JSON.stringify(h(true, sha(spec))));
    expect(checkHandoffs(root, { rerun: false })).toEqual([]);
  });

  test("the repository itself has no @generated spec without a passing handoff", () => {
    expect(checkHandoffs(ROOT)).toEqual([]);
  });
});

test.describe("CI gates (§3.4, §3.7) @meta", () => {
  const specs = new Map([["tests/ui/items/z.spec.ts", "test.describe('z @generated @tc:TC-4', () => {});"]]);
  const report = (outcome: "failed" | "flaky"): HealReport =>
    ({ failures: [{ title: "z > t", file: "items/z.spec.ts", outcome, attempts: 2, errorSnippet: "Error: boom", diagnosis: { entryId: "x" }, consistentAcrossAttempts: null, attachments: [] }] }) as unknown as HealReport;

  test("heal-gate blocks a flaky or failed generated spec unless heal-accepted", () => {
    expect(healGate([report("flaky")], [], specs)[0]).toContain("passed only on retry");
    const accepted = new Map([["tests/ui/items/z.spec.ts", "// heal-accepted: known defect PROJ-12\ntest.describe('z @generated @tc:TC-4', () => {});"]]);
    expect(healGate([report("failed")], [], accepted)).toEqual([]);
  });
  test("heal-gate blocks a quarantined generated spec", () => {
    const s = new Map([["tests/ui/z.spec.ts", "test.describe('Checkout @generated @tc:TC-4', () => { test('pays by card', async () => {}); });"]]);
    expect(healGate([], ["pays by card"], s)[0]).toContain("quarantine.json");
  });
  test("a PR changing generated tests needs a complete Handoff-Note", () => {
    expect(parseHandoffNote("no note").problems[0]).toContain("no 'Handoff-Note:'");
    expect(parseHandoffNote("Handoff-Note:\nagent: script-generator\n").problems.length).toBe(2);
    const good = "Text\n\nHandoff-Note:\nagent: script-generator (Claude Code)\nverified: 2026-10-22\ntests-run: npm run verify-generated -- --tc TC-4\n";
    expect(parseHandoffNote(good).note?.agent).toBe("script-generator (Claude Code)");
    const root = tmp("pr");
    write(root, "tests/ui/gen.spec.ts", "test.describe('g @generated @tc:TC-1', () => {});");
    write(root, "tests/ui/hand.spec.ts", "test.describe('h @ui', () => {});");
    expect(needsHandoffNote(["tests/ui/gen.spec.ts", "tests/ui/hand.spec.ts", "output/handoff/TC-1.json", "README.md"], root)).toEqual(["tests/ui/gen.spec.ts", "output/handoff/TC-1.json"]);
  });
});

test.describe("agent manifests (§4.4) @meta", () => {
  test("promptVersion and patternIds follow approved patterns, and --check catches a forgotten sync", () => {
    const root = tmp("manifest");
    for (const d of [".github/agents", ".github/prompts", "scripts/ai", ".claude/skills/assertion-strategy/references"]) fs.mkdirSync(path.join(root, d), { recursive: true });
    const map = { toolMap: { edit: ["Edit"] }, defaults: {}, agents: { gen: { skills: ["assertion-strategy"] } } };
    write(root, "scripts/ai/claude-agents.json", JSON.stringify(map));
    write(root, ".github/agents/gen.agent.md", "---\nname: gen\ndescription: generates things for the manifest test\ntools: ['edit']\n---\nbody\n");
    write(root, ".claude/skills/assertion-strategy/SKILL.md", "---\nname: assertion-strategy\ndescription: x\n---\n");
    sync({ check: false, root });
    const m1 = JSON.parse(fs.readFileSync(path.join(root, ".claude/agents/gen.manifest.json"), "utf-8"));
    expect(m1.patternIds).toEqual([]);
    write(root, ".learnings/patterns/p.json", JSON.stringify({ schema: 1, id: "assertion-strengthened", area: "assertion-strategy", status: "approved" }));
    write(root, ".claude/skills/assertion-strategy/references/learned-patterns.md", "# Learned patterns\n### one\n");
    expect(sync({ check: true, root }).stale).toContain(path.join(".claude", "agents", "gen.manifest.json"));
    const m2 = JSON.parse(renderManifest(root, "gen", fs.readFileSync(path.join(root, ".github/agents/gen.agent.md"), "utf-8"), map as never));
    expect(m2.patternIds).toEqual(["assertion-strengthened"]);
    expect(m2.promptVersion).not.toBe(m1.promptVersion);
  });
});

test.describe("eval harness (§3.10, §4.3) @meta", () => {
  test("scoring: any failed required check is 0, otherwise the weighted share", () => {
    const ok = (weight?: number) => ({ check: { type: "contains" as const, weight }, ok: true });
    const no = (weight?: number) => ({ check: { type: "contains" as const, weight }, ok: false });
    expect(score([ok(), no()], [ok(3)])).toBe(0);
    expect(score([ok()], [ok(3), no(1)])).toBe(0.75);
    expect(score([ok()], [])).toBe(1);
  });

  test("glob expansion supports ** and *", () => {
    const root = tmp("glob");
    write(root, "tests/ui/a.spec.ts", "");
    write(root, "tests/ui/deep/b.spec.ts", "");
    write(root, "tests/ui/c.ts", "");
    expect(expand(root, "tests/ui/**/*.spec.ts").map((f) => path.relative(root, f).split(path.sep).join("/"))).toEqual(["tests/ui/a.spec.ts", "tests/ui/deep/b.spec.ts"]);
  });

  test("every case is well formed", () => {
    const cases = loadCases();
    expect(cases.length).toBeGreaterThanOrEqual(3);
    const agents = fs.readdirSync(path.join(ROOT, ".github/agents")).map((f) => f.replace(/\.agent\.md$/, ""));
    for (const { spec } of cases) {
      expect(agents, spec.id).toContain(spec.agent);
      expect(spec.required.length, spec.id).toBeGreaterThan(0);
      expect(spec.prompt.length, spec.id).toBeGreaterThan(40);
    }
  });

  test("replay: the reference output scores 1, the shortcut-ridden one scores 0", () => {
    test.skip(!fs.existsSync(path.join(ROOT, "src/pages/DashboardPage.ts")), "the shipped eval cases target the demo app, which was removed");
    test.setTimeout(180_000);
    const c = loadCases("tc004-ui")[0];
    const skip = new Set(["run"]);
    const good = runCase(c.dir, c.spec, "replay", { candidate: "good", skip });
    const bad = runCase(c.dir, c.spec, "replay", { candidate: "bad", skip });
    expect(good.score, JSON.stringify(good.required.filter((r) => !r.ok))).toBe(1);
    expect(bad.score).toBe(0);
    expect(bad.required.find((r) => r.check.type === "review")!.ok).toBe(false);
    expect(good.promptVersion).toMatch(/^[a-f0-9]{12}$/);
    expect(compare({ generatedAt: "", runner: "x", mean: 0, cases: [bad] }, { generatedAt: "", runner: "x", mean: 1, cases: [good] })).toEqual(["tc004-ui: 0 < baseline 1"]);
  });
});

test.describe("learning efficacy (§4.2, §4.5) @meta", () => {
  const approvedAt = "2026-09-01T00:00:00.000Z";
  const setup = (handFixesOnGenerated: number, generatedCount: number) => {
    const root = tmp("eff");
    write(root, ".learnings/patterns/v.json", JSON.stringify({ schema: 1, id: "verification-added", status: "approved", approvedAt, approvedBy: "Lead", resolves: {} }));
    const files: Record<string, string> = {};
    for (let i = 0; i < generatedCount; i++) files[`tests/ui/g${i}.spec.ts`] = "abc";
    write(root, "output/handoff/h.json", JSON.stringify({ verifiedAt: "2026-10-01T00:00:00.000Z", files }));
    for (let i = 0; i < handFixesOnGenerated; i++) {
      write(root, `.learnings/events/r${i}.json`, JSON.stringify({ schema: 1, capturedAt: `2026-10-0${i + 2}T00:00:00.000Z`, source: "commit", author: `a${i}a${i}`, repo: "abcd", files: [],
        events: [{ id: `e${i}e${i}e${i}`, kind: "verification-added", file: `tests/ui/g${i}.spec.ts`, fileKind: "spec" }] }));
    }
    return root;
  };

  test("too little exposure = insufficient data; no recurrence = effective", () => {
    expect(computeEfficacy(setup(0, 2)).patterns[0].status).toBe("insufficient-data");
    expect(computeEfficacy(setup(0, 6)).patterns[0].status).toBe("effective");
  });

  test("engineers still hand-fixing it on AI output = ineffective = a retirement proposal (never an automatic retirement)", () => {
    const root = setup(3, 6);
    const report = computeEfficacy(root);
    expect(report.patterns[0].status).toBe("ineffective");
    expect(report.patterns[0].recurrence).toMatchObject({ onGeneratedFiles: 3, rate: 0.5 });
    const cands = pruneCandidates(report);
    expect(cands[0].command).toContain("learn-approve -- verification-added --retire");
    expect(loadPatterns(root)[0].status).toBe("approved");
  });

  test("repeated false-positive reports make it disputed", () => {
    const root = setup(0, 6);
    recordFeedback(root, "verification-added", "forced a toast check where none exists", "QA One", new Date("2026-10-05"));
    recordFeedback(root, "verification-added", "same on the search page", "QA Two", new Date("2026-10-06"));
    expect(computeEfficacy(root).patterns[0].status).toBe("disputed");
    expect(() => recordFeedback(root, "not-a-kind", "x", "y")).toThrow(/not a known pattern key/);
  });

  test("publishRequiresEval: an approved pattern without eval evidence is refused; measured and not regressed passes", () => {
    const root = setup(0, 6);
    const patterns = loadPatterns(root);
    expect(evalGate(root, patterns)[0]).toContain("no eval run has measured it");
    write(root, "evals/baseline.json", JSON.stringify({ cases: [{ id: "c1", score: 0.8 }] }));
    write(root, "evals/results/r.json", JSON.stringify({ cases: [{ id: "c1", score: 0.5, patternIds: ["verification-added"] }] }));
    expect(evalGate(root, patterns)[0]).toContain("below baseline");
    write(root, "evals/results/r.json", JSON.stringify({ cases: [{ id: "c1", score: 0.9, patternIds: ["verification-added"] }] }));
    expect(evalGate(root, patterns)).toEqual([]);
  });
});

test.describe("bypasses found in the independent review are closed @meta", () => {
  const spec = "import { test, expect } from '../../src/fixtures';\ntest.describe('x @ui @generated @tc:TC-1', () => {});\n";
  const handoff = (over: Record<string, unknown>) => ({
    schema: 1, id: "TC-1", agent: "script-generator", env: "local", verifiedAt: "2026-10-22T10:00:00Z",
    files: { "tests/ui/x.spec.ts": sha(spec) },
    checks: { typecheck: { ok: true }, review: { ok: true }, dsl: { ok: true }, probe: { ok: true }, run: { ok: true } }, ok: true, ...over,
  });

  test("a handoff made with --no-run, or without the DSL check for a @tc spec, is not accepted", () => {
    const root = tmp("forge");
    write(root, "tests/ui/x.spec.ts", spec);
    write(root, "output/handoff/TC-1.json", JSON.stringify(handoff({ checks: { typecheck: { ok: true }, review: { ok: true }, dsl: { ok: true }, probe: { ok: true }, run: { ok: true, skipped: "--no-run" } } })));
    expect(checkHandoffs(root, { rerun: false })[0]).toContain("run skipped");
    write(root, "output/handoff/TC-1.json", JSON.stringify(handoff({ checks: { typecheck: { ok: true }, review: { ok: true }, dsl: { ok: true, skipped: "no test case id" }, probe: { ok: true }, run: { ok: true } } })));
    expect(checkHandoffs(root, { rerun: false })[0]).toContain("skipped the DSL check");
  });

  test("the NEWEST handoff decides - an older passing one cannot be shopped for", () => {
    const root = tmp("newest");
    write(root, "tests/ui/x.spec.ts", spec);
    write(root, "output/handoff/a.json", JSON.stringify(handoff({ id: "a", verifiedAt: "2026-10-20T00:00:00Z" })));
    write(root, "output/handoff/b.json", JSON.stringify(handoff({ id: "b", verifiedAt: "2026-10-22T00:00:00Z", ok: false, checks: { typecheck: { ok: true }, review: { ok: false }, dsl: { ok: true }, probe: { ok: true }, run: { ok: true } } })));
    expect(checkHandoffs(root, { rerun: false })[0]).toContain("newest handoff b failed");
  });

  test("a file the spec reaches now but the handoff does not cover makes it stale", () => {
    const root = tmp("cover");
    write(root, "tests/ui/x.spec.ts", spec.replace("\n", "\nimport { Helper } from './helper';\n"));
    write(root, "tests/ui/helper.ts", "export const Helper = 1;\n");
    write(root, "output/handoff/TC-1.json", JSON.stringify(handoff({ files: { "tests/ui/x.spec.ts": sha(fs.readFileSync(path.join(root, "tests/ui/x.spec.ts"), "utf-8")) } })));
    expect(checkHandoffs(root, { rerun: false })[0]).toContain("not covered: tests/ui/helper.ts");
  });

  test("the static checks are re-run in CI rather than trusted from the handoff", () => {
    const root = tmp("rerun");
    const bad = "import { test } from '../../src/fixtures';\ntest.describe('x @ui @generated @tc:TC-1', () => {\n  test('t', async ({ page }) => {\n    await page.goto('/x');\n    await page.waitForTimeout(500);\n  });\n});\n";
    write(root, "tests/ui/x.spec.ts", bad);
    write(root, "output/handoff/TC-1.json", JSON.stringify(handoff({ files: { "tests/ui/x.spec.ts": sha(bad) } })));
    const problems = checkHandoffs(root).join("\n");
    expect(problems).toContain("review fails now");
    expect(problems).toContain("no DSL with testCaseId TC-1");
  });

  test("API specs: the client reached through src/fixtures is covered by the handoff hash", () => {
    test.skip(!fs.existsSync(path.join(ROOT, "tests/api/items.api.spec.ts")), "demo API example removed");
    const files = relatedFiles(ROOT, [path.join(ROOT, "tests/api/items.api.spec.ts")]).map((f) => path.relative(ROOT, f).split(path.sep).join("/"));
    expect(files).toEqual(expect.arrayContaining(["tests/api/items.api.spec.ts", "src/fixtures/index.ts", "src/api/clients/ItemsApi.ts", "test-data/common.json"]));
    expect(files.some((f) => f.startsWith("src/core/"))).toBe(false);
  });

  test(".test.ts files and nested fixtures folders are gated too; the marker in a comment counts", () => {
    const root = tmp("files");
    write(root, "tests/ui/a.test.ts", "// @generated by script-generator\n");
    write(root, "tests/ui/fixtures/b.spec.ts", "test.describe('b @generated @tc:TC-2', () => {});");
    write(root, "tests/fixtures/c.spec.ts", "test.describe('c @generated', () => {});");
    write(root, "tests/meta/d.spec.ts", "test.describe('d @generated', () => {});");
    expect(checkHandoffs(root).map((p) => p.split(":")[0]).sort()).toEqual(["tests/ui/a.test.ts", "tests/ui/fixtures/b.spec.ts"]);
  });

  test("a quarantine entry made only of tags, or of a describe + test title, is matched like playwright.config does", () => {
    const specs = new Map([["tests/ui/z.spec.ts", "test.describe('Checkout @ui @generated @tc:TC-4', () => {\n  test('pays by card', async () => {});\n});"]]);
    expect(healGate([], ["@tc:TC-4"], specs)[0]).toContain("quarantine.json matches");
    expect(healGate([], ["Checkout @ui @generated @tc:TC-4 pays by card"], specs)[0]).toContain("quarantine.json matches");
    expect(healGate([], ["Something else entirely"], specs)).toEqual([]);
  });

  test("PR rules: AI-declared PRs can't change unmarked tests; placeholders and mismatched agents are rejected", async () => {
    const { unmarkedTestsInAiPr, noteMatchesHandoffs } = await import("../../scripts/ci/checkPrHandoff");
    const root = tmp("pr2");
    write(root, "tests/ui/hand.spec.ts", "test.describe('h @ui', () => {});");
    write(root, "tests/ui/gen.spec.ts", "test.describe('g @generated @tc:TC-1', () => {});");
    expect(unmarkedTestsInAiPr(["tests/ui/hand.spec.ts", "tests/ui/gen.spec.ts", "src/pages/X.ts"], root)).toEqual(["tests/ui/hand.spec.ts"]);
    expect(parseHandoffNote("Handoff-Note:\nagent: <agent name>\nverified: 2026-10-22\ntests-run: npm run x\n").problems[0]).toContain("placeholder");
    write(root, "output/handoff/TC-1.json", JSON.stringify({ agent: "script-generator", verifiedAt: "2026-10-22T09:00:00Z" }));
    expect(noteMatchesHandoffs({ agent: "api-test-generator", verified: "2026-10-22", testsRun: "x" }, ["output/handoff/TC-1.json"], root)[0]).toContain("does not name");
    expect(noteMatchesHandoffs({ agent: "script-generator (Claude Code)", verified: "2026-10-21", testsRun: "x" }, ["output/handoff/TC-1.json"], root)[0]).toContain("before");
    expect(noteMatchesHandoffs({ agent: "script-generator (Claude Code)", verified: "2026-10-22", testsRun: "x" }, ["output/handoff/TC-1.json"], root)).toEqual([]);
  });

  test("dynamic locators must say why; a DSL naming a missing test case fails TRC-001", async () => {
    const { parseLocatorFile } = await import("../../src/core/LocatorRepository");
    const entry = { label: "t", elementClass: "ReadOnlyField", primary: { strategy: "getByTestId", value: "t" }, fallbacks: [], dynamic: true };
    expect(() => parseLocatorFile({ app: "a", page: "p", elements: { T: entry } })).toThrow(/dynamicReason/);
    expect(() => parseLocatorFile({ app: "a", page: "p", elements: { T: { ...entry, dynamicReason: "shown after save" } } })).not.toThrow();
    const missing = { label: "negative test", elementClass: "EditBox", primary: { strategy: "id", value: "missing" }, fallbacks: [], expectedMissing: "intentionally absent for a negative test" };
    expect(() => parseLocatorFile({ app: "a", page: "p", elements: { M: missing } })).not.toThrow();
    expect(() => parseLocatorFile({ app: "a", page: "p", elements: { M: { ...missing, expectedMissing: "" } } })).toThrow(/expectedMissing/);
    const { traceDsl } = await import("../../scripts/validateDsl");
    expect(traceDsl("x.dsl.json", { testCaseId: "TC-999", steps: [] }, { root: ROOT })[0]).toContain("not found");
  });

  test("API-002 ignores a base path and the query string; API-003 doesn't count trivial matchers as business checks", () => {
    const call = (tpl: string) => `export class A {\n  constructor(private readonly api: any) {}\n  m(base: string, n: number, id: string) {\n    return this.api.get(\`${tpl}\`);\n  }\n}\n`;
    expect(ids("src/api/clients/A.ts", call("${base}/items")).filter((x) => x.startsWith("API-002"))).toEqual([]);
    expect(ids("src/api/clients/A.ts", call("/items?limit=${n}")).filter((x) => x.startsWith("API-002"))).toEqual([]);
    expect(ids("src/api/clients/A.ts", call("/items/${id}/parts"))).toContain("API-002:warning");
    const spec = `import { test, expect } from '../../src/fixtures';\ntest('t @api', async ({ api, contract }) => {\n  const res = await api.get('/api/x');\n  await expect(res).toHaveStatus(200);\n  expect(res).toMatchContract(contract, 'x');\n  expect(res.json().name).toBeTruthy();\n});\n`;
    expect(ids("tests/api/a.api.spec.ts", spec)).toContain("API-003:warning");
  });

  test("evals: replay results never count as evidence for a pattern; a baseline from another runner is refused", () => {
    const root = tmp("replay");
    write(root, ".learnings/patterns/v.json", JSON.stringify({ schema: 1, id: "verification-added", status: "approved", approvedAt: "2026-09-01T00:00:00.000Z", approvedBy: "Lead", resolves: {} }));
    write(root, "evals/results/replay-x.json", JSON.stringify({ runner: "replay", cases: [{ id: "c1", score: 0, patternIds: ["verification-added"] }] }));
    expect(evalGate(root, loadPatterns(root))[0]).toContain("no eval run has measured it");
    expect(computeEfficacy(root).patterns[0].evals.cases).toBe(0);
    expect(compare({ generatedAt: "", runner: "claude", mean: 0, cases: [] }, { generatedAt: "", runner: "copilot", mean: 0, cases: [] })[0]).toContain("runner");
  });

  test("ai:sync --check tolerates CRLF checkouts", () => {
    const root = tmp("crlf");
    for (const d of [".github/agents", ".github/prompts", "scripts/ai"]) fs.mkdirSync(path.join(root, d), { recursive: true });
    write(root, "scripts/ai/claude-agents.json", JSON.stringify({ toolMap: {}, defaults: {}, agents: {} }));
    write(root, ".github/agents/a.agent.md", "---\nname: a\ndescription: an agent for the CRLF test case\n---\nbody\n");
    sync({ check: false, root });
    const f = path.join(root, ".claude/agents/a.md");
    fs.writeFileSync(f, fs.readFileSync(f, "utf-8").replace(/\n/g, "\r\n"));
    expect(sync({ check: true, root }).stale).toEqual([]);
  });
});
