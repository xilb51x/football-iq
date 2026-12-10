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
check((await post({ ...slip, slip_id: crypto.randomUUID(), legs: Array(13).fill(slip.legs[0]) })).status === 422, "13 copies of one line_id -> 422 duplicate (no max-legs cap)");
const manyLines = slate.lines.filter((x: any) => x.stat !== "anytime TD").slice(0, 13);
const manyLegs = manyLines.map((x: any) => {
  const gg = slate.games.find((z: any) => z.game_id === x.game_id);
  const thr = Number.isInteger(x.prediction) && x.prediction >= 1 ? x.prediction : (x.stat === "INT" || x.stat === "pass TD" ? 1 : 10);
  return { line_id: x.line_id, game_id: x.game_id, kickoff_et: gg.kickoff_et, team: x.team,
    player: x.player, stat: x.stat, side: "over", threshold: thr, model_p: 0.5,
    model: { model_version: "forged", floor: 0, prediction: 0, ceiling: 0, td_prob: null, p_floor: 0.99, p_pred: 0.99, p_ceil: 0.99, calibration_n: 9999 } };
});
check(manyLegs.length === 13, "sample slate has 13 non-TD lines for the no-cap test");
check((await post({ ...slip, slip_id: crypto.randomUUID(), legs: manyLegs })).status === 200, "13 unique legs accepted (no max-legs cap)");
check((await post("x".repeat(70000))).status === 413, "oversized body -> 413");
const past = JSON.parse(JSON.stringify(slate)); past.games.find((x: any) => x.game_id === l.game_id).kickoff_et = "2020-01-01T13:00:00";
await getStore({ name: "football" }).set("slate.json", JSON.stringify(past));
// t172/t173: a game in progress takes legs (singles and combos); a finished game does not. ESPN is stubbed (no network).
const realFetch = globalThis.fetch;
let espnState: any = null, espnCalls = 0;
globalThis.fetch = (async (u: any, o: any) => {
  if (String(u).startsWith("https://site.api.espn.com/")) {
    espnCalls++;
    if (!espnState) throw new Error("scoreboard down");
    return new Response(JSON.stringify({ events: [{ competitions: [{ competitors: [
      { homeAway: "away", team: { abbreviation: g.away } }, { homeAway: "home", team: { abbreviation: g.home } }],
      status: { type: espnState } }] }] }));
  }
  return realFetch(u, o);
}) as any;
check((await post({ ...slip, slip_id: crypto.randomUUID() })).status === 422 && espnCalls === 1, "game over (kickoff 2020, scoreboard down -> kickoff + 4.5 h) -> 422");
const etWall = (ms: number) => new Date(ms).toLocaleString("sv-SE", { timeZone: "America/New_York" }).replace(" ", "T");
const liveSlate = JSON.parse(JSON.stringify(slate)); liveSlate.games.find((x: any) => x.game_id === l.game_id).kickoff_et = etWall(Date.now() - 3600e3);
await getStore({ name: "football" }).set("slate.json", JSON.stringify(liveSlate));
espnState = { state: "in", completed: false, shortDetail: "Q2" };
r = await post({ ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], threshold: 51 }] });
check(r.status === 200, `single on a game in progress -> 200 (${r.status})`);
const l2 = slate.lines.find((x: any) => x.game_id === l.game_id && x.player !== l.player && x.stat !== "anytime TD");
const combo = { ...slip, slip_id: crypto.randomUUID(), mode: "combo", legs: [slip.legs[0], { ...slip.legs[0], line_id: l2.line_id, player: l2.player, team: l2.team, stat: l2.stat }] };
r = await post(combo);
check(r.status === 200, `same-game combo on a game in progress -> 200 (${r.status})`);
espnState = { state: "post", completed: true, shortDetail: "Final" };
r = await post({ ...slip, slip_id: crypto.randomUUID() });
check(r.status === 422 && /is over/.test((await r.json()).error), "scoreboard says final (kicked off 1 h ago) -> 422 is over");
espnState = null;
r = await post({ ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], threshold: 52 }] });
check(r.status === 200, "scoreboard down, kicked off 1 h ago -> fallback says not over -> 200");
const lateSlate = JSON.parse(JSON.stringify(slate)); lateSlate.games.find((x: any) => x.game_id === l.game_id).kickoff_et = etWall(Date.now() - 5 * 3600e3);
await getStore({ name: "football" }).set("slate.json", JSON.stringify(lateSlate));
espnState = { state: "in", completed: false, shortDetail: "OT" };
check((await post({ ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], threshold: 53 }] })).status === 200, "5 h after kickoff but scoreboard says in progress (OT) -> 200");
// CTO r2: duplicate content (other slip_id, same legs + sides + mode) within 5 min -> 409; same slip_id retry -> stored row
const dupBase = { ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], threshold: 54 }] };
check((await post(dupBase)).status === 200, "dedupe: first slip -> 200");
const sameId = await post(dupBase); const sameIdJ = await sameId.json();
check(sameId.status === 200 && sameIdJ.duplicate === true, "dedupe: retry with the SAME slip_id -> 200 duplicate (idempotent, not 409)");
let dr = await post({ ...dupBase, slip_id: crypto.randomUUID() }); const drj = await dr.json();
check(dr.status === 409 && drj.code === "duplicate" && drj.duplicate_of === dupBase.slip_id, "dedupe: same content, new slip_id within 5 min -> 409");
check((await post({ ...dupBase, slip_id: crypto.randomUUID(), legs: [{ ...dupBase.legs[0], side: "under" }] })).status === 200, "dedupe: other side -> 200");
const dk = (await import("node:crypto")).createHash("sha256").update((await import("../netlify/lib/slips.mjs")).slipSignature(dupBase)).digest("hex");
const ds = getStore({ name: "slip-dedupe" });
await ds.setJSON(dk, { slip_id: dupBase.slip_id, at: Date.now() - 301e3 });
check((await post({ ...dupBase, slip_id: crypto.randomUUID() })).status === 200, "dedupe: same content after 5 min -> 200");
const rejBase = { ...slip, slip_id: crypto.randomUUID(), legs: [{ ...slip.legs[0], threshold: 55 }] };
check((await post(rejBase)).status === 200, "dedupe: slip A sent");
const sa: any = await getStore({ name: "trade-slips" }).get(rejBase.slip_id, { type: "json" });
await getStore({ name: "trade-slips" }).setJSON(rejBase.slip_id, { ...sa, status: "rejected" });
check((await post({ ...rejBase, slip_id: crypto.randomUUID() })).status === 200, "dedupe: resend of a slip the bot rejected -> 200");
check(!(await getStore({ name: "trade-slips" }).list()).blobs.some((b: any) => b.key.length === 64), "dedupe keys never land in the bot's trade-slips store");
globalThis.fetch = realFetch;
for (const [ko, label] of [[undefined, "missing"], ["", "empty"], ["not a time", "unreadable"], [12345, "non-string"]] as const) {
  const bad = JSON.parse(JSON.stringify(slate)); const bg = bad.games.find((x: any) => x.game_id === l.game_id);
  if (ko === undefined) delete bg.kickoff_et; else bg.kickoff_et = ko;
  await getStore({ name: "football" }).set("slate.json", JSON.stringify(bad));
  const rk = await post({ ...slip, slip_id: crypto.randomUUID() });
  check(rk.status === 422 && /kickoff/.test((await rk.json()).error), `${label} kickoff on the slate -> 422`);
}
r = await slipsFn(new Request("http://x/api/slips/bad id"), ctx({ params: { id: "bad id" } }) as any);
check(r.status === 400, "bad slip id -> 400");

