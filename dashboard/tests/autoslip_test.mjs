// node dashboard/tests/autoslip_test.mjs : quick-slip builder (dashboard/web/autoslip.js, pure part)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
const src = fs.readFileSync(new URL("../web/autoslip.js", import.meta.url), "utf8");
new Function(src)();
const { autoBuild, autoWeather, splitLegs, autoLegBytes, AUTO_VERSION, leanSide, sizeTier, oneDirection, balanceLegs, autoSubmittable, AUTO_BALANCE, AUTO_MAX_SLIPS } = globalThis.__FIQ_AUTO;
const pYes = (l, t) => { const z = (t - 0.5 - l.prediction) / (l.sd || l.prediction * 0.4 + 1); return 1 - 0.5 * (1 + Math.tanh(z * 0.8)); };
const pOver = (l, side, t) => (side === "over" ? pYes(l, t) : 1 - pYes(l, t));   // like app.js legP: under = 1 - over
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
ok(new Set(r.tiers.high.legs.map(x => x.line.line_id)).size === r.tiers.high.legs.length, "one leg per stat line");
for (const k of ["high", "medium", "low"]) ok(new Set(r.tiers[k].legs.map(x => x.line.line_id)).size === r.tiers[k].legs.length, `${k}: one leg per stat line`);
ok(r.tiers.high.legs.every(x => x.side === "over" || x.side === "under"), "every leg carries its side");
// ---- v1.4: all qualifying Kalshi-valid legs, 1 per player+category (NOT 1 per player), no 3-per-game cap, no combined-chance cutoff
ok(AUTO_VERSION === "2.4", "AUTO_VERSION is 2.4");
const qual = lines.filter(l => ladder(l).some(t => pOver(l, "over", t) >= 0.78 || pOver(l, "under", t) >= 0.78)).length;
for (const k of ["high", "medium", "low"]) {
  const t = r.tiers[k];
  ok(new Set(t.legs.map(x => `${x.line.game_id}|${x.line.team}|${x.line.player}|${x.line.stat}`)).size === t.legs.length, `${k}: at most one leg per player+category`);
  ok(globalThis.__FIQ_COMBO.comboConflicts(t.legs).length === 0, `${k}: no leg Kalshi would refuse`);
}
// High keeps all qualifying Kalshi-valid legs (not truncated at 30% combined chance or 3 per game)
const perGameHigh = {}; for (const x of r.tiers.high.legs) perGameHigh[x.line.game_id] = (perGameHigh[x.line.game_id] || 0) + 1;
ok(Object.values(perGameHigh).some(v => v > 3), `High has >3 legs in a game (no 3-per-game cap: ${JSON.stringify(perGameHigh)})`);
ok(r.tiers.high.p < 0.30, `High is not truncated at 30% combined chance (p=${(r.tiers.high.p * 100).toFixed(2)}%)`);
ok(r.tiers.high.legs.length === qual || r.tiers.high.legs.length >= qual - 4, `High keeps all qualifying Kalshi-valid legs (${r.tiers.high.legs.length} of ${qual})`);
// Same player across DIFFERENT categories is allowed (e.g., WR1 rec yds + receptions)
const wr1High = r.tiers.high.legs.filter(x => x.line.game_id === "g1" && x.line.player === "KC WR1");
ok(wr1High.length >= 2 && new Set(wr1High.map(x => x.line.stat)).size === wr1High.length, `same player allowed in multiple categories (KC WR1 has ${wr1High.length} categories)`);
// Same player in SAME category (e.g. O20 rush yds + U100 rush yds) is deduped to 1
const dupSameCat = sizeTier([
  { line: L("g1", "KC", "KC RB1", "rush yds", 55), side: "over", t: 20, p: 0.90 },
  { line: L("g1", "KC", "KC RB1", "rush yds", 55), side: "under", t: 100, p: 0.85 },
  { line: L("g1", "KC", "KC RB1", "rec yds", 25), side: "over", t: 10, p: 0.82 },
]);
ok(dupSameCat.length === 2 && dupSameCat.filter(x => x.line.stat === "rush yds").length === 1 && dupSameCat.some(x => x.line.stat === "rec yds"),
  "same player + same category (O20 + U100 rush yds) deduped to 1 while different category (rec yds) is kept");
