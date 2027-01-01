// Football IQ dashboard: QUICK SLIPS (James, Dec 16 2026). One tap fills a new slip from the model's own chances.
// Loaded after app.js (uses its globals: S, F, $, el, legP, liveStrikesFor, isOver, isLocked, isGameLine) and slips.js
// (createSlip, snapOf, touch, toast). The pure part, autoBuild(), has no DOM and is unit-tested (tests/autoslip_test.mjs).
//
// v1.1 (Dec 18 2026, James): Yes (over) and No (under) on every listed strike, one leg per stat line; a slip too big for the
//   64 KB intake is split into numbered slips (1/N) of at most 100 legs / ~50 KB, highest model chance first; a missing or
//   wrong slip passcode on the Kalshi list says so instead of "still loading".
// v1.2 (Dec 19 2026, James): every tier and every game script takes the best of Yes (over) or No (under) per line.
//   Medium and Low first pick the side the model favors on that line (its side at the listed strike closest to a coin
//   flip), then the tier's strike on that side; only if that side has no strike in the tier do they take the other side.
//   High keeps v1.1 (the harder of Yes on the highest clearing strike / No on the lowest). Game scripts now carry the
//   No legs that fit the script: bad weather = No on both QBs' pass yds; shootout = No on both teams' rush attempts;
//   lopsided game = No on the favorite's pass attempts and the underdog's rush attempts.
// v1.3 (Dec 19 2026, James: "the quick slips have no intelligence behind them ... learn kalshi slips logic that's why our
//   slips are getting rejected"): two CHI@BUF / ATL@WAS High chance slips (42 and 29 legs) were refused by Kalshi with
//   duplicated_legs (Swift U60 rec yds + U40 rush yds already guarantee U120 rush+rec). Now:
//   * every slip goes through kalshi_combo.js (comboFilter): no leg that other legs already decide (Kalshi codes
//     duplicated_legs / conflicting_leg_outcomes);
//   * one leg per player per tier slip, and at most 3 legs per game when building across all games, so a slip is
//     spread over different players instead of five Unders on one receiver;
//   * each tier is sized to a real combined model chance instead of "every line": High stops before the combined
//     chance falls under 30%, Medium under 10%, Low under 3% (best legs first, at least 2 legs). A 42-leg "High
//     chance" slip of 88% legs had a 0.5% combined chance, which is not high chance.
// Rules:
//  * Chances are our model's own (legP = football data only). Kalshi is used ONLY to check that a strike is listed, so every
//    leg is one the market will take. Prices are never read. If the Kalshi list has not loaded, nothing is built.
//  * Scope: every upcoming game, or only the game picked in the game filter (single-game tab).
// v1.4 (Dec 19 2026, James): fixed three v1.3 rules:
//   * dedup is one leg per player per stat category (NOT one leg per player): a player can have legs in different
//     categories (e.g. rush yds + rec yds + anytime TD), but never two legs in the same category (e.g. O20 + U100 rush yds);
//   * removed the 3-per-game cap and the 30%/10%/3% combined-chance leg cutoff so every qualifying Kalshi-valid leg is
//     included and James decides what to prune (splitLegs still splits >100 legs / 50 KB to stay under the 64 KB cap);
//   * added "anytime TD" (1+, 2+, 3+ TDs, Yes and No from KXNFLTD) to AUTO_STATS so multi-TD Yes/No legs populate.
//  * Tiers by our chance for that leg: High >= 78%, Medium 55-78%, Low (upside, toward the ceiling) 30-55%. One strike per player+category; every qualifying Kalshi-valid leg is kept.
//  * Stacks: game-script combos that tend to happen together (shootout, lopsided game, bad weather). The combined chance shown
//    multiplies the legs as if independent; stacked legs move together, so the real chance of a stack is usually higher.
// v1.5 (Dec 20 2026, James: "Yes on 67"): High chance takes the Yes when a line has a Yes strike at 78%+, even when a No
//   also clears (67 lines on live Week 15 data); No only when no Yes clears. Medium/Low unchanged.
// v1.8 (Dec 22 2026, James: "a receiver for KC had No over 25 yards and YES for 2 receptions ... in the same slip ... that doesn't
//   make any sense"): a player's legs in one slip must agree about his game. A No below his projection (betting on a bad game)
//   never sits with a Yes on him, and a Yes above his projection (a big game) never with a No. A receiver's / back's yardage,
//   volume and TD legs are checked together; a QB's passing legs together and his rushing legs together; INT is free. The
//   higher-chance leg wins. Not a leg limit: every leg that agrees stays.
// v1.6 (Dec 20 2026, James: "re updating our legs if it changes the football metrics"): when the page loads a new slate
//   (app.js checkSlate), autoRefreshSlips() rebuilds every OPEN Quick slip the page built (tier, game scope and part read
//   from its name) and swaps in the new legs when they changed. A slip edited by hand is left alone (its legs no longer
//   match what Quick slips built), and sent slips never change (they are orders on Kalshi). Same rules as a fresh tap:
//   no leg limit, Kalshi combo check, High takes Yes when a Yes strike clears 78%.
// v1.9 (Dec 24 2026, James: "Low probability slips should have less legs because the payout should be more. Higher probability
//   legs should have more because the payout is less ... find a balance ... the user can spend as little time in the dashboard
//   as possible"): each tap now makes up to AUTO_MAX_SLIPS balanced slips instead of one giant slip. Legs (best chance first,
//   same filters as before) are added to a slip until one more would take its combined chance under the tier's floor, then the
//   next slip starts. High legs (~88%) make ~5-leg slips that win about 60%; Medium (~66%) ~3 legs, ~35%; Low (~45%) 2 legs,
//   ~20% with the biggest payout. Week 15 slip legs, rebuilt this way: High 22 of 36 slips won (model said 22.9), Medium 13 of 40
//   (16.7), Low 5 of 16 (3.9); the old High slips won 0 of 35 with 11+ legs (backtest/QUICK_SLIPS_BALANCE_20261224.md).
//   "Submit all" sends every open Quick slip in one tap, each through the same checks and LIVE confirmation as Submit.
// v2.1 (Dec 26 2026, James: "add a quick slip for picking game winners and put them all on one slip ... go back and look at
//   data winners to determine the rules for this"): Game winners puts the model's pick in every upcoming game on ONE slip,
//   by these rules from backtest/GAME_WINNERS_BT_20261226.md (walk-forward Elo, 3,876 regular-season games 2012-2026, plus
//   58 published Football IQ picks, weeks 12-15):
//   * picks under 60% stay off: 50-55% picks won 52.5% (886 games), 55-60% won 60.1% (853), a coin flip that halves the slip;
//   * every pick at 60%+ goes on, best chance first: those won 71.3% as legs; the slip of all of them (about 8 legs) won
//     8.9% of 259 weeks vs 6.3% expected. A slip of every game won 1 week in 259;
//   * picks at 60-65% are marked "weak leg" (won 65.1%, the softest legs left on);
//   * home vs road, rest days and division games moved hit rates 1-5 points with no steady direction, so no extra rule.
//   The win chance is the model's own (Phi(margin / 13.5)); Kalshi prices are never read.
// v2.2 (Dec 28 2026, James: "If a team has already clinched a spot they are less likely to play starters ... Wild card teams
//   are hungry ... teams who are out ... will also likely slip"; then "Do due dolligence on this though"): each game in
//   slate.json carries both teams' playoff stakes (football/playoff_stakes.py: locked / clinched / must_win / alive / out).
//   Rules from backtest/LATE_SEASON_FACTORS_20261228.md (snap counts 2021-2026, every Quick slip tier 2023-2026):
//   * locked (in, seed settled): no legs. Their starters played 21% of their usual snaps (35 starter-games, 2022-2024 week 18).
//   * clinched in week 18 (seed still moving): no Yes (over) legs. Starters played 72% of usual snaps, 27% under half.
//     Clinched before week 18: no rule (starters played 95% of usual snaps, the same as every other team).
//   * must_win (a win moves its playoff chance 30+ points): no No (under) legs at 55%+. Their Medium unders hit 2-5 points
//     under the model's chance in every season 2023-2026, and High unders 0-4 points under, while their overs hit over.
//   * out: no rule. Their High legs ran 0-2 points under the model both ways (more swing, not a direction), and dropping
//     them only made the pool smaller.
//   Off switch: slate games without `stakes` (older slates) keep every leg.
// v2.3 (Dec 29 2026, Week 16 grade): two caps. The evidence (real slips and money) is kept private, in box-data-mirror
//   notte/football-trade-bot/reports/SLIP_CAPS_20261229.md; this public file only states the rules.
//   * High chance slips have at most 4 legs (AUTO_MAX_LEGS). Long High slips won less often than the model's own combined
//     chance said; 2-3 leg High slips matched it. Legs of ~91% used to make 7-8 leg slips because 0.91^7 still clears 60%.
//   * one exact leg (player, stat, side, strike) goes on at most 2 slips (AUTO_LEG_REUSE), counting slips already sent
//     (not refused) and open Quick slips. One missed leg used to sink up to 7 slips. This caps how much rides on one leg;
//     it lowers spending and swings, it does not make the legs better.
// v2.4 (Dec 29 2026, James: "find a winning pattern ... think about football"; then "Backtest the rest of the season"):
//   game script. Evidence is private (real slips and money): box-data-mirror notte/football-trade-bot/reports/
//   GAME_SCRIPT_20261229.md and SEASON_BT_20261229.md. On every graded 2026 line, weeks 1-16 (8,926 lines), with each leg a
//   Yes/No at the strike nearest our projection, a team ahead keeps running and stops throwing, and a team behind stops
//   running and throws more; the edge grows with the margin (dog rush No 58% at 3+, 60% at 4+, 63% at 6+, 66% at 8+):
//   * favorite by 6+: no Yes on its QB's pass att (No hit 65%, 69 legs, both halves of the season);
//   * underdog by 6+: no Yes on its rush att or rush yds (No hit 63%, 285 legs, 11 of 16 weeks up);
//   * underdog by 3+: no No on its QB's pass att (Yes hit 59%, 135 legs, both halves);
//   * no Yes on pass TD anywhere (those legs hit far below both our model and Kalshi's price).
//   The favorite's own rushing is a coin flip at its projection (50% of 410), so it gets no rule.
//   "Script edge" Quick slips (autoEdge) build 2-leg slips from only those three legs, across different games: 489 legs
//   hit 62% at the strike next to our projection; random 2-leg slips of them were up 11 of 16 weeks.
//   Off switch: a slate game without margin/winner keeps every leg and makes no Script edge leg.
// v2.5 (Dec 31 2026, James: "keep doing analysis ... target is 100%"; a hit = the stat lands past Kalshi's line on our side):
//   cushion rule. Evidence is private (real slips): box-data-mirror notte/football-trade-bot/reports/
//   KALSHI_LEG_GRADES_20261231.md. Cushion = how far the Kalshi strike sits from our projection, as a share of our own
//   floor-to-ceiling range (Yes: (prediction - strike) / range; No: (strike - 0.5 - prediction) / range). Legs whose strike
//   sits right on top of our projection hit far below their model chance in every graded week (13-16), while legs with room
//   hit near it. So a High or Medium leg (model chance 55%+) needs cushion >= AUTO_CUSHION.min. Chosen on weeks 13-15,
//   checked on week 16. Low (upside) legs and lines with no range (anytime TD) are not touched.
//   Off switch: AUTO_CUSHION.min = -Infinity.
"use strict";
const AUTO_VERSION = "2.5";   // 2.5 (Dec 31 2026): cushion rule for High and Medium legs. 2.4 (Dec 29 2026): game script rule, no pass TD Yes. 2.3 (Dec 29 2026): High slips max 4 legs; one leg on at most 2 slips. 2.2 (Dec 28 2026, James): playoff stakes rules. 2.1: Game winners Quick slip (60%+ picks on one slip). 2.0: Submit all, no pop-ups
const AUTO_WIN = { min: 0.60, weak: 0.65, label: "Game winners" };   // v2.1 rules (backtest/GAME_WINNERS_BT_20261226.md)
const AUTO_BALANCE = { high: 0.60, medium: 0.35, low: 0.20 };   // v1.9: lowest combined model chance one slip of the tier may have
const AUTO_MAX_SLIPS = 5;                                        // v1.9: slips per tap (the best legs first)
const AUTO_MAX_LEGS = { high: 4 };                               // v2.3: most legs one slip of the tier may have
const AUTO_LEG_REUSE = 2;                                        // v2.3: one exact leg on at most this many slips
const AUTO_DEAD = new Set(["rejected", "refused", "cancelled", "canceled", "failed", "error", "expired"]);   // sent slips that hold no legs
// v2.3: one exact leg = game, player, stat, side and strike (line_id changes with every model version, so it is not used)
const autoLegKey = (gid, player, stat, side, t) => `${gid}|${String(player || "").toLowerCase()}|${stat}|${side || "over"}|${Number(t)}`;
const autoPickKey = x => autoLegKey(x.line.game_id, x.line.player, x.line.stat, x.side, x.t);
// v2.3: how many slips each exact leg is already on. slips = every slip on the page (open and sent); botOf(sl) = the bot's
// record for a sent slip. Counts sent slips the bot did not refuse, and open Quick slips (not hand-made drafts) unless
// skipOpen (a re-pick rebuilds the open ones). Pure.
function autoUsedLegs(slips, botOf = () => null, skipOpen = false) {
  const used = new Map();
  for (const sl of slips || []) {
    if (!sl) continue;
    if (sl.status === "sent") { const b = botOf(sl); if (b && AUTO_DEAD.has(String(b.status || "").toLowerCase())) continue; }
    else if (skipOpen || !sl.auto_sig) continue;
    const seen = new Set();
    for (const l of sl.legs || []) { const k = autoLegKey(l.game_id, l.player, l.stat, l.side, l.threshold); if (!seen.has(k)) { seen.add(k); used.set(k, (used.get(k) || 0) + 1); } }
  }
  return used;
}
const AUTO_SPLIT = { maxLegs: 100, maxBytes: 50 * 1024 };   // /api/slips and /api/slip-draft refuse bodies over 64 KB