// GET /api/slips list (t179u): passcode required, even when SITE_PROTECTION=private. Newest first, public view only.
const listGet = (headers: Record<string, string> = {}, qs = "") =>
  slipsFn(new Request("http://x/api/slips" + qs, { headers }), ctx({ user: undefined, params: {} }) as any);
env.set("SITE_PROTECTION", "private");
env.delete("SLIP_PASSCODE");
env.delete("ALLOWED_USER_IDS");
check((await listGet()).status === 401, "list: SITE_PROTECTION=private, no SLIP_PASSCODE -> 401");
env.set("SLIP_PASSCODE", PASS);
check((await listGet()).status === 401, "list: missing X-Slip-Passcode header -> 401");
const badList = await listGet({ "X-Slip-Passcode": "wrong-passcode-xx" });
check(badList.status === 401 && (await badList.json()).code === "passcode", "list: wrong passcode -> 401");
check((await slipsFn(new Request("http://x/api/slips"), ctx({ params: {} }) as any)).status === 401,
  "list: Identity user without the passcode header -> 401");
const { parseListLimit, publicSlipList } = await import("../netlify/lib/slips.mjs");
check(parseListLimit(null) === 50 && parseListLimit("50") === 50 && parseListLimit("100") === 100 && parseListLimit("999") === 100, "parseListLimit default and cap");
check(parseListLimit("0") === null && parseListLimit("-1") === null && parseListLimit("1.5") === null && parseListLimit("nope") === null, "parseListLimit rejects junk");
const storeList = getStore({ name: "trade-slips" });
const mkRow = (id: string, at: string, status: string, extra: any = {}) => ({
  slip_id: id, created_at: at, paper: true, mode: extra.mode || "combo", stake_usd: extra.stake ?? 10, status,
  slip_json: { legs: [{ line_id: "L1", player: "Pat Test", stat: "rec yds", side: "over", threshold: 50, model_p: 0.77, model: { floor: 1 } }] },
  result_json: extra.result ?? null, submitted_by: "passcode"
});
const rowNew = mkRow("slip-new", "2099-01-03T00:00:00.000Z", "settled", { stake: 5, result: { message: "settled: P&L $1.20", paper_cost_usd: 3.8, paper_payout_usd: 5, pnl_usd: 1.2, settled_at: "2099-01-04T00:00:00.000Z", legs: [{ line_id: "L1", status: "settled", reason: null }] } });
const rowMid = mkRow("slip-mid", "2099-01-02T00:00:00.000Z", "placed", { result: { message: "placed at an estimated price", legs: [{ line_id: "L1", status: "placed", reason: null }] } });
const rowOld = mkRow("slip-old", "2099-01-01T00:00:00.000Z", "rejected", { result: { message: "rejected: stake too small", legs: [{ line_id: "L1", status: "rejected", reason: "stake too small" }] } });
await storeList.setJSON("slip-old", rowOld);
await storeList.setJSON("slip-mid", rowMid);
await storeList.setJSON("slip-new", rowNew);
const helperOrder = publicSlipList([rowOld, rowNew, rowMid], 2);
check(helperOrder.length === 2 && helperOrder[0].slip_id === "slip-new" && helperOrder[1].slip_id === "slip-mid", "publicSlipList: newest first, honors limit");
let lr = await listGet({ "X-Slip-Passcode": PASS }, "?limit=2");
let lj = await lr.json();
check(lr.status === 200 && Array.isArray(lj.slips) && lj.slips.length === 2, "list: right passcode + limit=2 -> 200, two slips");
check(lj.slips[0].slip_id === "slip-new" && lj.slips[1].slip_id === "slip-mid", "list: newest first");
check(lj.slips[0].created_at === rowNew.created_at && lj.slips[0].mode === "combo" && lj.slips[0].stake_usd === 5, "list: created time, mode, stake");
check(lj.slips[0].legs[0].player === "Pat Test" && lj.slips[0].legs[0].stat === "rec yds" && lj.slips[0].legs[0].side === "over" && lj.slips[0].legs[0].threshold === 50, "list: public leg fields");
check(lj.slips[0].legs[0].status === "settled" && lj.slips[0].message === "settled: P&L $1.20", "list: status and message");
check(lj.slips[0].pnl_usd === 1.2 && lj.slips[0].paper_cost_usd === 3.8 && lj.slips[0].paper_payout_usd === 5, "list: cost/P&L only when already on the public view");
check(!("pnl_usd" in lj.slips[1]) && !("paper_cost_usd" in lj.slips[1]) && !("paper_payout_usd" in lj.slips[1]), "list: no cost/P&L when the bot has not written them");
const blob = JSON.stringify(lj);
check(!blob.includes("model_p") && !blob.includes("ticker") && !/KXNFL/i.test(blob), "list: no model numbers or tickers");
check((await listGet({ "X-Slip-Passcode": PASS }, "?limit=nope")).status === 400, "list: bad limit -> 400");
check((await slipsFn(new Request("http://x/api/slips/slip-new"), ctx({ user: undefined, params: { id: "slip-new" } }) as any)).status === 200,
  "GET by id: SITE_PROTECTION=private still allows public status");