// ---- v1.8 (James Dec 22 2026): one direction per player. KC WR: No 25+ rec yds and Yes 2+ receptions never share a slip.
const kcWr = sizeTier([
  { line: L("g1", "KC", "KC WR3", "receptions", 3.2), side: "over", t: 2, p: 0.86 },
  { line: L("g1", "KC", "KC WR3", "rec yds", 30), side: "under", t: 25, p: 0.81 },
  { line: L("g1", "KC", "KC WR3", "anytime TD", 0.2), side: "under", t: 1, p: 0.84 },
  { line: L("g1", "KC", "KC WR4", "rec yds", 12), side: "under", t: 25, p: 0.83 },
  { line: L("g1", "KC", "KC WR4", "receptions", 1.5), side: "under", t: 3, p: 0.80 },
]);
ok(kcWr.some(x => x.line.player === "KC WR3" && x.line.stat === "receptions") && !kcWr.some(x => x.line.player === "KC WR3" && x.line.stat === "rec yds"),
  "KC WR3: Yes 2+ receptions (higher chance) kept; No 25 rec yds (below his 30 projection, a bad game) left out");
ok(kcWr.some(x => x.line.player === "KC WR3" && x.line.stat === "anytime TD"), "KC WR3: No TD (above his 0.2 expected TDs) agrees and stays");
ok(kcWr.filter(x => x.line.player === "KC WR4").length === 2, "KC WR4: two No legs agree, both kept");
const qbMix = oneDirection([
  { line: L("g1", "KC", "KC QB", "pass yds", 250), side: "over", t: 200, p: 0.85 },
  { line: L("g1", "KC", "KC QB", "pass att", 34), side: "under", t: 30, p: 0.83 },
  { line: L("g1", "KC", "KC QB", "completions", 22), side: "under", t: 30, p: 0.82 },
  { line: L("g1", "KC", "KC QB", "rush yds", 20), side: "under", t: 15, p: 0.81 },
  { line: L("g1", "KC", "KC QB", "INT", 0.8), side: "over", t: 1, p: 0.80 },
]);
ok(qbMix.length === 4 && !qbMix.some(x => x.line.stat === "pass att"),
  "QB: Over 200 pass yds kept, No 30 pass att (bad game) out, No 30 completions (no huge game) kept; rushing and INT checked apart");
const rbOk = oneDirection([
  { line: { ...L("g1", "BUF", "BUF RB1", "anytime TD", 1), td_prob: 0.6 }, side: "under", t: 3, p: 0.95 },
  { line: L("g1", "BUF", "BUF RB1", "rush yds", 75), side: "over", t: 25, p: 0.9 },
]);
ok(rbOk.length === 2, "RB: No 3+ TDs and Yes 25+ rush yds agree (normal game), both kept");
const clash = (legs) => { const by = new Map(); for (const x of legs) { if (x.line.stat === "INT") continue; const k = x.line.game_id + x.line.player; const st = (() => {
  const pr = x.line.stat === "anytime TD" && typeof x.line.td_prob === "number" ? -Math.log(1 - x.line.td_prob) : x.line.prediction;
  return x.side === "over" ? (x.t <= pr ? "floor" : "up") : (x.t > pr ? "cap" : "down"); })(); (by.get(k) || by.set(k, new Set()).get(k)).add(st); }
  return [...by.values()].some(s => (s.has("down") && (s.has("floor") || s.has("up"))) || (s.has("up") && s.has("cap"))); };
