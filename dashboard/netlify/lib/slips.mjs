// Slip intake rules for the Football IQ dashboard (Netlify). Ported verbatim from the football-dash Worker
// (claude-grok-bridge files/069b/out/index.js, Worker 2.1-069b) so both hosts enforce the same contract:
// slip.schema.json shape, legs must match the current slate and not be kicked off, and the page's model numbers are
// replaced with the slate's (069b item 2). Pure functions, no storage: tested by tests/netlify_functions_test.mts and
// tests/max_combo_price_test.mjs.
// Football metrics only: nothing here reads prices.

export const SLIPS_LIB_VERSION = "1.2";   // 1.2 (Dec 28 2026): lineupGate - no slip in the last 45 min before kickoff unless starters/inactives were re-checked in the last 20 min
// 1.1:   // 1.1 (Dec 22 2026): leg.model.chance_at carries the chance v2 points around the threshold

import { isDistLineId, isPublishedPlayer, findExportLine, distExportReady, playerKey } from "./full_dist.mjs";

export const SLATE_KEY = "slate.json";
const PLAYER_STATS = ["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds", "anytime TD"];
export const GAME_STATS = ["game winner", "spread", "total pts"];
const STATS = [...PLAYER_STATS, ...GAME_STATS];
const SLIP_ID_RE = /^[A-Za-z0-9-]{8,64}$/;
const LEG_KEYS = ["line_id", "game_id", "kickoff_et", "team", "player", "stat", "side", "threshold", "model_p", "model"];
const LEG_REQ = LEG_KEYS;
const SLIP_KEYS = ["schema_version", "slip_id", "created_at", "season", "week", "slate_generated_at", "mode", "paper", "stake_usd",
  "model_p_combined", "same_game_legs", "note", "max_combo_price", "legs"];
const SLIP_REQ = ["schema_version", "slip_id", "created_at", "season", "week", "mode", "paper", "stake_usd", "legs"];
const MODEL_KEYS = ["model_version", "floor", "prediction", "ceiling", "td_prob", "p_floor", "p_pred", "p_ceil", "calibration_n", "chance_at"];
// Leg chance window (Dec 22 2026): the server copies the slate line's chance_at points from threshold - CHANCE_WINDOW to
// threshold + CHANCE_WINDOW (plus one point either side) into leg.model.chance_at, so the trade bot can price a snapped strike
// (snap cap 5) with the same chance the page used instead of the old pooled curve. CHANCE_AT_MAX caps the points per leg.
export const CHANCE_WINDOW = 6;
export const CHANCE_AT_MAX = 40;

const isNum = v => typeof v === "number" && Number.isFinite(v);
const isNumOrNull = v => v === null || isNum(v);

// Kickoff times in the slate are Eastern wall-clock without an offset. Same rule as app.js kickoffMs().
// Returns NaN when missing or unreadable: callers must treat that as "cannot prove pregame" and refuse.
export function kickoffMs(k) {
  if (typeof k !== "string" || !k.trim()) return NaN;
  let s = String(k).replace(" ", "T");
  if (!/[zZ]|[+-]\d\d:?\d\d$/.test(s)) {
    const m = +s.slice(5, 7);
    s += (m >= 4 && m <= 10) ? "-04:00" : "-05:00";
  }
  const t = Date.parse(s);
  return isNaN(t) ? NaN : t;
}

