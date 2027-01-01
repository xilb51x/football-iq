// node dashboard/tests/cushion_rule_test.mjs : autoslip.js v2.5 cushion rule (Dec 31 2026)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { cushionKeep, autoCushion, AUTO_CUSHION, autoBuild, AUTO_VERSION } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(AUTO_VERSION === "2.5" && AUTO_CUSHION.min === 0.20 && AUTO_CUSHION.fromP === 0.55, "v2.5: cushion 0.20 on 55%+ legs");
const wr = { floor: 20, prediction: 60, ceiling: 120 };   // range 100
ok(Math.abs(autoCushion(wr, 40, "over") - 0.20) < 1e-9, "Yes cushion = (prediction - strike) / range");
ok(Math.abs(autoCushion(wr, 90.5, "under") - 0.30) < 1e-9, "No cushion = (strike - 0.5 - prediction) / range");
ok(!cushionKeep(wr, { t: 55, p: 0.80, side: "over" }) && cushionKeep(wr, { t: 40, p: 0.80, side: "over" }), "High Yes right on the projection is out, with room stays");
ok(!cushionKeep(wr, { t: 65, p: 0.60, side: "under" }) && cushionKeep(wr, { t: 85, p: 0.60, side: "under" }), "Medium No too close is out, with room stays");
ok(cushionKeep(wr, { t: 60, p: 0.45, side: "over" }), "Low (under 55%) legs are not touched");
ok(cushionKeep({ floor: null, prediction: 0.4, ceiling: null }, { t: 1, p: 0.85, side: "under" }), "no range (anytime TD): kept");
ok(cushionKeep({ floor: 3, prediction: 3, ceiling: 3 }, { t: 3, p: 0.9, side: "over" }), "zero-width range: kept");
const qbInt = { floor: 0, prediction: 1, ceiling: 2 };
ok(!cushionKeep(qbInt, { t: 1, p: 0.8, side: "over" }), "INT Yes at 1 with projection 1 is out (cushion 0)");
// autoBuild applies it and counts what it left off
const pOver = (l, side, t) => { const z = (t - 0.5 - l.prediction) / (l.prediction * 0.25 + 1), y = 1 - 0.5 * (1 + Math.tanh(z * 0.8)); return side === "over" ? y : 1 - y; };
const games = [{ game_id: "g1", home: "DET", away: "NYG", winner: "DET", margin: 1, total_pts: 44, why: { text: "dome" } }];
const lines = [["DET", "DET WR1", "rec yds", 20, 65, 125], ["NYG", "NYG WR1", "receptions", 2, 5, 9], ["DET", "DET RB1", "rush att", 10, 16, 22]]
  .map(([team, player, stat, floor, prediction, ceiling]) => ({ line_id: `g1|v|${player}|${stat}`, game_id: "g1", team, player, stat, floor, prediction, ceiling }));
const ladder = () => [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80];
const r = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver });
const pool = Object.values(r.tiers).flatMap(t => t.pool);
ok(r.cushion_left > 0, `autoBuild counts legs the rule left off (${r.cushion_left})`);
ok(pool.length > 0, "legs with room are still picked");
ok(pool.every(x => x.p < 0.55 || autoCushion(x.line, x.t, x.side) >= 0.20), "no 55%+ leg in any tier sits inside the cushion");
console.log(`cushion_rule_test: ${n} checks passed`);
