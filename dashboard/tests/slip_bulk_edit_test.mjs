// Dec 31 2026 (James): "a button so I can switch all slips to live and adjust all slips price ... bulk editing", keeping the
// per-slip toggle and stake. slips.js 1.7: bulkSetPaper / bulkSetStake / bulkBar. Bulk edits never send; LIVE asks once.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const rd = f => fs.readFileSync(new URL(`../web/${f}`, import.meta.url), "utf8");
const code = rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "");
const toastEl = { hidden: true };
const document = { getElementById: id => (id === "toast" ? toastEl : null), querySelector: () => ({ value: "combo" }), querySelectorAll: () => [], activeElement: null,
  createElement: () => ({ append() {}, setAttribute() {}, click() {}, remove() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }),
  createTextNode: t => ({ textContent: t }), addEventListener() {}, body: { append() {} } };
const asked = []; let answer = true, fetches = 0;
const c = vm.createContext({ console, crypto: globalThis.crypto, document, URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} }, Blob, setTimeout, clearTimeout,
  confirm: m => { asked.push(m); return answer; },
  localStorage: { getItem: () => "", setItem() {}, removeItem() {} }, fetch: async () => { fetches++; return { ok: false, status: 500 }; } });
vm.runInContext(code, c);
// Shaped like James's Week 17 queue (Dec 31 screenshot): 5 Medium BAL@CIN slips, paper, $0.50 each, plus one already sent.
vm.runInContext(`S.slate = { season: 2026, week: 17, games: [] };
  S.games.set("2026_17_BAL_CIN", { game_id: "2026_17_BAL_CIN", away: "BAL", home: "CIN", kickoff_et: "2099-12-31 20:15:00-05:00" });
  for (const [id, stat, p] of [["a", "receptions", 4], ["b", "rec yds", 40], ["c", "rush yds", 70]])
    S.lines.set(id, { line_id: id, game_id: "2026_17_BAL_CIN", team: "BAL", player: "P" + id, stat, floor: p * 0.6, prediction: p, ceiling: p * 1.5 });`, c);
const mk = (id, extra) => vm.runInContext(`({ id: ${JSON.stringify(id)}, name: "Medium · BAL@CIN (${id})", rev: 3, legs: [snapOf(S.lines.get("a"), "under", 3, "under"), snapOf(S.lines.get("b"), "over", 10, "over")],
  mode: "combo", paper: true, stake_usd: 0.5, season: 2026, week: 17, status: "open", dirty: false, edit: 0, ...${JSON.stringify(extra || {})} })`, c);
c.__list = ["m1", "m2", "m3", "m4", "m5"].map(id => mk(id)).concat([mk("old", { status: "sent", sent: { slip_id: "x", at: "2026-12-30T20:00:00Z" } })]);
vm.runInContext(`B.slips = __list; B.ready = true;`, c);
const get = id => vm.runInContext(`B.slips.find(s => s.id === ${JSON.stringify(id)})`, c);
const open5 = () => ["m1", "m2", "m3", "m4", "m5"].map(get);
let n = 0;

// 1. LIVE asks once, with count and total; cancel changes nothing
answer = false;
assert.equal(vm.runInContext("bulkSetPaper(false)", c), 0); n++;
assert.equal(asked.length, 1); assert.match(asked[0], /Switch 5 queued slips to LIVE\? Total stake \$2\.50/); assert.match(asked[0], /Nothing is sent until you tap Submit/); n++;
assert.ok(open5().every(s => s.paper === true && !s.dirty), "cancel: all still paper, nothing marked to save"); n++;

// 2. OK: every open slip LIVE, marked dirty for the shared save; the sent slip is untouched; nothing sent
answer = true;
assert.equal(vm.runInContext("bulkSetPaper(false)", c), 5); n++;
assert.ok(open5().every(s => s.paper === false && s.dirty && s.edit === 1 && s.status === "open"), "all live + dirty"); n++;
assert.equal(get("old").paper, true); assert.equal(get("old").status, "sent"); n++;
assert.equal(fetches, 0, "bulk edit sends nothing (no intake call; saves are debounced through queueSync)"); n++;

// 3. bulk stake while LIVE asks with the new real-money total; cancel keeps old stakes
answer = false; asked.length = 0;
assert.equal(vm.runInContext("bulkSetStake(5)", c), 0); n++;
assert.match(asked[0], /Set \$5 on 5 slips\? 5 LIVE slips then total \$25\.00/); n++;
assert.ok(open5().every(s => s.stake_usd === 0.5)); n++;
answer = true;
assert.equal(vm.runInContext("bulkSetStake(5)", c), 5); n++;
assert.ok(open5().every(s => s.stake_usd === 5) && get("old").stake_usd === 0.5); n++;

// 4. back to paper: no pop-up; then a custom stake on paper slips: no pop-up, rounded to cents
asked.length = 0;
assert.equal(vm.runInContext("bulkSetPaper(true)", c), 5); n++;
assert.equal(vm.runInContext(`bulkSetStake("1.234")`, c), 5); n++;
assert.equal(asked.length, 0, "paper changes never ask"); n++;
assert.ok(open5().every(s => s.paper === true && s.stake_usd === 1.23)); n++;

// 5. bad stake refused; a slip being sent is left alone; per-slip toggle still works on its own
assert.equal(vm.runInContext(`bulkSetStake("0")`, c), 0); n++;
assert.equal(vm.runInContext(`bulkSetStake("abc")`, c), 0); n++;
vm.runInContext(`B.sending.add("m5")`, c);
assert.equal(vm.runInContext("bulkSetStake(10)", c), 4); n++;
assert.equal(get("m5").stake_usd, 1.23); n++;
vm.runInContext(`B.sending.clear(); togglePaper(B.slips.find(s => s.id === "m2"))`, c);
assert.equal(get("m2").paper, false); assert.equal(get("m1").paper, true); n++;

// 5b. with sync on, every changed slip goes through the same debounced save as a single edit (queueSync -> pushSlip)
vm.runInContext(`S.config.intake_url = "/api/slips"; S.sample = false; B.timers.clear();`, c);
c.localStorage.getItem = k => (k === "fiq.slipPasscode" ? "test-pass" : "");
assert.equal(vm.runInContext("bulkSetStake(25)", c), 5); n++;
assert.deepEqual([...vm.runInContext("[...B.timers.keys()].sort()", c)], ["m1", "m2", "m3", "m4", "m5"], "one queued save per changed slip"); n++;
vm.runInContext(`for (const t of B.timers.values()) clearTimeout(t); B.timers.clear();`, c);
c.localStorage.getItem = () => "";

// 6. the per-slip controls are still in slipCard; the bar lives under the queue bar
const sj = rd("slips.js"), html = rd("index.html");
assert.match(sj, /seg\("Paper or live", \[\["paper", "Paper"\], \["live", "Live", "livebtn"\]\]/); n++;
assert.match(sj, /for \(const v of \[0\.5, 5, 10, 25\]\) srow\.append\(el\("button", \{ class: `qchip\$\{sl\.stake_usd === v/); n++;
assert.match(html, /id="qsBulk"[^>]*>\s*<\/div>\s*<div id="qsList"/); n++;
assert.doesNotMatch(sj.slice(sj.indexOf("function bulkTargets"), sj.indexOf("function renderBulk")), /submit\(|quickSubmit|submitAllOpen/, "bulk code never calls a send"); n++;
assert.equal(vm.runInContext("SLIPS_JS_VERSION", c), "1.8"); n++;
console.log(`slip_bulk_edit_test: ${n} checks passed`);
