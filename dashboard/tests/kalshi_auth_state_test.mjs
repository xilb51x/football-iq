// Quick slips v1.1 (Dec 18 2026): a 401 from /api/kalshi-strikes sets S.marketsState = "auth" (not "error"), and Quick slips then
// ask for the slip passcode instead of saying the Kalshi list is still loading.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const code = fs.readFileSync(new URL("../web/slips.js", import.meta.url), "utf8") + "\n" +
  fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8").replace(/boot\(\);/g, "") + "\n" +
  fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8");
const document = { getElementById: () => null, querySelector: () => ({ value: "combo" }), querySelectorAll: () => [],
  createElement: () => ({ append() {}, setAttribute() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }),
  createTextNode: t => ({ textContent: t }), addEventListener() {} };
let status = 401, toasts = [];
const c = vm.createContext({ console, crypto: globalThis.crypto, document, localStorage: { getItem: () => "", setItem() {}, removeItem() {} },
  fetch: async () => ({ ok: status === 200, status, json: async () => ({ games: {} }) }) });
vm.runInContext(code, c);
vm.runInContext(`S.slate = { season: 2026, week: 15, games: [] }; S.sample = false; toast = (m, e) => globalThis.__toasts.push(m); renderBoard = () => {};
  S.games.set("2026_15_NYG_DAL", { game_id: "2026_15_NYG_DAL", away: "NYG", home: "DAL", kickoff_et: "2099-12-20 13:00:00-05:00" });
  S.lines.set("l1", { line_id: "l1", game_id: "2026_15_NYG_DAL", team: "DAL", player: "DAL RB1", stat: "rush att", floor: 10, prediction: 16, ceiling: 22 });`, Object.assign(c, { __toasts: toasts }));
let n = 0;
await vm.runInContext("loadStrikes()", c);
assert.equal(vm.runInContext("S.marketsState", c), "auth"); n++;
vm.runInContext("autoRun('high')", c);
assert.match(toasts.at(-1) || "", /Enter your slip passcode \(Sync across devices\) to load Kalshi markets and Quick slips\./); n++;
assert.doesNotMatch(toasts.at(-1) || "", /still loading/); n++;
status = 500;
vm.runInContext("S.marketsState = 'loading'", c);
await vm.runInContext("loadStrikes()", c);
assert.equal(vm.runInContext("S.marketsState", c), "error"); n++;
status = 200;
await vm.runInContext("loadStrikes()", c);
assert.equal(vm.runInContext("S.marketsState", c), "ready"); n++;
status = 401;
await vm.runInContext("loadStrikes()", c);
assert.equal(vm.runInContext("S.marketsState", c), "ready", "a loaded list is kept on a later 401"); n++;
console.log(`kalshi_auth_state_test: ${n} checks passed`);
