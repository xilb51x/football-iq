// Queued slips (a list): lifecycle, per-slip revisions, move/copy, loader by name, per-slip double-submit guard, Sent section,
// legacy migration and preview isolation, against a local Netlify Blobs server.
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
const book = async (ctx?: any) => (await call("GET", "", undefined, ctx || prodCtx())).body.book;
const slipOf = (b: any, nameOrId: string) => b.slips.find((s: any) => s.id === nameOrId || s.name === nameOrId);

// ---- gate
let r: any = await call("GET", "", undefined, prodCtx(), {});
check(r.status === 401, "GET without passcode -> 401");
r = await call("PUT", "", { id: "abc", base_rev: 0, legs: [] }, prodCtx(), { "X-Slip-Passcode": "wrong-passcode-123456", "Content-Type": "application/json" });
check(r.status === 401, "PUT with a wrong passcode -> 401");
check((await call("POST", "claim", { id: "x", rev: 0 }, prodCtx("claim"), {})).status === 401, "claim without passcode -> 401");
r = await call("GET", "");
check(r.status === 200 && r.body.book.slips.length === 0 && r.body.env.preview === false, "GET with passcode, no slips yet -> empty book, env production");

// ---- the page creates and edits slips (per-slip revisions)
const pl = (stat: string, who: string) => slate.lines.find((x: any) => x.stat === stat && x.player === who);
const L1 = pl("pass yds", "Sample AAA QB"), L2 = pl("rec yds", "Sample AAA WR1"), L3 = pl("rush yds", "Sample BBB RB"), L4 = pl("rec yds", "Sample CCC WR1");
const leg = (l: any, side: string, threshold: number, tier = side) => ({ line_id: l.line_id, key: `${l.game_id}|${l.player}|${l.stat}`, side, threshold, tier, player: l.player, team: l.team, stat: l.stat, game_id: l.game_id });
const common = { season: slate.season, week: slate.week, mode: "combo", paper: true, stake_usd: 10 };
r = await call("PUT", "", { id: "slipaaa", base_rev: 0, legs: [leg(L1, "over", 300), leg(L2, "over", 60)], ...common, paper: false, stake_usd: 12.5, note: "n1" });
check(r.status === 200 && r.body.book.slips.length === 1 && r.body.book.slips[0].name === "Slip 1" && r.body.book.slips[0].auto_name === true && r.body.book.slips[0].rev === 1, "PUT of a new id creates it as \"Slip 1\" (auto name) at rev 1");
check(r.body.book.slips[0].paper === false && r.body.book.slips[0].stake_usd === 12.5 && r.body.book.slips[0].legs[0].player === "Sample AAA QB", "settings and the leg display snapshot are stored");
r = await call("PUT", "", { id: "slipbbb", base_rev: 0, legs: [leg(L3, "over", 50)], ...common });
check(r.body.book.slips.length === 2 && slipOf(r.body.book, "slipbbb").name === "Slip 2", "second new slip is auto-named \"Slip 2\"");
r = await call("PUT", "", { id: "slipaaa", base_rev: 0, legs: [] });
check(r.status === 409 && r.body.code === "stale", "base_rev 0 on an id that exists -> 409 stale");
r = await call("PUT", "", { id: "slipaaa", base_rev: 1, legs: [leg(L1, "over", 300), leg(L1, "under", 200), leg(L4, "over", 40)], name: "Early games" });
check(r.status === 200 && slipOf(r.body.book, "slipaaa").legs.length === 2 && slipOf(r.body.book, "slipaaa").name === "Early games" && slipOf(r.body.book, "slipaaa").auto_name === false && slipOf(r.body.book, "slipaaa").rev === 2, "edit at the right rev: repeated line collapses, rename sticks, rev 2");
r = await call("PUT", "", { id: "slipaaa", base_rev: 1, legs: [] });
check(r.status === 409 && r.body.code === "stale" && slipOf(r.body.book, "slipaaa").legs.length === 2, "stale edit refused, current slip returned, nothing overwritten");
r = await call("PUT", "", { id: "slipbbb", base_rev: 1, legs: [leg(L3, "over", 50), leg(L2, "over", 60)] });
check(r.status === 200 && slipOf(r.body.book, "slipbbb").rev === 2 && slipOf(r.body.book, "slipaaa").rev === 2, "editing Slip 2 does not touch Slip 1's revision (no cross-slip conflicts)");
r = await call("PUT", "", { id: "slipbbb", base_rev: 2, name: "early games" });
check(r.status === 409 && r.body.code === "name_taken", "rename to a name another slip has (case-insensitive) -> 409 name_taken");
r = await call("PUT", "", { id: "nope-id", base_rev: 5, legs: [] });
check(r.status === 404 && r.body.code === "gone", "editing a slip deleted elsewhere -> 404 gone");
for (const bad of [{ id: "slipaaa", base_rev: 2, legs: "x" }, { id: "slipaaa", base_rev: 2, legs: [{ line_id: "a", side: "sideways", threshold: 1 }] }, { id: "slipaaa", base_rev: 2, legs: [], mode: "parlay" }, { id: "slipaaa", base_rev: 2, legs: [], stake_usd: -3 }, { id: "!!", base_rev: 0 }, { id: "slipaaa", legs: [] }])
  check((await call("PUT", "", bad)).status === 400, `PUT rejects bad body ${JSON.stringify(bad).slice(0, 50)}`);

