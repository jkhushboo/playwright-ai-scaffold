#!/usr/bin/env node
// Runs one of Spider's Python scripts with whichever Python this machine has (python3, python, py -3),
// so npm scripts and the MCP configs are the same on Windows, macOS and Linux.
//   node scripts/spider/py.cjs <spider|harvest|spider_mcp|spider_hook> [args...]
//   node scripts/spider/py.cjs test        run Spider's tests (vendor/spider/tests)
const { spawnSync, spawn } = require("child_process");
const path = require("path");

const [script, ...args] = process.argv.slice(2);
if (!script) {
  console.error("usage: node scripts/spider/py.cjs <spider|harvest|spider_mcp|spider_hook> [args...]");
  process.exit(2);
}
const ROOT = path.join(__dirname, "..", "..");
const file = path.join(ROOT, ".claude", "skills", "spider", "scripts", `${script}.py`);
const candidates = process.env.SPIDER_PYTHON
  ? [[process.env.SPIDER_PYTHON]]
  : process.platform === "win32" ? [["py", "-3"], ["python"], ["python3"]] : [["python3"], ["python"]];
const python = candidates.find(([cmd, ...pre]) => spawnSync(cmd, [...pre, "--version"], { stdio: "ignore" }).status === 0);
if (!python) {
  console.error("Spider needs Python 3.8+ (python3 / python / py -3). Install it, or set SPIDER_PYTHON.");
  process.exit(2);
}
const [cmd, ...pre] = python;
// -I: isolated mode, so a stray module in the working folder can't shadow the standard library
const argv = script === "test"
  ? ["-I", "-m", "unittest", "discover", "-s", path.join(ROOT, "vendor", "spider", "tests"), ...args]
  : ["-I", file, ...args];
const child = spawn(cmd, [...pre, ...argv], { stdio: "inherit" });
child.on("exit", (code, signal) => process.exit(signal ? 1 : code ?? 1));
