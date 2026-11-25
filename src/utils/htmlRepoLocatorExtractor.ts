import * as cheerio from "cheerio";
import fs from "fs";
import path from "path";
import { RawElementAttrs, toCandidate } from "./locatorCandidate";
import { loadSettings } from "../config/settings";

/**
 * `html-source` (access to the HTML page source / front-end repository) -
 * the most stable locator source once the client grants repo or HTML-export access
 * or agrees to periodic HTML exports. Unlike `crawl` (crawlOnce.ts), this needs no
 * running browser or live app - it reads static, versioned HTML, which is
 * why the sheet calls it "the most stable, deterministic source."
 *
 * Point this at either:
 *   - a directory of exported .html pages (QE_HTML_EXPORT_DIR), or
 *   - a checked-out copy of the app.s front-end repo, if access is granted
 *     directly to page templates/HTML fixtures (QE_HTML_EXPORT_DIR can
 *     point at that checkout too - this script doesn't care which).
 *
 * Produces the exact same CandidateLocator shape as crawlOnce.ts (via the
 * shared classifyElement()/toCandidate() in locatorCandidate.ts), so
 * whichever option is actually available in a given environment, the rest
 * of the pipeline (validation, src/locators/*.json) doesn't need to know or
 * care which one ran.
 *
 * KNOWN GAP - Shadow DOM and iframes: cheerio parses the raw HTML text
 * only. Anything attached at runtime inside a shadow root, or living inside
 * an `<iframe>`'s own document, simply isn't present in that source - this
 * extractor will silently produce zero candidates for those elements rather
 * than erroring, which is easy to miss. This is a different failure mode
 * than crawlOnce.ts's Shadow-DOM gap (that one runs a real browser but
 * still can't pierce closed shadow roots or cross-origin iframes); here,
 * there's no browser at all. Expect to fill anything inside a shadow root
 * or iframe in by hand, or via `playwright-mcp` (MCP, against the live, rendered
 * DOM) instead.
 *
 * Usage: npm run extract-html -- login.html login.candidates.json
 *        (directory: QE_HTML_EXPORT_DIR, else config/project.json ui.locatorSources.htmlSourcePath, else ./html-exports)
 */
function extractFromHtml(html: string): RawElementAttrs[] {
  const $ = cheerio.load(html);
  const results: RawElementAttrs[] = [];

  $("input, select, textarea, button, a, [role='button'], [role='textbox'], [data-testid]").each((_, el) => {
    const $el = $(el);
    const tag = (el as any).tagName?.toLowerCase() ?? "";
    results.push({
      tag,
      type: $el.attr("type") ?? null,
      id: $el.attr("id") ?? null,
      name: $el.attr("name") ?? null,
      ariaLabel: $el.attr("aria-label") ?? null,
      role: $el.attr("role") ?? null,
      text: $el.text().trim().slice(0, 60) || null,
      testId: $el.attr("data-testid") ?? null,
      label: ($el.attr("id") ? $(`label[for="${$el.attr("id")}"]`).first().text().trim() : $el.closest("label").text().trim()) || null,
    });
  });

  return results;
}

async function main() {
  const [, , inputFile, outFile = "candidates.json"] = process.argv;
  if (!inputFile) {
    console.error("Usage: npm run extract-html -- <file-under-QE_HTML_EXPORT_DIR> [outFile]");
    process.exit(1);
  }

  const exportDir = process.env.QE_HTML_EXPORT_DIR || loadSettings().project.ui.locatorSources.htmlSourcePath || "./html-exports";
  const inputPath = path.join(exportDir, inputFile);

  console.log(`[htmlRepoLocatorExtractor] Reading ${inputPath} ...`);
  const html = fs.readFileSync(inputPath, "utf-8");
  const rawAttrs = extractFromHtml(html);
  const candidates = rawAttrs.map((attrs) => toCandidate(attrs, "html-repo"));

  const outDir = path.join(__dirname, "..", "..", "output", "locator-candidates");
  fs.mkdirSync(outDir, { recursive: true });
  const outPath = path.join(outDir, path.basename(outFile));
  fs.writeFileSync(
    outPath,
    JSON.stringify(
      {
        _comment:
          "`html-source` (HTML/repo access) output - still validate against the rendered page before trusting " +
          "(static HTML can omit anything injected by client-side JS at runtime).",
        source: inputPath,
        candidates,
      },
      null,
      2
    )
  );

  console.log(`[htmlRepoLocatorExtractor] Wrote ${candidates.length} candidate locators to ${outPath}`);
}

if (require.main === module) {
  main().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}