// ---- create / copy / delete
r = await call("POST", "create", { name: "Night games" });
check(r.status === 200 && r.body.book.slips.length === 3 && slipOf(r.body.book, "Night games").legs.length === 0, "create makes a named empty slip");
check(slipOf(r.body.book, "Night games").stake_usd === 0.5, "a newly created slip defaults to a $0.50 stake");
const nightId = slipOf(r.body.book, "Night games").id;
r = await call("POST", "create", { from: "slipaaa" });
const copyOf = r.body.book.slips.find((s: any) => s.id === r.body.slip_id);
check(r.status === 200 && copyOf.legs.length === 2 && copyOf.name === "Slip 3" && copyOf.rev === 1, "create with from: copies the legs into a new auto-named slip");
r = await call("POST", "delete", { id: copyOf.id });
check(r.status === 200 && r.body.book.slips.length === 3, "delete removes a slip");
r = await call("POST", "delete", { id: copyOf.id });
check(r.status === 200 && r.body.ignored === true, "deleting twice is harmless");

// ---- move / copy a leg between slips
r = await call("POST", "move", { from: "slipaaa", to: "slipbbb", line_id: L4.line_id });
check(r.status === 200 && slipOf(r.body.book, "slipaaa").legs.length === 1 && slipOf(r.body.book, "slipbbb").legs.some((l: any) => l.line_id === L4.line_id), "move: leg leaves Slip 1 and lands in Slip 2");
r = await call("POST", "move", { from: "slipbbb", to: nightId, line_id: L3.line_id, copy: true });
check(r.status === 200 && slipOf(r.body.book, "slipbbb").legs.some((l: any) => l.line_id === L3.line_id) && slipOf(r.body.book, nightId).legs.some((l: any) => l.line_id === L3.line_id), "copy: leg stays in Slip 2 and is added to Night games");
r = await call("POST", "move", { from: "slipbbb", to: nightId, line_id: L3.line_id, copy: true });
check(slipOf(r.body.book, nightId).legs.filter((l: any) => l.line_id === L3.line_id).length === 1, "copying a leg that is already there does not duplicate it");
r = await call("POST", "move", { from: "slipbbb", to: "new", line_id: L2.line_id });
check(r.status === 200 && r.body.book.slips.length === 4 && slipOf(r.body.book, r.body.slip_id).legs.length === 1 && !slipOf(r.body.book, "slipbbb").legs.some((l: any) => l.line_id === L2.line_id), "move to \"new\" makes a new slip holding that leg");
r = await call("POST", "move", { from: "slipaaa", to: nightId, line_id: "not-a-line" });
check(r.status === 404, "moving a leg that is not in the slip -> 404");

