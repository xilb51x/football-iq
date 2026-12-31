// Dec 26 2026 (James): "a submit all button and no more pop up warnings". slips.js 1.4 / autoslip.js 2.0.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const rd = f => fs.readFileSync(new URL(`../web/${f}`, import.meta.url), "utf8");
const code = rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "");
const document = { getElementById: () => null, querySelector: () => ({ value: "combo" }), querySelectorAll: () => [],
  createElement: () => ({ append() {}, setAttribute() {}, click() {}, remove() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }),
  createTextNode: t => ({ textContent: t }), addEventListener() {}, body: { append() {} } };
let confirms = 0;
const c = vm.createContext({ console, crypto: globalThis.crypto, document, URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, Blob, setTimeout, clearTimeout, confirm: () => { confirms++; return false; },
  localStorage: { getItem: () => "", setItem() {}, removeItem() {} }, fetch: async () => ({ ok: false, status: 500 }) });
vm.runInContext(code, c);
vm.runInContext(`S.slate = { season: 2026, week: 16, games: [] };
  S.games.set("2026_16_TB_ATL", { game_id: "2026_16_TB_ATL", away: "TB", home: "ATL", kickoff_et: "2099-12-27 13:00:00-05:00" });
  for (const [id, stat, p] of [["a", "rec yds", 60], ["b", "receptions", 5], ["c", "rush yds", 70]])
    S.lines.set(id, { line_id: id, game_id: "2026_16_TB_ATL", team: "TB", player: "P" + id, stat, floor: p * 0.6, prediction: p, ceiling: p * 1.5 });`, c);
let n = 0;
const mk = (ids, extra) => vm.runInContext(`({ legs: ${JSON.stringify(ids)}.map(([id, t]) => snapOf(S.lines.get(id), "under", t, "under")), mode: "combo", stake_usd: 0.5, season: 2026, week: 16, status: "open", ...${JSON.stringify(extra || {})} })`, c);
c.__list = [mk([["a", 90], ["b", 8]], { id: "ok" }), mk([["a", 90]], { id: "one-leg" }), mk([["a", 90], ["c", 100]], { id: "sent", status: "sent" }), mk([], { id: "empty" })];
const ids = vm.runInContext("sendAllReady(__list).map(s => s.id)", c);
assert.deepEqual([...ids], ["ok"], "only slips Send would accept"); n++;
// a LIVE slip sent through Submit all never asks; a single Send still asks
c.__sl = mk([["a", 90], ["b", 8]], { id: "s1", paper: false, name: "Test" });
vm.runInContext(`B.slips.push(__sl)`, c);
const run = o => vm.runInContext(`submit("s1", ${JSON.stringify(o)})`, c);
await run({ noConfirm: true }); assert.equal(confirms, 0, "Submit all: no pop-up"); n++;
vm.runInContext(`(() => { const s = B.slips.find(x => x.id === "s1"); s.status = "open"; s.sent = null; B.sending.clear(); })()`, c);
await run(undefined); assert.equal(confirms, 1, "single Send: pop-up kept"); n++;
assert.match(rd("autoslip.js"), /quickSubmit\(sl\.id, \{ noConfirm: true \}\)/); n++;
assert.match(rd("index.html"), /id="qsSendAll"/); n++;
assert.equal(vm.runInContext("SLIPS_JS_VERSION", c), "1.7"); n++;
console.log(`slip_send_all_test: ${n} checks passed`);
