import fs from "fs";
import path from "path";

/**
 * The ONE place the framework learns about the project and environment it is
 * testing. Everything client-specific lives in data, not code:
 *
 *   config/project.json              what the project is (UI/API on/off, auth strategy,
 *                                    locator-source order, layout, tags) - committed
 *   config/environments/<env>.json   URLs and timeouts per environment - committed, no secrets
 *   .env / CI secrets                credentials and tokens - never committed
 *
 * Resolution order for every value: process env var > .env file > environment JSON > default.
 * TEST_ENV picks the environment file (default: project.json "defaultEnvironment").
 *
 * Agents (Claude Code and Copilot) read the same JSON files, so a human, a generated
 * script and an AI assistant never disagree about where the app lives.
 */

export const ROOT = path.join(__dirname, "..", "..");

export type UiAuthStrategy = "ui-form" | "storage-state" | "none";
export type ApiAuthStrategy = "bearer-token" | "api-key" | "basic" | "none";

export interface ProjectConfig {
  project: { name: string; displayName?: string; owner?: string };
  defaultEnvironment: string;
  credentials?: { usernameEnv?: string; passwordEnv?: string };
  testCaseSources: { inbox: string; formats: string[]; idPattern?: string; managementTool?: string };
  ui: {
    enabled: boolean;
    browsers: string[];
    auth: { strategy: UiAuthStrategy; loginPath: string; loginPageObject?: string };
    locatorSources: { order: string[]; htmlSourcePath?: string; crawlStartPaths?: string[] };
    locatorNaming?: string;
    healthCheck?: { path: string; locatorFile: string; locatorKey: string };
  };
  api: {
    enabled: boolean;
    openApiSpec?: string;
    auth: { strategy: ApiAuthStrategy; tokenEnv?: string; tokenEndpoint?: string; headerName?: string };
    healthPath?: string;
    schemaDir?: string;
  };
  layout: Record<string, string>;
  testData: { format: string; secretsFrom: string };
  tags?: Record<string, unknown>;
  reporting?: { html?: boolean; json?: boolean; junit?: boolean };
  ai?: { assistants?: string[]; humanApprovalRequired?: boolean };
}

export interface EnvironmentConfig {
  baseUrl: string;
  apiBaseUrl?: string;
  startDemoApp?: boolean;
  timeouts?: { test?: number; expect?: number; navigation?: number };
  /** Only for the bundled demo app. Real environments take credentials from env vars. */
  credentialsDefault?: { username: string; password: string };
}

export interface Settings {
  envName: string;
  project: ProjectConfig;
  env: EnvironmentConfig;
  baseUrl: string;
  apiBaseUrl: string;
  credentials: { username: string; password: string } | null;
  apiToken: string;
  timeouts: { test: number; expect: number; navigation: number };
}

/** Minimal .env reader (KEY=VALUE, # comments, optional quotes). Never overrides real env vars. */
export function loadDotEnv(file = path.join(ROOT, ".env")): void {
  if (!fs.existsSync(file)) return;
  for (const raw of fs.readFileSync(file, "utf-8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$/);
    if (!m) continue;
    let value = m[2].trim();
    if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) value = value.slice(1, -1);
    if (process.env[m[1]] === undefined) process.env[m[1]] = value;
  }
}

function readJson<T>(file: string): T {
  const relative = path.relative(ROOT, file).split(path.sep).join("/");
  if (!fs.existsSync(file)) throw new Error(`[settings] Missing ${relative} - run "npm run qe:init" or copy the template.`);
  try {
    return JSON.parse(fs.readFileSync(file, "utf-8")) as T;
  } catch (e) {
    throw new Error(`[settings] ${relative} is not valid JSON: ${(e as Error).message}`);
  }
}

