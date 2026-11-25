"""Tests for the playwright-ai-scaffold patches to Spider (see ../LOCAL-PATCHES.md).

Run with: python3 -m unittest discover vendor/spider/tests   (npm run spider:test)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "spider" / "scripts"))
import catalogue  # noqa: E402
import guard  # noqa: E402
import harvest  # noqa: E402
import spider  # noqa: E402
import spider_mcp  # noqa: E402


def quiet(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = fn([str(a) for a in args])
    return code, out.getvalue()


class GuardTest(unittest.TestCase):
    BAD = {
        "password: hunter22": "credential value",
        "client_secret = s3cr3tv4lue": "credential value",
        "key AKIAABCDEFGHIJKLMNOP leaked": "aws access key",
        "Authorization: Bearer abcdefghijklmnop123": "authorization header",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghij": "jwt",
        "-----BEGIN RSA PRIVATE KEY-----": "private key",
        "Server=x;Password=hunter22;": "connection string secret",
        "https://user:pw@qa.example.test/": "url with credentials",
        "ask jane.doe@acme.com": "email address",
        "card 4111 1111 1111 1111": "card number",
        "call +44 20 7946 0958": "phone number",
        "token aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z": "long token",
    }
    GOOD = [
        "Login uses APP_PASSWORD from .env",
        "token: API_TOKEN from the CI secrets",
        "password: ${ENV:APP_PASSWORD}",
        "api key: in vault path qa/api",
        "Retries configured in playwright.config.ts: 1",
        "evals/cases/tc004-ui/candidates/good/tests/ui/items",
        "commit c527fc30ace76118e051f6cacced8a76c5e24ddc",
        "Build 20261029193212 failed on the smoke gate",
        "Use getByRole('button', { name: 'Save' }) - the id changes per release",
    ]

    def test_flags_secrets_and_personal_data(self):
        for text, kind in self.BAD.items():
            self.assertIn(kind, guard.findings(text), text)

    def test_leaves_ordinary_engineering_notes_alone(self):
        for text in self.GOOD:
            self.assertEqual(guard.findings(text), [], text)

    def test_message_never_echoes_the_value(self):
        msg = guard.message("The strand", guard.findings("password: hunter22"))
        self.assertNotIn("hunter22", msg)


class WebTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.web = self.d / "spider"
        quiet(spider.main, "init", self.web, "--role", "test-automation-engineer", "--name", "QE")

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_refuses_a_secret_and_writes_nothing(self):
        with self.assertRaises(SystemExit) as e:
            quiet(spider.main, "add", self.web, "claims", "env", "QA login admin password: hunter22",
                  "--type", "app", "--name", "Claims")
        self.assertIn("credential value", str(e.exception.code))
        self.assertNotIn("hunter22", str(e.exception.code))
        self.assertFalse((self.web / "threads" / "app" / "claims.md").exists())

    def test_add_accepts_a_pointer_to_where_the_secret_lives(self):
        code, _ = quiet(spider.main, "add", self.web, "claims", "env", "QA admin credentials in vault path qa/claims",
                        "--type", "app", "--name", "Claims")
        self.assertEqual(code, 0)

    def test_check_reports_a_secret_already_in_the_web(self):
        quiet(spider.main, "add", self.web, "claims", "env", "QA via SSO", "--type", "app", "--name", "Claims")
        f = self.web / "threads" / "app" / "claims.md"
        f.write_text(f.read_text() + "- 2026-10-01 [env] admin password: hunter22\n")
        code, out = quiet(spider.main, "check", self.web)
        self.assertEqual(code, 1)
        self.assertIn("credential value", out)

    def test_hash_in_a_name_is_kept(self):
        quiet(spider.main, "add", self.web, "csharp-api", "convention", "NUnit + RestSharp",
              "--type", "framework", "--name", "C# API tests")
        meta, _ = spider.split_frontmatter((self.web / "threads" / "framework" / "csharp-api.md").read_text())
        self.assertEqual(meta["name"], "C# API tests")

    def test_import_leaves_out_secret_lines_from_a_kit(self):
        kit = self.d / "bad-kit.zip"
        with zipfile.ZipFile(kit, "w") as z:
            z.writestr("kit.md", "---\nkit: bad\n---\n")
            z.writestr("threads/pattern/otp.md", "---\nid: otp\ntype: pattern\nname: OTP\n---\n"
                       "- 2026-09-01 [pattern] Read the code from the mail stub\n"
                       "- 2026-09-02 [gotcha] stub admin password: hunter22\n")
        code, out = quiet(spider.main, "import", self.web, kit)
        text = (self.web / "threads" / "pattern" / "otp.md").read_text()
        self.assertIn("mail stub", text)
        self.assertNotIn("hunter22", text)
        self.assertIn("look like secrets or personal data", out)


class HarvestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.repo = Path(self.tmp.name) / "repo"
        for rel, body in {
            "package.json": json.dumps({"devDependencies": {"@playwright/test": "1"}}),
            "tests/api/items.api.spec.ts": "test('x @api', async () => {});\n",
            "src/api/clients/ItemsApi.ts": "export class ItemsApi {\n  /** Lists items. */\n  list() {\n  }\n}\n",
            "src/utils/secret.ts": "/** token aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z */\nexport function helper() {}\n",
            "node_modules/x/utils/a.ts": "export function nope() {}\n",
            ".claude/skills/s/utils/b.ts": "export function nope2() {}\n",
            "evals/cases/c/tests/ui/a.spec.ts": "test('y', async () => {});\n",
        }.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(body)
        self.web = r / "spider"
        quiet(spider.main, "init", self.web, "--role", "test-automation-engineer")
        (self.web / "harvest-ignore").write_text("# not the framework\nevals/\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_specs_in_an_api_folder_are_tests_not_clients(self):
        found = harvest.scan(self.repo, harvest.read_ignore(self.web))
        self.assertIn("tests/api/items.api.spec.ts", found["tests"])
        self.assertNotIn("tests/api/items.api.spec.ts", found["api"])
        self.assertIn("src/api/clients/ItemsApi.ts", found["api"])

    def test_skipped_and_ignored_folders_are_not_scanned(self):
        found = harvest.scan(self.repo, harvest.read_ignore(self.web))
        every = found["tests"] + found["helpers"] + found["api"]
        for leak in ("node_modules", ".claude/", "evals/"):
            self.assertFalse(any(leak in p for p in every), leak)

    def test_catalogue_drops_a_doc_comment_that_holds_a_secret(self):
        text, _ = catalogue.build(self.repo, ["src/utils/secret.ts"], "2026-11-03")
        self.assertIn("helper()", text)
        self.assertNotIn("aB3dE5fG7hJ9", text)


class McpTest(unittest.TestCase):
    def test_tools_refuse_paths_outside_the_workspace(self):
        with tempfile.TemporaryDirectory() as root:
            os.environ["SPIDER_ROOT"] = root
            try:
                with self.assertRaises(ValueError):
                    spider_mcp.inside("/etc")
                with self.assertRaises(ValueError):
                    spider_mcp.inside("../outside.zip")
                self.assertTrue(spider_mcp.inside("kits/pw.zip").startswith(str(Path(root).resolve())))
                resp = spider_mcp.handle({"id": 1, "method": "tools/call",
                                          "params": {"name": "spider_harvest", "arguments": {"repo": "/etc"}}})
                self.assertTrue(resp["result"]["isError"])
                self.assertIn("outside the workspace", resp["result"]["content"][0]["text"])
            finally:
                del os.environ["SPIDER_ROOT"]


if __name__ == "__main__":
    unittest.main()
