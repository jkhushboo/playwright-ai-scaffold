import { chromium } from "@playwright/test";
import fs from "fs";
import path from "path";
import { RawElementAttrs, toCandidate } from "./locatorCandidate";
import { loadSettings } from "../config/settings";

/**
 * `crawl` - one of three locator sources (order configured in
 * config/project.json ui.locatorSources.order). The working fallback while
 * `html-source` (front-end repo / HTML export access - see
 * htmlRepoLocatorExtractor.ts) is pending with the client. Once an app's
 * pattern is learned (crawl once per page), reuse the result instead of
 * re-crawling - this is a one-off generation step, not something that runs
 * on every test.
 *
 * IMPORTANT - this only produces *candidates*. Every locator is
 * validated before it is saved - a human (or the locator-strategist agent)
 * must check each generated entry against the real page before it's copied
 * into src/locators/*.json. Shadow-DOM elements and pop-up/dynamic content
 * are known misses for this option - expect to fill some entries in by hand.
 *
 * Usage: TEST_ENV=qa npm run crawl -- /login login.candidates.json
 *        (base URL from config/environments/<TEST_ENV>.json; APP_BASE_URL overrides)
 */
async function crawlPage(url: string): Promise<RawElementAttrs[]> {
  const browser = await chromium.launch(process.env.QE_CHROMIUM_EXECUTABLE ? { executablePath: process.env.QE_CHROMIUM_EXECUTABLE } : {});
  const page = await browser.newPage();
  // "load", not "networkidle": apps with polling, analytics or websockets are never network-idle,
  // and the synchronization-strategy skill bans networkidle for the same reason. For content that
  // renders after load, pass a selector to wait for: QE_CRAWL_WAIT_FOR="[data-testid=app-ready]".
  await page.goto(url, { waitUntil: "load" });
  if (process.env.QE_CRAWL_WAIT_FOR) await page.locator(process.env.QE_CRAWL_WAIT_FOR).first().waitFor();

  // Only extract raw, serializable attributes here - classification happens
  // back in Node via the shared classifyElement()/toCandidate() so both
  // this crawler and htmlRepoLocatorExtractor.ts agree on element classes.
  const rawAttrs: RawElementAttrs[] = await page.$$eval(
    "input, select, textarea, button, a, [role='button'], [role='textbox'], [data-testid]",
    (elements) =>
      elements.map((el) => ({
        tag: el.tagName.toLowerCase(),
        type: (el as HTMLInputElement).type ?? null,
        id: el.id || null,
        name: el.getAttribute("name"),
        ariaLabel: el.getAttribute("aria-label"),
        role: el.getAttribute("role"),
        text: el.textContent?.trim().slice(0, 60) || null,
        testId: el.getAttribute("data-testid"),
        label: (el as HTMLInputElement).labels?.[0]?.textContent?.trim() || null,
      }))
  );

  await browser.close();
  return rawAttrs;
}

async function main() {
  const [, , routePath = "/", outFile = "candidates.json"] = process.argv;
  const baseUrl = loadSettings().baseUrl;
  const url = `${baseUrl.replace(/\/$/, "")}${routePath}`;

  console.log(`[crawlOnce] Crawling ${url} ...`);
  const rawAttrs = await crawlPage(url);
  const candidates = rawAttrs.map((attrs) => toCandidate(attrs, "crawl"));

  const outDir = path.join(__dirname, "..", "..", "output", "locator-candidates");
  fs.mkdirSync(outDir, { recursive: true });
  const outPath = path.join(outDir, path.basename(outFile));
  fs.writeFileSync(
    outPath,
    JSON.stringify({ _comment: "UNVALIDATED crawl output - review each candidate before moving it into src/locators/", url, candidates }, null, 2)
  );

  console.log(`[crawlOnce] Wrote ${candidates.length} candidate locators to ${outPath}`);
  console.log(`[crawlOnce] Next: validate each entry against the live page, then move it into a proper *.locators.json file.`);
}

if (require.main === module) {
  main().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}
