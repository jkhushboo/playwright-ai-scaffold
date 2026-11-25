import fs from "fs";
import path from "path";
import { validateEnvironmentConfig, validateProjectConfig } from "../src/config/settings";

/**
 * npm run qe:init -- --name acme-portal --env qa --base-url https://qa.acme.example \
 *                    [--api-base-url https://qa-api.acme.example] [--display-name "ACME Portal"] \
 *                    [--no-ui | --no-api] [--auth ui-form|storage-state|none] \
 *                    [--api-auth bearer-token|api-key|basic|none] [--openapi path/to/openapi.json] \
 *                    [--token-endpoint /oauth/token] [--header-name x-api-key] [--token-env ACME_API_KEY] \
 *                    [--login-path /login] [--browsers chromium,firefox] \
 *                    [--id-pattern "^PROJ-[0-9]+"] [--html-source ../client-frontend/src] [--dry-run]
 *
 * Points the scaffold at a client project: updates config/project.json and
 * writes config/environments/<env>.json (no secrets), then makes <env> the
 * default. Re-runnable; flags you leave out keep their current value. The
 * demo app stays as a working reference until you delete it (see README,
 * "Removing the demo app").
 */
const ROOT = path.join(__dirname, "..");

export function parseArgs(argv: string[]): Record<string, string | boolean> {
  const out: Record<string, string | boolean> = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) continue;
    const key = a.slice(2);
    if (key.startsWith("no-")) out[key.slice(3)] = false;
    else if (argv[i + 1] !== undefined && !argv[i + 1].startsWith("--")) out[key] = argv[++i];
    else out[key] = true;
  }
  return out;
}

export function applyInit(project: any, env: any, args: Record<string, string | boolean>) {
  const p = JSON.parse(JSON.stringify(project));
  const e = { ...(env ?? {}) };
  const str = (k: string) => (typeof args[k] === "string" ? (args[k] as string) : undefined);

  if (str("name")) {
    if (!/^[a-z0-9][a-z0-9-]*$/.test(str("name")!)) throw new Error("--name must be lowercase letters, digits and dashes");
    p.project.name = str("name");
  }
  if (str("display-name")) p.project.displayName = str("display-name");
  if (str("owner")) p.project.owner = str("owner");
  if (args.ui === false) p.ui.enabled = false;
  if (args.ui === true) p.ui.enabled = true;
  if (args.api === false) p.api.enabled = false;
  if (args.api === true) p.api.enabled = true;
  if (str("auth")) p.ui.auth.strategy = str("auth");
  if (str("login-path")) {
    const old = p.ui.auth.loginPath;
    p.ui.auth.loginPath = str("login-path");
    // Keep the health check and crawl start pointing at the login page if they were.
    if (p.ui.healthCheck?.path === old) p.ui.healthCheck.path = str("login-path");
    p.ui.locatorSources.crawlStartPaths = (p.ui.locatorSources.crawlStartPaths ?? []).map((x: string) => (x === old ? str("login-path") : x));
  }
  if (str("browsers")) p.ui.browsers = str("browsers")!.split(",").map((b) => b.trim());
  if (str("html-source")) p.ui.locatorSources.htmlSourcePath = str("html-source");
  if (str("api-auth")) p.api.auth.strategy = str("api-auth");
  if (str("openapi")) p.api.openApiSpec = str("openapi");
  if (str("token-endpoint")) p.api.auth.tokenEndpoint = str("token-endpoint");
  if (str("header-name")) p.api.auth.headerName = str("header-name");
  if (str("token-env")) p.api.auth.tokenEnv = str("token-env");
  if (str("id-pattern")) p.testCaseSources.idPattern = str("id-pattern");

  const envName = str("env") ?? p.defaultEnvironment;
  if (!/^[A-Za-z0-9_-]+$/.test(envName)) throw new Error("--env must be letters, digits, dash or underscore");
  if (str("base-url")) e.baseUrl = str("base-url")!.replace(/\/$/, "");
  if (str("api-base-url")) e.apiBaseUrl = str("api-base-url")!.replace(/\/$/, "");
  if (envName !== "local") e.startDemoApp = false;
  e.timeouts = e.timeouts ?? { test: 90000, expect: 15000, navigation: 30000 };
  delete e.credentialsDefault; // real environments never carry credentials in files
  if (str("env")) p.defaultEnvironment = envName;

  const errors = [...validateProjectConfig(p), ...validateEnvironmentConfig(e, envName)];

  // Demo-app values that would silently survive into a client project.
  const warnings: string[] = [];
  if (envName !== "local") {
    if (p.api.enabled && String(p.api.openApiSpec ?? "").startsWith("demo-app/")) warnings.push("api.openApiSpec still points at the demo app's spec - pass --openapi <path>");
    if (p.api.enabled && p.api.auth.strategy === "bearer-token" && p.api.auth.tokenEndpoint === "/api/auth/token" && !str("token-endpoint")) warnings.push("api.auth.tokenEndpoint is still the demo app's /api/auth/token - pass --token-endpoint, or set API_TOKEN and remove it");
    if (p.project.name === "demo-app") warnings.push("project.name is still demo-app - pass --name");
  }
  return { project: p, env: e, envName, errors, warnings };
}

if (require.main === module) {
  const args = parseArgs(process.argv.slice(2));
  const projectFile = path.join(ROOT, "config", "project.json");
  const project = JSON.parse(fs.readFileSync(projectFile, "utf-8"));
  const envName = (typeof args.env === "string" ? args.env : project.defaultEnvironment) as string;
  const envFile = path.join(ROOT, "config", "environments", `${envName}.json`);
  const env = fs.existsSync(envFile) ? JSON.parse(fs.readFileSync(envFile, "utf-8")) : {};
  if (envName === "local" && fs.existsSync(envFile)) env.credentialsDefault = env.credentialsDefault; // keep demo defaults for local

  const r = applyInit(project, env, args);
  if (envName === "local" && env.credentialsDefault) r.env.credentialsDefault = env.credentialsDefault;
  if (r.errors.length) {
    console.error(`qe:init: configuration would be invalid:\n  - ${r.errors.join("\n  - ")}`);
    process.exit(1);
  }
  for (const w of r.warnings) console.warn(`qe:init: warning - ${w}`);
  if (args["dry-run"]) {
    console.log(JSON.stringify({ project: r.project, [`environments/${r.envName}`]: r.env }, null, 2));
    process.exit(0);
  }
  fs.writeFileSync(projectFile, JSON.stringify(r.project, null, 2) + "\n");
  fs.writeFileSync(envFile, JSON.stringify(r.env, null, 2) + "\n");
  console.log(`qe:init: updated config/project.json and config/environments/${r.envName}.json (default environment: ${r.project.defaultEnvironment}).
Next:
  1. cp .env.example .env and fill APP_USERNAME / APP_PASSWORD / API_TOKEN for ${r.envName}
  2. npm run test:smoke                  # environment health gate
  3. Source real locators for the health-check page (npm run extract-html / npm run crawl), update src/locators/
  4. Drop manual test cases into ${r.project.testCaseSources.inbox}/ and run /convert-testcase (Copilot or Claude Code)`);
}
