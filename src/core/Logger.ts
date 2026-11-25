import fs from "fs";
import path from "path";

/**
 * Framework logger - "log every event by default":
 * one named logger per Page Object / API client, every navigation, action,
 * verification, fallback and API call logged, to console AND a file CI can
 * archive (logs/qe-<yyyy-mm-dd>.log).
 *
 * Level: QE_LOG_LEVEL=debug|info|warn|error (default info; console shows warn+
 * unless QE_LOG_CONSOLE=1 so `--reporter=list` output stays readable).
 * Secrets: values passed under keys that look like secrets are masked.
 */
export type LogLevel = "debug" | "info" | "warn" | "error";
const ORDER: Record<LogLevel, number> = { debug: 10, info: 20, warn: 30, error: 40 };
const SECRET_KEY = /pass(word)?|secret|token|authorization|api[-_]?key|cookie/i;

const LOG_DIR = path.join(__dirname, "..", "..", "logs");

function threshold(): LogLevel {
  const v = (process.env.QE_LOG_LEVEL ?? "info").toLowerCase();
  return (Object.keys(ORDER) as LogLevel[]).includes(v as LogLevel) ? (v as LogLevel) : "info";
}

export function maskSecrets(value: unknown, depth = 0): unknown {
  if (depth > 4 || value === null || typeof value !== "object") return value;
  if (Array.isArray(value)) return value.map((v) => maskSecrets(v, depth + 1));
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(value as Record<string, unknown>)) {
    out[k] = SECRET_KEY.test(k) ? "***" : maskSecrets(v, depth + 1);
  }
  return out;
}

export class Logger {
  private static fileReady = false;

  constructor(readonly name: string) {}

  static for(name: string): Logger {
    return new Logger(name);
  }

  debug(msg: string, data?: unknown) { this.write("debug", msg, data); }
  info(msg: string, data?: unknown) { this.write("info", msg, data); }
  warn(msg: string, data?: unknown) { this.write("warn", msg, data); }
  error(msg: string, data?: unknown) { this.write("error", msg, data); }

  private write(level: LogLevel, msg: string, data?: unknown): void {
    if (ORDER[level] < ORDER[threshold()]) return;
    const line = JSON.stringify({
      ts: new Date().toISOString(),
      level,
      logger: this.name,
      worker: process.env.TEST_WORKER_INDEX,
      msg,
      ...(data === undefined ? {} : { data: maskSecrets(data) }),
    });
    if (process.env.QE_LOG_CONSOLE === "1" || ORDER[level] >= ORDER.warn) {
      (level === "error" ? console.error : level === "warn" ? console.warn : console.log)(`[${level}] ${this.name}: ${msg}`);
    }
    try {
      if (!Logger.fileReady) {
        fs.mkdirSync(LOG_DIR, { recursive: true });
        Logger.fileReady = true;
      }
      fs.appendFileSync(path.join(LOG_DIR, `qe-${new Date().toISOString().slice(0, 10)}.log`), line + "\n");
    } catch {
      // Logging must never fail a test.
    }
  }
}
