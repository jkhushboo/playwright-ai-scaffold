import fs from "fs";
import path from "path";
import { ROOT } from "../config/settings";

/**
 * Test data = test-data/common.json deep-merged with test-data/<env>.json.
 * Secrets never live in these files: write "${ENV:VAR_NAME}" and the value is
 * read from the environment at load time (an unset variable is an error, not
 * an empty string, so a missing CI secret fails loudly).
 *
 * Unique values for create-flows: use uniqueName("item") rather than a fixed
 * literal, so parallel workers and re-runs don't collide.
 */
/**
 * A required secret / environment value is not set. A distinct class (and a
 * fixed "[missing-secret]" prefix the healer catalog matches) so a missing CI
 * secret is reported as an environment/setup problem, not a test bug.
 */
export class MissingSecretError extends Error {
  constructor(readonly variable: string, readonly where: string) {
    super(`[missing-secret] ${where} needs environment variable ${variable}, which is not set - add it to .env locally or to the pipeline secrets`);
    this.name = "MissingSecretError";
  }
}

type Json = string | number | boolean | null | Json[] | { [k: string]: Json };

function isObject(v: unknown): v is Record<string, Json> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

function merge(a: Json, b: Json): Json {
  if (isObject(a) && isObject(b)) {
    const out: Record<string, Json> = { ...a };
    for (const [k, v] of Object.entries(b)) out[k] = k in out ? merge(out[k], v) : v;
    return out;
  }
  return b;
}

export function resolveEnvRefs(value: Json, where = "test-data"): Json {
  if (typeof value === "string") {
    return value.replace(/\$\{ENV:([A-Za-z_][A-Za-z0-9_]*)\}/g, (_m, name: string) => {
      const v = process.env[name];
      if (v === undefined || v === "") throw new MissingSecretError(name, where);
      return v;
    });
  }
  if (Array.isArray(value)) return value.map((v, i) => resolveEnvRefs(v, `${where}[${i}]`));
  if (isObject(value)) {
    const out: Record<string, Json> = {};
    // Keys starting with "_" are comments/metadata and are kept verbatim.
    for (const [k, v] of Object.entries(value)) out[k] = k.startsWith("_") ? v : resolveEnvRefs(v, `${where}.${k}`);
    return out;
  }
  return value;
}

export function loadTestData(envName: string, dir = path.join(ROOT, "test-data")): Record<string, any> {
  const read = (f: string): Json => (fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, "utf-8")) : {});
  const merged = merge(read(path.join(dir, "common.json")), read(path.join(dir, `${envName}.json`)));
  return resolveEnvRefs(merged) as Record<string, any>;
}

let counter = 0;
export function uniqueName(prefix: string): string {
  counter += 1;
  return `${prefix}-${Date.now().toString(36)}-${process.env.TEST_WORKER_INDEX ?? 0}-${counter}`;
}