// ---- loader by name or id
r = await call("POST", "load", { slip: "Sunday early", legs: [
  { player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 },
  { player: "sample bbb rb", stat: "anytime TD" },
  { stat: "game winner", team: "DDD" },
  { stat: "total pts", game_id: "2099_11_AAA_BBB", side: "over", threshold: 44 },
  { player: "Nobody Real", stat: "rec yds", side: "over", threshold: 40 },
  { player: "Sample AAA WR1", stat: "rec yds", side: "over", threshold: 0 },
  { player: "Sample AAA WR1", stat: "rec yds", side: "sideways", threshold: 40 },
  { stat: "spread", team: "BBB" },
], mode: "combo", paper: true, stake_usd: 5, by: "Test Bot", loaded_note: "unit test" });
const sun = slipOf(r.body.book, "Sunday early");
check(r.status === 200 && r.body.created === true && sun && sun.legs.length === 4 && r.body.rejected.length === 4, `load by NEW name creates that slip: 4 legs in, 4 refused with reasons (${r.body.rejected?.map((x: any) => x.reason).join(" | ")})`);
check(sun.updated_by === "loader:Test Bot" && sun.loaded_note === "unit test" && sun.paper === true && sun.stake_usd === 5 && sun.legs.every((l: any) => l.player && l.stat), "loader marks the slip, applies settings, stores display snapshots");
const atd = sun.legs.find((l: any) => l.line_id.includes("anytime TD"));
check(atd && atd.tier === "td_yes" && atd.threshold === 1, "anytime TD default = Yes with the page's tier name");
const before = (await book()).slips.length;
r = await call("POST", "load", { slip: "sunday EARLY", legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }], replace: false });
check(r.status === 200 && r.body.created !== true && r.body.book.slips.length === before && slipOf(r.body.book, "Sunday early").legs.length === 5, "load by existing name (any case), replace:false adds to that slip");
r = await call("POST", "load", { slip: sun.id, legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }] });
check(r.status === 200 && slipOf(r.body.book, "Sunday early").legs.length === 1, "load by slip id, default replace swaps the legs");
r = await call("POST", "load", { legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }] });
check(r.status === 200 && r.body.created === true && r.body.book.slips.length === before + 1, "load with no name makes a new auto-named slip");
r = await call("POST", "load", { slip: "Sunday early", legs: [{ player: "Sample AAA TE", stat: "rec yds", side: "over", threshold: 50 }, { player: "Nobody", stat: "rec yds", threshold: 5 }], strict: true });
check(r.status === 422 && r.body.code === "rejected_legs", "strict load: any refused leg -> nothing loaded");
r = await call("POST", "load", { slip: "Sunday early", legs: [{ player: "Nobody", stat: "rec yds", threshold: 5 }] });
check(r.status === 422 && r.body.code === "no_legs", "load with no usable legs -> 422, slip untouched");
const pastSlate = JSON.parse(JSON.stringify(slate)); pastSlate.games[0].kickoff_et = "2020-11-15T13:00:00";
const { resolveLegs } = await import("../netlify/lib/draft.mjs");
const pr = resolveLegs([{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }], pastSlate, null, Date.now());
check(pr.legs.length === 0 && /is over/.test(pr.rejected[0]?.reason || ""), "loader refuses a leg on a finished game (same rule as Send)");

