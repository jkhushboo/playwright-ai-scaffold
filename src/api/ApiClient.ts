import { APIRequestContext, APIResponse } from "@playwright/test";
import { Logger } from "../core/Logger";

/**
 * Thin, logged wrapper over Playwright's APIRequestContext - the API-side
 * counterpart of BasePage. Every call is logged (method, path, status,
 * duration; auth headers masked) so a failing API test can be diagnosed from
 * logs/ and the HTML report without re-running.
 *
 * It deliberately does NOT throw on 4xx/5xx: a negative test needs to assert
 * a 400/401/404, so status checks belong in the test
 * (`await expect(res).toHaveStatus(201)` from src/fixtures).
 *
 * Paths are relative to the API base URL (config/environments/<env>.json
 * apiBaseUrl), so the same test runs in every environment.
 */
export interface RequestOptions {
  params?: Record<string, string | number | boolean>;
  headers?: Record<string, string>;
  data?: unknown;
  form?: Record<string, string | number | boolean>;
  timeout?: number;
}

export class ApiResult<T = unknown> {
  constructor(
    readonly method: string,
    readonly path: string,
    readonly response: APIResponse,
    readonly durationMs: number,
    private readonly bodyText: string
  ) {}

  get status(): number {
    return this.response.status();
  }

  get headers(): Record<string, string> {
    return this.response.headers();
  }

  text(): string {
    return this.bodyText;
  }

  /** Parsed JSON body. Throws a readable error (with the raw body) when the body is not JSON. */
  json<R = T>(): R {
    try {
      return JSON.parse(this.bodyText) as R;
    } catch {
      throw new Error(`${this.method} ${this.path} -> ${this.status}: body is not JSON: ${this.bodyText.slice(0, 300)}`);
    }
  }
}

export class ApiClient {
  private readonly log: Logger;

  constructor(
    private readonly request: APIRequestContext,
    private readonly defaultHeaders: Record<string, string> = {},
    name = "ApiClient"
  ) {
    this.log = Logger.for(name);
  }

  /** A client with extra default headers (e.g. a different token for a permissions test). */
  withHeaders(headers: Record<string, string>): ApiClient {
    return new ApiClient(this.request, { ...this.defaultHeaders, ...headers }, this.log.name);
  }

  /** A client with no auth header - for 401 tests. */
  anonymous(): ApiClient {
    const h = { ...this.defaultHeaders };
    delete h.Authorization;
    delete h.authorization;
    return new ApiClient(this.request, h, this.log.name);
  }

  get<T = unknown>(path: string, opts?: RequestOptions) { return this.send<T>("GET", path, opts); }
  post<T = unknown>(path: string, opts?: RequestOptions) { return this.send<T>("POST", path, opts); }
  put<T = unknown>(path: string, opts?: RequestOptions) { return this.send<T>("PUT", path, opts); }
  patch<T = unknown>(path: string, opts?: RequestOptions) { return this.send<T>("PATCH", path, opts); }
  delete<T = unknown>(path: string, opts?: RequestOptions) { return this.send<T>("DELETE", path, opts); }

  private async send<T>(method: string, path: string, opts: RequestOptions = {}): Promise<ApiResult<T>> {
    if (/^https?:\/\//i.test(path)) {
      throw new Error(`ApiClient: pass a path relative to apiBaseUrl, not an absolute URL (${path}) - keeps tests environment-independent.`);
    }
    const started = Date.now();
    const response = await this.request.fetch(path, {
      method,
      params: opts.params,
      headers: { ...this.defaultHeaders, ...opts.headers },
      data: opts.data,
      form: opts.form,
      timeout: opts.timeout,
      failOnStatusCode: false,
    });
    const body = await response.text();
    const durationMs = Date.now() - started;
    const level = response.status() >= 500 ? "warn" : "info";
    this.log[level](`${method} ${path} -> ${response.status()} (${durationMs} ms)`, {
      params: opts.params,
      headers: opts.headers,
      request: opts.data,
    });
    return new ApiResult<T>(method, path, response, durationMs, body);
  }
}