const AUTO_TIERS = {
  high: { lo: 0.78, hi: 1.01, label: "High chance", pick: "max_thr" },
  medium: { lo: 0.55, hi: 0.78, label: "Medium", pick: "near", target: 0.66 },
  low: { lo: 0.30, hi: 0.55, label: "Low (upside)", pick: "max_p" },
};
const AUTO_CAPS = { perPlayerStat: 1, minLegs: 2 };   // v1.4: 1 leg per player+stat category; no per-game or combined-chance cap
const autoCombo = () => globalThis.__FIQ_COMBO;       // kalshi_combo.js (loaded first)
// v2.2: playoff stakes rule for one leg. st = the leg's team record from game.stakes ({status, ...}), week = slate week.
const AUTO_STAKES = { mustWinUnderFrom: 0.55, lastWeek: 18 };
function stakesKeep(st, week, side, p) {
  const s = st && st.status;
  if (!s) return true;
  if (s === "locked") return false;
  if (s === "clinched" && Number(week) >= AUTO_STAKES.lastWeek && side === "over") return false;
  if (s === "must_win" && side === "under" && p >= AUTO_STAKES.mustWinUnderFrom) return false;
  return true;
}
// v2.4: game script. g = slate game ({winner, margin}), team = the leg's team.
const AUTO_SCRIPT = { margin: 6, dogPass: 3, dogRun: new Set(["rush att", "rush yds"]), maxSlips: 10, label: "Script edge" };
const autoMargin = g => (g && g.winner && g.margin != null && isFinite(Number(g.margin)) ? Math.abs(Number(g.margin)) : null);
// the side the game script calls for on this line, or null (no script call). team = the line's team.
function scriptSide(g, team, stat) {
  const m = autoMargin(g);
  if (m === null) return null;
  const fav = team === g.winner;
  if (fav && m >= AUTO_SCRIPT.margin && stat === "pass att") return "under";
  if (!fav && m >= AUTO_SCRIPT.margin && AUTO_SCRIPT.dogRun.has(stat)) return "under";
  if (!fav && m >= AUTO_SCRIPT.dogPass && stat === "pass att") return "over";
  return null;
}
function scriptKeep(g, team, stat, side) {
  if (stat === "pass TD" && side === "over") return false;
  const want = scriptSide(g, team, stat);
  return want === null || side === want;
}
// v2.5: cushion rule (see header). l = slate line with floor / prediction / ceiling, x = {t, p, side}.
const AUTO_CUSHION = { min: 0.20, fromP: 0.55 };
function autoCushion(l, t, side) {
  const fl = Number(l && l.floor), pr = Number(l && l.prediction), ce = Number(l && l.ceiling), k = Number(t);
  if (!l || l.floor == null || l.prediction == null || l.ceiling == null || ![fl, pr, ce, k].every(isFinite) || !(ce > fl)) return null;
  return (side === "over" ? pr - k : k - 0.5 - pr) / (ce - fl);
}
function cushionKeep(l, x) {
  if (!(x.p >= AUTO_CUSHION.fromP)) return true;
  const c = autoCushion(l, x.t, x.side);
  return c === null || c >= AUTO_CUSHION.min;
}
const autoPlayerStat = x => `${x.line.game_id}|${x.line.team}|${String(x.line.player || "").toLowerCase()}|${x.line.stat}`;
// v1.4: best legs first, at most one leg per player+stat category (different categories for the same player allowed),
// no per-game cap, no combined-chance cutoff, and drop only legs Kalshi would refuse with the legs already in.
// v1.8: which legs of one player must point the same way (null = free, e.g. INT)
const AUTO_PASS = new Set(["pass att", "completions", "pass yds", "pass TD"]);
const autoPlayerKey = x => `${x.line.game_id}|${x.line.team}|${String(x.line.player || "").toLowerCase()}`;
function autoDirGroup(x, qbs) {
  const st = x.line.stat;
  if (st === "INT") return null;
  if (!qbs.has(autoPlayerKey(x))) return `${autoPlayerKey(x)}|all`;
  if (AUTO_PASS.has(st)) return `${autoPlayerKey(x)}|pass`;
  if (st === "rush att" || st === "rush yds") return `${autoPlayerKey(x)}|rush`;
  return null;   // a QB's anytime TD (rushing / receiving TDs) is free
}
// v1.8 (James Dec 22 2026): what a leg bets about the player's game, against his projection:
//   "floor" = Yes at or below the projection (no bad game), "cap" = No above it (no huge game),
//   "down" = No at or below it (a bad game), "up" = Yes above it (a big game).
// A bad-game leg never shares a slip with a Yes leg on the same player, and a big-game leg never with a No leg.
// Floor + cap agree (a normal game), so "Yes 25+ rush yds" and "No 3+ TDs" stay together.
function autoStance(x) {
  const l = x.line, s = x.side || "over";
  let proj = Number(l.prediction);
  if (l.stat === "anytime TD" && typeof l.td_prob === "number" && l.td_prob >= 0 && l.td_prob < 1) proj = -Math.log(1 - l.td_prob);
  if (!isFinite(proj)) return null;
  if (s === "over") return x.t <= proj ? "floor" : "up";
  return x.t > proj ? "cap" : "down";
}
const AUTO_CLASH = { floor: ["down"], cap: ["up"], down: ["floor", "up"], up: ["down", "cap"] };
// keep each player's legs highest chance first; leave out a leg that bets against one already kept
function oneDirection(picks) {
  const qbs = new Set(picks.filter(x => AUTO_PASS.has(x.line.stat)).map(autoPlayerKey));
  const kept = new Map(), out = [];
  for (const x of picks) {   // picks are highest chance first
    const g = autoDirGroup(x, qbs), st = g === null ? null : autoStance(x);
    if (st === null) { out.push(x); continue; }
    const have = kept.get(g) || new Set();
    if ([...have].some(h => AUTO_CLASH[st].includes(h))) continue;
    have.add(st); kept.set(g, have); out.push(x);
  }
  return out;
}
function sizeTier(picks) {
  const deduped = [], seen = new Set();
  for (const x of oneDirection(picks)) {
    const k = autoPlayerStat(x);
    if (seen.has(k)) continue;
    seen.add(k);
    deduped.push(x);
  }
  const c = autoCombo();
  return c ? c.comboFilter(deduped).kept : deduped;
}
const AUTO_STATS = new Set(["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds", "anytime TD"]);