for (const k of ["high", "medium", "low"]) ok(!clash(r.tiers[k].legs.filter(x => !/QB/.test(x.line.player))), `${k}: no receiver or back has legs betting against each other`);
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
// ---- v1.1: Yes (over) and No (under)
ok(Number(AUTO_VERSION) >= 1.1, "autoslip v1.1+");
const yn = (o) => autoBuild({ lines: o.lines, games: [G("g9", "DAL", "NYG")], strikesFor: o.strikes, pFor: pOver });
// floor 0-1, Kalshi's lowest strike is 2: High takes No (under) on the lowest strike that clears, not a weak Over
const lowLine = { ...L("g9", "DAL", "DAL WR3", "receptions", 0.8), floor: 0, ceiling: 2 };
const other = L("g9", "NYG", "NYG RB1", "rush att", 16);
const rr = yn({ lines: [lowLine, other], strikes: l => (l === lowLine ? [2, 3, 4, 5] : [5, 8, 10, 12, 15, 20, 25, 30]) });
const lowLeg = rr.tiers.high.legs.find(x => x.line === lowLine);
ok(lowLeg && lowLeg.side === "under", "No (under) leg taken when every Over is weak");
ok(lowLeg.t === Math.min(...[2, 3, 4, 5].filter(t => pOver(lowLine, "under", t) >= 0.78)), "No leg is on the lowest strike that clears High (most value)");
ok(lowLeg.p >= 0.78, "No leg clears High");
// a big line where Over clears High: the harder of Yes on the highest clearing strike / No on the lowest
const bigLine = L("g9", "DAL", "DAL RB1", "rush att", 22);
const rb = yn({ lines: [bigLine, other], strikes: () => [5, 8, 10, 12, 15, 20, 25, 30] });
const bigLeg = rb.tiers.high.legs.find(x => x.line === bigLine);
const overT = Math.max(...[5, 8, 10, 12, 15, 20, 25, 30].filter(t => pOver(bigLine, "over", t) >= 0.78));
const underT = Math.min(...[5, 8, 10, 12, 15, 20, 25, 30].filter(t => pOver(bigLine, "under", t) >= 0.78));
ok(bigLeg && bigLeg.side === "over" && bigLeg.t === overT, `v1.5: both clear 78%, High takes Yes ${overT} (not No ${underT})`);
const yesCount = r.tiers.high.legs.filter(x => x.side === "over").length;
const { scriptKeep } = globalThis.__FIQ_AUTO;   // v2.4: Yes legs the game script rule leaves off do not count
const yesLines = lines.filter(l => scriptKeep(games.find(g => g.game_id === l.game_id), l.team, l.stat, "over") && ladder(l).some(t => pOver(l, "over", t) >= 0.78)).length;
ok(yesCount === yesLines, `v1.5: every line with a 78%+ Yes strike takes Yes (${yesCount} of ${yesLines})`);
ok(rb.tiers.high.legs.filter(x => x.line === bigLine).length === 1, "never both Yes and No on one stat line");
// a Yes-only market (only Over clears): Yes on the highest strike that clears
const yesOnly = autoBuild({ lines: [bigLine, other], games: [G("g9", "DAL", "NYG")], strikesFor: () => [5, 8, 10, 12, 15, 20, 25, 30],
  pFor: (l, side, t) => (side === "over" ? pYes(l, t) : Math.min(0.5, 1 - pYes(l, t))) });
ok(yesOnly.tiers.high.legs.find(x => x.line === bigLine).side === "over" && yesOnly.tiers.high.legs.find(x => x.line === bigLine).t === overT, "Yes (over) leg when only Over clears");
// ---- v1.2: best of Yes / No on every tier and every game script
ok(Number(AUTO_VERSION) >= 1.2, "autoslip v1.2+");
const sideOf = (st, side) => r.stacks.find(s => s.kind === st).legs.filter(x => x.side === side);
ok(sideOf("weather", "under").some(x => x.line.stat === "pass yds"), "bad weather stack: No on QB pass yds");
ok(sideOf("weather", "over").some(x => x.line.stat === "rush att"), "bad weather stack: Yes on rush att");
ok(sideOf("shootout", "under").some(x => x.line.stat === "rush att"), "shootout stack: No on rush attempts");
ok(sideOf("script", "under").length >= 1 && sideOf("script", "over").length >= 1, "lopsided-game stack has Yes and No legs");
const scr = r.stacks.find(s => s.kind === "script"), g2 = games[1];
ok(scr.legs.filter(x => x.side === "under").every(x => (x.line.team === g2.winner && x.line.stat === "pass att") || (x.line.team !== g2.winner && x.line.stat === "rush att")),
  "lopsided No legs fit the script (favorite throws less, underdog runs less)");