// Schema check (slip.schema.json by hand). Returns an error string or null.
export function validateShape(b) {
  if (!b || typeof b !== "object" || Array.isArray(b)) return "body must be a JSON object";
  for (const k of Object.keys(b)) if (!SLIP_KEYS.includes(k)) return `schema: unknown field ${k}`;
  for (const k of SLIP_REQ) if (!(k in b)) return `schema: missing ${k}`;
  if (b.schema_version !== 1) return "schema: schema_version must be 1";
  if (typeof b.slip_id !== "string" || !SLIP_ID_RE.test(b.slip_id)) return "schema: slip_id must be a UUID-like string";
  if (typeof b.created_at !== "string" || isNaN(Date.parse(b.created_at))) return "schema: created_at must be a date-time";
  if (!Number.isInteger(b.season) || !Number.isInteger(b.week)) return "schema: season and week must be integers";
  if (b.mode !== "combo" && b.mode !== "singles") return "schema: mode must be combo or singles";
  if (typeof b.paper !== "boolean") return "schema: paper must be boolean";
  if (!isNum(b.stake_usd) || !(b.stake_usd > 0)) return "schema: stake_usd must be a number above 0";
  if ("model_p_combined" in b && !isNum(b.model_p_combined)) return "schema: model_p_combined must be a number";
  if ("same_game_legs" in b && typeof b.same_game_legs !== "boolean") return "schema: same_game_legs must be boolean";
  if ("note" in b && (typeof b.note !== "string" || b.note.length > 500)) return "schema: note must be a string up to 500 chars";
  if ("max_combo_price" in b && (!isNum(b.max_combo_price) || !(b.max_combo_price > 0 && b.max_combo_price < 1))) return "schema: max_combo_price must be a number between 0 and 1 (dollars per combo contract)";
  if ("max_combo_price" in b && b.mode !== "combo") return "schema: max_combo_price is only for combo slips";
  if ("slate_generated_at" in b && typeof b.slate_generated_at !== "string") return "schema: slate_generated_at must be a string";
  if (!Array.isArray(b.legs) || b.legs.length < 1) return "schema: legs must be a non-empty array";
  for (let i = 0; i < b.legs.length; i++) {
    const l = b.legs[i], p = `schema: leg ${i + 1}`;
    if (!l || typeof l !== "object" || Array.isArray(l)) return `${p} must be an object`;
    for (const k of Object.keys(l)) if (!LEG_KEYS.includes(k)) return `${p} unknown field ${k}`;
    for (const k of LEG_REQ) if (!(k in l)) return `${p} missing ${k}`;
    for (const k of ["line_id", "game_id", "kickoff_et", "team", "player"]) if (typeof l[k] !== "string" || !l[k] || l[k].length > 200) return `${p} bad ${k}`;
    if (!STATS.includes(l.stat)) return `${p} unknown stat`;
    if (l.side !== "over" && l.side !== "under") return `${p} side must be over or under`;
    if (GAME_STATS.includes(l.stat)) {
      if (!isNum(l.threshold) || !(l.threshold > 0)) return `${p} threshold must be a number above 0`;
    } else if (!Number.isInteger(l.threshold) || l.threshold < 1) return `${p} threshold must be a whole number >= 1`;
    if (!isNum(l.model_p) || l.model_p < 0 || l.model_p > 1) return `${p} model_p must be 0-1`;
    const m = l.model;
    if (!m || typeof m !== "object" || Array.isArray(m)) return `${p} model must be an object`;
    for (const k of Object.keys(m)) if (!MODEL_KEYS.includes(k)) return `${p} model: unknown field ${k}`;
    for (const k of ["floor", "prediction", "ceiling", "td_prob"]) if (k in m && !isNumOrNull(m[k])) return `${p} model.${k} must be number or null`;
    for (const k of ["p_floor", "p_pred", "p_ceil"]) if (k in m && !isNum(m[k])) return `${p} model.${k} must be a number`;
    if ("calibration_n" in m && !Number.isInteger(m.calibration_n)) return `${p} model.calibration_n must be an integer`;
    if ("model_version" in m && typeof m.model_version !== "string") return `${p} model.model_version must be a string`;
    if ("chance_at" in m && !(ladderOk(m.chance_at) && m.chance_at.length <= CHANCE_AT_MAX)) return `${p} model.chance_at must be up to ${CHANCE_AT_MAX} [x, p] pairs`;
  }
  return null;
}


export function allSlateLines(slate) {
  const out = [...(slate.lines || [])];
  for (const g of slate.games || []) for (const b of g.bets || []) out.push(b);
  return out;
}