// ---- per-slip claim / done / release and the double-submit guard
await call("POST", "load", { slip: "Sunday early", legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }, { player: "Sample BBB QB", stat: "pass yds", side: "under", threshold: 250 }], paper: true });
let sb = slipOf(await book(), "Sunday early");
r = await call("POST", "claim", { id: sb.id, rev: sb.rev - 1 });
check(r.status === 409 && r.body.code === "stale", "claim with a stale rev -> 409 (page must reload first)");
const c1 = await call("POST", "claim", { id: sb.id, rev: sb.rev });
check(c1.status === 200 && c1.body.claim.slip_id && c1.body.claim.again === false && slipOf(c1.body.book, sb.id).status === "submitting", "claim hands out one slip_id and marks THAT slip submitting");
const other = slipOf(c1.body.book, "Night games");
check(other.status === "open", "the other slips are not affected by this claim");
const c2 = await call("POST", "claim", { id: sb.id, rev: 0 });
check(c2.status === 200 && c2.body.claim.slip_id === c1.body.claim.slip_id && c2.body.claim.again === true, "second claim (second tap or device) gets the SAME slip_id");
r = await call("PUT", "", { id: sb.id, base_rev: slipOf(c1.body.book, sb.id).rev, legs: [] });
check(r.status === 409 && r.body.code === "submitting", "editing the slip is refused while its send is in flight");
r = await call("POST", "load", { slip: sb.id, legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }] });
check(r.status === 409 && r.body.code === "submitting", "a bot load into it is refused while its send is in flight");
r = await call("POST", "delete", { id: sb.id });
check(r.status === 409 && r.body.code === "submitting", "deleting it is refused while its send is in flight");
r = await call("PUT", "", { id: nightId, base_rev: slipOf(c1.body.book, nightId).rev, legs: [leg(L3, "over", 50), leg(L2, "over", 60)] });
check(r.status === 200, "other slips stay editable while one is sending");
r = await call("POST", "claim", { id: nightId, rev: slipOf(r.body.book, nightId).rev });
check(r.status === 200 && r.body.claim.slip_id !== c1.body.claim.slip_id, "a different slip gets its own, different slip_id (guard is per slip)");
await call("POST", "release", { id: nightId, slip_id: r.body.claim.slip_id });

// send through the UNCHANGED intake with the claimed id, twice (two devices): one stored slip
const drafted = slipOf(await book(), sb.id);
const slipFor = (d: any, id: string, at: string) => ({ schema_version: 1, slip_id: id, created_at: at, season: slate.season, week: slate.week, mode: d.mode, paper: d.paper, stake_usd: d.stake_usd,
  legs: d.legs.map((l: any) => { const sl = [...slate.lines, ...slate.games.flatMap((g: any) => g.bets)].find((x: any) => x.line_id === l.line_id); const g = slate.games.find((x: any) => x.game_id === sl.game_id);
    return { line_id: l.line_id, game_id: sl.game_id, kickoff_et: g.kickoff_et, team: sl.team, player: sl.player, stat: sl.stat, side: l.side, threshold: l.threshold, model_p: 0.5, model: {} }; }) });
const postSlip = (s: any, ctx: any) => slipsFn(new Request("http://x/api/slips", { method: "POST", headers: H, body: JSON.stringify(s) }), ctx);
const sp = slipFor(drafted, c1.body.claim.slip_id, c1.body.claim.created_at);
kicks = 0;
const s1 = await postSlip(sp, prodCtx("", { params: {} }));
check(s1.status === 200 && (await s1.json() as any).status === "received" && kicks === 1, `production send: stored and the trade bot was kicked once (status ${s1.status})`);
const s2 = await postSlip(sp, prodCtx("", { params: {} }));
check(s2.status === 200 && (await s2.json() as any).duplicate === true && kicks === 1, "same claimed slip_id sent again -> duplicate, no second row, no second kick");
check((await getStore({ name: "trade-slips" }).list()).blobs.length === 1, "exactly one row in trade-slips");
const nBefore = (await book()).slips.length;
r = await call("POST", "done", { id: sb.id, slip_id: c1.body.claim.slip_id, outcome: "received" });
const sent = slipOf(r.body.book, sb.id);
check(r.status === 200 && sent.status === "sent" && sent.legs.length === 2 && sent.sent.slip_id === c1.body.claim.slip_id && sent.sent.legs === 2 && sent.sent.at && r.body.book.slips.length === nBefore, "done moves the slip to Sent: read-only, legs kept, sent time and slip_id recorded, not removed");
r = await call("POST", "done", { id: sb.id, slip_id: c1.body.claim.slip_id, outcome: "received" });
check(r.status === 200 && r.body.ignored === true, "done twice is harmless");
r = await call("PUT", "", { id: sb.id, base_rev: sent.rev, legs: [] });
check(r.status === 409 && r.body.code === "sent", "a sent slip cannot be edited");
r = await call("POST", "claim", { id: sb.id, rev: sent.rev });
check(r.status === 409 && r.body.code === "sent", "a sent slip cannot be claimed again (cannot re-send)");
r = await call("POST", "load", { slip: sb.id, legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }] });
check(r.status === 409 && r.body.code === "sent", "a bot load into a sent slip is refused");
r = await call("POST", "move", { from: sb.id, to: nightId, line_id: sent.legs[0].line_id });
check(r.status === 409 && r.body.code === "sent", "legs cannot be moved out of a sent slip");
r = await call("POST", "create", { from: sb.id });
const cp = r.body.book.slips.find((s: any) => s.id === r.body.slip_id);
check(r.status === 200 && cp.status === "open" && cp.legs.length === 2 && cp.sent === null, "a sent slip can be copied into a new open slip");
await call("POST", "delete", { id: cp.id });