ok(r.stacks.every(s => s.legs.every(x => x.p >= 0.30)), "every stack leg keeps a real chance");
for (const k of ["medium", "low"]) ok(new Set(r.tiers[k].pool.map(x => x.side)).size === 2, `${k}: lines take Yes or No (both in the pool)`);
// lean: a line the model has under its coin-flip strike gets No in Medium/Low; one over it gets Yes
const strikes = [5, 8, 10, 12, 15, 20, 25, 30];
const leanUnder = L("g9", "DAL", "DAL RB2", "rush att", 11.0), leanOver = L("g9", "NYG", "NYG RB2", "rush att", 14.8);
ok(leanSide(strikes.flatMap(t => ["over", "under"].map(sd => ({ t, side: sd, p: pOver(leanUnder, sd, t) })))) === "under", "lean: No when Yes at the coin-flip strike is under 50%");
ok(leanSide(strikes.flatMap(t => ["over", "under"].map(sd => ({ t, side: sd, p: pOver(leanOver, sd, t) })))) === "over", "lean: Yes when Yes at the coin-flip strike is over 50%");
const rl = autoBuild({ lines: [leanUnder, leanOver], games: [G("g9", "DAL", "NYG")], strikesFor: () => strikes, pFor: pOver });
for (const k of ["medium", "low"]) {
  const u = rl.tiers[k] && rl.tiers[k].legs.find(x => x.line === leanUnder), o = rl.tiers[k] && rl.tiers[k].legs.find(x => x.line === leanOver);
  ok(u && u.side === "under" && o && o.side === "over", `${k}: favored side per line (No ${u && u.t} / Yes ${o && o.t})`);
}
// favored side has no strike in the tier -> the other side is used, the line is not dropped
const oneSide = autoBuild({ lines: [leanOver, leanUnder], games: [G("g9", "DAL", "NYG")], strikesFor: () => strikes,
  pFor: (l, sd, t) => { if (l !== leanOver) return pOver(l, sd, t); const y = t <= 10 ? 0.6 : t === 12 ? 0.48 : 0.1; return sd === "over" ? y : 1 - y; } });   // favors No, but only Yes 60% is Medium
ok(oneSide.tiers.medium && oneSide.tiers.medium.legs.some(x => x.line === leanOver && x.side === "over" && x.p === 0.6), "falls back to the other side when the favored side has no Medium strike");
// ---- v1.3 regression: the CHI@BUF High chance slip Kalshi refused (Swift U120 rush+rec, U60 rec yds, U40 rush yds, U7 rec)
const gB = G("2026_15_CHI_BUF", "BUF", "CHI");
const sw = ["rush+rec yds", "rec yds", "rush yds", "receptions"].map((st, i) => ({ ...L(gB.game_id, "CHI", "D'Andre Swift", st, [70, 28, 42, 3.2][i]) }));
const others = ["BUF WR1", "BUF WR2", "CHI WR1", "CHI TE"].map(p => L(gB.game_id, p.slice(0, 3), p, "rec yds", 45));
const rs = autoBuild({ lines: sw.concat(others), games: [gB], strikesFor: l => (l.stat === "receptions" ? [3, 4, 5, 6, 7, 8] : [10, 20, 25, 30, 40, 50, 60, 75, 80, 100, 120, 150]), pFor: pOver, gameId: gB.game_id });
// Swift can have multiple valid categories (e.g. rec yds + receptions + rush yds), just never a Kalshi-refused duplicate (U120 rush+rec + U60 rec + U40 rush)
ok(rs.tiers.high && rs.tiers.high.legs.filter(x => x.line.player === "D'Andre Swift").length >= 2, "CHI@BUF High chance: Swift keeps multiple non-conflicting categories");
ok(Object.values(rs.tiers).every(t => globalThis.__FIQ_COMBO.comboConflicts(t.legs).length === 0) && rs.stacks.every(s => globalThis.__FIQ_COMBO.comboConflicts(s.legs).length === 0), "CHI@BUF: no tier or stack Kalshi would refuse");
// ---- v1.1: 401 on the Kalshi list -> passcode message
const auth = autoBuild({ lines, games, strikesFor: () => undefined, pFor: pOver, marketsState: "auth" });
ok(auth.ready === false && /slip passcode \(Sync across devices\)/.test(auth.note) && !/still loading/.test(auth.note), "401 says enter the passcode");
ok(/still loading/.test(autoBuild({ lines, games, strikesFor: () => undefined, pFor: pOver, marketsState: "loading" }).note), "loading still says loading");
// ---- v1.1: split under the 64 KB intake cap (347-leg Medium slip)
const many = [];
for (let i = 0; i < 347; i++) many.push({ line: { ...L(`2026_15_T${i % 16}_U${i % 16}`, "KC", `Player Number ${i} Jr.`, "rush+rec yds", 60), floor: 20, ceiling: 110 },
  t: 50 + (i % 7) * 25, p: 0.78 - i * 0.0005, side: i % 3 ? "over" : "under" });