// Game bets (t187u): model-only game winner / spread / total, accepted when they match the slate.
const gbGame = (slate.games || []).find((g: any) => (g.bets || []).length);
const gb = gbGame && (gbGame.bets || []).find((b: any) => b.stat === "game winner");
check(!!gb, "sample slate includes a game-winner bet");
if (gb) {
  env.set("SLIP_PASSCODE", PASS);
  const gleg = { line_id: gb.line_id, game_id: gb.game_id, kickoff_et: gbGame.kickoff_et, team: gb.team, player: gb.player,
    stat: gb.stat, side: gb.side, threshold: gb.threshold, model_p: gb.model_p || 0.5,
    model: { model_version: "forged", floor: null, prediction: null, ceiling: null, td_prob: null, p_floor: 0.5, p_pred: 0.5, p_ceil: 0.15, calibration_n: 0 } };
  await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
  const postPass = (body: any) => postH(body, ctx({ user: undefined }), { "X-Slip-Passcode": PASS });
  let gr = await postPass({ schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
    season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 10, legs: [gleg] });
  check(gr.status === 200, `game winner slip -> 200 (${gr.status})`);
  const tot = (gbGame.bets || []).find((b: any) => b.stat === "total pts" && b.side === "over");
  if (tot) {
    const tleg = { ...gleg, line_id: tot.line_id, team: tot.team, player: tot.player, stat: tot.stat, side: tot.side, threshold: tot.threshold, model_p: tot.model_p || 0.5 };
    gr = await postPass({ schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
      season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 10, legs: [tleg] });
    check(gr.status === 200, `total-points over slip -> 200 (${gr.status})`);
    gr = await postPass({ schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
      season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 10,
      legs: [{ ...tleg, line_id: crypto.randomUUID().slice(0, 8) + "-x" }] });
    check(gr.status === 422, "unknown game-bet line_id -> 422");
    // CTO review: game legs take team/player from the slate, or reject a mismatch; never trust client model_p.
    const mismatch = { ...gleg, team: "XX", player: "XX" };
    gr = await postPass({ schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
      season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 10, legs: [mismatch] });
    check(gr.status === 422, `game-leg team/player mismatch -> 422 (${gr.status})`);
    const saved = gb.model_p;
    gb.model_p = "not-a-number";
    await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
    gr = await postPass({ schema_version: 1, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
      season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 10,
      legs: [{ ...gleg, model_p: 0.99 }] });
    check(gr.status === 422, `non-numeric slate model_p is rejected, not taken from the client (${gr.status})`);
    gb.model_p = saved;
    await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
  }
}