// release keeps legs
await call("POST", "load", { slip: "Release me", legs: [{ player: "Sample AAA QB", stat: "pass yds", side: "over", threshold: 250 }, { player: "Sample BBB QB", stat: "pass yds", side: "under", threshold: 250 }] });
let rm = slipOf(await book(), "Release me");
const cl = await call("POST", "claim", { id: rm.id, rev: rm.rev });
r = await call("POST", "release", { id: rm.id, slip_id: cl.body.claim.slip_id });
check(r.status === 200 && slipOf(r.body.book, rm.id).legs.length === 2 && slipOf(r.body.book, rm.id).status === "open" && slipOf(r.body.book, rm.id).pending === null, "release (intake refused) keeps the legs and frees the slip");
r = await call("POST", "release", { id: rm.id, slip_id: "not-the-claim-id" });
check(r.body.ignored === true, "release with another slip_id is ignored");
rm = slipOf(await book(), rm.id);
r = await call("PUT", "", { id: rm.id, base_rev: rm.rev, legs: [leg(L1, "over", 300)], mode: "combo" });
r = await call("POST", "claim", { id: rm.id, rev: slipOf(r.body.book, rm.id).rev });
check(r.status === 422 && r.body.code === "combo_min", "a 1-leg combo cannot be claimed");
const { opClaim, opPut } = await import("../netlify/lib/draft.mjs");
const bk = JSON.parse(JSON.stringify(await book())); for (const s of bk.slips) delete s.claim_live;
const target = bk.slips.find((s: any) => s.id === rm.id); target.mode = "singles";
const cc: any = opClaim(bk, { id: rm.id, rev: target.rev }, 1_000_000);
check(opPut(cc.book, { id: rm.id, base_rev: cc.slip.rev, legs: [] }, 1_000_000 + 60e3).error?.includes("being sent"), "claim still live after 1 min: edits refused");
check(!opPut(cc.book, { id: rm.id, base_rev: cc.slip.rev, legs: [] }, 1_000_000 + 4 * 60e3).error, "abandoned claim (>3 min) no longer blocks edits");

// ---- limits
for (let i = 0; i < 45; i++) await call("PUT", "", { id: `fill-${i}`, base_rev: 0, legs: [] });
const lim = await call("PUT", "", { id: "one-too-many", base_rev: 0, legs: [] });
check(lim.status === 409 && lim.body.code === "too_many", "more than 40 open slips -> 409 too_many");
for (const s of (await book()).slips.filter((x: any) => x.id.startsWith("fill-"))) await call("POST", "delete", { id: s.id });