const parts = splitLegs(many);
ok(parts.length === 4, `347 legs -> 4 slips (got ${parts.length})`);
ok(parts.reduce((a, x) => a + x.length, 0) === 347 && parts.flat().every((x, i) => x === many[i]), "every leg kept, highest chance first");
ok(parts.every(x => x.length <= 100), "at most 100 legs per slip");
const body = legs => JSON.stringify({ schema_version: 1, slip_id: "8c2f5e44-1d3a-4c1e-9a77-2b6f0f0e1a11", created_at: new Date().toISOString(), season: 2026,
  week: 15, slate_generated_at: "2026-12-18T12:00:00Z", mode: "combo", paper: true, stake_usd: 5, model_p_combined: 0.0001, same_game_legs: 3,
  note: "Quick slip", legs: legs.map(x => ({ line_id: x.line.line_id, game_id: x.line.game_id, kickoff_et: "2026-12-20 13:00:00-05:00",
    team: x.line.team, player: x.line.player, stat: x.line.stat, side: x.side, threshold: x.t, model_p: +x.p.toFixed(4),
    model: { model_version: "r23-2026-12-18T00:00:00Z-abcdef12", floor: 20, prediction: 60, ceiling: 110, td_prob: null, p_floor: 0.9123, p_pred: 0.5123, p_ceil: 0.1123, calibration_n: 1234 } })) });
const largest = Math.max(...parts.map(x => body(x).length));
ok(largest < 64 * 1024, `each split slip body under 64 KB (largest ${largest} bytes)`);
ok(body(many).length > 64 * 1024, "the unsplit 347-leg slip is over 64 KB (the old failure)");
ok(splitLegs(many, { maxLegs: 1000, maxBytes: 20 * 1024 }).every(x => body(x).length < 24 * 1024), "byte limit splits even without the leg limit");
ok(splitLegs(many.slice(0, 40)).length === 1, "a small slip is not split");
ok(autoLegBytes(many[0]) > 250, "leg size estimate follows the sent leg shape");
const big = autoBuild({ lines: many.map(x => x.line), games: [...new Set(many.map(x => x.line.game_id))].map(id => G(id, "KC", "BUF")),
  strikesFor: () => [10, 25, 50, 75, 100, 125, 150, 200], pFor: pOver });
