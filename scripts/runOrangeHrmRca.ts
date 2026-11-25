import { spawnSync } from "child_process";
import path from "path";
import { ROOT } from "../src/config/settings";

const result = spawnSync(
  process.execPath,
  [path.join(ROOT, "node_modules", "@playwright", "test", "cli.js"), "test", "--project=orangehrm-rca", "--grep=@rca-poc", ...process.argv.slice(2)],
  {
    cwd: ROOT,
    env: { ...process.env, TEST_PROJECT: "orangehrm", TEST_ENV: "orangehrm" },
    stdio: "inherit",
  }
);

if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
