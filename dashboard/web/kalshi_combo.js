// Football IQ dashboard: KALSHI COMBO CHECK (v1.1, Dec 19 2026). Pure, no DOM; loaded before slips.js and autoslip.js,
// and unit-tested in node (tests/kalshi_combo_test.mjs).
//
// Kalshi refuses a combo (POST /multivariate_event_collections/{ticker}, 400) when one leg is already decided by the
// others. Codes from Kalshi's API docs (create-market-in-multivariate-event-collection + changelog Jul 30 / Oct 15 2026):
//  * duplicated_legs           : other legs already guarantee this leg wins, or two legs target the same player in the
//                                same stat category (e.g. Over 20 rush yds + Under 100 rush yds, or 1+ TD + 2+ TD).
//                                Seen Dec 19 2026 on two High chance slips: "D'Andre Swift fewer than 60 receiving
//                                yards and fewer than 40 rushing yards already guarantee NO D'Andre Swift: 120+ rushing
//                                and receiving yards".
//  * conflicting_leg_outcomes  : other legs already guarantee this leg loses (the combo can never pay).
//  * invalid_market_combination: markets that can't be combined (not modeled here: the bot's error text names them).
//  * invalid_parameters        : too few / too many legs, a No on a Yes-only event, per-event limits, closed markets.
// This file catches the first two before a slip is sent, with whole-number bounds per player:
//   rush+rec yds = rush yds + rec yds; completions <= pass att; completions + INT <= pass att; pass TD <= completions;
//   any rec yds needs a catch, any rush yds needs a carry, any pass yds needs a completion; every stat >= 0;
//   at most one leg per player per stat category (different categories for the same player are allowed unless one decides
//   another). Game lines: one winner-or-spread leg per game.
// A leg is "over t" = stat >= t (Kalshi Yes on "t+"), "under t" = stat <= t - 1 (Kalshi No on "t+").
"use strict";
const KALSHI_COMBO_VERSION = "1.1";
const KC_STATS = ["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds", "anytime TD"];
const KC_GAME_SIDE = new Set(["game winner", "spread"]);

// leg accessor: slip legs {player, team, stat, side, threshold, game_id} or Quick-slip picks {line, side, t}
function kcLeg(x) {
  const l = x && x.line ? x.line : x || {};
  return { player: String(l.player || "").trim(), team: l.team || "", stat: l.stat, game_id: l.game_id || "",
    side: x.side || "over", t: Number(x.t != null ? x.t : x.threshold) };
}
function kcName(x) {
  const g = kcLeg(x);
  return `${g.player} ${g.side === "over" ? "" : "fewer than "}${g.t}${g.side === "over" ? "+" : ""} ${g.stat}`.trim();
}

