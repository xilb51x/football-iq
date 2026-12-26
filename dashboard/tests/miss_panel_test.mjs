// Dec 26 2026: "Why we missed" panel text (app.js 1.4, missLines) from grades.json miss_review.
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
let n = 0;
c.__mr = { week: 15, n: 786, below: 0.05, above: 0.14, patterns: ["rec yds: 22% over the ceiling in weeks 13, 14, 15 (target about 10%)"],
  worst_stats: [{ stat: "rush yds", n: 41, below: 0.12, above: 0.24 }], biggest: ["LV Fernando Mendoza rush yds: 70 vs 15-25"],
  legs: { High: { n: 19, hit: 18, expected: 17.4 }, Medium: { n: 0 } } };
const L = vm.runInContext("missLines(__mr)", c);
assert.match(L[0], /Week 15: 786 lines checked\. 5% finished under the floor and 14% over the ceiling/); n++;
assert.ok(L.some(t => t.startsWith("Repeat: rec yds"))); n++;
assert.ok(L.some(t => t === "High slip legs: 18 of 19 hit (model expected 17.4)")); n++;
assert.ok(!L.some(t => t.startsWith("Medium"))); n++;
assert.equal(vm.runInContext("missLines(null).length", c), 0); n++;
assert.equal(vm.runInContext("APP_JS_VERSION", c), "1.4"); n++;
console.log(`miss_panel_test: ${n} checks passed`);
