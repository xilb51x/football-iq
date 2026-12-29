// Dec 20 2026: the page picks up a new published slate by itself (app.js checkSlate, every 2 min) and re-picks open
// Quick slips that the page built (autoslip.js v1.6 autoRefreshSlips). Hand-edited and sent slips are left alone.
import assert from "node:assert/strict"; import fs from "node:fs"; import vm from "node:vm";
const rd = f => fs.readFileSync(new URL(`../web/${f}`, import.meta.url), "utf8");
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
// ---- pure parts
new Function(rd("kalshi_combo.js"))(); new Function(rd("autoslip.js"))();
const A = globalThis.__FIQ_AUTO;
ok(A.AUTO_VERSION === "2.2", "autoslip v2.2");
ok(JSON.stringify(A.parseAutoName("High chance · all games (2/5)")) === JSON.stringify({ tier: "high", where: "all games", part: 2, parts: 5 }), "parses a split tier slip");
ok(A.parseAutoName("Medium · CHI@BUF (2)").tier === "medium" && A.parseAutoName("Medium · CHI@BUF (2)").part === 1, "parses a single-game tier slip with a duplicate-name suffix");
ok(A.parseAutoName("Stack: Shootout (51 projected points) KC@BUF").stack === "shootout", "parses a stack");
ok(A.parseAutoName("Slip 4") === null, "a hand slip is not a Quick slip");
const line = id => ({ line_id: id, game_id: "g", team: "BUF", player: id, stat: "rec yds" });
const picks = ids => ids.map(id => ({ line: line(id), side: "over", t: 40, p: 0.8 }));
const snaps = ids => ids.map(id => ({ line_id: id, side: "over", threshold: 40 }));
const games = [{ game_id: "g", away: "CHI", home: "BUF" }];
const build = gid => ({ ready: true, note: "", tiers: { high: { legs: picks(gid ? ["a", "c"] : ["a", "b", "c"]), parts: null } }, stacks: [] });
const mk = (name, legs, extra = {}) => ({ name, legs: snaps(legs), status: "open", auto_sig: A.autoLegSig(snaps(legs)), ...extra });
const slips = [mk("High chance · CHI@BUF", ["a", "b"]), mk("High chance · all games", ["a"]),
  { ...mk("High chance · CHI@BUF (2)", ["a", "b"]), legs: snaps(["a"]) },   // edited by hand after it was built
  mk("High chance · CHI@BUF (3)", ["a", "b"], { status: "sent" }), { ...mk("Slip 7", ["a"]) }];
const out = A.autoRefreshCore(slips, games, build);
ok(out.length === 2, `re-picks the 2 untouched open Quick slips (got ${out.length})`);
ok(out[0].legs.map(x => x.line.line_id).join() === "a,c" && out[1].legs.map(x => x.line.line_id).join() === "a,b,c", "new legs from the new slate, per scope");
// ---- page: checkSlate pulls a new slate and re-picks
const slateA = { season: 2026, week: 15, generated_at: "2026-12-20T15:00:00Z", export_version: "x", games: [{ game_id: "g", away: "CHI", home: "BUF", kickoff_et: "2099-12-20 13:00:00" }], lines: [] };
const slateB = { ...slateA, generated_at: "2026-12-20T16:30:00Z" };
let served = slateA, calls = [];
const document = { hidden: false, getElementById: id => (id === "quickSlips" ? null : { textContent: "", hidden: true, append() {}, addEventListener() {}, classList: { add() {}, remove() {}, toggle() {} } }), querySelector: () => null, querySelectorAll: () => [],
  createElement: () => ({ append() {}, setAttribute() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }), createTextNode: t => ({ textContent: t }), addEventListener() {} };
const c = vm.createContext({ console, crypto: globalThis.crypto, document, localStorage: { getItem: () => "", setItem() {}, removeItem() {} },
  fetch: async url => { calls.push(url); const meta = /meta=1/.test(url); return { ok: true, status: 200, json: async () => (meta ? { generated_at: served.generated_at, export_version: served.export_version, week: served.week } : served) }; } });
vm.runInContext(rd("freshness.js") + "\n" + rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "") + "\n" + rd("autoslip.js"), c);
vm.runInContext(`S.slate = __A; applySlateData(S.slate); toast = m => __toasts.push(m); renderBoard = () => {}; renderFilters = () => {}; renderSlip = () => {};
  __FIQ_AUTO.autoRefreshSlips = () => { __refreshed.n++; return 1; };`, Object.assign(c, { __A: slateA, __toasts: [], __refreshed: { n: 0 } }));
ok(vm.runInContext("APP_JS_VERSION", c) === "1.6", "app.js 1.6");
{ const b = JSON.parse(vm.runInContext(`JSON.stringify(stakesBadges({ away: "NE", home: "DEN", stakes: { week: 17, NE: { status: "must_win", record: "8-7", p_playoff: 0.7 }, DEN: { status: "alive" } } }))`, c));
  ok(b.length === 1 && b[0].text === "NE must win" && /70%/.test(b[0].title), "stakes badge: must-win team only (v1.6)");
  ok(vm.runInContext("stakesBadges({ away: 'A', home: 'B' }).length", c) === 0, "no stakes on the slate -> no badge"); }
calls = [];
ok((await vm.runInContext("checkSlate()", c)) === false && c.__refreshed.n === 0 && calls.filter(u => /slate\.json/.test(u)).length === 1 && /meta=1/.test(calls.find(u => /slate/.test(u))), "same slate: only the small meta check, nothing reloaded");
served = slateB;
ok((await vm.runInContext("checkSlate()", c)) === true, "new slate loaded");
ok(vm.runInContext("S.slate.generated_at", c) === slateB.generated_at && c.__refreshed.n === 1, "slate swapped and Quick slips re-picked");
ok(/New projections loaded .*re-picked 1 Quick slip/.test(c.__toasts.at(-1) || ""), "tells you it updated");
ok(typeof vm.runInContext("S.lastCheck", c) === "number", "a good check records the check time");
const fr = vm.runInContext("renderFreshness()", c);
ok(fr && /^Projections updated Sun 11:30 AM ET · checked /.test(fr.text) && fr.stale === false, `header freshness line (${fr && fr.text})`);
console.log(`slate_refresh_test: ${n} checks passed`);