// bounds after the given legs, propagated through the stat links
function kcBounds(legs) {
  const b = {};
  for (const s of KC_STATS) b[s] = [0, Infinity];
  const cut = (s, lo, hi) => { const v = b[s]; const nlo = Math.max(v[0], lo), nhi = Math.min(v[1], hi); const ch = nlo !== v[0] || nhi !== v[1]; v[0] = nlo; v[1] = nhi; return ch; };
  for (const x of legs) { const g = kcLeg(x); if (!b[g.stat] || !isFinite(g.t)) continue; g.side === "over" ? cut(g.stat, g.t, Infinity) : cut(g.stat, 0, g.t - 1); }
  const R = "rush yds", C = "rec yds", T = "rush+rec yds", A = "pass att", P = "completions", I = "INT", D = "pass TD";
  for (let i = 0, ch = true; ch && i < 20; i++) {
    ch = false;
    ch = cut(T, b[R][0] + b[C][0], b[R][1] + b[C][1]) || ch;
    ch = cut(R, b[T][0] - b[C][1], b[T][1] - b[C][0]) || ch;
    ch = cut(C, b[T][0] - b[R][1], b[T][1] - b[R][0]) || ch;
    ch = cut(P, 0, b[A][1] - b[I][0]) || ch;                       // completions + INT <= attempts
    ch = cut(I, 0, b[A][1] - b[P][0]) || ch;
    ch = cut(A, b[P][0] + b[I][0], Infinity) || ch;
    ch = cut(D, 0, b[P][1]) || ch;                                  // a pass TD is a completion
    ch = cut(P, b[D][0], Infinity) || ch;
    if (b[P][1] <= 0) ch = cut("pass yds", 0, 0) || ch;             // no completion -> no pass yards
    if (b["pass yds"][0] >= 1) ch = cut(P, 1, Infinity) || ch;
    if (b.receptions[1] <= 0) ch = cut(C, 0, 0) || ch;              // no catch -> no rec yards
    if (b[C][0] >= 1) ch = cut("receptions", 1, Infinity) || ch;
    if (b["rush att"][1] <= 0) ch = cut(R, 0, 0) || ch;             // no carry -> no rush yards
    if (b[R][0] >= 1) ch = cut("rush att", 1, Infinity) || ch;
  }
  return b;
}
// is this leg already decided by the others? -> "win" | "lose" | null
function kcDecided(leg, others) {
  const g = kcLeg(leg); const b = kcBounds(others)[g.stat];
  if (!b || !isFinite(g.t)) return null;
  const [lo, hi] = b;
  if (lo > hi) return "lose";                                        // the others contradict each other
  if (g.side === "over") return lo >= g.t ? "win" : hi <= g.t - 1 ? "lose" : null;
  return hi <= g.t - 1 ? "win" : lo >= g.t ? "lose" : null;
}
const kcKey = x => { const g = kcLeg(x); return `${g.game_id}|${g.team}|${g.player.toLowerCase()}`; };

// every leg Kalshi would refuse in this combo: [{i, code, text}]
function comboConflicts(legs) {
  const out = [], byPlayer = new Map(), gameSide = new Map();
  legs.forEach((x, i) => {
    const g = kcLeg(x);
    if (KC_GAME_SIDE.has(g.stat)) {
      const k = g.game_id || "?";
      if (gameSide.has(k)) out.push({ i, code: "duplicated_legs", text: `${kcName(x)} and ${kcName(legs[gameSide.get(k)])} are the same game's winner/spread` });
      else gameSide.set(k, i);
      return;
    }
    if (!KC_STATS.includes(g.stat)) return;
    const k = kcKey(x); if (!byPlayer.has(k)) byPlayer.set(k, []); byPlayer.get(k).push(i);
  });
  for (const idx of byPlayer.values()) {
    if (idx.length < 2) continue;
    const seenStat = new Map();
    for (const i of idx) {
      const g = kcLeg(legs[i]);
      const others = idx.filter(j => j !== i).map(j => legs[j]);
      const d = kcDecided(legs[i], others);
      if (d) {
        out.push({ i, code: d === "win" ? "duplicated_legs" : "conflicting_leg_outcomes",
          text: `${others.map(kcName).join(" and ")} already ${d === "win" ? "guarantee" : "rule out"} ${kcName(legs[i])}` });
      } else if (seenStat.has(g.stat)) {
        out.push({ i, code: "duplicated_legs",
          text: `${kcName(legs[i])} and ${kcName(legs[seenStat.get(g.stat)])} are the same player's ${g.stat} category` });
      }
      if (!seenStat.has(g.stat)) seenStat.set(g.stat, i);
    }
  }
  return out.sort((a, b) => a.i - b.i);
}
// keep legs in the given order, skipping any leg that would make a refused combo (it or an earlier leg decided)
function comboFilter(legs) {
  const kept = [], dropped = [];
  for (const x of legs) {
    const k = kcKey(x), same = kept.filter(y => kcKey(y) === k);
    const g = kcLeg(x);
    const trial = KC_GAME_SIDE.has(g.stat) ? kept.filter(y => KC_GAME_SIDE.has(kcLeg(y).stat) && kcLeg(y).game_id === g.game_id).concat([x]) : same.concat([x]);
    if (trial.length > 1 && comboConflicts(trial).length) dropped.push(x); else kept.push(x);
  }
  return { kept, dropped };
}
globalThis.__FIQ_COMBO = { comboConflicts, comboFilter, kcBounds, kcDecided, KALSHI_COMBO_VERSION };