// weather from the game write-up text (the publish writes e.g. "49°F, very windy, 73-96% chance of light rain")
function autoWeather(g) {
  const t = String((g && g.why && g.why.text) || (g && g.why) || "");
  if (/\bdome\b|played indoors|retractable roof closed/i.test(t)) return { bad: false, why: "indoors" };
  const fc = (t.match(/[^\n]*-?\d+°F[^\n]*/) || [""])[0];   // the forecast sentence only (other lines mention "rain or snow" generically)
  if (!fc) return { bad: false, why: "" };
  const why = [];
  if (/very windy|strong wind|high wind|gale/i.test(fc)) why.push("very windy");
  const m = [...fc.matchAll(/(\d+)(?:-(\d+))?% chance of ([a-z ]*?)(rain|snow|thunderstorm|showers|sleet)/gi)];
  for (const x of m) { const hi = Number(x[2] || x[1]); if (hi >= 60) { why.push(`${hi}% chance of ${x[4].toLowerCase()}`); break; } }
  const temp = fc.match(/(-?\d+)°F/);
  if (temp && Number(temp[1]) <= 25) why.push(`${temp[1]}°F`);
  return { bad: why.length > 0, why: why.join(", ") };
}

// every listed-strike leg for one line, both sides: [{line, t, p, side}]; null = Kalshi list not loaded
function autoCands(l, strikesFor, pFor) {
  const ks = strikesFor(l);
  if (ks === undefined) return null;
  const out = [];
  for (const t of ks || []) {
    for (const side of ["over", "under"]) {
      const p = pFor(l, side, t);
      if (p != null && isFinite(p)) out.push({ line: l, t: Number(t), p, side });
    }
  }
  return out;
}
// the hardest leg that still clears the tier: Over on the highest strike, or No (under) on the lowest strike
const harder = (a, b) => (b.p < a.p || (b.p === a.p && (b.side === "over" ? b.t > a.t : b.t < a.t) && b.side === a.side) ? b : a);
function choose(cands, tier) {
  const c = cands.filter(x => x.p >= tier.lo && x.p < tier.hi && (!tier.side || x.side === tier.side));
  if (!c.length) return null;
  if (tier.pick === "max_thr") return c.reduce(harder);
  if (tier.pick === "max_p") return c.reduce((a, b) => (b.p > a.p ? b : a));
  return c.reduce((a, b) => (Math.abs(b.p - tier.target) < Math.abs(a.p - tier.target) ? b : a));
}
// the side the model favors on this line: its side at the listed strike where Yes is closest to 50/50 (v1.2)
function leanSide(cands) {
  const ov = cands.filter(x => x.side === "over");
  if (!ov.length) return cands.length ? cands[0].side : "over";
  const coin = ov.reduce((a, b) => (Math.abs(b.p - 0.5) < Math.abs(a.p - 0.5) ? b : a));
  return coin.p >= 0.5 ? "over" : "under";
}
// best of Yes / No for one line in one tier (v1.2): High = harder leg of either side; Medium/Low = the favored side first
function chooseBest(cands, tier) {
  if (tier.side) return choose(cands, tier);
  // v1.5 (Dec 20 2026, James: "Yes on 67"): High takes Yes on its hardest 78%+ strike whenever the line has one; No only
  // when no Yes strike clears 78%. Live Week 15: 67 lines had both and v1.4 took the harder side, mostly No.
  if (tier.pick === "max_thr") return choose(cands, { ...tier, side: "over" }) || choose(cands, { ...tier, side: "under" });
  const lean = leanSide(cands);
  return choose(cands, { ...tier, side: lean }) || choose(cands, { ...tier, side: lean === "over" ? "under" : "over" });
}