// Over = the scoreboard says final; with no status for the game, kickoff + 4.5 h (same rule as the page and the trade bot).
export const GAME_OVER_FALLBACK_MS = 4.5 * 3600e3;
export function gameOver(g, ko, nowMs, status) {
  const st = status && status[g.game_id];
  if (st && st.final === true) return true;
  if (st && (st.state === "pre" || st.state === "in")) return false;
  return nowMs >= ko + GAME_OVER_FALLBACK_MS;
}

// A republish (e.g. post-inactives r5 -> r7) changes the model-version part of every published line_id, so a slip built
// before it names line_ids that are no longer on the slate. Re-point each such leg to the one current line with the same
// game, team, player and stat. Game bets and |dist| ids carry no version and are not touched. Ambiguous or missing -> left alone (the check below
// refuses it). Mutates the slip; returns # re-pointed.
const VERSIONED_ID_RE = /^([0-9]{4}_[0-9]{2}_[A-Z]{2,3}_[A-Z]{2,3})\|[a-z][a-z0-9]*-[^|]*\|[0-9]{1,4}$/;
export function rekeyStaleLegs(slip, slate) {
  const all = allSlateLines(slate), ids = new Set(all.map(l => l.line_id));
  let n = 0;
  for (const l of slip.legs || []) {
    if (!l || typeof l.line_id !== "string" || ids.has(l.line_id) || GAME_STATS.includes(l.stat)) continue;
    const m = VERSIONED_ID_RE.exec(l.line_id);           // only a published "<game_id>|<model_version>|<nnn>" id of this leg's game
    if (!m || m[1] !== l.game_id) continue;
    const hits = all.filter(sl => typeof sl.line_id === "string" && VERSIONED_ID_RE.test(sl.line_id) && sl.kind !== "game" &&
      sl.game_id === l.game_id && sl.player === l.player && sl.stat === l.stat && (sl.team ?? null) === (l.team ?? null));
    if (hits.length === 1) { l.line_id = hits[0].line_id; n++; }
  }
  return n;
}

// Checks against the live slate. Returns an error string or null. `status` (optional) = game_status.mjs statusFromScoreboard().
export function validateAgainstSlate(slip, slate, nowMs, status = null, dist = null) {
  rekeyStaleLegs(slip, slate);
  const lines = new Map(allSlateLines(slate).map(l => [l.line_id, l]));
  const games = new Map((slate.games || []).map(g => [g.game_id, g]));
  const seen = new Set();
  for (const l of slip.legs) {
    if (seen.has(l.line_id)) return `duplicate leg for line_id ${l.line_id}`;
    seen.add(l.line_id);
    let sl = lines.get(l.line_id);
    if (isDistLineId(l.line_id)) {
      // Full-distribution legs are checked against the Blobs export, not the merged display slate.
      // Fail closed if the export is missing or the line isn't in it. Blanked / absent players are not sendable.
      if (!distExportReady(dist, slate)) return `full distribution export is unavailable`;
      const ex = findExportLine(dist, l.line_id);
      if (!ex) return `unknown line_id ${l.line_id} (not in the distribution export)`;
      if (!isPublishedPlayer(slate, ex)) return `${ex.player}: role uncertain, not on published list`;
      if (ex.game_id !== l.game_id || ex.player !== l.player || ex.stat !== l.stat || ex.team !== l.team)
        return `leg ${l.line_id} does not match the distribution export`;
      const publishedSameStat = (slate.lines || []).some((pl) =>
        !isDistLineId(pl.line_id) && pl.kind !== "game" &&
        playerKey(pl) === playerKey(ex) && pl.stat === ex.stat);
      if (publishedSameStat) return `${ex.player}: ${ex.stat} is already on the published list`;
      sl = ex;
    } else {
      if (!sl) return `unknown line_id ${l.line_id} (not on the current slate)`;
      if (sl.game_id !== l.game_id || sl.player !== l.player || sl.stat !== l.stat) return `leg ${l.line_id} does not match the slate line`;
      if (GAME_STATS.includes(l.stat) || sl.kind === "game") {
        if (sl.team !== l.team) return `leg ${l.line_id} does not match the slate game bet`;
        if (l.side !== sl.side || Number(l.threshold) !== Number(sl.threshold))
          return `leg ${l.line_id} does not match the slate game bet`;
        if (typeof sl.model_p !== "number" || !Number.isFinite(sl.model_p))
          return `leg ${l.line_id} has no model probability on the slate`;
      }
    }
    const g = games.get(l.game_id) || games.get(sl.game_id);
    if (!g) return `unknown game ${l.game_id}`;
    const ko = kickoffMs(g.kickoff_et);
    if (!Number.isFinite(ko)) return `${l.player}: ${g.away} @ ${g.home} has no readable kickoff time on the slate, so its timing cannot be checked`;
    if (nowMs < ko) continue;
    // t172/t173 (James, Nov 22 2026 8:46 PM ET "Allow in-game legs and same-game combos", 8:49 PM ET "Lift all rules except the
    // cash/400"): games in progress are fine for every slip; only a game that is over is refused (Kalshi can't fill it).
    if (gameOver(g, ko, nowMs, status)) return `${l.player}: ${g.away} @ ${g.home} is over`;
  }
  if (slip.season !== slate.season || slip.week !== slate.week) return "slip season/week does not match the current slate";
  return null;
}


