// Market-activity labels: endpoint + page isolation. Runs the function against a local Netlify Blobs server (no network).
//   cd dashboard && npm ci && npx --yes tsx tests/market_flags_test.mts      exit 0 = pass
import { getStore } from "@netlify/blobs";
import { BlobsServer } from "@netlify/blobs/server";
import { mkdtempSync, readFileSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url)), DASH = join(HERE, "..");
const env = new Map<string, string>();
(globalThis as any).Netlify = { env: { get: (k: string) => env.get(k), has: (k: string) => env.has(k), toObject: () => Object.fromEntries(env) } };
const token = "local-test", port = 19000 + Math.floor(Math.random() * 1000);
const server = new BlobsServer({ directory: mkdtempSync(join(tmpdir(), "blobs-")), port, token });
await server.start();
const blobsCtx = Buffer.from(JSON.stringify({ siteID: "test-site", token, edgeURL: `http://localhost:${port}`, uncachedEdgeURL: `http://localhost:${port}` })).toString("base64");
env.set("NETLIFY_BLOBS_CONTEXT", blobsCtx); process.env.NETLIFY_BLOBS_CONTEXT = blobsCtx;

const errs: string[] = [];
const check = (ok: boolean, msg: string) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };
const { shapeForPage, FLAGS_STORE, FLAGS_KEY } = await import("../netlify/lib/market_flags.mjs");
const fn = (await import("../netlify/functions/market_flags.mts")).default;
const cfg = (await import("../netlify/functions/market_flags.mts")).config;
const call = () => fn(new Request("http://x/api/market-flags"), { user: undefined, params: {}, deploy: { context: "production" } } as any);

// endpoint config
check(cfg.path === "/api/market-flags" && cfg.method === "GET", "endpoint is GET /api/market-flags");
check(FLAGS_STORE === "market-flags" && FLAGS_STORE !== "football", "own blob store, not the football (slate) store");

const store = getStore({ name: FLAGS_STORE, consistency: "strong" });
let r = await call();
check(r.status === 404, "no blob yet -> 404 (page shows no panel)");
await store.set(FLAGS_KEY, "not json");
check((await call()).status === 503, "unreadable blob -> 503");
await store.set(FLAGS_KEY, JSON.stringify({ schema: 99, games: {} }));
check((await call()).status === 503, "unknown schema -> 503");

const flag = (label: string, extra: any = {}) => ({ label, title: label, subject: "SF to win", value_text: "$1", detail: "", threshold_text: "x", strength: "notable", ...extra });
const mk = (fetchedAgoS: number, extra: any = {}) => ({
  schema: 1, display_only: true, fetched_at: new Date(Date.now() - fetchedAgoS * 1000).toISOString(), cadence_s: 900, stale_after_s: 2250,
  games: {
    "2026_13_SF_NYG": { game_id: "2026_13_SF_NYG", frozen: false, flags: [flag("high_volume"), flag("floor"), flag("big_mover")], counts: {} },
    "2026_13_KC_LA": { game_id: "2026_13_KC_LA", frozen: true, frozen_at: "2026-12-03T20:14:00-05:00", flags: [flag("large_trade")], counts: {} },
  }, ...extra,
});
await store.set(FLAGS_KEY, JSON.stringify(mk(60)));
r = await call();
let body: any = await r.json();
check(r.status === 200 && body.display_only === true, "200 with display_only true");
check(body.games["2026_13_SF_NYG"].flags.map((f: any) => f.label).join() === "high_volume,big_mover", "unknown labels are dropped (only the 5 known labels pass)");
check(body.stale === false && body.games["2026_13_SF_NYG"].stale === false && body.age_s >= 59 && body.age_s < 120, "fresh data is not stale; age_s is computed by the server");
check(r.headers.get("cache-control") === "no-store", "never cached");
await store.set(FLAGS_KEY, JSON.stringify(mk(4000)));
body = await (await call()).json();
check(body.stale === true && body.games["2026_13_SF_NYG"].stale === true, "older than stale_after_s -> stale");
check(body.games["2026_13_KC_LA"].stale === false, "a frozen (kicked off) game is never stale");
check(shapeForPage({ ...mk(10), fetched_at: undefined })!.stale === true, "no fetched_at -> stale (fails loud)");
check(shapeForPage(null) === null && shapeForPage({ schema: 1 }) === null, "bad shapes -> null");
check(shapeForPage(mk(3000), Date.now() + 60_000 * 0)!.stale === true, "3000 s > 2250 s is stale");
check(shapeForPage({ ...mk(1000), stale_after_s: undefined })!.stale === false, "default stale window when the blob has none (2700 s)");

// isolation: nothing that builds or serves projections / slips / strikes mentions the labels
const lib = readdirSync(join(DASH, "netlify/lib")).filter(f => f !== "market_flags.mjs").map(f => join("netlify/lib", f));
const fns = readdirSync(join(DASH, "netlify/functions")).filter(f => f !== "market_flags.mts").map(f => join("netlify/functions", f));
for (const f of [...lib, ...fns, "export_slate.py", "game_bets.py", "full_dist.py"]) {
  check(!/market[-_]flags/i.test(readFileSync(join(DASH, f), "utf8")), `${f} never mentions market flags`);
}
const toml = readFileSync(join(DASH, "..", "netlify.toml"), "utf8");
check(!/market/i.test(toml), "netlify.toml unchanged by the panel");

// page: only the panel code touches S.mflags / the endpoint; model and pick code never does
const app = readFileSync(join(DASH, "web/app.js"), "utf8") + "\n" + readFileSync(join(DASH, "web/slips.js"), "utf8");   // slips live in slips.js
function body_of(name: string): string {
  const m = new RegExp(`(?:async )?function ${name}\\(`).exec(app);
  if (!m) return "";
  let i = app.indexOf("{", m.index + m[0].length - 1 + app.slice(m.index + m[0].length - 1).indexOf(")") ), depth = 0, j = i;
  for (; j < app.length; j++) { if (app[j] === "{") depth++; else if (app[j] === "}") { depth--; if (depth === 0) break; } }
  return app.slice(i, j + 1);
}
const TOUCH = /mflags|market-flags|renderMarketPanel|MF_LABELS|mfOpen|mfHow/;
for (const name of ["pAtLeast", "legP", "bestSideP", "isStrongNo", "enforceRules", "ensureGameBets", "toggleLeg", "submit", "calFor", "pickText", "renderGameBets", "renderLine", "renderSlip", "pickButton"]) {
  const b = body_of(name);
  check(b.length > 40, `found ${name}() in app.js or slips.js`);
  check(!TOUCH.test(b), `${name}() never reads the market labels`);
}
check(!/S\.(slate|games|lines|slip)\b[^;\n]*mflags|mflags[^;\n]*S\.(slate|games|lines|slip)\b/.test(app.replace(/\/\/.*$/gm, "")), "market data is never merged into slate / games / lines / slip");
check((app.match(/fetch\(\s*["'`]\/api\/market-flags/g) || []).length === 1 && body_of("loadMarketFlags").includes("/api/market-flags"), "the endpoint is fetched in exactly one place (loadMarketFlags)");
check(body_of("renderMarketPanel").includes("Display only") || app.includes("Display only · does not change our projections"), "panel says it does not change projections");

await server.stop();
if (errs.length) { console.error(`\n${errs.length} FAILED`); process.exit(1); }
console.log("\nall passed");