// rough size of one leg as /api/slips gets it (buildSlip in slips.js), so a split slip stays under the 64 KB body cap
function autoLegBytes(x) {
  const l = x.line || {};
  return JSON.stringify({ line_id: l.line_id, game_id: l.game_id, kickoff_et: "2026-12-20 13:00:00-05:00", team: l.team, player: l.player,
    stat: l.stat, side: x.side || "over", threshold: x.t, model_p: 0.1234, model: { model_version: "r23-2026-12-18T00:00:00Z-xxxxxxxx",
    floor: l.floor ?? 0, prediction: l.prediction ?? 0, ceiling: l.ceiling ?? 0, td_prob: l.td_prob ?? null, p_floor: 0.1234, p_pred: 0.1234,
    p_ceil: 0.1234, calibration_n: 1234 } }).length + 1;
}
// v1.9: legs are highest chance first; fill a slip until one more leg would take its combined chance under `floor`
// (at least 2 legs a slip), then start the next. At most `max` slips; a slip left with 1 leg is dropped. Each slip also keeps
// to the intake's size limits (splitLegs).
function balanceLegs(legs, floor, max = AUTO_MAX_SLIPS, maxLegs = Infinity) {
  const out = []; let cur = [], p = 1;
  for (const x of legs) {
    if (out.length >= max) break;
    if (cur.length >= 2 && (p * x.p < floor || cur.length >= maxLegs)) { out.push(cur); cur = []; p = 1; if (out.length >= max) break; }   // v2.3: or the tier's leg cap
    cur.push(x); p *= x.p;
  }
  if (cur.length >= 2 && out.length < max) out.push(cur);
  return out.flatMap(s => splitLegs(s));
}
// legs are already highest chance first; cut into parts of at most maxLegs legs and maxBytes bytes, in that order
function splitLegs(legs, o = {}) {
  const maxLegs = o.maxLegs || AUTO_SPLIT.maxLegs, maxBytes = o.maxBytes || AUTO_SPLIT.maxBytes, size = o.sizeOf || autoLegBytes;
  const base = 700;   // slip header, note, JSON punctuation
  const parts = []; let cur = [], bytes = base;
  for (const x of legs) {
    const b = size(x);
    if (cur.length && (cur.length >= maxLegs || bytes + b > maxBytes)) { parts.push(cur); cur = []; bytes = base; }
    cur.push(x); bytes += b;
  }
  if (cur.length) parts.push(cur);
  return parts;
}
const AUTO_NOTE = {
  auth: "Enter your slip passcode (Sync across devices) to load Kalshi markets and Quick slips.",
  error: "The Kalshi market list didn't load, so the market check can't run yet. It tries again every minute.",
  loading: "Kalshi market list is still loading, so the market check can't run yet.",
};