// ---- 1.2 (Dec 28 2026, MNF NYG@DET): pre-kickoff lineup gate ----
// The post-inactives window run re-checks starters (qb_reconfirm.py: ESPN starter flag, auto QB swap) and inactives, and
// stamps football/lineup_check.json {games: {game_id: {checked_at}}} every run, changed or not (box/push_lineup_check.py).
// On Dec 28 the last check before slips went in was 7:33 PM for an 8:15 PM kickoff; the 8:00 PM re-check was held up and
// 26 slips were sent 8:05-8:11 PM on the 7:18 PM slate. From LINEUP_GATE_MIN before kickoff until kickoff, a leg's game must
// have a check no older than LINEUP_FRESH_MIN, or the slip is refused (fail closed: no stamp = refused). After kickoff the
// gate does not apply (in-game legs are James's rule, Nov 22). A starter change rebuilds the slate, so the old QB's line_ids
// stop matching and validateAgainstSlate refuses them.
export const LINEUP_GATE_MIN = 45;
export const LINEUP_FRESH_MIN = 20;
export function lineupGate(slip, slate, lineup, nowMs) {
  const games = new Map((slate.games || []).map(g => [g.game_id, g]));
  const done = new Set();
  for (const l of slip.legs || []) {
    if (done.has(l.game_id)) continue;
    done.add(l.game_id);
    const g = games.get(l.game_id);
    if (!g) continue;                                   // validateAgainstSlate already refuses unknown games
    const ko = kickoffMs(g.kickoff_et);
    if (!Number.isFinite(ko) || nowMs >= ko || nowMs < ko - LINEUP_GATE_MIN * 60000) continue;
    const st = lineup && lineup.games && lineup.games[l.game_id];
    const at = st ? Date.parse(st.checked_at) : NaN;
    const mins = Math.round((ko - nowMs) / 60000);
    if (!Number.isFinite(at))
      return `${g.away} @ ${g.home} kicks off in ${mins} min and its starters and inactives have not been re-checked yet; wait for the pre-game check`;
    const age = Math.round((nowMs - at) / 60000);
    if (nowMs - at > LINEUP_FRESH_MIN * 60000)
      return `${g.away} @ ${g.home} kicks off in ${mins} min; starters and inactives were last checked ${age} min ago (limit ${LINEUP_FRESH_MIN}); wait for the next pre-game check`;
  }
  return null;
}

