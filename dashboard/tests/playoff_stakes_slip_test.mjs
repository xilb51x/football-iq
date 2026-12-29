// node dashboard/tests/playoff_stakes_slip_test.mjs : autoslip.js v2.2 playoff stakes rules (stakesKeep + autoBuild)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { autoBuild, stakesKeep, AUTO_VERSION } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(AUTO_VERSION === "2.3", "autoslip v2.3");
// rules
ok(stakesKeep(null, 17, "over", 0.9) && stakesKeep({}, 17, "under", 0.9), "no stakes -> keep");
ok(!stakesKeep({ status: "locked" }, 17, "over", 0.9) && !stakesKeep({ status: "locked" }, 18, "under", 0.4), "locked -> no legs");
ok(stakesKeep({ status: "clinched" }, 17, "over", 0.9), "clinched before week 18 -> keep");
ok(!stakesKeep({ status: "clinched" }, 18, "over", 0.9) && stakesKeep({ status: "clinched" }, 18, "under", 0.9), "clinched week 18 -> no overs, unders kept");
ok(!stakesKeep({ status: "must_win" }, 17, "under", 0.80) && !stakesKeep({ status: "must_win" }, 17, "under", 0.55), "must_win -> no unders at 55%+");
ok(stakesKeep({ status: "must_win" }, 17, "under", 0.45) && stakesKeep({ status: "must_win" }, 17, "over", 0.9), "must_win -> low unders and overs kept");
ok(stakesKeep({ status: "out" }, 17, "under", 0.9) && stakesKeep({ status: "alive" }, 18, "over", 0.9), "out / alive -> keep");
// autoBuild end to end
const pYes = (l, t) => { const z = (t - 0.5 - l.prediction) / (l.prediction * 0.4 + 1); return 1 - 0.5 * (1 + Math.tanh(z * 0.8)); };
const pFor = (l, side, t) => (side === "over" ? pYes(l, t) : 1 - pYes(l, t));
const L = (gid, team, player, stat, prediction) => ({ line_id: `${gid}|${player}|${stat}`, game_id: gid, team, player, stat, prediction });
const ladder = l => l.stat.includes("yds") ? [25, 50, 75, 100, 150, 200, 250, 300] : [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40];
const lines = [];
for (const t of ["BUF", "MIA", "NE", "DEN"]) lines.push(L(t === "BUF" || t === "MIA" ? "g1" : "g2", t, `${t} QB`, "pass yds", 240), L(t === "BUF" || t === "MIA" ? "g1" : "g2", t, `${t} RB`, "rush att", 16), L(t === "BUF" || t === "MIA" ? "g1" : "g2", t, `${t} WR`, "rec yds", 65));
const games = (week) => [
  { game_id: "g1", away: "BUF", home: "MIA", winner: "BUF", margin: 3, total_pts: 44, why: { text: "dome" }, stakes: { week, BUF: { status: "locked" }, MIA: { status: "out" } } },
  { game_id: "g2", away: "NE", home: "DEN", winner: "DEN", margin: 3, total_pts: 44, why: { text: "dome" }, stakes: { week, NE: { status: "must_win" }, DEN: { status: "clinched" } } }];
const legs = r => Object.values(r.tiers).flatMap(t => t.pool).concat(r.stacks.flatMap(s => s.legs));
const r17 = autoBuild({ lines, games: games(17), strikesFor: ladder, pFor });
ok(r17.ready && !legs(r17).some(x => x.line.team === "BUF"), "locked BUF: no legs anywhere");
ok(!legs(r17).some(x => x.line.team === "NE" && x.side === "under" && x.p >= 0.55), "must_win NE: no 55%+ unders");
ok(legs(r17).some(x => x.line.team === "DEN" && x.side === "over"), "clinched DEN in week 17 keeps overs");
ok(legs(r17).some(x => x.line.team === "MIA"), "out MIA keeps legs");
ok(r17.stakes_left > 0, "stakes_left counts what the rules left out");
const r18 = autoBuild({ lines, games: games(18), strikesFor: ladder, pFor });
ok(!legs(r18).some(x => x.line.team === "DEN" && x.side === "over"), "clinched DEN in week 18: no overs");
const plain = autoBuild({ lines, games: games(17).map(g => ({ ...g, stakes: undefined })), strikesFor: ladder, pFor });
ok(legs(plain).some(x => x.line.team === "BUF") && plain.stakes_left === 0, "older slate without stakes keeps every leg");
console.log(`playoff_stakes_slip_test: ${n} checks passed`);
