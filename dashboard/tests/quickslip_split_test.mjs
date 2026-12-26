// node dashboard/tests/quickslip_split_test.mjs : tools/quickslip_split.mjs runs the page's own code on a slate + strike list
import assert from "node:assert/strict"; import { execFileSync } from "node:child_process";
const u = p => new URL(p, import.meta.url).pathname;
const out = execFileSync("node", [u("../../tools/quickslip_split.mjs"), u("fixtures/quickslip_slate.json"), u("fixtures/quickslip_strikes.json")], { encoding: "utf8" });
let n = 0;
assert.match(out, /^autoslip \d+\.\d+, scope all upcoming games, 1 games/); n++;
assert.match(out, /high: 4 legs, 2 Yes \/ 2 No/); n++;
assert.match(out, /low: \d+ legs, \d+ Yes \/ \d+ No/); n++;
console.log(`quickslip_split_test: ${n} checks passed`);
