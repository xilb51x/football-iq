// Queued slip: draft lifecycle, loader rules, double-submit guard, and preview isolation, against a local Netlify Blobs server.
//   cd dashboard && npm install && npx --yes tsx tests/slip_draft_test.mts      exit 0 = pass
import { getStore } from "@netlify/blobs";
import { BlobsServer } from "@netlify/blobs/server";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const env = new Map<string, string>();
(globalThis as any).Netlify = { env: { get: (k: string) => env.get(k), has: (k: string) => env.has(k), toObject: () => Object.fromEntries(env) } };
const token = "local-test", port = 19000 + Math.floor(Math.random() * 1000);
const server = new BlobsServer({ directory: mkdtempSync(join(tmpdir(), "blobs-draft-")), port, token });
await server.start();
const blobsCtx = Buffer.from(JSON.stringify({ siteID: "test-site", token, edgeURL: `http://localhost:${port}`, uncachedEdgeURL: `http://localhost:${port}` })).toString("base64");
env.set("NETLIFY_BLOBS_CONTEXT", blobsCtx); process.env.NETLIFY_BLOBS_CONTEXT = blobsCtx;
const PASS = "test-passcode-0123456789";
env.set("SLIP_PASSCODE", PASS);

const slate = JSON.parse(readFileSync(join(HERE, "..", "web", "sample", "slate.sample.json"), "utf8"));
await getStore({ name: "football" }).set("slate.json", JSON.stringify(slate));
const draftFn = (await import("../netlify/functions/slip_draft.mts")).default;
const slipsFn = (await import("../netlify/functions/slips.mts")).default;
const botKick = await import("../netlify/lib/trade_bot_kick.mjs");
let kicks = 0;
botKick._test.fetchImpl = (async () => { kicks++; return new Response("{}", { status: 202 }); }) as any;
env.set(botKick.ENV_KEY, "fake-key-not-real");

const prodCtx = (action = "", extra: any = {}) => ({ params: action ? { action } : {}, deploy: { context: "production" }, ...extra });
const prevCtx = (action = "") => prodCtx(action, { deploy: { context: "deploy-preview" } });
const H = { "X-Slip-Passcode": PASS, "Content-Type": "application/json" };
const call = async (method: string, action: string, body?: any, ctx: any = prodCtx(action), headers: any = H) => {
  const r = await draftFn(new Request("http://x/api/slip-draft" + (action ? "/" + action : ""), { method, headers, body: body === undefined ? undefined : JSON.stringify(body) }), ctx);
  return { status: r.status, body: await r.json() };
};
const errs: string[] = [];
const check = (ok: boolean, msg: string) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };

// ---- gate
let r: any = await call("GET", "", undefined, prodCtx(), {});
check(r.status === 401, "GET without passcode -> 401");
r = await call("PUT", "", { base_rev: 0, legs: [] }, prodCtx(), { "X-Slip-Passcode": "wrong-passcode-123456", "Content-Type": "application/json" });
check(r.status === 401, "PUT with a wrong passcode -> 401");
r = await call("POST", "claim", { rev: 0 }, prodCtx("claim"), {});
check(r.status === 401, "claim without passcode -> 401");
r = await call("GET", "");
check(r.status === 200 && r.body.draft === null && r.body.env.preview === false, "GET with passcode, no draft yet -> {draft:null}, env production");