/** Structural validation with errors a person can act on, so a typo fails at startup, not mid-run. */
export function validateProjectConfig(cfg: unknown): string[] {
  const errors: string[] = [];
  const c = cfg as Partial<ProjectConfig>;
  if (!c || typeof c !== "object") return ["project.json must be an object"];
  if (!c.project?.name) errors.push("project.name is required");
  if (!c.defaultEnvironment) errors.push("defaultEnvironment is required");
  for (const [label, envName] of Object.entries({
    "credentials.usernameEnv": c.credentials?.usernameEnv,
    "credentials.passwordEnv": c.credentials?.passwordEnv,
  })) {
    if (envName !== undefined && !/^[A-Za-z_][A-Za-z0-9_]*$/.test(envName)) errors.push(`${label} must be a valid environment variable name`);
  }
  if (!c.testCaseSources?.inbox) errors.push("testCaseSources.inbox is required");
  if (!c.ui || typeof c.ui.enabled !== "boolean") errors.push("ui.enabled must be true/false");
  if (!c.api || typeof c.api.enabled !== "boolean") errors.push("api.enabled must be true/false");
  if (!c.ui?.enabled && !c.api?.enabled) errors.push("at least one of ui.enabled / api.enabled must be true");
  const uiAuth = ["ui-form", "storage-state", "none"];
  if (c.ui?.enabled && !uiAuth.includes(c.ui.auth?.strategy as string)) errors.push(`ui.auth.strategy must be one of ${uiAuth.join(", ")}`);
  const apiAuth = ["bearer-token", "api-key", "basic", "none"];
  if (c.api?.enabled && !apiAuth.includes(c.api.auth?.strategy as string)) errors.push(`api.auth.strategy must be one of ${apiAuth.join(", ")}`);
  const order = c.ui?.locatorSources?.order ?? [];
  const known = ["html-source", "crawl", "playwright-mcp"];
  for (const o of order) if (!known.includes(o)) errors.push(`ui.locatorSources.order: unknown source "${o}" (known: ${known.join(", ")})`);
  if (!c.layout || typeof c.layout !== "object") errors.push("layout is required");
  return errors;
}

export function validateEnvironmentConfig(env: unknown, name: string): string[] {
  const e = env as Partial<EnvironmentConfig>;
  const errors: string[] = [];
  if (!e || typeof e !== "object") return [`environments/${name}.json must be an object`];
  if (!e.baseUrl || !/^https?:\/\//.test(e.baseUrl)) errors.push(`environments/${name}.json: baseUrl must be an absolute http(s) URL`);
  if (e.apiBaseUrl && !/^https?:\/\//.test(e.apiBaseUrl)) errors.push(`environments/${name}.json: apiBaseUrl must be an absolute http(s) URL`);
  return errors;
}

let cached: Settings | undefined;

export function loadSettings(opts: { root?: string; refresh?: boolean } = {}): Settings {
  if (cached && !opts.refresh && !opts.root) return cached;
  const root = opts.root ?? ROOT;
  loadDotEnv(path.join(root, ".env"));

  const projectName = process.env.TEST_PROJECT || "default";
  if (!/^[A-Za-z0-9_-]+$/.test(projectName)) throw new Error(`[settings] TEST_PROJECT "${projectName}" is not a valid project profile name`);
  const projectFile = projectName === "default" ? "project.json" : `project.${projectName}.json`;
  const project = readJson<ProjectConfig>(path.join(root, "config", projectFile));
  const pErr = validateProjectConfig(project);
  if (pErr.length) throw new Error(`[settings] config/project.json is invalid:\n  - ${pErr.join("\n  - ")}`);

  const envName = process.env.TEST_ENV || project.defaultEnvironment;
  if (!/^[A-Za-z0-9_-]+$/.test(envName)) throw new Error(`[settings] TEST_ENV "${envName}" is not a valid environment name`);
  const env = readJson<EnvironmentConfig>(path.join(root, "config", "environments", `${envName}.json`));
  const eErr = validateEnvironmentConfig(env, envName);
  if (eErr.length) throw new Error(`[settings] ${eErr.join("; ")}`);

  const usernameEnv = project.credentials?.usernameEnv ?? "APP_USERNAME";
  const passwordEnv = project.credentials?.passwordEnv ?? "APP_PASSWORD";
  const username = process.env[usernameEnv] || env.credentialsDefault?.username || "";
  const password = process.env[passwordEnv] || env.credentialsDefault?.password || "";
  const tokenEnv = project.api.auth?.tokenEnv || "API_TOKEN";

  const settings: Settings = {
    envName,
    project,
    env,
    baseUrl: (process.env.APP_BASE_URL || env.baseUrl).replace(/\/$/, ""),
    apiBaseUrl: (process.env.API_BASE_URL || env.apiBaseUrl || env.baseUrl).replace(/\/$/, ""),
    credentials: username && password ? { username, password } : null,
    apiToken: process.env[tokenEnv] || "",
    timeouts: {
      test: env.timeouts?.test ?? 90_000,
      expect: env.timeouts?.expect ?? 15_000,
      navigation: env.timeouts?.navigation ?? 30_000,
    },
  };
  if (!opts.root) cached = settings;
  return settings;
}
