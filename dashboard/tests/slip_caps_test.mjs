// node dashboard/tests/slip_caps_test.mjs : autoslip.js v2.3 caps (Dec 29 2026)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
new Function(fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8"))();
const { autoBuild, balanceLegs, autoUsedLegs, autoLegKey, AUTO_MAX_LEGS, AUTO_LEG_REUSE, AUTO_BALANCE, AUTO_VERSION } = globalThis.__FIQ_AUTO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(AUTO_VERSION === "2.4" && AUTO_MAX_LEGS.high === 4 && AUTO_LEG_REUSE === 2, "v2.3: High max 4 legs, one leg on at most 2 slips");
// ---- High max 4 legs: 92% legs made 7-leg slips under v2.2 (0.92^6 = 61% still cleared the 60% floor)
const mk = (n, p) => Array.from({ length: n }, (_, i) => ({ line: { line_id: `b${p}_${i}` }, p, t: 1 }));
ok(balanceLegs(mk(30, 0.92), AUTO_BALANCE.high)[0].length === 6, "v2.2 rule alone: 92% legs -> 6-leg slips");
const capped = balanceLegs(mk(30, 0.92), AUTO_BALANCE.high, 5, AUTO_MAX_LEGS.high);
ok(capped.length === 5 && capped.every(s => s.length === 4), "capped: 5 slips of 4 legs");
ok(balanceLegs(mk(30, 0.8), AUTO_BALANCE.high, 5, 4).every(s => s.length === 2), "80% legs: the 60% floor still cuts first (2 legs)");
ok(balanceLegs(mk(30, 0.66), AUTO_BALANCE.medium, 5, AUTO_MAX_LEGS.medium ?? Infinity).every(s => s.length === 2), "Medium has no leg cap");
// ---- autoBuild: High parts never over 4 legs
const pYes = (l, t) => { const z = (t - 0.5 - l.prediction) / (l.prediction * 0.2 + 1); return 1 - 0.5 * (1 + Math.tanh(z * 0.8)); };
const pOver = (l, side, t) => (side === "over" ? pYes(l, t) : 1 - pYes(l, t));
const G = (id, home, away) => ({ game_id: id, home, away, winner: home, margin: 3, total_pts: 44, why: { text: "55°F, light wind." } });
const games = [G("g1", "KC", "BUF"), G("g2", "CHI", "GB"), G("g3", "DAL", "NYG")];
const lines = [];
for (const g of games) for (const t of [g.home, g.away]) for (const [p, st, pr] of [["QB", "pass yds", 250], ["QB", "pass att", 34], ["WR1", "rec yds", 70], ["WR1", "receptions", 6], ["RB1", "rush att", 16], ["RB1", "rush yds", 70], ["WR2", "rec yds", 45], ["TE", "receptions", 4]])
  lines.push({ line_id: `${g.game_id}|v|${t} ${p}|${st}`, game_id: g.game_id, team: t, player: `${t} ${p}`, stat: st, prediction: pr });
const ladder = l => l.stat.includes("yds") ? [25, 50, 75, 100, 150, 200, 250, 300] : [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40];
const r = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver });
ok(r.tiers.high && r.tiers.high.parts.length >= 2 && r.tiers.high.parts.every(s => s.length >= 2 && s.length <= 4), `High slips 2-4 legs (got ${r.tiers.high && r.tiers.high.parts.map(s => s.length)})`);
// ---- one leg on at most 2 slips
const key = x => autoLegKey(x.line.game_id, x.line.player, x.line.stat, x.side, x.t);
const first = r.tiers.high.parts[0];
const used = new Map(first.map(x => [key(x), 2]));
const r2 = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver, used });
const keys2 = new Set(r2.tiers.high.legs.map(key));
ok(first.every(x => !keys2.has(key(x))), "legs already on 2 slips are left off");
ok(r2.reuse_left >= first.length, `reuse_left counts them (${r2.reuse_left})`);
const r3 = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver, used: new Map(first.map(x => [key(x), 1])) });
ok(first.every(x => r3.tiers.high.legs.some(y => key(y) === key(x))), "a leg on 1 slip can go on a second");
// ---- autoUsedLegs: what counts
const leg = (player, t, side = "over") => ({ game_id: "g1", player, stat: "rec yds", side, threshold: t });
const slips = [
  { id: "a", status: "sent", sent: { slip_id: "A" }, legs: [leg("KC WR1", 50), leg("KC WR1", 50)] },   // same leg twice in one slip counts once
  { id: "b", status: "sent", sent: { slip_id: "B" }, legs: [leg("KC WR1", 50)] },                        // refused by the bot: no count
  { id: "c", status: "draft", auto_sig: "x", legs: [leg("KC WR1", 50), leg("KC WR1", 75, "under")] },     // open Quick slip
  { id: "d", status: "draft", auto_sig: null, legs: [leg("KC WR1", 50)] },                               // hand-made draft: no count
];
const bot = { A: { status: "settled" }, B: { status: "rejected" } };
const botOf = sl => bot[sl.sent && sl.sent.slip_id] || null;
const u = autoUsedLegs(slips, botOf);
ok(u.get(autoLegKey("g1", "KC WR1", "rec yds", "over", 50)) === 2, "sent + open Quick slip count; refused and hand drafts do not");
ok(u.get(autoLegKey("g1", "kc wr1", "rec yds", "under", 75)) === 1, "side and strike are part of the leg; name case ignored");
ok(autoUsedLegs(slips, botOf, true).get(autoLegKey("g1", "KC WR1", "rec yds", "over", 50)) === 1, "re-pick: open Quick slips are not counted");
console.log(`slip_caps_test: ${n} checks passed`);
