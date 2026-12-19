// Dec 19 2026: Send refuses a combo Kalshi would refuse (slips.js sendBlocker + kalshi_combo.js), the Swift slip case.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const rd = f => fs.readFileSync(new URL(`../web/${f}`, import.meta.url), "utf8");
const code = rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "");
const document = { getElementById: () => null, querySelector: () => ({ value: "combo" }), querySelectorAll: () => [],
  createElement: () => ({ append() {}, setAttribute() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }),
  createTextNode: t => ({ textContent: t }), addEventListener() {} };
const c = vm.createContext({ console, crypto: globalThis.crypto, document, localStorage: { getItem: () => "", setItem() {}, removeItem() {} }, fetch: async () => ({ ok: false, status: 500 }) });
vm.runInContext(code, c);
vm.runInContext(`S.slate = { season: 2026, week: 15, games: [] };
  S.games.set("2026_15_CHI_BUF", { game_id: "2026_15_CHI_BUF", away: "CHI", home: "BUF", kickoff_et: "2099-12-20 20:20:00-05:00" });
  for (const [id, stat, p] of [["s1", "rush+rec yds", 75], ["s2", "rec yds", 30], ["s3", "rush yds", 45]])
    S.lines.set(id, { line_id: id, game_id: "2026_15_CHI_BUF", team: "CHI", player: "D'Andre Swift", stat, floor: p * 0.6, prediction: p, ceiling: p * 1.5 });`, c);
let n = 0;
const mk = ids => vm.runInContext(`({ legs: ${JSON.stringify(ids)}.map(([id, t]) => snapOf(S.lines.get(id), "under", t, "under")), mode: "combo", stake_usd: 0.5, season: 2026, week: 15 })`, c);
c.__sl = mk([["s1", 120], ["s2", 60], ["s3", 40]]);
const why = vm.runInContext("sendBlocker(__sl)", c);
assert.match(why || "", /Kalshi would refuse this combo \(duplicated_legs\)/); n++;
assert.match(why, /D'Andre Swift fewer than 60 rec yds and D'Andre Swift fewer than 40 rush yds already guarantee D'Andre Swift fewer than 120 rush\+rec yds/); n++;
c.__sl = mk([["s1", 120], ["s2", 60]]);
assert.equal(vm.runInContext("sendBlocker(__sl)", c), null); n++;
c.__sl = { ...mk([["s1", 120], ["s2", 60], ["s3", 40]]), mode: "singles" };
assert.equal(vm.runInContext("sendBlocker(__sl)", c), null, "singles are separate orders, no combo check"); n++;
assert.equal(vm.runInContext("SLIPS_JS_VERSION", c), "1.2"); n++;
console.log(`combo_send_block_test: ${n} checks passed`);
