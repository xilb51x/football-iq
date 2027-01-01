// Dec 31 2026 (James: "Why are our slips still stuck in received"): the trade bot's live permission ran out and it skipped
// every slip without a word. slips.js 1.8 flags a sent slip the bot has not touched in 10+ min. Display only.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const rd = f => fs.readFileSync(new URL(`../web/${f}`, import.meta.url), "utf8");
const code = rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "");
const banner = { hidden: true, textContent: "" };
const document = { getElementById: id => (id === "botStuck" ? banner : null), querySelector: () => ({ value: "combo" }), querySelectorAll: () => [], activeElement: null,
  createElement: () => ({ append() {}, setAttribute() {}, click() {}, remove() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }),
  createTextNode: t => ({ textContent: t }), addEventListener() {}, body: { append() {} } };
let fetches = 0;
const c = vm.createContext({ console, crypto: globalThis.crypto, document, URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, Blob, setTimeout, clearTimeout, confirm: () => true,
  localStorage: { getItem: () => "", setItem() {}, removeItem() {} }, fetch: async () => { fetches++; return { ok: false, status: 500 }; } });
vm.runInContext(code, c);
const now = Date.parse("2027-01-01T01:20:00Z");
const sent = (id, at, paper) => ({ id, name: id, legs: [], status: "sent", sent: { slip_id: "x-" + id, at, paper, stake_usd: 0.5, mode: "combo" } });
c.__slips = [sent("a", "2027-01-01T01:07:51Z", false), sent("b", "2027-01-01T01:08:55Z", true), sent("fresh", "2027-01-01T01:15:00Z", false),
  sent("placed", "2027-01-01T01:00:00Z", false), sent("msg", "2027-01-01T01:00:00Z", false)];
vm.runInContext(`B.slips = __slips;
  B.bot.set("x-placed", { status: "placed" });
  B.bot.set("x-msg", { status: "received", message: "waiting for a Kalshi quote" });
  B.bot.set("x-a", { status: "received" });`, c);
let n = 0;
const w = id => vm.runInContext(`botWaitMin(B.slips.find(s => s.id === "${id}"), B.bot.get("x-${id}"), ${now})`, c);
assert.equal(w("a"), 12); n++;
assert.equal(w("b"), 11, "no bot row yet counts as received"); n++;
assert.equal(w("fresh"), 0, "under 10 min is not flagged"); n++;
assert.equal(w("placed"), 0); n++;
assert.equal(w("msg"), 0, "a bot message means the bot is working on it"); n++;
assert.deepEqual([...vm.runInContext(`stuckSent(${now}).map(s => s.id).sort()`, c)], ["a", "b"]); n++;
// banner (real clock: these are hours old by now, so all untouched ones are stuck)
vm.runInContext("renderBotStuck()", c);
assert.equal(banner.hidden, false); assert.match(banner.textContent, /^3 sent slips \(2 LIVE\) waiting on the trade bot/); assert.match(banner.textContent, /Nothing was bought/); n++;
vm.runInContext(`B.bot.set("x-a", { status: "placed" }); B.bot.set("x-b", { status: "paper_filled" }); B.bot.set("x-fresh", { status: "placed" }); renderBotStuck()`, c);
assert.equal(banner.hidden, true, "banner clears once the bot acts"); n++;
assert.equal(fetches, 0, "display only: nothing re-sent"); n++;
assert.match(rd("index.html"), /id="botStuck"/); n++;
assert.equal(vm.runInContext("SLIPS_JS_VERSION", c), "1.8"); n++;
console.log(`slip_bot_stuck_test: ${n} checks passed`);
// advance warning from the bot's lease stamp (bot 2.7.4+), shown 5 days ahead and after it ends
{
  let m = 0;
  const lw = (exp, at) => { vm.runInContext(`B.bot.clear(); ${exp ? `B.bot.set("z", { status: "placed", bot_lease_expiry: "${exp}" })` : ""}`, c); return vm.runInContext(`leaseWarning(${Date.parse(at)})`, c); };
  assert.equal(lw(null, "2027-01-01T00:00:00Z"), ""); m++;
  assert.equal(lw("2027-02-15T23:59:00+00:00", "2027-02-01T00:00:00Z"), "", "more than 5 days out: quiet"); m++;
  assert.match(lw("2027-02-15T23:59:00+00:00", "2027-02-12T12:00:00Z"), /ends Feb 15, 6:59 PM ET \(4 days\)/); m++;
  assert.match(lw("2026-12-31T23:59:46+00:00", "2027-01-01T01:20:00Z"), /ended Dec 31, 6:59 PM ET\. It won't place slips/); m++;
  const lib = fs.readFileSync(new URL("../netlify/lib/slips.mjs", import.meta.url), "utf8");
  assert.match(lib, /out\.bot_lease_expiry = /); m++;
  console.log(`slip_bot_stuck_test lease warning: ${m} checks passed`);
}