// ---- page PUT, revisions, stale writes
const pl = (stat: string, who: string) => slate.lines.find((x: any) => x.stat === stat && x.player === who);
const L1 = pl("pass yds", "Sample AAA QB"), L2 = pl("rec yds", "Sample AAA WR1"), L3 = pl("rush yds", "Sample BBB RB");
const leg = (l: any, side: string, threshold: number, tier = side) => ({ line_id: l.line_id, key: `${l.game_id}|${l.player}|${l.stat}`, side, threshold, tier });
r = await call("PUT", "", { base_rev: 0, season: slate.season, week: slate.week, legs: [leg(L1, "over", 300), leg(L2, "over", 60)], mode: "combo", paper: false, stake_usd: 12.5, note: "n1" });
check(r.status === 200 && r.body.draft.rev === 1 && r.body.draft.legs.length === 2 && r.body.draft.paper === false && r.body.draft.stake_usd === 12.5, "PUT creates the draft at rev 1 with settings");
r = await call("PUT", "", { base_rev: 0, legs: [] });
check(r.status === 409 && r.body.code === "stale" && r.body.draft.rev === 1 && r.body.draft.legs.length === 2, "PUT with an old rev -> 409 stale and returns the current draft (nothing overwritten)");
r = await call("PUT", "", { base_rev: 1, legs: [leg(L1, "over", 300), leg(L1, "under", 200), leg(L3, "over", 50)] });
check(r.status === 200 && r.body.draft.rev === 2 && r.body.draft.legs.length === 2, "one leg per line: a repeated line_id collapses");
for (const bad of [{ base_rev: 2, legs: "x" }, { base_rev: 2, legs: [{ line_id: "a", side: "sideways", threshold: 1 }] }, { base_rev: 2, legs: [], mode: "parlay" }, { base_rev: 2, legs: [], stake_usd: -3 }, { legs: [] }])
  check((await call("PUT", "", bad)).status === 400, `PUT rejects bad body ${JSON.stringify(bad).slice(0, 50)}`);
check((await call("GET", "")).body.draft.rev === 2, "bad writes changed nothing");

// ---- loader (bot) rules
r = await call("POST", "load", { legs: [
  { player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 },
  { player: "sample bbb rb", stat: "anytime TD" },
  { stat: "game winner", team: "DDD" },
  { stat: "total pts", game_id: "2099_11_AAA_BBB", side: "over", threshold: 44 },
  { player: "Nobody Real", stat: "rec yds", side: "over", threshold: 40 },
  { player: "Sample AAA WR1", stat: "rec yds", side: "over", threshold: 0 },
  { player: "Sample AAA WR1", stat: "rec yds", side: "sideways", threshold: 40 },
  { stat: "spread", team: "BBB" },
], mode: "combo", paper: true, stake_usd: 5, by: "Test Bot", loaded_note: "unit test" });
check(r.status === 200 && r.body.draft.legs.length === 4 && r.body.rejected.length === 4, `load: 4 legs in, 4 refused with reasons (${r.body.rejected?.map((x: any) => x.reason).join(" | ")})`);
const ld = r.body.draft;
check(ld.rev === 3 && ld.updated_by === "loader:Test Bot" && ld.loaded_note === "unit test" && ld.paper === true && ld.stake_usd === 5, "load replaced the basket, rev bumped, marked as loader, settings applied");
const atd = ld.legs.find((l: any) => l.line_id.includes("anytime TD"));
check(atd && atd.tier === "td_yes" && atd.threshold === 1 && atd.side === "over", "anytime TD default = Yes with the page's tier name");
check(ld.legs.some((l: any) => l.tier === "game" && /game winner/.test(l.line_id)) && ld.legs.some((l: any) => /total pts/.test(l.line_id) && l.threshold === 44), "game bets resolved to their slate line_ids");
r = await call("POST", "load", { legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }], replace: false, strict: true });
check(r.status === 200 && r.body.draft.legs.length === 5 && r.body.draft.mode === "combo", "load with replace:false adds to the basket and keeps settings");
r = await call("POST", "load", { legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }, { player: "Nobody", stat: "rec yds", threshold: 5 }], strict: true });
check(r.status === 422 && r.body.code === "rejected_legs", "strict load: any refused leg -> nothing loaded");
r = await call("POST", "load", { legs: [{ player: "Nobody", stat: "rec yds", threshold: 5 }] });
check(r.status === 422 && r.body.code === "no_legs", "load with no usable legs -> 422, draft untouched");
const before = (await call("GET", "")).body.draft;
check(before.legs.length === 5, "refused loads left the draft alone");

