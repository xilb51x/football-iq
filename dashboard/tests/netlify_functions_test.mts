// Runs the two Netlify functions against a local Netlify Blobs server (no network, no Netlify account).
//   cd dashboard && npm install && npx --yes tsx tests/netlify_functions_test.mts      exit 0 = pass
import { getStore } from "@netlify/blobs";
import { BlobsServer } from "@netlify/blobs/server";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const env = new Map<string, string>();
(globalThis as any).Netlify = { env: { get: (k: string) => env.get(k), has: (k: string) => env.has(k), toObject: () => Object.fromEntries(env) } };
const token = "local-test", port = 18000 + Math.floor(Math.random() * 1000);
const server = new BlobsServer({ directory: mkdtempSync(join(tmpdir(), "blobs-")), port, token });
await server.start();
const blobsCtx = Buffer.from(JSON.stringify({ siteID: "test-site", token, edgeURL: `http://localhost:${port}`, uncachedEdgeURL: `http://localhost:${port}` })).toString("base64");
env.set("NETLIFY_BLOBS_CONTEXT", blobsCtx); process.env.NETLIFY_BLOBS_CONTEXT = blobsCtx;

const slate = JSON.parse(readFileSync(join(HERE, "..", "web", "sample", "slate.sample.json"), "utf8"));
const slateFn = (await import("../netlify/functions/slate.mts")).default;
const slipsFn = (await import("../netlify/functions/slips.mts")).default;
const user = { id: "u-owner", email: "owner@example.test", expiresAt: new Date(Date.now() + 3.6e6) };
const ctx = (extra: any = {}) => ({ user, params: {}, deploy: { context: "production" }, ...extra });
const errs: string[] = [];
const check = (ok: boolean, msg: string) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };
const post = (body: any, c = ctx()) => slipsFn(new Request("http://x/api/slips", { method: "POST", body: typeof body === "string" ? body : JSON.stringify(body) }), c as any);

// gate (r3: SITE_PROTECTION=private never opens a write by itself)
const PASS = "test-passcode-0123456789";
const postH = (body: any, c: any, headers: Record<string, string> = {}) => slipsFn(new Request("http://x/api/slips", { method: "POST", headers, body: JSON.stringify(body) }), c);
const getAnon = () => slipsFn(new Request("http://x/api/slips/abcdefgh-1"), ctx({ user: undefined, params: { id: "abcdefgh-1" } }) as any);
check((await slateFn(new Request("http://x/data/slate.json"), ctx({ user: undefined }) as any)).status === 404, "slate: not gated (no user -> served; none loaded -> 404)");
check((await post({}, ctx({ user: undefined }))).status === 401, "slips POST: no user, no passcode -> 401");
env.set("ALLOW_ANONYMOUS", "1");
check((await post({}, ctx({ user: undefined }))).status === 401, "ALLOW_ANONYMOUS ignored outside netlify dev");
env.delete("ALLOW_ANONYMOUS");
env.set("SITE_PROTECTION", "private");
check((await post({}, ctx({ user: undefined }))).status === 401, "SITE_PROTECTION=private alone does NOT open POST");
check((await getAnon()).status === 404, "SITE_PROTECTION=private still allows the public status GET");
let rr = await post({}, ctx({ user: undefined }));
check((await rr.json()).code === "passcode_unset", "no SLIP_PASSCODE set -> 401 code passcode_unset");
env.set("SLIP_PASSCODE", "short");
check((await postH({}, ctx({ user: undefined }), { "X-Slip-Passcode": "short" })).status === 401, "SLIP_PASSCODE under 12 chars is never accepted");
env.set("SLIP_PASSCODE", PASS);
rr = await postH({}, ctx({ user: undefined }), { "X-Slip-Passcode": PASS + "x" });
check(rr.status === 401 && (await rr.json()).code === "passcode", "wrong passcode -> 401 code passcode");
check((await post({}, ctx({ user: undefined }))).status === 401, "missing passcode header -> 401");
check((await postH({}, ctx({ user: undefined }), { "X-Slip-Passcode": PASS })).status === 400, "right passcode -> passes the gate (bad body 400)");
env.delete("SITE_PROTECTION");
check((await postH({}, ctx({ user: undefined }), { "X-Slip-Passcode": PASS })).status === 400, "passcode works without SITE_PROTECTION too");
env.delete("SLIP_PASSCODE");
check((await post({})).status === 401, "Identity user with no ALLOWED_USER_IDS cannot POST");
env.set("ALLOWED_USER_IDS", "someone-else");
check((await post({})).status === 401, "ALLOWED_USER_IDS excludes other users");
env.set("ALLOWED_USER_IDS", "someone-else, u-owner");
check((await post({})).status === 400, "Identity user in ALLOWED_USER_IDS passes the gate");
check((await getAnon()).status === 401, "no Private flag and no user -> status GET 401");