// ---- server-side model numbers (069b item 2): the page's model / model_p are never trusted ----
const DEFAULT_CAL = { p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15, n: 0 };
const clampP = p => Math.min(0.99, Math.max(0.01, p));
// Same curve as README "Probability curve" / app.js pAtLeast / the bot's p_at_least. Returns P(actual >= x) or null (TD with x > 3).
// Anytime TD at x TDs: the model's chance of 1+ TD is 1 - e^(-expected TDs) (Poisson; see the Why panel), so
// expected TDs = -ln(1 - td_prob) and P(x or more) = 1 - sum_{k<x} e^-lam lam^k / k!. 2+ and 3+ come from the same number.
export function tdAtLeast(tdProb, x) {
  if (tdProb == null || !Number.isFinite(+tdProb)) return null;
  if (x <= 0) return 0.99;
  if (x > 3) return null;
  const lam = -Math.log(1 - Math.min(Math.max(+tdProb, 0), 0.99));
  let cdf = 0, term = Math.exp(-lam);
  for (let k = 0; k < x; k++) { cdf += term; term *= lam / (k + 1); }
  return clampP(1 - cdf);
}
export function pAtLeast(m, stat, x) {
  if (stat === "anytime TD") return tdAtLeast(m.td_prob ?? 0, x);
  const pts = [[0, 1]];
  // p_ceil = share with actual > ceiling = actual >= ceiling + 1 (whole numbers), so it anchors at ceiling + 1 (R20-01b).
  for (const [v, p] of [[m.floor, m.p_floor], [m.prediction, m.p_pred], [m.ceiling == null ? null : m.ceiling + 1, m.p_ceil]]) {
    if (v == null || !Number.isFinite(v)) continue;
    const last = pts[pts.length - 1];
    if (v <= last[0]) { last[1] = Math.min(last[1], p); continue; }
    pts.push([v, Math.min(p, last[1])]);
  }
  if (x <= 0) return 0.99;
  for (let i = 1; i < pts.length; i++) {
    const [x0, p0] = pts[i - 1], [x1, p1] = pts[i];
    if (x <= x1) return clampP(p0 + (p1 - p0) * (x - x0) / (x1 - x0));
  }
  const [xl, pl] = pts[pts.length - 1];
  const scale = Math.max(1, m.ceiling != null && m.prediction != null ? m.ceiling + 1 - m.prediction : xl * 0.25);
  return clampP(pl * Math.exp(-(x - xl) / scale));
}

// Chance v2 (Dec 21 2026): the slate line's chance_at ladder [[x, P(stat >= x)], ...] (dashboard/chance_v2.py), read the
// same way as app.js chanceAt(). Lines without it keep pAtLeast() above.
export function chanceAt(lad, x) {
  if (x <= 0) return 0.99;
  const [x0, p0] = lad[0];
  if (x <= x0) return x === x0 ? clampP(p0) : clampP(1 - (1 - p0) * x / x0);
  for (let i = 1; i < lad.length; i++) {
    const [xa, pa] = lad[i - 1], [xb, pb] = lad[i];
    if (x <= xb) return clampP(pa + (pb - pa) * (x - xa) / (xb - xa));
  }
  return clampP(lad[lad.length - 1][1]);
}
// The ladder points a leg needs (see CHANCE_WINDOW): every point within the window, plus the nearest point outside it on each
// side so a strike at the window's edge still interpolates. Points are [x, P(stat >= x)] numbers, oldest ladder order kept.
export function chanceWindow(lad, x) {
  const pts = lad.map(r => [+r[0], +r[1]]);
  let lo = 0, hi = pts.length - 1;
  while (lo < pts.length - 1 && pts[lo + 1][0] <= x - CHANCE_WINDOW) lo++;
  while (hi > 0 && pts[hi - 1][0] >= x + CHANCE_WINDOW) hi--;
  let out = pts.slice(lo, hi + 1);
  if (out.length > CHANCE_AT_MAX) {   // keep the points nearest the leg's own threshold
    const i = out.findIndex(r => r[0] >= x), mid = i < 0 ? out.length - 1 : i, half = Math.floor(CHANCE_AT_MAX / 2);
    const a = Math.max(0, Math.min(mid - half, out.length - CHANCE_AT_MAX));
    out = out.slice(a, a + CHANCE_AT_MAX);
  }
  return out;
}
export const ladderOk = lad => Array.isArray(lad) && lad.length > 0 && lad.every(r => Array.isArray(r) && r.length === 2 && Number.isFinite(+r[0]) && Number.isFinite(+r[1]));