// a leg on a game that is over is refused like the intake would (kickoff + 4.5 h, no scoreboard)
const pastSlate = JSON.parse(JSON.stringify(slate)); const g0 = pastSlate.games[0]; g0.kickoff_et = "2020-11-15T13:00:00";
const { resolveLegs } = await import("../netlify/lib/draft.mjs");
const pr = resolveLegs([{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }], pastSlate, null, Date.now());
check(pr.legs.length === 0 && /is over/.test(pr.rejected[0]?.reason || ""), "loader refuses a leg on a finished game (same rule as Send)");

// ---- claim / done / release and the double-submit guard
r = await call("POST", "claim", { rev: 1 });
check(r.status === 409 && r.body.code === "stale", "claim with a stale rev -> 409 (page must reload first)");
const rev = (await call("GET", "")).body.draft.rev;
const c1 = await call("POST", "claim", { rev });
check(c1.status === 200 && c1.body.claim.slip_id && c1.body.claim.again === false && c1.body.draft.status === "submitting", "claim hands out one slip_id and marks the draft submitting");
const c2 = await call("POST", "claim", { rev: 0 });
check(c2.status === 200 && c2.body.claim.slip_id === c1.body.claim.slip_id && c2.body.claim.again === true, "second claim (second tap or device) gets the SAME slip_id");
r = await call("PUT", "", { base_rev: c1.body.draft.rev, legs: [] });
check(r.status === 409 && r.body.code === "submitting", "editing is refused while a send is in flight");
r = await call("POST", "load", { legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }] });
check(r.status === 409 && r.body.code === "submitting", "a bot load is refused while a send is in flight");

// send through the UNCHANGED intake with the claimed id, twice (two devices): one stored slip
const drafted = (await call("GET", "")).body.draft;
const slipFor = (d: any, id: string, at: string) => ({ schema_version: 1, slip_id: id, created_at: at, season: slate.season, week: slate.week, mode: d.mode, paper: d.paper, stake_usd: d.stake_usd,
  legs: d.legs.map((l: any) => { const sl = [...slate.lines, ...slate.games.flatMap((g: any) => g.bets)].find((x: any) => x.line_id === l.line_id); const g = slate.games.find((x: any) => x.game_id === sl.game_id);
    return { line_id: l.line_id, game_id: sl.game_id, kickoff_et: g.kickoff_et, team: sl.team, player: sl.player, stat: sl.stat, side: l.side, threshold: l.threshold, model_p: 0.5, model: {} }; }) });
const postSlip = (s: any, ctx: any) => slipsFn(new Request("http://x/api/slips", { method: "POST", headers: H, body: JSON.stringify(s) }), ctx);
const sp = slipFor(drafted, c1.body.claim.slip_id, c1.body.claim.created_at);
kicks = 0;
let s1 = await postSlip(sp, prodCtx("", { params: {} }));
const s1j: any = await s1.json();
check(s1.status === 200 && s1j.status === "received" && kicks === 1, `production send: stored and the trade bot was kicked once (status ${s1.status})`);
const s2 = await postSlip(sp, prodCtx("", { params: {} }));
check(s2.status === 200 && (await s2.json() as any).duplicate === true && kicks === 1, "same claimed slip_id sent again -> duplicate, no second row, no second kick");
const rows = await getStore({ name: "trade-slips" }).list();
check(rows.blobs.length === 1, "exactly one row in trade-slips");
r = await call("POST", "done", { slip_id: c1.body.claim.slip_id, outcome: "received" });
check(r.status === 200 && r.body.draft.legs.length === 0 && r.body.draft.status === "open" && r.body.draft.last_submitted.slip_id === c1.body.claim.slip_id && r.body.draft.last_submitted.legs === 5, "done clears the legs and records last_submitted (5 legs)");
r = await call("POST", "done", { slip_id: c1.body.claim.slip_id, outcome: "received" });
check(r.status === 200 && r.body.ignored === true, "done twice is harmless");
r = await call("POST", "claim", { rev: r.body.draft.rev });
check(r.status === 422 && r.body.code === "empty", "nothing to claim after a send (second device cannot re-send)");

