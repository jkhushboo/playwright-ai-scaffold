# Spider

A work memory for Claude (or any LLM) that is shaped by your role.

Most AI memory is a loose pile of facts. Spider gives it a structure that fits your job. A sales lead's memory holds accounts, contacts and objections. An engineer's holds services, decisions and gotchas. So when you ask "what did I pitch to Northwind and who was in the room?", there's one obvious place to look and the answer comes back with dates.

Everything lives in plain markdown files that you own. Read them, edit them, keep them in git, or point a different LLM at them tomorrow.

## How it works

Your memory is a folder called the **web**. Each thing you track gets a **thread** (one file). Each fact is a **strand** (one dated line).

```markdown
---
id: northwind
type: account
name: Northwind Logistics
aliases: [Northwind, NWL]
links: [jane-doe, northwind-rfp-2026]
---
- 2026-10-02 [insight] Regression takes 3 weeks per release; they want it under 1
- 2026-10-09 [pitch] AI-led test impact analysis. Landed well with [[jane-doe]], CFO wanted cost per release
- 2026-10-09 [commitment open due:2026-11-03] Send POC scope to [[jane-doe]]
```

A **role file** decides which threads and strand kinds exist, what's worth capturing, what must never be stored, and the questions you'll ask most. Pick one, or write your own in ten minutes.

Built-in roles:

| Role | Tracks |
|---|---|
| `qi-practice-head` | accounts, bids, people, offerings, assets |
| `account-manager` | accounts, opportunities, people, competitors |
| `software-engineer` | services, projects, people, incidents, topics |
| `project-manager` | projects, people, vendors, milestones |
| `test-automation-engineer` | frameworks, apps under test, packs, patterns, people |
| `_template` | copy this to build your own |

## Install

### Claude (Cowork, Claude Code, claude.ai)

Copy `skills/spider` into your skills folder, or zip it and upload it under Settings > Capabilities > Skills.

```bash
git clone https://github.com/[your-username]/spider.git
cp -r spider/skills/spider ~/.claude/skills/
```

Then say "set up spider". Claude asks which role fits, creates your web, and from then on proposes what to remember at the end of each task. You say yes, edit, or skip.

### VS Code (Copilot or Claude)

```bash
python spider/install_vscode.py path/to/your-repo
```

This installs the skills, slash-command prompts, Copilot instructions and a small MCP server, then creates `spider/` in your repo. See [docs/vscode.md](docs/vscode.md).

### Other LLMs

Paste `skills/spider/SKILL.md` and your role file into the tool's custom instructions. See [docs/other-llms.md](docs/other-llms.md) for ChatGPT, Copilot and local models.

## Using it

Just talk to it.

- "Spider, remember that Jane is moving to the CTO office in January."
- "Catch me up on Northwind before my 3pm."
- "What's due this week?"
- "What reusable content do I have on test data management?"
- "Spider, weekly review."

There's also a small CLI (Python 3.8+, no dependencies) that the skill uses when a shell is available, and that you can use by hand:

```bash
S=skills/spider/scripts/spider.py
python3 $S roles
python3 $S init ~/spider --role qi-practice-head --name "Your Name"
python3 $S add ~/spider northwind pitch "Test impact analysis" --type account --name "Northwind Logistics"
python3 $S add ~/spider northwind commitment "Send POC scope" --due 2026-11-03
python3 $S due ~/spider
python3 $S find ~/spider --kind pitch
python3 $S done ~/spider northwind "POC scope"
python3 $S check ~/spider
```

Try it against the sample web in `examples/qi-practice-head-web` first.

## For test automation teams

Spider can act as the team's automation knowledge base, and each new test pack builds on what came before.

- `/spider-harvest` scans an existing automation repo (Playwright, Cypress, Selenium, WebdriverIO, pytest, Robot, REST Assured, SpecFlow and more) and fills the memory with its stack, layout, reusable page objects and helpers, tags, retries, skipped tests and CI. It also builds a capability catalogue: every exported function, class, method and fixture with its doc comment, so complex helpers get found even if nobody logged them.
- Pattern threads carry `use_when` triggers (otp, mfa, two-step...). `spider.py match` and the `spider_match` tool return the patterns, gotchas and existing code that cover a scenario, so reuse doesn't depend on exact wording.
- Copilot loads `.github/instructions/spider-tests.instructions.md` automatically whenever it works on tests or helpers, with or without a slash command.
- Spider offers to remember at the end of tasks where reusable code changed or a test was fixed. A pre-commit reminder (never blocking) and a PR checkbox catch the rest.
- `/new-pack` builds a new pack from that memory. It reuses existing assets, follows the team's conventions and applies fixes for problems the team has already hit. When it's done, it records the new pack, patterns and gotchas.
- `/log-gotcha` and `/recall` make flaky-test fixes and how-tos easy to find again.

- `/spider-export` and `/spider-import` move reusable memory (framework conventions, patterns, gotchas, decisions) from one project to another as a kit, with client details scrubbed.

Try it on `examples/sample-playwright-repo`, which comes with a team memory already filled in.

## Make it yours

1. Copy `skills/spider/roles/_template.md` to `roles/<your-role>.md`.
2. List your thread types and strand kinds.
3. Write the Capture, Never store and Shortcuts sections in your own words. The more specific, the better Spider gets.
4. Check it: `python3 skills/spider/scripts/spider.py check-role skills/spider/roles/<your-role>.md`

Capture mode is set in your web's `profile.md`: `confirm` (default, one yes per task), `auto`, or `manual`.

## Privacy

Spider never stores passwords, keys, card or ID numbers, or sensitive personal details, and each role adds its own rules (client pricing, NDA content, opinions about named people). When in doubt it stores a pointer to where the file lives rather than the content.

Your web is personal. `.gitignore` excludes `spider/` so you don't push it by accident. If you version your web, use a private repo.

## Tests

```bash
python3 -m unittest discover tests
```

## Contributing

New role files are the most useful contribution. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT. Created by Abhilash Giridharan.