// Overwrites each leg's model + model_p with the slate's numbers (call after validateAgainstSlate). Mutates and returns the slip.
export function applySlateModel(slip, slate, dist = null) {
  const lines = new Map(allSlateLines(slate).map(l => [l.line_id, l]));
  const games = new Map((slate.games || []).map(g => [g.game_id, g]));
  for (const l of slip.legs) {
    const ex = isDistLineId(l.line_id) ? findExportLine(dist, l.line_id) : null;
    const sl = ex || lines.get(l.line_id), g = games.get((sl && sl.game_id) || l.game_id) || {};
    if (!sl) throw new Error(`leg ${l.line_id} has no server-side line`);
    if (ex) {
      // Pin identity and anchors from the export; never from the client. model_p is computed here.
      l.game_id = ex.game_id;
      l.team = ex.team;
      l.player = ex.player;
      l.stat = ex.stat;
    }
    if (GAME_STATS.includes(l.stat) || sl.kind === "game") {
      if (typeof sl.model_p !== "number" || !Number.isFinite(sl.model_p)) {
        throw new Error(`leg ${l.line_id} has no model probability on the slate`);
      }
      l.model_p = sl.model_p;
      l.threshold = sl.threshold;
      l.side = sl.side;
      l.stat = sl.stat;
      l.team = sl.team;
      l.player = sl.player;
      if (g.kickoff_et) l.kickoff_et = g.kickoff_et;
      l.model = { model_version: g.model_version ?? null, floor: null, prediction: g.total_pts ?? g.margin ?? null,
        ceiling: null, td_prob: null, p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15, calibration_n: 0 };
      continue;
    }
    const c = (slate.calibration && slate.calibration[sl.stat]) || DEFAULT_CAL;
    l.model = { model_version: g.model_version ?? sl.model_version ?? null, floor: sl.floor ?? null, prediction: sl.prediction ?? null,
      ceiling: sl.ceiling ?? null, td_prob: sl.td_prob ?? null, p_floor: c.p_floor, p_pred: c.p_pred, p_ceil: c.p_ceil, calibration_n: c.n ?? 0 };
    if (g.kickoff_et) l.kickoff_et = g.kickoff_et;
    const tdOk = l.stat !== "anytime TD" || (l.threshold >= 1 && l.threshold <= 3);   // chance v2.1: TD ladder covers 1-3 TDs
    const useLad = tdOk && ladderOk(sl.chance_at);
    const p = useLad ? chanceAt(sl.chance_at, l.threshold) : pAtLeast(l.model, l.stat, l.threshold);
    if (useLad) l.model.chance_at = chanceWindow(sl.chance_at, l.threshold);
    if (p === null) {
      if (ex) throw new Error(`leg ${l.line_id} has no model probability on the export`);
    } else {
      l.model_p = +(l.side === "over" ? p : 1 - p).toFixed(4);
    }
  }
  return slip;
}

// Duplicate-content key (CTO r2 on PR #2, Nov 22 2026): mode + sorted (line_id, side, threshold). Same rule as the trade bot's
// slip_signature(). Two slips with this key inside DUP_WINDOW_MS are the same bet (double tap / bug), not a count limit.
export const DUP_WINDOW_MS = 5 * 60e3;
export function slipSignature(slip) {
  const legs = (slip.legs || []).map(l => [String(l.line_id), String(l.side), String(l.threshold)]);
  legs.sort((a, b) => (a.join("\u0000") < b.join("\u0000") ? -1 : a.join("\u0000") > b.join("\u0000") ? 1 : 0));
  return JSON.stringify([slip.mode, legs]);
}

// Statuses the page shows as placed (the trade bot's own words included, Dec 18 2026: "filled"/"executed" are read as placed).
export const PLACED_STATUSES = new Set(["placed", "paper_filled", "filled", "executed", "settled"]);
// Statuses that end a slip's run on the bot side; a leg with no result of its own then shows the slip's status (a combo is
// one Kalshi order, so the bot may write one slip status and no per-leg results).
const FINAL_FOR_LEGS = new Set(["placed", "paper_filled", "filled", "executed", "settled", "rejected", "dropped", "needs_review"]);

