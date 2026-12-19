// node dashboard/tests/slip_status_test.mjs : placed status reaches the page (Dec 18 2026, James: slips placed on Kalshi
// still showed "received"). Pure parts of netlify/lib/slips.mjs and the Sent-card text in web/slips.js.
import assert from "node:assert/strict";
import fs from "node:fs";
import { publicSlip, publicSlipList, parseIdList, PLACED_STATUSES } from "../netlify/lib/slips.mjs";
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
const legs = [{ line_id: "L1", player: "Pat Test", stat: "rec yds", side: "over", threshold: 50 },
  { line_id: "L2", player: "Sam Test", stat: "rush att", side: "under", threshold: 15 }];
const row = (status, mode, result = null, extra = {}) => ({ slip_id: "11111111-2222-3333-4444-555555555555", created_at: "2026-12-18T22:00:00Z",
  paper: false, mode, stake_usd: 0.5, status, slip_json: { legs }, result_json: result, ...extra });
// combo placed with no per-leg results: legs show placed, not "received"
let v = publicSlip(row("placed", "combo", { message: "placed" }));
ok(v.status === "placed" && v.legs.every(l => l.status === "placed"), "combo placed, no leg results -> every leg placed");
// combo with leg results keeps them
v = publicSlip(row("placed", "combo", { legs: [{ line_id: "L1", status: "placed" }, { line_id: "L2", status: "placed" }] }));
ok(v.legs.map(l => l.status).join() === "placed,placed", "leg results kept");
// singles: fully placed slip -> legs placed; partially placed -> legs without a result stay received
ok(publicSlip(row("placed", "singles")).legs.every(l => l.status === "placed"), "singles placed, no leg results -> legs placed");
v = publicSlip(row("partially_placed", "singles", { legs: [{ line_id: "L1", status: "placed" }] }));
ok(v.legs[0].status === "placed" && v.legs[1].status === "received", "singles partial: only the reported leg is placed");
// still waiting: received stays received
ok(publicSlip(row("received", "combo")).legs.every(l => l.status === "received"), "received slip -> legs received");
ok(publicSlip(row("matching", "combo")).legs.every(l => l.status === "received"), "matching slip -> legs received");
// bot words for placed
ok(PLACED_STATUSES.has("filled") && PLACED_STATUSES.has("executed") && PLACED_STATUSES.has("placed"), "filled / executed count as placed");
ok(publicSlip(row("filled", "combo")).legs.every(l => l.status === "filled"), "combo filled -> legs filled");
// rejected combo: legs show rejected
ok(publicSlip(row("rejected", "combo", { message: "no quote" })).legs.every(l => l.status === "rejected"), "combo rejected -> legs rejected");
// updated_at passes through when the bot writes it
ok(publicSlip(row("placed", "combo", null, { updated_at: "2026-12-18T22:05:00Z" })).updated_at === "2026-12-18T22:05:00Z", "updated_at shown");
// no prices or tickers leak through
ok(!/price|ticker|KXNFL/i.test(JSON.stringify(publicSlip(row("placed", "combo", { message: "placed", legs: [] , ticker: "KXNFL-X", price: 0.4 })))), "no prices or tickers");
// ids list
ok(parseIdList("") .length === 0 && parseIdList(null).length === 0, "no ids -> old newest-first list");
ok(parseIdList("11111111-2222-3333-4444-555555555555, 11111111-2222-3333-4444-555555555555,abcdefgh").length === 2, "ids deduped and trimmed");
ok(parseIdList("bad id!") === null && parseIdList(Array(101).fill(0).map((_, i) => `slip-${String(i).padStart(4, "0")}`).join(",")) === null, "bad or too many ids -> null (400)");
ok(publicSlipList([row("placed", "combo")], 1).length === 1, "list helper unchanged");
// page: Sent card text and the status call
const src = fs.readFileSync(new URL("../web/slips.js", import.meta.url), "utf8");
const fn = new Function(src.match(/function sentStatusText[\s\S]*?\n}\n/)[0] + "; return sentStatusText;")();
ok(fn({ status: "placed" }, { outcome: "received" }) === "placed", "bot status wins over the send-time answer");
ok(fn({ status: "filled" }, {}) === "placed" && fn({ status: "partially_placed" }, {}) === "partially placed", "bot words shown plainly");
ok(fn(null, { outcome: "received" }) === "sent, checking status", "no bot status yet -> not shown as 'received'");
ok(/\/api\/slips\?ids=/.test(src) && !/\/api\/slips\?limit=100/.test(src), "Sent section asks for its own slips by id, not the newest 100");
const app = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
ok(/st === "filled" \|\| st === "executed"\) return \{ cls: "st-placed"/.test(app), "My bets badge reads filled / executed as Placed");
console.log(`slip_status_test: ${n} checks passed`);