function autoBuild(o) {
  const { lines, games, strikesFor, pFor, gameId = "", now = Date.now(), isOver = () => false, isLocked = () => false, marketsState = "loading", used = null } = o;
  const scope = [...games].filter(g => g && (gameId ? g.game_id === gameId && !isOver(g) : !isLocked(g) && !isOver(g)));
  const gids = new Set(scope.map(g => g.game_id));
  const res = { scope: gameId ? "game" : "all", games: scope.length, ready: true, tiers: {}, stacks: [], note: "" };
  if (!scope.length) { res.note = gameId ? "That game is over." : "No upcoming games."; return res; }
  const byLine = new Map(), stakesOf = new Map(scope.map(g => [g.game_id, g]));
  res.stakes_left = 0;
  for (const l of lines) {
    if (!gids.has(l.game_id) || !AUTO_STATS.has(l.stat) || l.sendable === false || l.role_uncertain === true) continue;
    let c = autoCands(l, strikesFor, pFor);
    if (c === null) { res.ready = false; res.note = AUTO_NOTE[marketsState] || AUTO_NOTE.loading; return res; }
    const g = stakesOf.get(l.game_id), st = g && g.stakes && g.stakes[l.team];   // v2.2
    if (st) { const n0 = c.length; c = c.filter(x => stakesKeep(st, g.stakes.week, x.side, x.p)); res.stakes_left += n0 - c.length; }
    { const n0 = c.length; c = c.filter(x => scriptKeep(g, l.team, l.stat, x.side)); res.script_left = (res.script_left || 0) + n0 - c.length; }   // v2.4
    { const n0 = c.length; c = c.filter(x => cushionKeep(l, x)); res.cushion_left = (res.cushion_left || 0) + n0 - c.length; }   // v2.5
    if (c.length) byLine.set(l, c);
  }
  // ---- tiers
  for (const [name, tier] of Object.entries(AUTO_TIERS)) {
    const picks = [];
    for (const [, c] of byLine) { const x = chooseBest(c, tier); if (x) picks.push(x); }
    picks.sort((a, b) => b.p - a.p || b.t - a.t);
    // v2.3: a leg already on AUTO_LEG_REUSE slips stays off (its line's next-best strike in the tier is not swapped in)
    const fresh = used ? picks.filter(x => (used.get(autoPickKey(x)) || 0) < AUTO_LEG_REUSE) : picks;
    res.reuse_left = (res.reuse_left || 0) + picks.length - fresh.length;
    const legs = sizeTier(fresh);   // v1.4: all qualifying Kalshi-valid legs, 1 per player+category, no per-game/chance cutoff
    const parts = balanceLegs(legs, AUTO_BALANCE[name] ?? 0, AUTO_MAX_SLIPS, AUTO_MAX_LEGS[name] ?? Infinity);   // v2.3: High max 4 legs   // v1.9: balanced slips, not one slip of every leg
    if (parts.length) res.tiers[name] = { label: tier.label, legs, p: legs.reduce((a, x) => a * x.p, 1), parts, pool: picks,
      slip_p: parts.map(s => s.reduce((a, x) => a * x.p, 1)) };
  }
  // ---- stacks (per game, football logic)
  const lineFor = (g, team, stat, rank = 0) => [...byLine.keys()].filter(l => l.game_id === g.game_id && l.team === team && l.stat === stat)
    .sort((a, b) => (b.prediction || 0) - (a.prediction || 0))[rank] || null;
  // a game-script leg on the side the script calls for (Yes = over, No = under)
  const pickIn = (l, lo, hi, prefer = "max_thr", side = "over") => l && choose(byLine.get(l) || [], { lo, hi, pick: prefer, side }) || null;
  const cands = [];
  for (const g of scope) {
    const fav = g.winner, dog = fav === g.home ? g.away : g.home, wx = autoWeather(g);
    if (wx.bad) {
      const legs = [pickIn(lineFor(g, g.home, "rush att"), 0.55, 1.01), pickIn(lineFor(g, g.away, "rush att"), 0.55, 1.01),
        pickIn(lineFor(g, g.home, "INT"), 0.40, 1.01, "max_p"), pickIn(lineFor(g, g.away, "INT"), 0.40, 1.01, "max_p"),
        pickIn(lineFor(g, g.home, "pass yds"), 0.55, 1.01, "max_thr", "under"), pickIn(lineFor(g, g.away, "pass yds"), 0.55, 1.01, "max_thr", "under")].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "weather", game: g, label: `Bad weather (${wx.why}): run more, throw for less, more INTs`, legs });
    }
    if (g.total_pts != null && g.total_pts >= 47 && !wx.bad) {
      const q1 = lineFor(g, fav, "pass yds"), w1 = lineFor(g, fav, "rec yds"), q2 = lineFor(g, dog, "pass yds"), w2 = lineFor(g, dog, "rec yds");
      const legs = [pickIn(q1, 0.30, 0.60, "max_p"), pickIn(w1, 0.30, 0.60, "max_p"), pickIn(q2, 0.45, 0.80, "near"), pickIn(w2, 0.45, 0.80, "near"),
        pickIn(lineFor(g, fav, "rush att"), 0.55, 1.01, "max_thr", "under"), pickIn(lineFor(g, dog, "rush att"), 0.55, 1.01, "max_thr", "under")].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "shootout", game: g, label: `Shootout (${Math.round(g.total_pts)} projected points): QB + top WR ceilings, fewer runs`, legs });
    }
    if (g.margin != null && Math.abs(g.margin) >= 6) {
      const legs = [pickIn(lineFor(g, fav, "rush att"), 0.55, 1.01), pickIn(lineFor(g, dog, "pass att"), 0.55, 1.01),
        pickIn(lineFor(g, dog, "receptions"), 0.55, 1.01),
        pickIn(lineFor(g, fav, "pass att"), 0.55, 1.01, "max_thr", "under"), pickIn(lineFor(g, dog, "rush att"), 0.55, 1.01, "max_thr", "under")].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "script", game: g, label: `${fav} by ${Math.round(Math.abs(g.margin))}: ${fav} runs it, ${dog} throws`, legs });
    }
  }
  for (const c of cands) { const k = autoCombo(); if (k) c.legs = k.comboFilter(c.legs).kept; c.p = c.legs.reduce((a, x) => a * x.p, 1); }
  // best stack of each kind (in single-game mode: every stack that game has)
  const best = new Map();
  for (const c of cands.filter(c => c.legs.length >= 2).sort((a, b) => b.p - a.p)) if (!best.has(c.kind)) best.set(c.kind, c);
  res.stacks = [...best.values()];
  return res;
}

