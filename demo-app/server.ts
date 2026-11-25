import http from "http";
import { randomUUID } from "crypto";
import fs from "fs";
import path from "path";

/**
 * A tiny reference application (no dependencies) so the scaffold is runnable
 * the moment it is cloned - before anyone has access to the client's app.
 * It gives the sample UI tests, API tests, crawler, healer and agents a real
 * target. Delete demo-app/ (and set startDemoApp=false) once the client's
 * environments are configured.
 *
 *   UI : /login -> /dashboard (items list + add form), cookie session
 *   API: GET /api/health, POST /api/auth/token, GET|POST /api/items,
 *        GET|DELETE /api/items/:id  - bearer token; contract in demo-app/openapi.json
 *
 * Usage: npm run demo-app   (PORT env var, default 4310)
 */

const USER = { username: "demo.user", password: "demo-password" };
interface Item { id: string; name: string; quantity: number; createdAt: string }
const items = new Map<string, Item>();
const sessions = new Set<string>();
const tokens = new Set<string>();

function send(res: http.ServerResponse, status: number, body: unknown, headers: Record<string, string> = {}) {
  const isHtml = typeof body === "string";
  res.writeHead(status, { "content-type": isHtml ? "text/html; charset=utf-8" : "application/json", ...headers });
  res.end(isHtml ? body : body === undefined ? "" : JSON.stringify(body));
}

async function readBody(req: http.IncomingMessage): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const c of req) chunks.push(c as Buffer);
  return Buffer.concat(chunks).toString("utf-8");
}

function esc(s: string) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}

