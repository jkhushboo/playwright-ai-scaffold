import { test as setup } from "@playwright/test";
import { authenticate } from "../../src/core/AuthScaffold";

/**
 * The "auth-setup" project: logs in once per run and saves .auth/<env>.json
 * for the ui projects (see src/core/AuthScaffold.ts). Skips, with the reason,
 * when there is nothing to do (UI disabled, no login, or credentials missing).
 */
setup("authenticate once and save the session", async () => {
  const r = await authenticate();
  setup.skip(Boolean(r.skipped), r.skipped);
});