// ---- v1 single draft migrates into "Slip 1" (fresh preview store has only the old row)
const legacyStore = getStore({ name: "slip-draft-preview" });
await legacyStore.setJSON("current", { v: 1, rev: 4, season: slate.season, week: slate.week, mode: "singles", paper: true, stake_usd: 7, note: "old", legs: [leg(L1, "over", 300), leg(L2, "over", 60)], status: "open", pending: null, last_submitted: null, loaded_note: "from v1" });
r = await call("GET", "", undefined, prevCtx());
check(r.status === 200 && r.body.book.slips.length === 1 && r.body.book.slips[0].name === "Slip 1" && r.body.book.slips[0].legs.length === 2 && r.body.book.slips[0].mode === "singles" && r.body.book.slips[0].stake_usd === 7, "old single draft shows up as \"Slip 1\" with its legs and settings");
const migId = r.body.book.slips[0].id;
r = await call("PUT", "", { id: migId, base_rev: 1, legs: [leg(L1, "over", 300)] }, prevCtx());
check(r.status === 200 && r.body.book.slips.length === 1 && r.body.book.slips[0].legs.length === 1, "first edit persists the migrated book");
check((await legacyStore.get("current", { type: "json" }) as any).rev === 4, "the old \"current\" blob is left untouched (rollback)");

// ---- preview isolation: separate stores, never kicks the bot, says so
const prodBefore = JSON.stringify(await book());
r = await call("PUT", "", { id: "prevslip", base_rev: 0, ...common, legs: [leg(L1, "over", 300), leg(L2, "over", 60)] }, prevCtx());
check(r.status === 200 && r.body.env.preview === true, "preview PUT works and says preview");
check(JSON.stringify(await book()) === prodBefore, "production slips untouched by the preview write");
const cpv = await call("POST", "claim", { id: "prevslip", rev: 1 }, prevCtx("claim"));
const pd = slipOf(await book(prevCtx()), "prevslip");
kicks = 0;
const ps = await postSlip(slipFor(pd, cpv.body.claim.slip_id, cpv.body.claim.created_at), prodCtx("", { params: {}, deploy: { context: "deploy-preview" } }));
const psj: any = await ps.json();
check(ps.status === 200 && psj.preview === true && kicks === 0, "preview send: stored, flagged preview, trade bot NOT kicked");
check((await getStore({ name: "trade-slips" }).list()).blobs.length === 1 && (await getStore({ name: "trade-slips-preview" }).list()).blobs.length === 1, "preview slip landed in trade-slips-preview, not in the bot's trade-slips store");
const unk = await postSlip(slipFor(pd, crypto.randomUUID(), new Date().toISOString()), prodCtx("", { params: {}, deploy: { context: "something-new" } }));
check(unk.status === 200 && kicks === 1, "an unknown deploy context behaves like production (fail-safe: a real slip is never swallowed)");


