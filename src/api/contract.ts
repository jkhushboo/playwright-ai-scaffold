import fs from "fs";
import path from "path";
import Ajv, { ValidateFunction } from "ajv";
import addFormats from "ajv-formats";
import { ROOT } from "../config/settings";

/**
 * Contract checks against the project's OpenAPI document (config/project.json
 * api.openApiSpec). Two ways in:
 *
 *   validateResponse("createItem", 201, body)  - the schema the spec declares for
 *                                                that operation + status
 *   validateSchema("Item", body)               - a named component schema
 *
 * Standalone JSON Schemas (for APIs without an OpenAPI doc) can be dropped in
 * src/api/schemas/<Name>.schema.json and are addressable by <Name>.
 *
 * OpenAPI 3.0 keywords JSON Schema doesn't know (nullable, example, ...) are
 * tolerated (strict: false). Results are cached per operation/status.
 */
export interface ContractResult {
  valid: boolean;
  errors: string[];
}

interface Operation {
  operationId: string;
  method: string;
  path: string;
  pointer: string;
  responses: Record<string, unknown>;
}

const HTTP_METHODS = ["get", "post", "put", "patch", "delete", "head", "options"];

function escapePointer(s: string) {
  return s.replace(/~/g, "~0").replace(/\//g, "~1");
}

export class ContractValidator {
  private readonly ajv: Ajv;
  private readonly spec: Record<string, any>;
  private readonly ops = new Map<string, Operation>();
  private readonly cache = new Map<string, ValidateFunction | null>();

  constructor(specPath: string, schemaDir?: string) {
    const abs = path.isAbsolute(specPath) ? specPath : path.join(ROOT, specPath);
    if (!fs.existsSync(abs)) throw new Error(`[contract] OpenAPI spec not found: ${specPath} (config/project.json api.openApiSpec)`);
    this.spec = JSON.parse(fs.readFileSync(abs, "utf-8"));
    this.ajv = new Ajv({ strict: false, allErrors: true });
    addFormats(this.ajv);
    this.ajv.addSchema({ ...this.spec, $id: "openapi" });

    for (const [p, item] of Object.entries<Record<string, any>>(this.spec.paths ?? {})) {
      for (const method of HTTP_METHODS) {
        const op = item[method];
        if (!op?.operationId) continue;
        this.ops.set(op.operationId, {
          operationId: op.operationId,
          method: method.toUpperCase(),
          path: p,
          pointer: `/paths/${escapePointer(p)}/${method}`,
          responses: op.responses ?? {},
        });
      }
    }

    const dir = schemaDir ? (path.isAbsolute(schemaDir) ? schemaDir : path.join(ROOT, schemaDir)) : undefined;
    if (dir && fs.existsSync(dir)) {
      for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".schema.json"))) {
        const schema = JSON.parse(fs.readFileSync(path.join(dir, f), "utf-8"));
        this.ajv.addSchema({ ...schema, $id: `file:${f.replace(/\.schema\.json$/, "")}` });
      }
    }
  }

  operations(): Operation[] {
    return [...this.ops.values()];
  }

  operation(operationId: string): Operation {
    const op = this.ops.get(operationId);
    if (!op) throw new Error(`[contract] Unknown operationId "${operationId}". Known: ${[...this.ops.keys()].join(", ")}`);
    return op;
  }

  validateResponse(operationId: string, status: number, body: unknown): ContractResult {
    const op = this.operation(operationId);
    const key = `${operationId}:${status}`;
    if (!this.cache.has(key)) {
      const statusKey = op.responses[String(status)] ? String(status) : op.responses[`${String(status)[0]}XX`] ? `${String(status)[0]}XX` : op.responses.default ? "default" : undefined;
      if (!statusKey) {
        return { valid: false, errors: [`status ${status} is not documented for ${operationId} (documented: ${Object.keys(op.responses).join(", ")})`] };
      }
      const response = op.responses[statusKey] as { content?: Record<string, { schema?: unknown }> };
      const media = response.content && Object.keys(response.content).find((m) => m.includes("json"));
      this.cache.set(
        key,
        media && response.content![media].schema
          ? this.ajv.compile({ $ref: `openapi#${op.pointer}/responses/${escapePointer(statusKey)}/content/${escapePointer(media)}/schema` })
          : null
      );
    }
    const fn = this.cache.get(key);
    if (!fn) return { valid: true, errors: [] }; // documented status without a JSON body (e.g. 204)
    return this.run(fn, body);
  }

  validateSchema(name: string, body: unknown): ContractResult {
    const key = `schema:${name}`;
    if (!this.cache.has(key)) {
      const ref = this.ajv.getSchema(`file:${name}`)
        ? `file:${name}`
        : this.spec.components?.schemas?.[name]
          ? `openapi#/components/schemas/${escapePointer(name)}`
          : undefined;
      if (!ref) throw new Error(`[contract] No schema named "${name}" in the OpenAPI components or src/api/schemas/`);
      this.cache.set(key, this.ajv.compile({ $ref: ref }));
    }
    return this.run(this.cache.get(key)!, body);
  }

  private run(fn: ValidateFunction, body: unknown): ContractResult {
    const valid = fn(body) as boolean;
    return {
      valid,
      errors: valid ? [] : (fn.errors ?? []).map((e) => `${e.instancePath || "(root)"} ${e.message}${e.params ? " " + JSON.stringify(e.params) : ""}`),
    };
  }
}