// Full-distribution No/Under legs: sendable only for players already on the published slate (t189u + CTO review).
{
  env.set("SLIP_PASSCODE", PASS);
  const { pAtLeast } = await import("../netlify/lib/slips.mjs");
  const distRaw = readFileSync(join(HERE, "fixtures", "full_dist_week11.json"), "utf8");
  const dist = JSON.parse(distRaw);
  const kick = "2030-11-23T20:15:00";
  const wkSlate = {
    season: 2026, week: 11, generated_at: "2026-11-22T00:00:00",
    games: [{ game_id: "2026_11_MIN_SF", away: "MIN", home: "SF", kickoff_et: kick, frozen: true,
      winner: "SF", margin: 6.5, total_pts: 45, p_win: 0.685, model_version: "test-pub" }],
    lines: [
      { line_id: "2026_11_MIN_SF|test|001", game_id: "2026_11_MIN_SF", team: "MIN", player: "Tai Felton",
        stat: "receptions", floor: 1, prediction: 3, ceiling: 6, td_prob: null, lower_prob: false },
      { line_id: "2026_11_MIN_SF|test|002", game_id: "2026_11_MIN_SF", team: "MIN", player: "Aaron Jones",
        stat: "receptions", floor: 1, prediction: 2, ceiling: 4, td_prob: null, lower_prob: false },
    ],
    calibration: slate.calibration,
  };
  await getStore({ name: "football" }).set("slate.json", JSON.stringify(wkSlate));
  const postPass = (body: any) => postH(body, ctx({ user: undefined }), { "X-Slip-Passcode": PASS });
  const fstore = getStore({ name: "football" });
  const feltonId = "2026_11_MIN_SF|dist|MIN|tai-felton|anytime TD";
  const feltonLeg = { line_id: feltonId, game_id: "2026_11_MIN_SF", kickoff_et: kick, team: "MIN", player: "Tai Felton",
    stat: "anytime TD", side: "under", threshold: 1, model_p: 0.5,
    model: { model_version: "forged", floor: 0, prediction: 0, ceiling: 0, td_prob: 0.5, p_floor: 0.5, p_pred: 0.5, p_ceil: 0.5, calibration_n: 0 } };
  const baseB = { schema_version: 1, created_at: new Date().toISOString(), season: 2026, week: 11, mode: "singles", paper: true, stake_usd: 10 };

  // Blobs redesign (CTO #23): the export is read from store "football" key full_dist.json at runtime; fail closed.
  await fstore.delete("full_dist.json");
  let br = await postPass({ ...baseB, slip_id: crypto.randomUUID(), legs: [feltonLeg] });
  let bj = await br.json();
  check(br.status === 422 && /export is unavailable/i.test(bj.error), `no export blob -> dist leg 422 (${br.status} ${bj.error})`);
  let sj: any = await (await slateFn(new Request("http://x/data/slate.json"), ctx() as any)).json();
  check(!sj.full_dist && sj.lines.length === 2, "no export blob -> slate served unmerged");
  const badBlobs: [string, string][] = [
    ["not JSON", "{oops"],
    ["lines is a dict", JSON.stringify({ ...dist, lines: { a: 1 } })],
    ["lines is a string", JSON.stringify({ ...dist, lines: "abc" })],
    ["lines empty", JSON.stringify({ ...dist, lines: [] })],
    ["wrong week", JSON.stringify({ ...dist, week: 12 })],
    ["no week", JSON.stringify({ ...dist, week: undefined })],
    ["non-dist line_id", JSON.stringify({ ...dist, lines: [...dist.lines, { ...dist.lines[0], line_id: "2026_11_ARI_KC|test|001" }] })],
    ["game_id from another week", JSON.stringify({ ...dist, lines: [...dist.lines, { ...dist.lines[0], game_id: "2026_12_ARI_KC" }] })],
  ];
  for (const [name, body] of badBlobs) {
    await fstore.set("full_dist.json", body);
    br = await postPass({ ...baseB, slip_id: crypto.randomUUID(), legs: [feltonLeg] });
    bj = await br.json();
    check(br.status === 422 && /export is unavailable/i.test(bj.error), `export blob ${name} -> dist leg 422 (${br.status})`);
    sj = await (await slateFn(new Request("http://x/data/slate.json"), ctx() as any)).json();
    check(!sj.full_dist, `export blob ${name} -> slate not merged`);
  }
  await fstore.set("full_dist.json", distRaw);
  sj = await (await slateFn(new Request("http://x/data/slate.json"), ctx() as any)).json();
  check(sj.full_dist === true && sj.full_dist_added > 0, `week-11 export blob -> slate merged from Blobs (+${sj.full_dist_added})`);
  const base = { schema_version: 1, created_at: new Date().toISOString(), season: 2026, week: 11,
    mode: "singles", paper: true, stake_usd: 10 };
  const modelStub = { model_version: "forged", floor: 0, prediction: 0, ceiling: 0, td_prob: 0.99, p_floor: 0.99, p_pred: 0.99, p_ceil: 0.99, calibration_n: 0 };

  const cousins = { line_id: "2026_11_MIN_SF|dist|MIN|kirk-cousins|pass yds", game_id: "2026_11_MIN_SF",
    kickoff_et: kick, team: "MIN", player: "Kirk Cousins", stat: "pass yds", side: "over", threshold: 250, model_p: 0.99, model: modelStub };
  let gr = await postPass({ ...base, slip_id: crypto.randomUUID(), legs: [cousins] });
  const cousinsJ = await gr.json();
  check(gr.status === 422, `blanked-player dist leg -> 422 (${gr.status})`);
  check(typeof cousinsJ.error === "string" && /role uncertain, not on published list/i.test(cousinsJ.error),
    `blanked-player error names the rule (${cousinsJ.error})`);

  const unknown = { ...cousins, line_id: "2026_11_MIN_SF|dist|MIN|nobody|pass yds", player: "Nobody" };
  gr = await postPass({ ...base, slip_id: crypto.randomUUID(), legs: [unknown] });
  const unkJ = await gr.json();
  check(gr.status === 422, `unknown |dist| line -> 422 (${gr.status})`);
  check(typeof unkJ.error === "string" && /not in the distribution export/i.test(unkJ.error),
    `unknown dist error mentions the export (${unkJ.error})`);

  const feltonLine = (dist.lines || []).find((x: any) => x.line_id === "2026_11_MIN_SF|dist|MIN|tai-felton|anytime TD");
  check(!!feltonLine, "export fixture has Tai Felton anytime TD");
  const felton = { line_id: feltonLine.line_id, game_id: "2026_11_MIN_SF", kickoff_et: kick, team: "MIN",
    player: "Tai Felton", stat: "anytime TD", side: "under", threshold: 1, model_p: 0.99, model: modelStub };
  const sid = crypto.randomUUID();
  gr = await postPass({ ...base, slip_id: sid, legs: [felton] });
  check(gr.status === 200, `valid published-player dist No leg -> 200 (${gr.status})`);
  const stored: any = await getStore({ name: "trade-slips" }).get(sid, { type: "json" });
  const yes = pAtLeast({ ...modelStub, td_prob: feltonLine.td_prob, floor: null, prediction: null, ceiling: null, p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15 }, "anytime TD", 1);
  const want = +(1 - (yes as number)).toFixed(4);
  check(stored && stored.slip_json.legs[0].model_p === want,
    `server model_p is ${stored?.slip_json?.legs?.[0]?.model_p}, expected ${want} (client sent 0.99)`);
  check(stored && stored.slip_json.legs[0].model_p !== 0.99, "tampered client model_p is ignored");
  check(stored && stored.slip_json.legs[0].player === "Tai Felton" && stored.slip_json.legs[0].team === "MIN",
    "export pinned team and player");

  // Dist line that duplicates a published line (same game, team, player, stat) is rejected.
  const recLine = (dist.lines || []).find((x: any) => x.line_id === "2026_11_MIN_SF|dist|MIN|tai-felton|receptions");
  check(!!recLine, "export fixture has Tai Felton receptions");
  const dup = { line_id: recLine.line_id, game_id: "2026_11_MIN_SF", kickoff_et: kick, team: "MIN",
    player: "Tai Felton", stat: "receptions", side: "under", threshold: 3, model_p: 0.99, model: modelStub };
  gr = await postPass({ ...base, slip_id: crypto.randomUUID(), legs: [dup] });
  const dupJ = await gr.json();
  check(gr.status === 422, `dist line that duplicates a published stat -> 422 (${gr.status})`);
  check(typeof dupJ.error === "string" && /already on the published list/i.test(dupJ.error),
    `duplicate-stat error names the rule (${dupJ.error})`);

  // 2+ TDs is a real pick now: server model_p is the Poisson tail from the same td_prob.
  const sid2 = crypto.randomUUID();
  gr = await postPass({ ...base, slip_id: sid2, legs: [{ ...felton, side: "over", threshold: 2 }] });
  check(gr.status === 200, `2+ TD leg -> 200 (${gr.status})`);
  const stored2: any = await getStore({ name: "trade-slips" }).get(sid2, { type: "json" });
  const want2 = +(pAtLeast({ ...modelStub, td_prob: feltonLine.td_prob, floor: null, prediction: null, ceiling: null, p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15 }, "anytime TD", 2) as number).toFixed(4);
  check(stored2 && stored2.slip_json.legs[0].model_p === want2, `2+ TD server model_p ${stored2?.slip_json?.legs?.[0]?.model_p} = ${want2}`);

  // applySlateModel throw is caught and returned as 422 (anytime TD threshold > 3 has no model probability).
  gr = await postPass({ ...base, slip_id: crypto.randomUUID(), legs: [{ ...felton, threshold: 4 }] });
  const boomJ = await gr.json();
  check(gr.status === 422, `applySlateModel throw -> 422 not 500 (${gr.status})`);
  check(typeof boomJ.error === "string" && /no model probability/i.test(boomJ.error),
    `applySlateModel error is returned (${boomJ.error})`);
}


