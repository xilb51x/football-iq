// node dashboard/tests/game_script_test.mjs : autoslip.js v2.4 game script rule (Dec 29 2026)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { scriptKeep, scriptSide, autoEdge, AUTO_SCRIPT, autoBuild, AUTO_VERSION } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(AUTO_VERSION === "2.5" && AUTO_SCRIPT.margin === 6, "v2.4, lopsided = model margin 6+");
const lop = { winner: "DET", margin: 9.5 }, close = { winner: "DET", margin: 2 };
// favorite by 6+: its QB throws less; its own rushing is a coin flip (no rule)
ok(!scriptKeep(lop, "DET", "pass att", "over") && scriptKeep(lop, "DET", "pass att", "under"), "favorite QB: no Yes on pass att, No stays");
ok(scriptKeep(lop, "DET", "rush att", "under") && scriptKeep(lop, "DET", "rush att", "over") && scriptKeep(lop, "DET", "rush+rec yds", "under"), "favorite rushing: both sides stay");
// underdog by 6+: stops running; underdog by 3+: throws more
ok(!scriptKeep(lop, "NYG", "rush att", "over") && !scriptKeep(lop, "NYG", "rush yds", "over"), "underdog: no Yes on rush att / rush yds");
ok(scriptKeep(lop, "NYG", "rush att", "under") && scriptKeep(lop, "NYG", "rush+rec yds", "over") && scriptKeep(lop, "NYG", "receptions", "over"), "underdog: other legs stay");
ok(!scriptKeep(lop, "NYG", "pass att", "under") && scriptKeep(lop, "NYG", "pass att", "over"), "underdog QB by 6+: no No on pass att");
const mid = { winner: "DET", margin: 4 };
ok(!scriptKeep(mid, "NYG", "pass att", "under") && scriptKeep(mid, "NYG", "rush att", "over") && scriptKeep(mid, "DET", "pass att", "over"), "margin 3-6: only the underdog QB rule");
ok(scriptSide(lop, "DET", "pass att") === "under" && scriptSide(lop, "NYG", "rush yds") === "under" && scriptSide(mid, "NYG", "pass att") === "over" && scriptSide(lop, "DET", "rush att") === null, "scriptSide calls");
// close games and missing data: no rule; negative margin counts by size
ok(scriptKeep(close, "DET", "rush att", "under") && scriptKeep(close, "NYG", "rush att", "over") && scriptKeep(close, "NYG", "pass att", "under"), "close game (<3): no rule");
ok(scriptKeep({}, "DET", "pass att", "over") && scriptKeep(null, "NYG", "rush att", "over") && scriptKeep({ winner: "DET", margin: null }, "NYG", "rush att", "over"), "no margin/winner: every leg kept");
ok(!scriptKeep({ winner: "DET", margin: -7 }, "NYG", "rush att", "over"), "margin sign does not matter, its size does");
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
ok(!all.some(x => x.line.team === "DET" && x.line.stat === "pass att" && x.side === "over"), "no favorite pass att Yes in any tier");
ok(!all.some(x => x.line.team === "NYG" && x.line.stat === "rush att" && x.side === "over"), "no underdog rush att Yes in any tier");
ok(!all.some(x => x.line.stat === "pass TD" && x.side === "over"), "no pass TD Yes in any tier");
// ---- Script edge slips
const games2 = [games[0], { game_id: "g2", home: "KC", away: "LV", winner: "KC", margin: 7, total_pts: 44, why: { text: "dome" } }, { game_id: "g3", home: "SF", away: "SEA", winner: "SF", margin: 1, total_pts: 44, why: { text: "dome" } }];
const lines2 = [...lines, ...[["g2", "KC", "KC QB", "pass att", 33.4], ["g2", "LV", "LV RB1", "rush yds", 61], ["g2", "LV", "LV QB", "pass att", 35], ["g3", "SF", "SF QB", "pass att", 33], ["g3", "SEA", "SEA RB1", "rush att", 15]]
  .map(([gid, team, player, stat, prediction]) => ({ line_id: `${gid}|v|${player}|${stat}`, game_id: gid, team, player, stat, prediction }))];
const ladder2 = l => l.stat.includes("yds") ? [25, 50, 60, 62, 75, 100] : [10, 12, 14, 16, 18, 20, 30, 32, 34, 36, 40];
const e = autoEdge({ lines: lines2, games: games2, strikesFor: ladder2, pFor: pOver });
ok(e.ready && !e.note && e.slips.length >= 2, `Script edge makes slips (${e.slips.length})`);
ok(e.slips.every(s => s.length === 2 && s[0].line.game_id !== s[1].line.game_id), "2 legs from different games");
ok(e.legs.every(x => scriptSide(games2.find(g => g.game_id === x.line.game_id), x.line.team, x.line.stat) === x.side), "every leg is on the script side");
ok(!e.legs.some(x => x.line.game_id === "g3"), "close game: no Script edge legs");
const kcq = e.legs.find(x => x.line.player === "KC QB"); ok(kcq && kcq.side === "under" && kcq.t === 34, "strike = lowest listed strike above the projection (33.4 -> 34)");
const lvr = e.legs.find(x => x.line.player === "LV RB1"); ok(lvr && lvr.side === "under" && lvr.t === 62, "underdog rush yds No at 62 (projection 61)");
const lvq = e.legs.find(x => x.line.player === "LV QB"); ok(lvq && lvq.side === "over" && lvq.t === 36, "underdog QB pass att Yes at 36 (projection 35)");
ok(new Set(e.slips.flat().map(x => x.line.line_id)).size === e.slips.flat().length, "each leg on one slip");
ok(autoEdge({ lines: lines2, games: games2, strikesFor: () => undefined, pFor: pOver }).ready === false, "Kalshi list not loaded: not ready");
ok(/two different games/.test(autoEdge({ lines: lines2, games: games2, strikesFor: ladder2, pFor: pOver, gameId: "g2" }).note), "single game: says it needs two games");
const usedAll = new Map(e.legs.map(x => [globalThis.__FIQ_AUTO.autoLegKey(x.line.game_id, x.line.player, x.line.stat, x.side, x.t), 2]));
ok(autoEdge({ lines: lines2, games: games2, strikesFor: ladder2, pFor: pOver, used: usedAll }).legs.length === 0, "legs already on 2 slips are left off");
ok(globalThis.__FIQ_AUTO.parseAutoName("Script edge · all games (2/5)").edge === true, "parseAutoName knows Script edge slips");
console.log(`game_script_test: ${n} checks passed`);
