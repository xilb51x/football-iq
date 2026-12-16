// node dashboard/tests/autoslip_test.mjs : quick-slip builder (dashboard/web/autoslip.js, pure part)
import fs from "node:fs"; import assert from "node:assert/strict";
const src = fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8");
new Function(src)();
const { autoBuild, autoWeather } = globalThis.__FIQ_AUTO;
const pOver = (l, side, t) => { const z = (t - 0.5 - l.prediction) / (l.sd || l.prediction * 0.4 + 1); return 1 - 0.5 * (1 + Math.tanh(z * 0.8)); };
const G = (id, home, away, extra = {}) => ({ game_id: id, home, away, winner: home, margin: 3, total_pts: 44, why: { text: "55°F, light wind, almost no chance of precipitation." }, ...extra });
const L = (gid, team, player, stat, prediction) => ({ line_id: `${gid}|v|${player}|${stat}`, game_id: gid, team, player, stat, prediction });
const games = [G("g1", "KC", "BUF", { total_pts: 51 }), G("g2", "CHI", "GB", { margin: 9, why: { text: "28°F, very windy, 70-90% chance of snow." } })];
const lines = [];
for (const [gid, tms] of [["g1", ["KC", "BUF"]], ["g2", ["CHI", "GB"]]]) for (const t of tms) {
  lines.push(L(gid, t, `${t} QB`, "pass yds", 250), L(gid, t, `${t} QB`, "pass att", 34), L(gid, t, `${t} QB`, "INT", 0.8),
    L(gid, t, `${t} WR1`, "rec yds", 70), L(gid, t, `${t} WR1`, "receptions", 5.5), L(gid, t, `${t} RB1`, "rush att", 15), L(gid, t, `${t} WR2`, "rec yds", 45));
}
const ladder = l => l.stat === "INT" ? [1, 2] : l.stat.includes("yds") ? [25, 50, 75, 100, 150, 200, 250, 300] : [2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40];
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
// Kalshi not loaded -> nothing built
ok(autoBuild({ lines, games, strikesFor: () => undefined, pFor: pOver }).ready === false, "no market list -> not ready");
const r = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver });
ok(r.ready && r.scope === "all", "all-games scope");
for (const k of ["high", "medium", "low"]) ok(r.tiers[k] && r.tiers[k].legs.length >= 2, `tier ${k} built`);
ok(r.tiers.high.legs.every(x => x.p >= 0.78), "high legs >= 78%");
ok(r.tiers.low.legs.every(x => x.p >= 0.30 && x.p < 0.55), "low legs 30-55%");
ok(r.tiers.high.legs.every(x => ladder(x.line).includes(x.t)), "only listed strikes");
ok(new Set(r.tiers.high.legs.map(x => x.line.line_id)).size === r.tiers.high.legs.length, "one strike per line");
const qual = lines.filter(l => ladder(l).some(t => pOver(l, "over", t) >= 0.78)).length;
ok(r.tiers.high.legs.length === qual, `no leg limit: every qualifying line (${qual}) is in`);
const kinds = r.stacks.map(s => s.kind).sort();
ok(kinds.includes("weather") && kinds.includes("shootout") && kinds.includes("script"), "weather, shootout and script stacks");
ok(r.stacks.find(s => s.kind === "weather").legs.some(x => x.line.stat === "INT"), "weather stack has an INT leg");
// single game tab
const r2 = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver, gameId: "g1" });
ok(r2.scope === "game" && Object.values(r2.tiers).every(t => t.legs.every(x => x.line.game_id === "g1")), "single game uses only that game");
// no market for a player -> skipped
const r3 = autoBuild({ lines, games, strikesFor: l => (l.player.includes("QB") ? [] : ladder(l)), pFor: pOver });
ok(Object.values(r3.tiers).every(t => t.legs.every(x => !x.line.player.includes("QB"))), "no-market lines skipped");
ok(autoWeather({ why: { text: "Ford Field (FieldTurf, dome) played indoors" } }).bad === false, "dome is not bad weather");
ok(autoWeather({ why: { text: "47°F, light wind, almost no chance of precipitation.\n- Counted somewhere else: Rain or snow (already counted)" } }).bad === false, "boilerplate 'rain or snow' is not weather");
ok(autoWeather({ why: { text: "47°F, light wind, 68-83% chance of light rain." } }).bad === true, "rain chance >= 60% is bad weather");
// locked/over games excluded in all-games mode
const r4 = autoBuild({ lines, games, strikesFor: ladder, pFor: pOver, isLocked: g => g.game_id === "g2" });
ok(Object.values(r4.tiers).every(t => t.legs.every(x => x.line.game_id === "g1")), "kicked-off games left out of all-games mode");
console.log(`autoslip_test: ${n} checks passed`);