// ---- atomic Merge into / Copy into a whole slip (Slip tab UX v1.3, Dec 19 2026)
{
  const mk = async (id: string, legs: any[], extra: any = {}) => { const x = await call("PUT", "", { id, base_rev: 0, legs, ...common, ...extra }); check(x.status === 200, "setup " + id); return slipOf(x.body.book, id); };
  const fake = (n: number, pre = "fake") => Array.from({ length: n }, (_, i) => ({ line_id: pre + "-" + i, key: "", side: "over", threshold: 1 + i, tier: "over" }));
  await mk("mg-a", [leg(L1, "over", 300), leg(L2, "over", 60)]);
  await mk("mg-b", [leg(L2, "under", 60), leg(L3, "over", 50)], { paper: false, stake_usd: 5 });
  let revBefore = (await book()).rev;
  r = await call("POST", "merge", { from: "mg-a", to: "mg-b" });
  let tb = slipOf(r.body.book, "mg-b");
  check(r.status === 200 && r.body.merge.added === 1 && r.body.merge.skipped === 1 && r.body.merge.conflicts === 1 && r.body.merge.deleted === null, "copy into: 1 added, 1 skipped, 1 conflict counted");
  check(tb.legs.length === 3 && tb.legs.find((l: any) => l.line_id === L2.line_id).side === "under", "copy into: the target keeps its own leg on a line_id conflict");
  check(tb.paper === false && tb.stake_usd === 5 && tb.mode === "combo", "copy into: the target keeps its LIVE mode and stake");
  check(!!slipOf(r.body.book, "mg-a") && slipOf(r.body.book, "mg-a").legs.length === 2, "copy into: the source is kept");
  check(r.body.book.rev === revBefore + 1, "copy into: exactly one book write");
  r = await call("POST", "merge", { from: "mg-a", to: "mg-b" });
  check(r.status === 200 && r.body.merge.added === 0 && r.body.merge.skipped === 2, "copy into again: nothing added twice");

  await mk("mg-c", [leg(L4, "over", 40), leg(L1, "over", 300)]);
  r = await call("POST", "merge", { from: "mg-c", to: "mg-b", delete_source: true });
  tb = slipOf(r.body.book, "mg-b");
  check(r.status === 200 && r.body.merge.added === 1 && r.body.merge.skipped === 1 && r.body.merge.deleted === "mg-c" && !slipOf(r.body.book, "mg-c") && tb.legs.length === 4, "merge into: legs copied and the source deleted in the same write");

  r = await call("POST", "merge", { from: "mg-a", to: "mg-a" });
  check(r.status === 400 && r.body.code === "same_slip", "merge into itself -> 400");
  r = await call("POST", "merge", { from: "mg-a" });
  check(r.status === 400, "merge without 'to' -> 400");
  r = await call("POST", "merge", { from: "mg-a", to: "no-such-slip" });
  check(r.status === 404 && r.body.code === "gone", "merge into a missing slip -> 404");
  check((await call("POST", "merge", { from: "mg-a", to: "mg-b" }, prodCtx("merge"), {})).status === 401, "merge without passcode -> 401");

  // submitting guard
  tb = slipOf(await book(), "mg-b");
  const clm = await call("POST", "claim", { id: "mg-b", rev: tb.rev });
  check(clm.status === 200, "setup: target claimed (submitting)");
  r = await call("POST", "merge", { from: "mg-a", to: "mg-b", delete_source: true });
  check(r.status === 409 && r.body.code === "submitting" && !!slipOf(await book(), "mg-a"), "merge into a slip being sent -> 409 submitting, source kept");
  r = await call("POST", "merge", { from: "mg-b", to: "mg-a" });
  check(r.status === 409 && r.body.code === "submitting", "copy from a slip being sent -> 409 submitting");
  await call("POST", "release", { id: "mg-b", slip_id: clm.body.claim.slip_id });

  // sent guard
  tb = slipOf(await book(), "mg-b");
  const cl2 = await call("POST", "claim", { id: "mg-b", rev: tb.rev });
  await call("POST", "done", { id: "mg-b", slip_id: cl2.body.claim.slip_id, outcome: "received" });
  r = await call("POST", "merge", { from: "mg-a", to: "mg-b" });
  check(r.status === 409 && r.body.code === "sent", "copy into a sent slip -> 409 sent");

  // 200-leg cap
  await mk("mg-big", fake(150, "big"));
  await mk("mg-src", fake(60, "src"));
  r = await call("POST", "merge", { from: "mg-src", to: "mg-big", delete_source: true });
  check(r.status === 422 && r.body.code === "too_many_legs" && slipOf(await book(), "mg-big").legs.length === 150 && !!slipOf(await book(), "mg-src"), "merge past 200 legs -> 422, nothing changed, source kept");
  await mk("mg-ok", fake(50, "ok"));
  r = await call("POST", "merge", { from: "mg-ok", to: "mg-big", delete_source: true });
  check(r.status === 200 && slipOf(r.body.book, "mg-big").legs.length === 200 && !slipOf(r.body.book, "mg-ok"), "merge to exactly 200 legs is allowed");
  for (const id of ["mg-a", "mg-b", "mg-big", "mg-src"]) await call("POST", "delete", { id });
}

await server.stop();
if (errs.length) { console.error(`\n${errs.length} FAILED`); process.exit(1); }
console.log("\nall slip_draft checks passed");
process.exit(0);