// v2.4: Script edge. Every script leg in scope (scriptSide), each at the lowest listed strike above our projection (the
// backtest's strike: Yes needs a result past the projection, No wins at or below it), then 2-leg slips from different games,
// best model chance first, each leg once, at most AUTO_SCRIPT.maxSlips slips. used (autoUsedLegs) leaves out legs already on
// AUTO_LEG_REUSE slips.
function autoEdge(o) {
  const { lines, games, strikesFor, pFor, gameId = "", isOver = () => false, isLocked = () => false, used = null } = o;
  const scope = [...games].filter(g => g && (gameId ? g.game_id === gameId && !isOver(g) : !isLocked(g) && !isOver(g)));
  const res = { ready: true, legs: [], slips: [], note: "" };
  if (!scope.length) { res.note = gameId ? "That game is over." : "No upcoming games."; return res; }
  const gm = new Map(scope.map(g => [g.game_id, g]));
  for (const l of lines) {
    const g = gm.get(l.game_id);
    if (!g || l.sendable === false || l.role_uncertain === true) continue;
    const side = scriptSide(g, l.team, l.stat);
    if (!side) continue;
    const ks = strikesFor(l);
    if (ks === undefined) { res.ready = false; res.note = AUTO_NOTE.loading; return res; }
    const pred = Number(l.prediction);
    const t = (ks || []).map(Number).filter(k => isFinite(k) && k > pred).sort((a, b) => a - b)[0];
    if (t === undefined) continue;
    const p = pFor(l, side, t);
    if (p == null || !isFinite(p)) continue;
    const x = { line: l, side, t, p };
    if (used && (used.get(autoPickKey(x)) || 0) >= AUTO_LEG_REUSE) continue;
    res.legs.push(x);
  }
  res.legs.sort((a, b) => b.p - a.p);
  const left = [...res.legs];
  while (left.length >= 2 && res.slips.length < AUTO_SCRIPT.maxSlips) {
    const a = left.shift();
    const j = left.findIndex(b => b.line.game_id !== a.line.game_id);
    if (j < 0) break;
    const [b] = left.splice(j, 1);
    res.slips.push([a, b]);
  }
  if (!res.slips.length) res.note = gameId ? "Script edge needs two different games; pick All games." : "No lopsided games with script legs right now.";
  return res;
}
// v2.1: the model's winner pick in every game in scope; 60%+ picks on the slip (best first), the rest listed as left off.
// gameLines = "game winner" lines (both teams per game); pFor(line, "over", 1) = that team's model win chance.
function autoWinners(o) {
  const { gameLines = [], games, pFor, gameId = "", isOver = () => false, isLocked = () => false } = o;
  const scope = [...games].filter(g => g && (gameId ? g.game_id === gameId && !isOver(g) : !isLocked(g) && !isOver(g)));
  const res = { legs: [], left: [], weak: [], games: scope.length, p: 1, note: "" };
  if (!scope.length) { res.note = gameId ? "That game is over." : "No upcoming games."; return res; }
  for (const g of scope) {
    let best = null;
    for (const l of gameLines) {
      if (l.game_id !== g.game_id || l.stat !== "game winner" || l.sendable === false) continue;
      const p = pFor(l, "over", 1);
      if (p == null || !isFinite(p)) continue;
      if (!best || p > best.p) best = { line: l, side: "over", t: 1, p, team: l.team, game: g };
    }
    if (!best) continue;
    if (best.p >= AUTO_WIN.min) res.legs.push(best); else res.left.push(best);
  }
  res.legs.sort((a, b) => b.p - a.p); res.left.sort((a, b) => b.p - a.p);
  res.weak = res.legs.filter(x => x.p < AUTO_WIN.weak);
  res.p = res.legs.reduce((a, x) => a * x.p, 1);
  if (!res.legs.length) res.note = res.left.length ? "Every game is under a 60% pick, so there's no game-winner slip to make." : "No game-winner chances on the slate yet.";
  return res;
}

