#!/usr/bin/env python3
"""
check_skill.py - Automated checks for a GitHub Copilot Agent Skill.

skill-check: ignore-patterns

Usage:
    python3 check_skill.py <skill-folder> [--json]

Runs the automated checks in references/rubric.md and prints one result per
check (pass / warn / fail). With --json, prints machine-readable output.
Exit code: 0 = no failures, 1 = at least one failure, 2 = bad usage.
Standard library only. Read-only: never modifies the skill.
A file whose first 20 lines contain "skill-check: ignore-patterns" is excluded
from pattern scans X3 and C1-C3 (for files that document the patterns).
Files under references/ are excluded from C2/C3 (documentation, not instructions).
"""
import json
import os
import re
import sys

KNOWN_DIRS = {"scripts", "references", "templates", "assets"}
KNOWN_KEYS = {"name", "description", "license", "allowed-tools", "metadata"}
SKILL_ROOTS = (".github/skills", ".claude/skills", ".copilot/skills")
SECTIONS = {
    "B1": ("When to use", r"when to use"),
    "B2": ("Prerequisites", r"prerequisite|requirements|before you start"),
    "B3": ("Steps", r"steps|procedure|workflow|instructions"),
    "B4": ("Validation", r"validat|verif|checklist|testing"),
    "B5": ("Examples", r"example"),
    "B6": ("Conventions / rules", r"convention|rules|guidelines|constraints|standards"),
}
VAGUE = [r"best practices", r"as appropriate", r"\betc\.?", r"if needed", r"as necessary", r"and so on"]
SECRET = [
    r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"AKIA[0-9A-Z]{16}",
    r"sk-[A-Za-z0-9]{20,}", r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?i)(password|passwd|secret|api[_-]?key|token)\s*[:=]\s*['\"][^'\"\s]{6,}['\"]",
]
DESTRUCTIVE = [r"rm\s+-rf", r"git\s+push\s+.*--force", r"git\s+push\s+-f\b", r"(?i)drop\s+(table|database)",
               r"git\s+reset\s+--hard", r"(?i)truncate\s+table"]
CONFIRM = r"(?i)confirm|approval|ask the user|explicit permission"
SKIP_CHECKS = [r"--no-verify", r"(?i)skip (the )?(tests|lint|linting|security)", r"(?i)disable (tests|lint|security)"]
IGNORE_MARK = "skill-check: ignore-patterns"


def ignored(src):
    return IGNORE_MARK in "\n".join(src.splitlines()[:20])


INTERACTIVE = [r"read\s+-p", r"\binput\(", r"Read-Host"]