// Page-visible view of a stored row (no prices, no tickers: the trade bot writes only public fields here).
export function publicSlip(row) {
  const res = row.result_json || {};
  const legsRes = new Map(((res.legs) || []).map(x => [x.line_id, x]));
  const slipSt = String(row.status || "received");
  const inherit = row.mode === "combo" ? slipSt !== "partially_placed" && slipSt !== "paper_partial" && FINAL_FOR_LEGS.has(slipSt)
    : PLACED_STATUSES.has(slipSt);   // singles: only a fully placed slip says every leg was placed
  const legs = ((row.slip_json && row.slip_json.legs) || []).map(l => {
    const r = legsRes.get(l.line_id) || {};
    const out = { line_id: l.line_id, player: l.player, stat: l.stat, side: l.side, threshold: l.threshold,
      status: r.status || (inherit ? slipSt : "received"), reason: r.reason || null };
    for (const k of ["requested_threshold", "matched_threshold", "snap_dist", "snap"]) if (r[k] != null) out[k] = r[k];
    return out;
  });
  const out = { slip_id: row.slip_id, status: row.status, mode: row.mode, paper: row.paper, stake_usd: row.stake_usd,
    created_at: row.created_at, legs };
  if (row.updated_at || res.updated_at) out.updated_at = row.updated_at || res.updated_at;
  if (res.message) out.message = res.message;
  for (const k of ["paper_cost_usd", "paper_payout_usd", "pnl_usd", "settled_at"]) if (k in res) out[k] = res[k];
  // Dec 31 2026: when the trade bot's live permission (NCB lease) ends, so the page can warn days ahead (bot 2.7.4+ writes it)
  if (typeof res.bot_lease_expiry === "string" && /^\d{4}-\d{2}-\d{2}T/.test(res.bot_lease_expiry)) out.bot_lease_expiry = res.bot_lease_expiry.slice(0, 32);
  return out;
}

// GET /api/slips?limit= list: newest first, default 50, hard cap 100. Returns null when the query is unusable.
export const LIST_DEFAULT = 50;
export const LIST_MAX = 100;
export function parseListLimit(raw) {
  if (raw == null || raw === "") return LIST_DEFAULT;
  if (typeof raw !== "string" && typeof raw !== "number") return null;
  if (typeof raw === "string" && !/^[0-9]+$/.test(raw.trim())) return null;
  const n = typeof raw === "number" ? raw : Number(raw.trim());
  if (!Number.isInteger(n) || n < 1) return null;
  return Math.min(LIST_MAX, n);
}

// Public cards for the My bets tab. Only fields publicSlip already exposes (cost/P&L only when present on the row).
// GET /api/slips?ids=a,b,c (Dec 18 2026): the page asks for its own sent slips by id, so a slip older than the newest 100
// still gets its status. null = unusable list. At most LIST_MAX ids.
export function parseIdList(raw, idRe = /^[A-Za-z0-9-]{8,64}$/) {
  if (raw == null || raw === "") return [];
  if (typeof raw !== "string") return null;
  const ids = [...new Set(raw.split(",").map(s => s.trim()).filter(Boolean))];
  if (ids.length > LIST_MAX || ids.some(x => !idRe.test(x))) return null;
  return ids;
}
export function publicSlipList(rows, limit = LIST_DEFAULT) {
  const out = [];
  for (const row of rows || []) {
    if (!row || typeof row !== "object" || !row.slip_id) continue;
    out.push(publicSlip(row));
  }
  out.sort((a, b) => {
    const ta = Date.parse(a.created_at) || 0, tb = Date.parse(b.created_at) || 0;
    if (tb !== ta) return tb - ta;
    return String(b.slip_id).localeCompare(String(a.slip_id));
  });
  return out.slice(0, limit);
}
