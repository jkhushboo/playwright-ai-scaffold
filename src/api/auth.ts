import { APIRequestContext } from "@playwright/test";
import { Settings } from "../config/settings";
import { Logger } from "../core/Logger";

/**
 * Resolves the headers every API request carries, per config/project.json
 * api.auth.strategy:
 *
 *   bearer-token  API_TOKEN (or api.auth.tokenEnv) if set; otherwise POST
 *                 credentials to api.auth.tokenEndpoint once per worker
 *   api-key       header api.auth.headerName (default x-api-key) = the token env var
 *   basic         Authorization: Basic base64(APP_USERNAME:APP_PASSWORD)
 *   none          no auth header
 *
 * Swap the tokenEndpoint branch for the client's real flow (OAuth client
 * credentials, SSO token service...) - call sites only ever see headers.
 */
const log = Logger.for("ApiAuth");

export async function resolveAuthHeaders(request: APIRequestContext, settings: Settings): Promise<Record<string, string>> {
  const auth = settings.project.api.auth;
  switch (auth.strategy) {
    case "none":
      return {};
    case "api-key": {
      if (!settings.apiToken) throw new Error(`[api-auth] strategy "api-key" needs ${auth.tokenEnv ?? "API_TOKEN"} set`);
      return { [auth.headerName ?? "x-api-key"]: settings.apiToken };
    }
    case "basic": {
      if (!settings.credentials) throw new Error("[api-auth] strategy \"basic\" needs APP_USERNAME / APP_PASSWORD");
      const b64 = Buffer.from(`${settings.credentials.username}:${settings.credentials.password}`).toString("base64");
      return { Authorization: `Basic ${b64}` };
    }
    case "bearer-token": {
      if (settings.apiToken) return { Authorization: `Bearer ${settings.apiToken}` };
      if (!auth.tokenEndpoint || !settings.credentials) {
        throw new Error(
          `[api-auth] strategy "bearer-token" needs ${auth.tokenEnv ?? "API_TOKEN"} set, or api.auth.tokenEndpoint plus APP_USERNAME / APP_PASSWORD`
        );
      }
      const res = await request.post(auth.tokenEndpoint, { data: settings.credentials, failOnStatusCode: false });
      if (!res.ok()) throw new Error(`[api-auth] token endpoint ${auth.tokenEndpoint} returned ${res.status()} - check credentials for ${settings.envName}`);
      const body = (await res.json()) as { token?: string; access_token?: string };
      const token = body.token ?? body.access_token;
      if (!token) throw new Error(`[api-auth] token endpoint response had no "token" / "access_token" field`);
      log.info(`obtained bearer token from ${auth.tokenEndpoint}`);
      return { Authorization: `Bearer ${token}` };
    }
    default:
      throw new Error(`[api-auth] unsupported strategy ${(auth as { strategy: string }).strategy}`);
  }
}