// ---------- page ----------
function autoSnap(x) {
  const side = x.side || "over";
  const tier = x.line.stat === "anytime TD"
    ? (x.t > 1 ? (side === "over" ? "td_multi" : "td_multi_no") : (side === "over" ? "td_yes" : "td_no"))
    : side;
  return snapOf(x.line, side, x.t, tier);
}
const autoBotOf = sl => (typeof B !== "undefined" && B.bot && sl.sent ? B.bot.get(sl.sent.slip_id) : null);   // v2.3
const autoGameLines = () => [...S.lines.values()].filter(l => isGameLine(l) && l.stat === "game winner");
function autoRunWinners() {
  const w = autoWinners({ gameLines: autoGameLines(), games: [...S.games.values()], pFor: legP, gameId: F.game || "", isOver, isLocked });
  if (w.note) { toast(w.note, true); return; }
  const where = F.game ? (() => { const g = S.games.get(F.game); return g ? `${g.away}@${g.home}` : "this game"; })() : "all games";
  const name = `${AUTO_WIN.label} · ${where}`;
  const sl = createSlip(name); if (!sl) return;
  sl.legs = w.legs.map(autoSnap); sl.auto_at = new Date().toISOString(); sl.auto_sig = autoLegSig(sl.legs);
  touch(sl, { board: true });
  const pc = x => `${x.team} ${Math.round(x.p * 100)}%`;
  let msg = `Made ${name} (${w.legs.length} picks, model ${(w.p * 100).toFixed(1)}% to hit all).`;
  if (w.weak.length) msg += ` Weak legs (60-65%): ${w.weak.map(pc).join(", ")}.`;
  if (w.left.length) msg += ` Left off as coin flips (under 60%): ${w.left.map(pc).join(", ")}.`;
  toast(msg);
}
function autoRunEdge() {   // v2.4
  const r = autoEdge({ lines: [...S.lines.values()].filter(l => !isGameLine(l)), games: [...S.games.values()], strikesFor: liveStrikesFor,
    pFor: legP, gameId: F.game || "", isOver, isLocked, used: autoUsedLegs(B.slips, autoBotOf) });
  if (!r.ready || r.note) { toast(r.note || "Nothing to build.", true); return; }
  const where = F.game ? (() => { const g = S.games.get(F.game); return g ? `${g.away}@${g.home}` : "this game"; })() : "all games";
  r.slips.forEach((legs, i) => {
    const sl = createSlip(`${AUTO_SCRIPT.label} · ${where} (${i + 1}/${r.slips.length})`); if (!sl) return;
    sl.legs = legs.map(autoSnap); sl.auto_at = new Date().toISOString(); sl.auto_sig = autoLegSig(sl.legs); touch(sl, { board: true });
  });
  toast(`Made ${r.slips.length} Script edge slips (2 legs each, from ${r.legs.length} game-script legs). Every leg is a listed Kalshi strike.`);
}
function autoRun(kind) {
  if (kind === "winners") return autoRunWinners();
  if (kind === "edge") return autoRunEdge();
  const r = autoBuild({ lines: [...S.lines.values()].filter(l => !isGameLine(l)), games: [...S.games.values()],
    strikesFor: liveStrikesFor, pFor: legP, gameId: F.game || "", isOver, isLocked, marketsState: S.marketsState,
    used: autoUsedLegs(B.slips, autoBotOf) });   // v2.3
  if (!r.ready || r.note) { toast(r.note || "Nothing to build.", true); return; }
  const where = r.scope === "game" ? (() => { const g = S.games.get(F.game); return g ? `${g.away}@${g.home}` : "this game"; })() : "all games";
  const made = [];
  const fill = (name, legs, p) => {
    const sl = createSlip(name); if (!sl) return;
    sl.legs = legs.map(autoSnap);
    sl.auto_at = new Date().toISOString();   // v1.7: when Quick slips picked these legs (shown on the slip card)
    sl.auto_sig = autoLegSig(sl.legs);   // v1.6: what Quick slips built, so a later re-pick skips hand-edited slips
    touch(sl, { board: true }); made.push(`${name} (${legs.length} legs, model ${Math.round(p * 100)}%)`);
  };
  if (kind === "stack") {
    if (!r.stacks.length) { toast(`No game-script stack with Kalshi markets in ${where} right now.`, true); return; }
    for (const s of r.stacks) fill(`Stack: ${s.label.split(":")[0]} ${s.game.away}@${s.game.home}`, s.legs, s.p);
  } else {
    const t = r.tiers[kind];
    if (!t) { toast(`Not enough ${AUTO_TIERS[kind].label.toLowerCase()} legs with Kalshi markets in ${where}${r.reuse_left ? ` (${r.reuse_left} already on ${AUTO_LEG_REUSE} slips)` : ""}.`, true); return; }
    const parts = t.parts || [t.legs];
    if (parts.length === 1) fill(`${t.label} · ${where}`, parts[0], parts[0].reduce((a, x) => a * x.p, 1));
    else parts.forEach((legs, i) => { if (legs.length) fill(`${t.label} · ${where} (${i + 1}/${parts.length})`, legs, legs.reduce((a, x) => a * x.p, 1)); });
  }
  if (made.length) toast(`Made ${made.join("; ")}. Every leg is a listed Kalshi strike.${r.reuse_left ? ` ${r.reuse_left} leg(s) left off: already on ${AUTO_LEG_REUSE} slips.` : ""}${r.script_left ? ` ${r.script_left} leg(s) left off: against the game script.` : ""}`);
}
// ---------- v1.6: re-pick open Quick slips when the slate changes ----------
const autoLegSig = legs => legs.map(l => `${l.line_id}|${l.side}|${l.threshold}`).sort().join(";");
// "High chance · all games (2/5)", "Medium · CHI@BUF", "Stack: Shootout (51 projected points) KC@BUF" -> {tier|stack, where, part, parts}
function parseAutoName(name) {
  const n = String(name || "").replace(/ \(\d+\)$/, "");          // uniqueLocalName suffix "(2)"
  const gw = /^Game winners · (all games|[A-Z]{2,3}@[A-Z]{2,3})$/.exec(n);   // v2.1
  if (gw) return { winners: true, where: gw[1] };
  const ed = /^Script edge · (all games|[A-Z]{2,3}@[A-Z]{2,3}) \((\d+)\/(\d+)\)$/.exec(n);   // v2.4
  if (ed) return { edge: true, where: ed[1], part: +ed[2], parts: +ed[3] };
  const st = /^Stack: (.+) ([A-Z]{2,3})@([A-Z]{2,3})$/.exec(n);
  if (st) return { stack: /^Shootout/.test(st[1]) ? "shootout" : /^Bad weather/.test(st[1]) ? "weather" : "script", where: `${st[2]}@${st[3]}` };
  const m = /^(.+?) · (all games|[A-Z]{2,3}@[A-Z]{2,3})(?: \((\d+)\/(\d+)\))?$/.exec(n);
  if (!m) return null;
  const tier = Object.keys(AUTO_TIERS).find(k => AUTO_TIERS[k].label === m[1]);
  return tier ? { tier, where: m[2], part: m[3] ? +m[3] : 1, parts: m[4] ? +m[4] : 1 } : null;
}
// pure: which open Quick slips to re-pick and their new picks. build(gameId) -> autoBuild result.
function autoRefreshCore(slips, games, build) {
  const gidFor = w => { const g = [...games].find(x => `${x.away}@${x.home}` === w); return g ? g.game_id : null; };
  const out = [];
  for (const sl of slips) {
    if (!sl || sl.status === "sent" || !sl.auto_sig || autoLegSig(sl.legs || []) !== sl.auto_sig) continue;
    const m = parseAutoName(sl.name); if (!m) continue;
    const gid = m.where === "all games" ? "" : gidFor(m.where);
    if (gid === null) continue;
    const r = build(gid); if (!r) continue;
    if (m.winners) { const w = r.winners; if (w && !w.note) out.push({ sl, legs: w.legs }); continue; }   // v2.1
    if (m.edge) { const e = r.edge; if (e && !e.note && e.slips[m.part - 1]) out.push({ sl, legs: e.slips[m.part - 1] }); continue; }   // v2.4
    if (!r.ready || r.note) continue;
    let legs = null;
    if (m.stack) { const s = r.stacks.find(x => x.kind === m.stack); legs = s ? s.legs : null; }
    else { const t = r.tiers[m.tier]; if (t) { const parts = t.parts || [t.legs]; legs = parts[m.part - 1] || []; } }
    if (legs) out.push({ sl, legs });
  }
  return out;
}
function autoRefreshSlips() {
  if (typeof S === "undefined" || S.marketsState !== "ready") return 0;
  const lines = [...S.lines.values()].filter(l => !isGameLine(l)), games = [...S.games.values()], cache = new Map();
  const gl = autoGameLines();
  const used = autoUsedLegs(B.slips, autoBotOf, true);   // v2.3: sent slips only; the open Quick slips are being re-picked
  const build = gid => { if (!cache.has(gid)) cache.set(gid, { ...autoBuild({ lines, games, strikesFor: liveStrikesFor, pFor: legP, gameId: gid, isOver, isLocked, marketsState: S.marketsState, used }),
    winners: autoWinners({ gameLines: gl, games, pFor: legP, gameId: gid, isOver, isLocked }),
    edge: autoEdge({ lines, games, strikesFor: liveStrikesFor, pFor: legP, gameId: gid, isOver, isLocked, used }) }); return cache.get(gid); };
  let n = 0;
  for (const { sl, legs } of autoRefreshCore(openSlips(), games, build)) {
    const snaps = legs.map(autoSnap);
    if (autoLegSig(snaps) === sl.auto_sig) continue;
    sl.legs = snaps; sl.auto_sig = autoLegSig(snaps); sl.auto_at = new Date().toISOString(); touch(sl); n++;
  }
  return n;
}
// v1.9: one tap sends every open Quick slip (built by Quick slips and not edited by hand), one at a time through quickSubmit
// (same send checks and LIVE confirmation as each slip's own Submit). Pure part: which slips.
function autoSubmittable(slips) {
  return (slips || []).filter(sl => sl && sl.status !== "sent" && sl.auto_sig && (sl.legs || []).length >= 2 && parseAutoName(sl.name));
}
async function autoSubmitAll() {
  const list = autoSubmittable(openSlips());
  if (!list.length) { toast("No open Quick slips to submit. Tap a Quick slip button first.", true); return; }
  for (const sl of list) await quickSubmit(sl.id, { noConfirm: true });
  const sent = list.filter(sl => (slipById(sl.id) || {}).status === "sent").length;
  toast(`Submitted ${sent} of ${list.length} Quick slips.`, sent < list.length);
}
function autoRender() {
  const box = $("quickSlips"); if (!box) return;
  const g = F.game && S.games.get(F.game);
  const scope = box.querySelector(".qs-scope");
  if (scope) scope.textContent = g ? `Using ${g.away} @ ${g.home} only` : "Using every upcoming game";
}
function autoInit() {
  const box = $("quickSlips"); if (!box) return;
  for (const b of box.querySelectorAll("button[data-auto]")) b.addEventListener("click", () => { autoRender(); autoRun(b.dataset.auto); });
  const all = box.querySelector("button[data-auto-submit]"); if (all) all.addEventListener("click", () => autoSubmitAll());
  autoRender();
  document.addEventListener("click", () => setTimeout(autoRender, 0), true);   // follow the game filter chips
}
if (typeof document !== "undefined" && typeof S !== "undefined") autoInit();
globalThis.__FIQ_AUTO = { cushionKeep, autoCushion, AUTO_CUSHION, scriptKeep, scriptSide, autoEdge, AUTO_SCRIPT, autoUsedLegs, autoLegKey, AUTO_MAX_LEGS, AUTO_LEG_REUSE, autoBuild, stakesKeep, AUTO_STAKES, autoWinners, AUTO_WIN, autoRefreshSlips, autoRefreshCore, parseAutoName, autoLegSig, autoWeather, AUTO_TIERS, AUTO_CAPS, sizeTier, oneDirection, leanSide, chooseBest, splitLegs, balanceLegs, autoSubmittable, AUTO_BALANCE, AUTO_MAX_SLIPS, autoLegBytes, AUTO_SPLIT, AUTO_VERSION, AUTO_NOTE };