// release keeps legs
r = await call("POST", "load", { legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }, { player: "Sample BBB QB", stat: "pass yds", side: "under", threshold: 250 }] });
const cl = await call("POST", "claim", { rev: r.body.draft.rev });
r = await call("POST", "release", { slip_id: cl.body.claim.slip_id });
check(r.status === 200 && r.body.draft.legs.length === 2 && r.body.draft.status === "open" && r.body.draft.pending === null, "release (intake refused) keeps the legs and frees the draft");
r = await call("POST", "release", { slip_id: "not-the-claim-id" });
check(r.body.ignored === true, "release with another slip_id is ignored");
// combo minimum
r = await call("PUT", "", { base_rev: r.body.draft.rev, legs: [leg(L1, "over", 300)], mode: "combo" });
r = await call("POST", "claim", { rev: r.body.draft.rev });
check(r.status === 422 && r.body.code === "combo_min", "a 1-leg combo cannot be claimed");
// expired claim frees the draft
const { applyClaim, applyPut } = await import("../netlify/lib/draft.mjs");
const d1 = { ...(await call("GET", "")).body.draft }; delete d1.claim_live;
const cc: any = applyClaim({ ...d1, mode: "singles" }, { rev: d1.rev }, 1_000_000);
check(applyPut(cc.draft, { base_rev: cc.draft.rev, legs: [] }, 1_000_000 + 60e3).error?.includes("being sent"), "claim still live after 1 min: edits refused");
check(!applyPut(cc.draft, { base_rev: cc.draft.rev, legs: [] }, 1_000_000 + 4 * 60e3).error, "abandoned claim (>3 min) no longer blocks edits");

// ---- preview isolation: separate stores, never kicks the bot, says so
const prodBefore = JSON.stringify((await call("GET", "")).body.draft);
r = await call("GET", "", undefined, prevCtx());
check(r.status === 200 && r.body.draft === null && r.body.env.preview === true, "preview deploy reads its OWN draft store (production draft not visible)");
r = await call("PUT", "", { base_rev: 0, season: slate.season, week: slate.week, legs: [leg(L1, "over", 300), leg(L2, "over", 60)], mode: "combo", paper: true, stake_usd: 10 }, prevCtx());
check(r.status === 200 && r.body.draft.rev === 1, "preview PUT works");
check(JSON.stringify((await call("GET", "")).body.draft) === prodBefore, "production draft untouched by the preview write");
const cp = await call("POST", "claim", { rev: 1 }, prevCtx("claim"));
const pd = (await call("GET", "", undefined, prevCtx())).body.draft;
kicks = 0;
const ps = await postSlip(slipFor(pd, cp.body.claim.slip_id, cp.body.claim.created_at), prodCtx("", { params: {}, deploy: { context: "deploy-preview" } }));
const psj: any = await ps.json();
check(ps.status === 200 && psj.preview === true && kicks === 0, "preview send: stored, flagged preview, trade bot NOT kicked");
check((await getStore({ name: "trade-slips" }).list()).blobs.length === 1 && (await getStore({ name: "trade-slips-preview" }).list()).blobs.length === 1, "preview slip landed in trade-slips-preview, not in the bot's trade-slips store");
const bc = prodCtx("", { params: {}, deploy: { context: "something-new" } });
const unk = await postSlip(slipFor(pd, crypto.randomUUID(), new Date().toISOString()), bc);
check(unk.status === 200 && kicks === 1, "an unknown deploy context behaves like production (fail-safe: a real slip is never swallowed)");

await server.stop();
if (errs.length) { console.error(`\n${errs.length} FAILED`); process.exit(1); }
console.log("\nall slip_draft checks passed");
process.exit(0);