function page(title: string, body: string) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title>
<style>body{font-family:system-ui;margin:2rem;max-width:40rem}label{display:block;margin:.5rem 0}
.error-banner{color:#a00;border:1px solid #a00;padding:.5rem}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.25rem .5rem}</style>
</head><body>${body}</body></html>`;
}

function loginPage(error?: string) {
  return page("Sign in", `<main><h1>Sign in</h1>
${error ? `<div class="error-banner" role="alert" data-testid="login-error">${esc(error)}</div>` : ""}
<form method="post" action="/login">
<label for="username">Username</label><input id="username" name="username" autocomplete="username">
<label for="password">Password</label><input id="password" name="password" type="password" autocomplete="current-password">
<button id="signin" type="submit">Sign In</button></form></main>`);
}

function dashboard(notice?: string) {
  const rows = [...items.values()]
    .map((i) => `<tr data-testid="item-row"><td>${esc(i.name)}</td><td>${i.quantity}</td></tr>`)
    .join("");
  return page("Dashboard", `<nav role="navigation" data-testid="app-shell-nav"><a href="/dashboard">Dashboard</a> · <a href="/logout">Sign out</a></nav>
<main><h1>Dashboard</h1>
${notice ? `<p role="status" data-testid="notice">${esc(notice)}</p>` : ""}
<form method="post" action="/dashboard/items" aria-label="Add item">
<label for="itemName">Item name</label><input id="itemName" name="name" required>
<label for="itemQuantity">Quantity</label><input id="itemQuantity" name="quantity" type="number" min="1" value="1">
<button id="addItem" type="submit">Add item</button></form>
<h2>Items</h2><table aria-label="Items"><thead><tr><th>Name</th><th>Quantity</th></tr></thead><tbody>${rows}</tbody></table>
</main>`);
}

function cookie(req: http.IncomingMessage, name: string) {
  return (req.headers.cookie ?? "").split(/;\s*/).find((c) => c.startsWith(name + "="))?.slice(name.length + 1);
}

function validateItem(body: unknown): { ok: true; item: { name: string; quantity: number } } | { ok: false; error: string } {
  const b = body as { name?: unknown; quantity?: unknown };
  if (!b || typeof b.name !== "string" || !b.name.trim()) return { ok: false, error: "name is required" };
  if (b.name.length > 100) return { ok: false, error: "name must be at most 100 characters" };
  const q = Number(b.quantity ?? 1);
  if (!Number.isInteger(q) || q < 1) return { ok: false, error: "quantity must be a positive integer" };
  return { ok: true, item: { name: b.name.trim(), quantity: q } };
}

function addItem(data: { name: string; quantity: number }): Item {
  const item = { id: randomUUID(), ...data, createdAt: new Date().toISOString() };
  items.set(item.id, item);
  return item;
}

export function createServer(): http.Server {
  return http.createServer(async (req, res) => {
    const url = new URL(req.url ?? "/", "http://localhost");
    const p = url.pathname;
    try {
      // ---- UI ----
      if (req.method === "GET" && (p === "/" || p === "/login")) return send(res, 200, loginPage());
      if (req.method === "POST" && p === "/login") {
        const form = new URLSearchParams(await readBody(req));
        if (form.get("username") === USER.username && form.get("password") === USER.password) {
          const sid = randomUUID();
          sessions.add(sid);
          return send(res, 302, "", { location: "/dashboard", "set-cookie": `sid=${sid}; HttpOnly; Path=/; SameSite=Lax` });
        }
        return send(res, 401, loginPage("Invalid username or password"));
      }
      if (p === "/logout") return send(res, 302, "", { location: "/login", "set-cookie": "sid=; Path=/; Max-Age=0" });
      if (p.startsWith("/dashboard")) {
        if (!sessions.has(cookie(req, "sid") ?? "")) return send(res, 302, "", { location: "/login" });
        if (req.method === "GET" && p === "/dashboard") return send(res, 200, dashboard(url.searchParams.get("notice") ?? undefined));
        if (req.method === "POST" && p === "/dashboard/items") {
          const form = new URLSearchParams(await readBody(req));
          const v = validateItem({ name: form.get("name"), quantity: form.get("quantity") });
          if (!v.ok) return send(res, 400, dashboard(v.error));
          const item = addItem(v.item);
          return send(res, 302, "", { location: `/dashboard?notice=${encodeURIComponent(`Added ${item.name}`)}` });
        }
      }
      // ---- API ----
      if (p === "/openapi.json") {
        return send(res, 200, JSON.parse(fs.readFileSync(path.join(__dirname, "openapi.json"), "utf-8")));
      }
      if (req.method === "GET" && p === "/api/health") return send(res, 200, { status: "ok", version: "1.0.0" });
      if (req.method === "POST" && p === "/api/auth/token") {
        let body: { username?: string; password?: string } = {};
        try { body = JSON.parse((await readBody(req)) || "{}"); } catch { return send(res, 400, { error: "invalid JSON" }); }
        if (body.username !== USER.username || body.password !== USER.password) return send(res, 401, { error: "invalid credentials" });
        const token = randomUUID();
        tokens.add(token);
        return send(res, 200, { token, tokenType: "Bearer", expiresIn: 3600 });
      }
      if (p.startsWith("/api/items")) {
        const auth = req.headers.authorization ?? "";
        if (!auth.startsWith("Bearer ") || !tokens.has(auth.slice(7))) return send(res, 401, { error: "unauthorized" });
        const id = p.split("/")[3];
        if (!id && req.method === "GET") return send(res, 200, { items: [...items.values()] });
        if (!id && req.method === "POST") {
          let body: unknown;
          try { body = JSON.parse((await readBody(req)) || "{}"); } catch { return send(res, 400, { error: "invalid JSON" }); }
          const v = validateItem(body);
          if (!v.ok) return send(res, 400, { error: v.error });
          return send(res, 201, addItem(v.item));
        }
        if (id && req.method === "GET") return items.has(id) ? send(res, 200, items.get(id)) : send(res, 404, { error: "not found" });
        if (id && req.method === "DELETE") return items.delete(id) ? send(res, 204, undefined) : send(res, 404, { error: "not found" });
      }
      return send(res, 404, p.startsWith("/api/") ? { error: "not found" } : page("Not found", "<h1>Not found</h1>"));
    } catch (e) {
      return send(res, 500, { error: (e as Error).message });
    }
  });
}

if (require.main === module) {
  const port = Number(process.env.PORT ?? 4310);
  createServer().listen(port, "127.0.0.1", () => console.log(`[demo-app] listening on http://127.0.0.1:${port}`));
}
