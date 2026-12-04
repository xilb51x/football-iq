#!/usr/bin/env node
// blobs.mjs get|put|list <store> [key] [file]   (Netlify Blobs, site football-iq-dash, Tea Daddy)
// Default SITE_ID is Tea Daddy football-iq-dash (36d4d633-...); override with NETLIFY_SITE_ID. Not a secret.
// Token is read from /workspace/.secrets/netlify_token at run time (override path: NETLIFY_TOKEN_FILE); never printed.
// Proxy: if HTTPS_PROXY/HTTP_PROXY is set, Node's env-proxy support is switched on (NODE_USE_ENV_PROXY) by re-exec.
// Test without a token: BLOBS_MOCK_DIR=/some/dir uses a local folder instead of Netlify.
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";
const SITE_ID = process.env.NETLIFY_SITE_ID || "36d4d633-e8b6-411c-a9a6-5f492192dba4";
const TOKEN_FILE = process.env.NETLIFY_TOKEN_FILE || "/workspace/.secrets/netlify_token";
const hasProxy = ["HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"].some((k) => process.env[k]);
if (hasProxy && !process.env.NODE_USE_ENV_PROXY) {
  const r = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit", env: { ...process.env, NODE_USE_ENV_PROXY: "1" } });
  process.exit(r.status ?? 1);
}
const die = (m, c = 1) => { console.error("blobs: " + m); process.exit(c); };
const [cmd, store, key, file] = process.argv.slice(2);
if (!["get", "put", "list"].includes(cmd) || !store) die("usage: blobs.mjs get|put|list <store> [key] [file]", 2);
if (cmd !== "list" && !key) die("key required", 2);
let backend;
if (process.env.BLOBS_MOCK_DIR) {
  const d = join(process.env.BLOBS_MOCK_DIR, store); mkdirSync(d, { recursive: true });
  const f = (k) => join(d, encodeURIComponent(k));
  backend = {
    get: async (k) => (existsSync(f(k)) ? readFileSync(f(k), "utf8") : null),
    set: async (k, v) => writeFileSync(f(k), v),
    list: async (o) => ({ blobs: readdirSync(d).map((n) => decodeURIComponent(n)).filter((n) => n.startsWith(o?.prefix || "")).map((k) => ({ key: k })) }),
  };
} else {
  let token;
  try { token = readFileSync(TOKEN_FILE, "utf8").trim(); } catch { die("waiting for token: " + TOKEN_FILE + " not readable", 3); }
  if (!token) die("token file empty", 3);
  const { getStore } = await import("@netlify/blobs");
  const s = getStore({ name: store, siteID: SITE_ID, token, consistency: "strong" });
  backend = { get: (k) => s.get(k, { type: "text" }), set: (k, v) => s.set(k, v), list: (o) => s.list(o) };
}
try {
  if (cmd === "get") {
    const v = await backend.get(key);
    if (v === null || v === undefined) die("not found", 4);
    if (file) writeFileSync(file, v); else process.stdout.write(v);
  } else if (cmd === "put") {
    const body = file ? readFileSync(file, "utf8") : readFileSync(0, "utf8");
    await backend.set(key, body); console.log("ok " + store + "/" + key + " " + body.length + " bytes");
  } else {
    const r = await backend.list(key ? { prefix: key } : undefined);
    for (const b of r.blobs) console.log(b.key);
  }
} catch (e) { die("error " + (e?.name || "Error") + (e?.status ? " " + e.status : ""), 1); }