ok(Object.values(big.tiers).every(t => t.parts.length <= AUTO_MAX_SLIPS && t.parts.every(x => x.length >= 2 && x.length <= 100)), "autoBuild tiers carry up to 5 balanced slips");
// ---- v1.9 (Dec 24 2026, James): balance legs against chance: safer legs -> more legs a slip, riskier -> fewer
const mk = (n, p) => Array.from({ length: n }, (_, i) => ({ line: { line_id: `b${p}_${i}` }, p, t: 1 }));
const hb = balanceLegs(mk(40, 0.9), AUTO_BALANCE.high), mb = balanceLegs(mk(40, 0.66), AUTO_BALANCE.medium), lb = balanceLegs(mk(40, 0.45), AUTO_BALANCE.low);
const prod = s => s.reduce((a, x) => a * x.p, 1);
ok(hb.length === AUTO_MAX_SLIPS && mb.length === AUTO_MAX_SLIPS && lb.length === AUTO_MAX_SLIPS, "each tier makes up to 5 slips");
ok(hb[0].length === 4 && mb[0].length === 2 && lb[0].length === 2, `90% legs -> 4 a slip, 66% -> 2, 45% -> 2 (got ${hb[0].length}, ${mb[0].length}, ${lb[0].length})`);
ok(hb.every(s => prod(s) >= AUTO_BALANCE.high) && mb.every(s => prod(s) >= AUTO_BALANCE.medium), "no slip under its tier's floor (when 2+ legs fit)");
ok(balanceLegs(mk(30, 0.95), AUTO_BALANCE.high)[0].length === 9, "95% legs -> 9 legs a slip (0.95^9 = 63%)");
ok(balanceLegs(mk(1, 0.9), AUTO_BALANCE.high).length === 0, "a single leg makes no slip");
ok(balanceLegs(mk(5, 0.9), AUTO_BALANCE.high).flat().length === 4, "short pool: a leftover single leg is not a slip");
const legsBig = balanceLegs([...mk(3, 0.97), ...mk(10, 0.8)], AUTO_BALANCE.high);
ok(legsBig[0].length === 4 && legsBig[0].slice(0, 3).every(x => x.p === 0.97), "best legs fill the first slip");
ok(Object.values(r.tiers).every(t => t.parts.every(s => s.length >= 2)), "built tiers: every slip has 2+ legs");
const fakeSlips = [{ name: "High chance · all games (1/3)", status: "draft", auto_sig: "x", legs: [{}, {}] }, { name: "High chance · all games (2/3)", status: "sent", auto_sig: "x", legs: [{}, {}] },
  { name: "My own slip", status: "draft", auto_sig: null, legs: [{}, {}] }, { name: "Medium · KC@BUF", status: "draft", auto_sig: "y", legs: [{}] }];
ok(autoSubmittable(fakeSlips).length === 1 && autoSubmittable(fakeSlips)[0].name.endsWith("(1/3)"), "Submit all: open Quick slips only (not sent, not hand-made, 2+ legs)");
// ---- v1.4: Multi-TD (1+, 2+, 3+ TDs, YES and NO) populate across tiers
const tdAtLeast = (tdProb, x) => {
  if (tdProb == null) return null;
  const lam = -Math.log(Math.max(1e-9, 1 - Math.min(0.99, Math.max(0.01, tdProb))));
  let cdf = 0, term = Math.exp(-lam);
  for (let k = 0; k < x; k++) { cdf += term; term *= lam / (k + 1); }
  return Math.min(0.99, Math.max(0.01, 1 - cdf));
};
const pWithTd = (l, side, t) => {
  if (l.stat === "anytime TD") { const y = tdAtLeast(l.td_prob, t); return side === "over" ? y : 1 - y; }
  return pOver(l, side, t);
};
const gTd = G("g_td", "BUF", "CHI");
const tdLines = [
  { ...L(gTd.game_id, "BUF", "James Cook", "anytime TD", 1), td_prob: 0.72 },
  { ...L(gTd.game_id, "BUF", "Josh Allen", "anytime TD", 1), td_prob: 0.68 },
  { ...L(gTd.game_id, "CHI", "D'Andre Swift", "anytime TD", 1), td_prob: 0.35 },
  { ...L(gTd.game_id, "CHI", "DJ Moore", "anytime TD", 1), td_prob: 0.25 },
  L(gTd.game_id, "BUF", "James Cook", "rush yds", 75),
];
const rTd = autoBuild({
  lines: tdLines, games: [gTd],
  strikesFor: l => (l.stat === "anytime TD" ? [1, 2, 3] : [25, 50, 75, 100]),
  pFor: pWithTd, gameId: gTd.game_id,
});
ok(rTd.tiers.high && rTd.tiers.high.legs.some(x => x.line.stat === "anytime TD" && x.t >= 2 && x.side === "under"), "High includes 2+/3+ TD NO legs");
ok(rTd.tiers.low && rTd.tiers.low.legs.some(x => x.line.stat === "anytime TD" && x.t >= 2 && x.side === "over"), "Low includes 2+ TD YES legs");
ok(rTd.tiers.high.legs.filter(x => x.line.player === "James Cook").length === 2, "James Cook has both anytime TD and rush yds in High (different categories)");
ok(Object.values(rTd.tiers).every(t => globalThis.__FIQ_COMBO.comboConflicts(t.legs).length === 0), "TD slips have 0 Kalshi combo conflicts");
console.log(`autoslip_test: ${n} checks passed (split: 347 legs -> ${parts.length} slips, largest body ${largest} bytes, unsplit ${body(many).length})`);
