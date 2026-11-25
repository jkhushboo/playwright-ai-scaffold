import { defineConfig, devices, Project } from "@playwright/test";
import fs from "fs";
import path from "path";
import { loadSettings } from "./src/config/settings";
import { authStateExpected, authStateFile } from "./src/core/AuthScaffold";

/**
 * Projects (run order enforced with `dependencies`):
 *
 *   meta   framework self-tests - no app, no browser target; cheapest signal, run first in CI
 *   smoke  environment health (UI page renders, API health answers) - gates ui + api
 *   api    API tests (tests/api, tag @api) - request context only, no browser
 *   auth-setup  logs in once (tests/setup/auth.setup.ts) - only the ui projects depend on it
 *   ui     UI tests (tests/ui, tag @ui) - start from the saved session
 *
 * Everything client-specific comes from config/project.json + config/environments/<TEST_ENV>.json
 * (src/config/settings.ts). Switch environments with TEST_ENV=qa; nothing in this file changes.
 *
 * Resilience decisions carried over from the reference scaffold:
 * - Don't raise global timeouts to fix slow elements; use a targeted wait on that element
 *   (synchronization-strategy skill). Timeouts come from the environment file.
 * - quarantine.json titles are excluded from the gating ui/api runs (grepInvert) while they
 *   are root-caused; FlakyQuarantineReporter records retry trends to .flaky-trend/.
 * - QE_RESULTS_FILE moves the JSON report - parallel shards sharing one workspace must each
 *   set a different value; `npm run heal-analyze` merges several.
 * - CI adds the blob reporter for `playwright merge-reports` across shards.
 */
const settings = loadSettings();
const { project } = settings;

const quarantineFile = path.join(__dirname, "quarantine.json");
const quarantined: string[] = fs.existsSync(quarantineFile) ? JSON.parse(fs.readFileSync(quarantineFile, "utf-8")) : [];
const quarantinePattern = quarantined.length
  ? new RegExp(quarantined.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|"))
  : undefined;

const browserDevices: Record<string, (typeof devices)[string]> = {
  chromium: devices["Desktop Chrome"],
  firefox: devices["Desktop Firefox"],
  webkit: devices["Desktop Safari"],
};

const projects: Project[] = [{ name: "meta", testDir: "./tests/meta" }];

// A disabled suite keeps its project (so CI commands like --project=api --project='ui*' work for
// every client) but matches no files.
const disabled = { testMatch: /^$/ };

if (project.project.name === "orangehrm") {
  projects.push({
    name: "orangehrm-rca",
    testDir: "./tests/ui",
    testMatch: /orangehrm-rca\.spec\.ts/,
    use: { ...devices["Desktop Chrome"], baseURL: settings.baseUrl },
  });
} else {
  projects.push({
    name: "smoke",
    testDir: "./tests/smoke",
    use: { ...devices["Desktop Chrome"], baseURL: settings.baseUrl },
  });

  projects.push({
    name: "api",
    testDir: "./tests/api",
    dependencies: ["smoke"],
    grepInvert: quarantinePattern,
    use: { baseURL: settings.apiBaseUrl },
    ...(project.api.enabled ? {} : disabled),
  });

  projects.push({
    name: "auth-setup",
    testDir: "./tests/setup",
    testMatch: /.*\.setup\.ts/,
    dependencies: ["smoke"],
    use: { ...devices["Desktop Chrome"], baseURL: settings.baseUrl },
  });

  const storageState = authStateExpected(settings) ? authStateFile(settings.envName) : undefined;
  const browsers = project.ui.browsers.length ? project.ui.browsers : ["chromium"];
  const excludedTitles = [...quarantined, "@rca-poc"];
  const uiExcludedPattern = excludedTitles.length
    ? new RegExp(excludedTitles.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|"))
    : undefined;
  for (const b of browsers) {
    if (!browserDevices[b]) throw new Error(`config/project.json ui.browsers: unknown browser "${b}" (chromium, firefox, webkit)`);
    projects.push({
      name: browsers.length === 1 ? "ui" : `ui-${b}`,
      testDir: "./tests/ui",
      dependencies: ["auth-setup"],
      grepInvert: uiExcludedPattern,
      use: { ...browserDevices[b], baseURL: settings.baseUrl, storageState },
      ...(project.ui.enabled ? {} : disabled),
    });
  }
}

const reporters: NonNullable<Parameters<typeof defineConfig>[0]["reporter"]> = [
  ["list"],
  ["json", { outputFile: process.env.QE_RESULTS_FILE ?? "test-results/results.json" }],
  ["html", { open: "never" }],
  [path.join(__dirname, "src/core/FlakyQuarantineReporter.ts")],
];
if (project.reporting?.junit) reporters.push(["junit", { outputFile: "test-results/junit.xml" }]);
if (process.env.CI) reporters.push(["blob"]);

export default defineConfig({
  timeout: settings.timeouts.test,
  expect: { timeout: settings.timeouts.expect },
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? undefined : 2,
  reporter: reporters,
  use: {
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    navigationTimeout: settings.timeouts.navigation,
    // Locked-down machines/CI images that can't run `npx playwright install`: point at an
    // approved, pre-installed Chromium/Chrome instead.
    launchOptions: process.env.QE_CHROMIUM_EXECUTABLE ? { executablePath: process.env.QE_CHROMIUM_EXECUTABLE } : undefined,
  },
  projects,
  // The bundled demo app starts automatically for environments that ask for it (local).
  webServer: settings.env.startDemoApp
    ? {
        command: "npx ts-node --transpile-only demo-app/server.ts",
        url: `${settings.baseUrl}/api/health`,
        reuseExistingServer: !process.env.CI,
        env: { PORT: new URL(settings.baseUrl).port || "4310" },
        timeout: 60_000,
      }
    : undefined,
});