// Instant trade-bot kick: only after a newly stored slip; never on duplicates or validation errors; failures do not fail the POST.
{
  const kickMod = await import("../netlify/lib/trade_bot_kick.mjs");
  const kicks: any[] = [];
  kickMod._test.fetchImpl = async (url: any, opts: any) => {
    kicks.push({ url: String(url), opts });
    return { status: 202, json: async () => ({ function_run_id: "run-test" }) } as any;
  };
  process.env.FOOTBALL_NOTTE_API_KEY = "test-notte-key-do-not-ship";
  env.delete("SLIP_PASSCODE");
  env.set("ALLOWED_USER_IDS", "someone-else, u-owner");
  await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
  const lKick = slate.lines.find((x: any) => x.line_id !== l.line_id) || l;
  const gKick = slate.games.find((x: any) => x.game_id === lKick.game_id) || g;
  const kslip = { ...slip, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
    legs: [{ ...slip.legs[0], line_id: lKick.line_id, game_id: lKick.game_id, kickoff_et: gKick.kickoff_et,
      team: lKick.team, player: lKick.player, stat: lKick.stat, threshold: Number.isInteger(lKick.floor) ? lKick.floor : Math.round(lKick.prediction || lKick.floor || 50),
      model: { ...slip.legs[0].model, floor: lKick.floor, prediction: lKick.prediction, ceiling: lKick.ceiling, td_prob: lKick.td_prob } }] };
  let kr = await post(kslip);
  check(kr.status === 200 && (await kr.json()).status === "received", "kick path: new slip still 200 received");
  check(kicks.length === 1, `kick path: fetch called once on new slip (got ${kicks.length})`);
  check(String(kicks[0]?.url || "").includes("0446f45f-df72-42db-a89a-d77a74e6d8b6/runs/start"), "kick path: Notte run-start URL");
  const before = kicks.length;
  kr = await post(kslip);
  check(kr.status === 200 && (await kr.json()).duplicate === true, "kick path: duplicate does not re-kick");
  check(kicks.length === before, "kick path: no second fetch on duplicate slip_id");
  kr = await post({ not: "a slip" });
  check(kr.status === 400 && kicks.length === before, "kick path: validation error does not kick");
  kickMod._test.fetchImpl = async () => { throw new Error("notte down"); };
  const lKick2 = slate.lines.find((x: any) => x.line_id !== l.line_id && x.line_id !== lKick.line_id) || lKick;
  const gKick2 = slate.games.find((x: any) => x.game_id === lKick2.game_id) || gKick;
  const kslip2 = { ...kslip, slip_id: crypto.randomUUID(), created_at: new Date().toISOString(),
    legs: [{ ...kslip.legs[0], line_id: lKick2.line_id, game_id: lKick2.game_id, kickoff_et: gKick2.kickoff_et,
      team: lKick2.team, player: lKick2.player, stat: lKick2.stat, threshold: Number.isInteger(lKick2.floor) ? lKick2.floor : Math.round(lKick2.prediction || lKick2.floor || 50),
      model: { ...kslip.legs[0].model, floor: lKick2.floor, prediction: lKick2.prediction, ceiling: lKick2.ceiling, td_prob: lKick2.td_prob } }] };
  kr = await post(kslip2);
  check(kr.status === 200 && (await kr.json()).status === "received", "kick path: Notte error still returns 200 and stores the slip");
  const storedKick: any = await getStore({ name: "trade-slips" }).get(kslip2.slip_id, { type: "json" });
  check(storedKick && storedKick.status === "received", "kick path: slip remains queued for the 3-min backup tick");
  delete process.env.FOOTBALL_NOTTE_API_KEY;
  kickMod._test.fetchImpl = null;
}

await server.stop();
console.log(errs.length ? `FAILED ${errs.length}` : "NETLIFY FUNCTION TESTS OK");
process.exit(errs.length ? 1 : 0);
