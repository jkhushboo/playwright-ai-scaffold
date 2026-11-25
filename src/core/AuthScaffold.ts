import { chromium } from "@playwright/test";
import fs from "fs";
import path from "path";
import { loadSettings, Settings } from "../config/settings";
import { Logger } from "./Logger";

/**
 * Login once, reuse everywhere: the "auth-setup" project
 * (tests/setup/auth.setup.ts) logs in through the project's login Page Object
 * (config/project.json ui.auth.loginPageObject), saves the browser storage
 * state to .auth/<env>.json, and the "ui" projects - which depend on
 * auth-setup - start every spec from that state. It is a setup PROJECT, not
 * globalSetup, so `--project=meta` or `--project=api` never opens a browser
 * or needs the app.
 *
 * ui.auth.strategy
 *   ui-form        log in through the login page (default)
 *   storage-state  you provide .auth/<env>.json yourself (SSO/MFA apps where a
 *                  bot can't log in) - e.g. `npx playwright codegen --save-storage`
 *   none           public app, no login
 *
 * Swap in the client's real flow (SSO, token injection, API login + cookie)
 * here; call sites never change - specs only see an authenticated context.
 * A spec that exercises login itself opts out with
 * `test.use({ storageState: { cookies: [], origins: [] } })`.
 *
 * Staleness: the state file is reused while younger than QE_AUTH_MAX_AGE_MIN
 * (default 60 minutes; 0 = always log in), then a fresh login runs. Never
 * reused against the bundled demo app, whose sessions die with the process.
 */
const log = Logger.for("AuthScaffold");
const AUTH_STATE_DIR = path.join(__dirname, "..", "..", ".auth");

export function authStateFile(envName = loadSettings().envName): string {
  return path.join(AUTH_STATE_DIR, `${envName}.json`);
}

/** Whether specs should start from a saved session this run (read by playwright.config.ts at parse time). */
export function authStateExpected(settings: Settings = loadSettings()): boolean {
  if (!settings.project.ui.enabled) return false;
  const s = settings.project.ui.auth.strategy;
  if (s === "storage-state") return fs.existsSync(authStateFile(settings.envName));
  return s === "ui-form" && settings.credentials !== null;
}

function isFresh(file: string, settings: Settings): boolean {
  if (!fs.existsSync(file) || settings.env.startDemoApp) return false;
  const maxAgeMin = Number(process.env.QE_AUTH_MAX_AGE_MIN ?? 60);
  return Date.now() - fs.statSync(file).mtimeMs < maxAgeMin * 60_000;
}

async function loadLoginPage(name: string) {
  const mod = await import(path.join(__dirname, "..", "pages", name));
  const Ctor = mod[name];
  if (typeof Ctor !== "function") throw new Error(`[AuthScaffold] src/pages/${name}.ts must export class ${name}`);
  return Ctor;
}

export async function ensureAuthenticated(settings: Settings): Promise<string | null> {
  const file = authStateFile(settings.envName);
  if (isFresh(file, settings)) {
    log.info(`reusing session ${path.basename(file)}`);
    return file;
  }
  if (!settings.credentials) return null;

  fs.mkdirSync(AUTH_STATE_DIR, { recursive: true });
  const browser = await chromium.launch(
    process.env.QE_CHROMIUM_EXECUTABLE ? { executablePath: process.env.QE_CHROMIUM_EXECUTABLE } : {}
  );
  try {
    const context = await browser.newContext({ baseURL: settings.baseUrl });
    const page = await context.newPage();
    const LoginPage = await loadLoginPage(settings.project.ui.auth.loginPageObject ?? "LoginPage");
    const login = new LoginPage(page);
    await login.goto();
    await login.login(settings.credentials.username, settings.credentials.password);
    await login.expectAuthenticated();
    await context.storageState({ path: file });
    log.info(`logged in as configured user and saved ${path.basename(file)}`);
    return file;
  } finally {
    await browser.close();
  }
}

/** Called by tests/setup/auth.setup.ts. Returns a reason when there is nothing to do (the setup test is then skipped). */
export async function authenticate(settings: Settings = loadSettings()): Promise<{ skipped?: string }> {
  if (!settings.project.ui.enabled) return { skipped: "ui disabled in config/project.json" };
  const strategy = settings.project.ui.auth.strategy;
  if (strategy === "none") return { skipped: "ui.auth.strategy is none" };
  if (strategy === "storage-state") {
    const file = authStateFile(settings.envName);
    if (!fs.existsSync(file)) {
      throw new Error(`ui.auth.strategy=storage-state but ${path.relative(process.cwd(), file)} is missing - record it with: npx playwright codegen --save-storage=${path.relative(process.cwd(), file)} ${settings.baseUrl}`);
    }
    return { skipped: "using the provided storage state" };
  }
  if (!settings.credentials) {
    return { skipped: "APP_USERNAME / APP_PASSWORD not set - authenticated UI tests will fail until they are provided (.env or CI secrets)" };
  }
  await ensureAuthenticated(settings);
  return {};
}
