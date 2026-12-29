// node dashboard/tests/game_script_test.mjs : autoslip.js v2.4 game script rule (Dec 29 2026)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { scriptKeep, AUTO_SCRIPT, autoBuild, AUTO_VERSION } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(AUTO_VERSION === "2.4" && AUTO_SCRIPT.margin === 6, "v2.4, lopsided = model margin 6+");
const lop = { winner: "DET", margin: 9.5 }, close = { winner: "DET", margin: 3 };
// favorite runs the clock
ok(!scriptKeep(lop, "DET", "rush att", "under") && !scriptKeep(lop, "DET", "rush yds", "under") && !scriptKeep(lop, "DET", "rush+rec yds", "under"), "favorite: no No on rushing");
ok(scriptKeep(lop, "DET", "rush att", "over") && scriptKeep(lop, "DET", "rush+rec yds", "over"), "favorite: Yes on rushing stays");
ok(!scriptKeep(lop, "DET", "pass att", "over") && scriptKeep(lop, "DET", "pass att", "under"), "favorite QB: no Yes on pass att, No stays");
// underdog stops running
ok(!scriptKeep(lop, "NYG", "rush att", "over") && !scriptKeep(lop, "NYG", "rush yds", "over"), "underdog: no Yes on rush att / rush yds");
ok(scriptKeep(lop, "NYG", "rush att", "under") && scriptKeep(lop, "NYG", "rush+rec yds", "over") && scriptKeep(lop, "NYG", "receptions", "over"), "underdog: other legs stay");
// close games and missing data: no rule; negative margin counts by size
ok(scriptKeep(close, "DET", "rush att", "under") && scriptKeep(close, "NYG", "rush att", "over"), "close game: no rule");
ok(scriptKeep({}, "DET", "rush att", "under") && scriptKeep(null, "DET", "pass att", "over") && scriptKeep({ winner: "DET", margin: null }, "DET", "rush att", "under"), "no margin/winner: every leg kept");
ok(!scriptKeep({ winner: "DET", margin: -7 }, "DET", "rush att", "under"), "margin sign does not matter, its size does");
// pass TD Yes is out everywhere; pass TD No stays
ok(!scriptKeep(close, "DET", "pass TD", "over") && !scriptKeep(null, "NYG", "pass TD", "over") && scriptKeep(lop, "DET", "pass TD", "under"), "no Yes on pass TD; No stays");
// autoBuild applies it and counts what it left off
const pOver = (l, side, t) => { const z = (t - 0.5 - l.prediction) / (l.prediction * 0.25 + 1), y = 1 - 0.5 * (1 + Math.tanh(z * 0.8)); return side === "over" ? y : 1 - y; };
const games = [{ game_id: "g1", home: "DET", away: "NYG", winner: "DET", margin: 9, total_pts: 44, why: { text: "dome" } }];
const lines = [["DET", "DET RB1", "rush att", 18], ["NYG", "NYG RB1", "rush att", 14], ["DET", "DET QB", "pass att", 32], ["NYG", "NYG QB", "pass TD", 1.4], ["DET", "DET WR1", "receptions", 6]]
  .map(([team, player, stat, prediction]) => ({ line_id: `g1|v|${player}|${stat}`, game_id: "g1", team, player, stat, prediction }));
const ladder = () => [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 32, 35, 38, 40];
const r = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver });
const all = Object.values(r.tiers).flatMap(t => t.pool);
ok(r.script_left > 0, `autoBuild counts legs the rule left off (${r.script_left})`);
ok(!all.some(x => x.line.team === "DET" && x.line.stat === "rush att" && x.side === "under"), "no favorite rush att No in any tier");
ok(!all.some(x => x.line.team === "NYG" && x.line.stat === "rush att" && x.side === "over"), "no underdog rush att Yes in any tier");
ok(!all.some(x => x.line.stat === "pass TD" && x.side === "over"), "no pass TD Yes in any tier");
console.log(`game_script_test: ${n} checks passed`);