// slate
check((await slateFn(new Request("http://x/data/slate.json"), ctx() as any)).status === 404, "slate: none loaded -> 404");
check((await post({})).status === 400, "bad body -> 400 before the slate is needed");
await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
const sr = await slateFn(new Request("http://x/data/slate.json"), ctx() as any);
const sj = await sr.json();
check(sr.status === 200 && sj.lines.length === slate.lines.length && sr.headers.get("cache-control") === "no-store", "slate: served from Blobs, no-store");

// slips
const l = slate.lines.find((x: any) => x.stat === "rec yds"), g = slate.games.find((x: any) => x.game_id === l.game_id);
const slip = { schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(), season: slate.season, week: slate.week,
  mode: "singles", paper: true, stake_usd: 10, legs: [{ line_id: l.line_id, game_id: l.game_id, kickoff_et: g.kickoff_et, team: l.team,
  player: l.player, stat: l.stat, side: "over", threshold: 50, model_p: 0.99,
  model: { model_version: "forged", floor: 0, prediction: 0, ceiling: 0, td_prob: null, p_floor: 0.99, p_pred: 0.99, p_ceil: 0.99, calibration_n: 9999 } }] };
let r = await post(slip);
check(r.status === 200 && (await r.json()).status === "received", "valid paper slip -> 200 received");
const row: any = await getStore({ name: "trade-slips" }).get(slip.slip_id, { type: "json" });
check(row && row.status === "received" && row.result_json === null && row.submitted_by === "u-owner", "row stored for the bot: status received, submitted_by");
check(row.slip_json.legs[0].model.model_version === g.model_version && row.slip_json.legs[0].model.floor === l.floor, "forged model numbers replaced with the slate's");
check(row.slip_json.legs[0].model_p < 0.99, `model_p recomputed server-side (${row.slip_json.legs[0].model_p})`);
r = await post(slip);
check(r.status === 200 && (await r.json()).duplicate === true, "same slip_id again -> stored row, duplicate");
r = await slipsFn(new Request(`http://x/api/slips/${slip.slip_id}`), ctx({ params: { id: slip.slip_id } }) as any);
const pj = await r.json();
check(r.status === 200 && pj.legs[0].status === "received" && !JSON.stringify(pj).includes("model_p"), "GET status: public view only");
check((await post({ ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], line_id: "nope" }] })).status === 422, "unknown line_id -> 422");
check((await post({ ...slip, slip_id: crypto.randomUUID(), week: slate.week + 1 })).status === 422, "wrong week -> 422");
check((await post({ ...slip, slip_id: crypto.randomUUID(), mode: "parlay" })).status === 400, "bad mode -> 400");
check((await post({ ...slip, slip_id: crypto.randomUUID(), legs: Array(13).fill(slip.legs[0]) })).status === 400, "13 legs -> 400");
check((await post("x".repeat(70000))).status === 413, "oversized body -> 413");
const past = JSON.parse(JSON.stringify(slate)); past.games.find((x: any) => x.game_id === l.game_id).kickoff_et = "2020-01-01T13:00:00";
await getStore({ name: "football" }).set("slate.json", JSON.stringify(past));
check((await post({ ...slip, slip_id: crypto.randomUUID() })).status === 422, "kicked-off game -> 422");
for (const [ko, label] of [[undefined, "missing"], ["", "empty"], ["not a time", "unreadable"], [12345, "non-string"]] as const) {
  const bad = JSON.parse(JSON.stringify(slate)); const bg = bad.games.find((x: any) => x.game_id === l.game_id);
  if (ko === undefined) delete bg.kickoff_et; else bg.kickoff_et = ko;
  await getStore({ name: "football" }).set("slate.json", JSON.stringify(bad));
  const rk = await post({ ...slip, slip_id: crypto.randomUUID() });
  check(rk.status === 422 && /kickoff/.test((await rk.json()).error), `${label} kickoff on the slate -> 422`);
}
r = await slipsFn(new Request("http://x/api/slips/bad id"), ctx({ params: { id: "bad id" } }) as any);
check(r.status === 400, "bad slip id -> 400");

await server.stop();
console.log(errs.length ? `FAILED ${errs.length}` : "NETLIFY FUNCTION TESTS OK");
process.exit(errs.length ? 1 : 0);