def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return None, text
    fm, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if kv:
            key = kv.group(1)
            fm[key] = kv.group(2).strip().strip("'\"")
        elif key and line.startswith((" ", "\t")):
            fm[key] = (fm[key] + " " + line.strip()).strip()
    for k, v in fm.items():
        if v in (">", "|", ">-", "|-"):
            fm[k] = ""
    return fm, text[m.end():]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    folder = os.path.abspath(args[0])
    if os.path.basename(folder) == "SKILL.md":
        folder = os.path.dirname(folder)
    results = []

    def add(cid, section, ok, detail, warn=False):
        status = "pass" if ok else ("warn" if warn else "fail")
        results.append({"id": cid, "section": section, "status": status, "detail": detail})

    skill_md = os.path.join(folder, "SKILL.md")
    if not os.path.isfile(skill_md):
        add("S1", "Structure & naming", False, f"SKILL.md not found in {folder}")
        return finish(folder, results, as_json)
    add("S1", "Structure & naming", True, "SKILL.md exists")

    text = open(skill_md, encoding="utf-8", errors="replace").read()
    lines = text.splitlines()
    norm = folder.replace("\\", "/")
    add("S2", "Structure & naming", any(r in norm for r in SKILL_ROOTS),
        "Located under a recognised skills root" if any(r in norm for r in SKILL_ROOTS)
        else "Not under .github/skills, .claude/skills or ~/.copilot/skills", warn=True)

    subdirs = [d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d)) and not d.startswith(".")]
    unknown = [d for d in subdirs if d not in KNOWN_DIRS]
    add("S3", "Structure & naming", not unknown, "Subfolders OK" if not unknown else f"Unknown subfolders: {unknown}")

    orphans, all_files = [], []
    for d in subdirs:
        for root, _, files in os.walk(os.path.join(folder, d)):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), folder).replace("\\", "/")
                all_files.append(rel)
                if rel not in text and f not in text:
                    orphans.append(rel)
    add("S4", "Structure & naming", not orphans,
        "All supporting files are referenced" if not orphans else f"Not referenced from SKILL.md: {orphans}")

    fm, body = parse_frontmatter(text)
    add("F1", "Frontmatter", fm is not None, "Frontmatter found" if fm is not None
        else "No YAML frontmatter (--- block) at top of file")
    fm = fm or {}
    name, desc = fm.get("name", ""), fm.get("description", "")
    add("F2", "Frontmatter", bool(name), f"name = '{name}'" if name else "name missing")
    ok = bool(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)) and len(name) <= 64
    add("F3", "Frontmatter", ok, "name format OK" if ok else f"'{name}' must be lowercase-hyphenated and ≤64 characters")
    base = os.path.basename(folder)
    add("F4", "Frontmatter", name == base, "name matches folder" if name == base
        else f"name '{name}' does not match folder '{base}'")
    add("F5", "Frontmatter", bool(desc), "description present" if desc else "description missing")
    extra = sorted(set(fm) - KNOWN_KEYS)
    add("F6", "Frontmatter", not extra, "No unknown keys" if not extra else f"Unknown keys: {extra}", warn=True)

    add("D1", "Description quality", 50 <= len(desc) <= 1024, f"description length {len(desc)} (needs 50-1024)")
    has_when = bool(re.search(r"(?i)\b(use (this )?when|when (the )?user|use for|trigger)", desc))
    add("D2", "Description quality", has_when, "Has a 'when to use' clause" if has_when
        else "Description does not say WHEN to use it (add 'Use when ...')")

    headings = [h.lower() for h in re.findall(r"^#{1,4}\s+(.+)$", body, re.M)]
    for cid, (label, pat) in SECTIONS.items():
        found = any(re.search(pat, h) for h in headings)
        add(cid, "Body sections", found, f"'{label}' section present" if found else f"Missing '{label}' section")

    add("Q1", "Instruction quality", len(lines) <= 500, f"{len(lines)} lines (limit 500)")
    numbered = bool(re.search(r"^\s*1\.\s+\S", body, re.M))
    add("Q2", "Instruction quality", numbered, "Numbered steps found" if numbered else "No numbered list of steps")
    vague_hits = sorted({m.group(0) for p in VAGUE for m in re.finditer(p, body, re.I)})
    add("Q3", "Instruction quality", not vague_hits, "No vague filler" if not vague_hits
        else f"Vague phrases: {vague_hits}", warn=True)

    scripts = [f for f in all_files if f.startswith("scripts/")]
    no_header, not_exec, interactive = [], [], []
    for s in scripts:
        p = os.path.join(folder, s)
        try:
            src = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        head = "\n".join(src.splitlines()[:15])
        if not re.search(r'(#|//|"""|<#|REM)\s*\S', head):
            no_header.append(s)
        if s.endswith(".sh") and not os.access(p, os.X_OK) and f"bash {s}" not in text and f"sh {s}" not in text:
            not_exec.append(s)
        if not ignored(src) and any(re.search(pat, src) for pat in INTERACTIVE):
            interactive.append(s)
    if scripts:
        add("X1", "Scripts", not no_header, "All scripts have header comments" if not no_header else f"No header/usage comment: {no_header}")
        add("X2", "Scripts", not not_exec, "Shell scripts runnable" if not not_exec else f"Not executable: {not_exec}", warn=True)
        add("X3", "Scripts", not interactive, "No interactive prompts" if not interactive else f"Interactive prompts in: {interactive}")
    else:
        add("X0", "Scripts", True, "No scripts/ folder (judge manually whether automation is needed)")

    docs = {}
    for f in all_files:
        fp = os.path.join(folder, f)
        if os.path.getsize(fp) < 1_000_000:
            src = open(fp, encoding="utf-8", errors="replace").read()
            if not ignored(src):
                docs[f] = src
    corpus = text + "\n" + "\n".join(docs.values())
    secret_hits = [p for p in SECRET if re.search(p, corpus)]
    add("C1", "Security & safety", not secret_hits, "No secret-like strings" if not secret_hits
        else f"Possible secrets matched {len(secret_hits)} pattern(s) - review immediately")
    corpus = text + "\n" + "\n".join(v for k, v in docs.items() if not k.startswith("references/"))
    destr = sorted({m.group(0) for p in DESTRUCTIVE for m in re.finditer(p, corpus)})
    ok = not destr or re.search(CONFIRM, text)
    add("C2", "Security & safety", bool(ok), "No unguarded destructive commands" if ok
        else f"Destructive commands {destr} without a confirmation instruction")
    skips = sorted({m.group(0) for p in SKIP_CHECKS for m in re.finditer(p, corpus)})
    add("C3", "Security & safety", not skips, "Does not bypass checks" if not skips else f"Bypasses checks: {skips}")

    return finish(folder, results, as_json)


def finish(folder, results, as_json):
    fails = sum(r["status"] == "fail" for r in results)
    warns = sum(r["status"] == "warn" for r in results)
    if as_json:
        print(json.dumps({"skill": folder, "failures": fails, "warnings": warns, "checks": results}, indent=2))
    else:
        icon = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
        section = None
        for r in results:
            if r["section"] != section:
                section = r["section"]
                print(f"\n== {section} ==")
            print(f"  [{icon[r['status']]}] {r['id']}: {r['detail']}")
        print(f"\n{fails} failure(s), {warns} warning(s)")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
