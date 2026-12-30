// node dashboard/tests/game_winners_test.mjs : Game winners Quick slip (autoslip.js v2.1 autoWinners, pure part)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { autoWinners, AUTO_WIN, AUTO_VERSION, parseAutoName, autoRefreshCore, autoLegSig } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
const G = (id, away, home, extra = {}) => ({ game_id: id, away, home, ...extra });
const W = (gid, team, p) => ({ line_id: `${gid}|game|game winner|${team}|over|1`, game_id: gid, team, player: team, stat: "game winner", side: "over", threshold: 1, model_p: p, kind: "game" });
const games = [G("g1", "BUF", "KC"), G("g2", "GB", "CHI"), G("g3", "NYJ", "MIA"), G("g4", "LV", "DEN"), G("g5", "ARI", "SF", { over: true })];
const lines = [W("g1", "KC", 0.72), W("g1", "BUF", 0.28), W("g2", "CHI", 0.62), W("g2", "GB", 0.38), W("g3", "MIA", 0.53), W("g3", "NYJ", 0.47),
  W("g4", "LV", 0.81), W("g4", "DEN", 0.19), W("g5", "SF", 0.9), W("g5", "ARI", 0.1)];
const pFor = (l, side) => side === "over" ? l.model_p : 1 - l.model_p;
const isOver = g => !!g.over;
ok(AUTO_VERSION === "2.4" && AUTO_WIN.min === 0.60 && AUTO_WIN.weak === 0.65, "v2.4 (game winner rules from v2.1): 60% min, 65% weak");
const r = autoWinners({ gameLines: lines, games, pFor, isOver });
ok(r.legs.map(x => x.team).join() === "LV,KC,CHI", "60%+ picks on the slip, best chance first (road pick LV kept)");
ok(r.left.map(x => x.team).join() === "MIA", "the 53% pick is left off as a coin flip");
ok(r.weak.map(x => x.team).join() === "CHI", "60-65% pick marked weak");
ok(!r.legs.some(x => x.team === "SF"), "a finished game is skipped");
ok(new Set(r.legs.map(x => x.line.game_id)).size === r.legs.length, "one pick per game");
ok(Math.abs(r.p - 0.81 * 0.72 * 0.62) < 1e-9, "slip chance = product of the picks");
ok(globalThis.__FIQ_COMBO.comboConflicts(r.legs).length === 0, "no leg Kalshi would refuse");
const one = autoWinners({ gameLines: lines, games, pFor, isOver, gameId: "g3" });
ok(one.legs.length === 0 && /under a 60% pick/.test(one.note), "single game under 60% -> no slip, says why");
ok(autoWinners({ gameLines: [], games, pFor, isOver }).note !== "", "no game lines -> note");
ok(JSON.stringify(parseAutoName("Game winners · all games")) === JSON.stringify({ winners: true, where: "all games" }), "name parses");
ok(parseAutoName("Game winners · BUF@KC (2)").where === "BUF@KC", "single-game name parses");
// re-pick: an untouched Game winners slip gets the new picks even when the Kalshi player list isn't loaded
const snap = x => ({ line_id: x.line.line_id, side: "over", threshold: 1 });
const sl = { name: "Game winners · all games", status: "open", legs: [snap(r.legs[1])] }; sl.auto_sig = autoLegSig(sl.legs);
const out = autoRefreshCore([sl], games, () => ({ ready: false, note: "loading", winners: r }));
ok(out.length === 1 && out[0].legs.length === 3, "re-pick uses the winners result");
console.log(`game_winners_test: ${n} checks passed`);
