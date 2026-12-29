// Football IQ dashboard. Static page: loads data/slate.json (our frozen projections, plus published numbers for games
// not frozen yet, + graded calibration),
// lets you pick Over / Under on player lines, and sends the slip to the trade bot's intake (config.json intake_url).
// Football metrics only on the slate. Listed Kalshi strikes are fetched separately (GET /api/kalshi-strikes) for the
// picker only: no prices, and they never enter the slate, model files or backtests. The trade bot still matches on its side.
"use strict";

const STAT_LABEL = {
  "pass att": "Pass att", "completions": "Completions", "pass yds": "Pass yds", "pass TD": "Pass TDs", "INT": "INTs",
  "rush att": "Rush att", "rush yds": "Rush yds", "receptions": "Receptions", "rec yds": "Rec yds",
  "rush+rec yds": "Rush+rec yds", "anytime TD": "Anytime TD",
  "game winner": "Game winner", "spread": "Spread", "total pts": "Total points",
};
const GAME_STATS = new Set(["game winner", "spread", "total pts"]);
const isGameLine = l => !!(l && (l.kind === "game" || GAME_STATS.has(l.stat)));
const STAT_ORDER = Object.keys(STAT_LABEL);
const YARD_STATS = new Set(["pass yds", "rush yds", "rec yds", "rush+rec yds"]);
const DEFAULT_CAL = { p_floor: 0.80, p_pred: 0.50, p_ceil: 0.15, n: 0, source: "default" };
const LS_SLIP = "fiq.slip.v2";   // the old single basket; slips.js migrates it into "Slip 1" once

const S = {
  config: { intake_url: "", default_paper: true },
  slate: null, sample: false,
  games: new Map(), lines: new Map(),
  status: new Map(),     // game_id -> { state: pre|in|post, final, detail } from data/game-status.json (display only)
  markets: null,         // GET /api/kalshi-strikes: games[game_id][stat][normName] -> [thresholds]. Execution only.
  marketsState: "idle",  // idle | loading | ready | error | auth (401: slip passcode missing or wrong)
  mflags: null,          // GET /api/market-flags (Linemate market-activity labels). DISPLAY ONLY: never read by any projection or pick code.
  mflagsState: "idle",   // idle | ready | none | error
  mflagsAt: 0,           // Date.now() when mflags was fetched (the page ages the server's age_s with this)
  mfOpen: new Set(),     // game_ids whose market panel is open (kept across redraws)
  mfHow: false,          // "How these are measured" open
  grades: null,          // GET /data/grades.json: post-game results check (football-grade). DISPLAY ONLY.
};

// ---------- storage (per-viewer convenience only; may be unavailable) ----------
function load(key, dflt) { try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : dflt; } catch { return dflt; } }
function save(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch { /* private mode */ } }

// ---------- model probability ----------
// P(actual >= x) from three anchors measured on our graded history:
//   floor -> p_floor, prediction -> p_pred, ceiling -> p_ceil; P(actual >= 0) = 1.
// Linear between anchors, exponential tail past the ceiling. The same curve is documented in README.md so the
// trade bot can recompute it at a nearby whole number.
function calFor(stat) { return (S.slate && S.slate.calibration && S.slate.calibration[stat]) || DEFAULT_CAL; }

// Anytime TD at x TDs: the model's chance of 1+ TD is 1 - e^(-expected TDs) (Poisson; see the Why panel), so
// expected TDs = -ln(1 - td_prob) and P(x or more) = 1 - sum_{k<x} e^-lam lam^k / k!. 2+ and 3+ come from the same number.
function tdAtLeast(tdProb, x) {
  if (tdProb == null || !isFinite(tdProb)) return null;
  if (x <= 0) return 0.99;
  if (x > 3) return null;
  const lam = -Math.log(1 - Math.min(Math.max(+tdProb, 0), 0.99));
  let cdf = 0, term = Math.exp(-lam);
  for (let k = 0; k < x; k++) { cdf += term; term *= lam / (k + 1); }
  return clamp(1 - cdf);
}
// v1.3 chance v2 (Dec 21 2026, James: "do better at picking the over under"): when the export attached chance_at
// ([[x, P(stat >= x)], ...] from dashboard/chance_v2.py: prediction blended with the player's recent games, spread from
// our graded misses), read it; a line without it keeps the calibration curve below. Same reader as netlify/lib/slips.mjs.
function chanceAt(lad, x) {
  if (x <= 0) return 0.99;
  const [x0, p0] = lad[0];
  if (x <= x0) return x === x0 ? clamp(p0) : clamp(1 - (1 - p0) * x / x0);
  for (let i = 1; i < lad.length; i++) {
    const [xa, pa] = lad[i - 1], [xb, pb] = lad[i];
    if (x <= xb) return clamp(pa + (pb - pa) * (x - xa) / (xb - xa));
  }
  return clamp(lad[lad.length - 1][1]);
}
const hasChance = line => Array.isArray(line && line.chance_at) && line.chance_at.length > 0;
function pAtLeast(line, x) {
  if (line.stat === "anytime TD") return hasChance(line) && x >= 1 && x <= 3 ? chanceAt(line.chance_at, x) : tdAtLeast(line.td_prob, x);  // v1.3: chance v2.1 TD
  if (hasChance(line)) return chanceAt(line.chance_at, x);
  const c = calFor(line.stat);
  const pts = [[0, 1]];
  // p_ceil = share with actual > ceiling = actual >= ceiling + 1 (whole numbers), so it anchors at ceiling + 1 (R20-01b).
  for (const [v, p] of [[line.floor, c.p_floor], [line.prediction, c.p_pred], [line.ceiling == null ? null : line.ceiling + 1, c.p_ceil]]) {
    if (v == null || !isFinite(v)) continue;
    const last = pts[pts.length - 1];
    if (v <= last[0]) { last[1] = Math.min(last[1], p); continue; } // equal / out-of-order anchors merge
    pts.push([v, Math.min(p, last[1])]);                             // keep the curve non-increasing
  }
  if (x <= 0) return 0.99;
  for (let i = 1; i < pts.length; i++) {
    const [x0, p0] = pts[i - 1], [x1, p1] = pts[i];
    if (x <= x1) return clamp(p0 + (p1 - p0) * (x - x0) / (x1 - x0));
  }
  const [xl, pl] = pts[pts.length - 1];
  const scale = Math.max(1, line.ceiling != null && line.prediction != null ? line.ceiling + 1 - line.prediction : xl * 0.25);
  return clamp(pl * Math.exp(-(x - xl) / scale));
}
function clamp(p) { return Math.min(0.99, Math.max(0.01, p)); }
function legP(line, side, t) {
  // Game bets already carry model_p for this exact side. Never fall through to pAtLeast()
  // (that curve is for player floor/proj/ceil and treats a missing projection as a 37% tail).
  if (isGameLine(line)) {
    return (line.model_p != null && isFinite(Number(line.model_p))) ? clamp(+line.model_p) : null;
  }
  const p = pAtLeast(line, t);
  return p == null ? null : side === "over" ? p : 1 - p;
}
const pct = p => p == null ? "–" : `${Math.round(p * 100)}%`;

// ---------- time ----------
function kickoffMs(g) {
  if (!g || !g.kickoff_et) return Infinity;
  let s = String(g.kickoff_et).replace(" ", "T");
  if (!/[zZ]|[+-]\d\d:?\d\d$/.test(s)) {          // no offset stored: it is Eastern time
    const m = +s.slice(5, 7);
    s += (m >= 4 && m <= 10) ? "-04:00" : "-05:00";
  }
  const t = Date.parse(s);
  return isNaN(t) ? Infinity : t;
}
// isLocked = kicked off (display only since t173: LIVE badge). Display is separate: a game stays on the board, marked
// LIVE, until it is over (t168, James: "Only if a game is over do you stop showing games").
const isLocked = g => !S.sample && Date.now() >= kickoffMs(g);
const OVER_FALLBACK_MS = 4.5 * 3600e3;   // no status for a game: treat it as over 4.5 h after kickoff
// Over = ESPN scoreboard says final (data/game-status.json); without a status, kickoff + 4.5 h.
function isOver(g) {
  if (S.sample) return false;
  const st = S.status.get(g.game_id);
  if (st && st.final) return true;
  if (st && (st.state === "pre" || st.state === "in")) return false;
  const t = kickoffMs(g);
  return isFinite(t) && Date.now() >= t + OVER_FALLBACK_MS;
}
const isInProgress = g => isLocked(g) && !isOver(g);
// t172/t173 (James, Nov 22 2026 8:46 PM ET "Allow in-game legs and same-game combos", 8:49 PM ET "Lift all rules except the
// cash/400"): any game that is not over takes legs, combos and singles alike. Finished games can't be filled on Kalshi.
const canAddLeg = (g, _combo) => !isOver(g);
function fmtKick(g) {
  const t = kickoffMs(g);
  if (!isFinite(t)) return "";
  return new Date(t).toLocaleString(undefined, { weekday: "short", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" }) + " ET";
}

// ---------- DOM helpers ----------
const $ = id => document.getElementById(id);
function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids) if (k != null) n.append(k);
  return n;
}
const fmtNum = v => v == null ? "–" : (Math.round(v * 10) / 10).toString();

// ---------- picks: one tap = one leg ----------
// Each line offers up to four buttons built from our own floor / prediction / ceiling (football numbers only):
//   Floor  = Over the floor   (at least round(floor))
//   Proj   = Over the projection
//   Under  = Under the projection (fewer than round(prediction))
//   Ceil   = Under the ceiling (at most the ceiling, i.e. fewer than round(ceiling)+1). Allowed in combos and singles (t173).
// Anytime TD: Yes / No for 1+, plus Yes for 2+ and 3+ TDs (same model chance, Poisson).
const TD_COUNTS = [1, 2, 3];
const TIER_LABEL = { floor: "Floor", pred: "Proj", under: "Under", over: "Over", ceil: "Ceiling", td_yes: "Yes", td_no: "No", td_multi: "Yes", td_multi_no: "No", game: "" };
function standardThresholds(l) {
  if (isGameLine(l)) return [];
  if (l.stat === "anytime TD") return l.td_prob == null ? [] : TD_COUNTS;
  const f = l.floor == null ? null : Math.round(l.floor);
  const p = l.prediction == null ? null : Math.round(l.prediction);
  const c = l.ceiling == null ? null : Math.round(l.ceiling);
  const step = YARD_STATS.has(l.stat) ? 10 : 1;
  const out = new Set();
  for (const v of [f, p, c]) if (v != null && v >= 1) out.add(v);
  if (p != null) for (const d of [-2 * step, -step, step, 2 * step]) if (p + d >= 1) out.add(p + d);
  return [...out].sort((a, b) => a - b);
}
function picksFor(l) {
  if (isGameLine(l)) return [];
  if (l.stat === "anytime TD") {
    if (l.td_prob == null) return [];
    // FIB-32 (Dec 10 2026): 2+ and 3+ TDs also get a No box (No, under 2 / under 3 TDs = 1 - the Yes chance), same as the anytime No.
    return [{ tier: "td_yes", side: "over", t: 1 }, { tier: "td_no", side: "under", t: 1 },
      { tier: "td_multi", side: "over", t: 2 }, { tier: "td_multi_no", side: "under", t: 2 },
      { tier: "td_multi", side: "over", t: 3 }, { tier: "td_multi_no", side: "under", t: 3 }];
  }
  const out = [];
  for (const t of standardThresholds(l)) {
    out.push({ tier: "over", side: "over", t });
    out.push({ tier: "under", side: "under", t });
  }
  return out;
}
function normPlayerName(s) {
  return String(s || "").toLowerCase().replace(/[.'`’]/g, "").replace(/\b(jr|sr|ii|iii|iv|v)\b/g, "")
    .replace(/[^a-z ]/g, " ").trim().replace(/\s+/g, " ");
}
// undefined = markets not applied (still loading, error, or a game line). [] = loaded and no market.
function liveStrikesFor(l) {
  if (!l || isGameLine(l)) return undefined;
  if (S.marketsState !== "ready" || !S.markets) return undefined;
  const g = S.markets.games && S.markets.games[l.game_id];
  const rec = g && g[l.stat] && g[l.stat][normPlayerName(l.player)];
  return Array.isArray(rec) ? rec : [];
}

function tdLegWords(leg, yes1, no1) {
  const t = Number(leg.threshold) || 1;
  if (leg.side === "over") return t > 1 ? `Scores ${t}+ TDs` : yes1;
  return t > 1 ? `No, under ${t} TDs` : no1;
}
function pickText(l, pk) {
  if (pk.tier === "td_multi") return `${pk.t}+ TDs`;
  if (pk.tier === "td_yes") return "Yes, scores a TD";
  if (pk.tier === "td_no") return "No TD";
  if (pk.tier === "td_multi_no") return `No, under ${pk.t} TDs`;
  if (isGameLine(l) && l.label) return l.label;
  return pk.side === "over" ? `Over ${pk.t}` : `Under ${pk.t}`;
}
function legWhat(l, leg) {
  if (isGameLine(l) && l.label) return l.label;
  if (l.stat === "anytime TD") return tdLegWords(leg, "Scores a TD", "No TD");
  return `${leg.side === "over" ? "Over" : "Under"} ${leg.threshold} ${STAT_LABEL[l.stat] || l.stat}`;
}
const STAT_PHRASE = {
  "pass att": "pass attempts", "completions": "completions", "pass yds": "passing yards",
  "pass TD": "passing TDs", "INT": "interceptions", "rush att": "rush attempts",
  "rush yds": "rushing yards", "receptions": "receptions", "rec yds": "receiving yards",
  "rush+rec yds": "rush + receiving yards",
};
function legTitle(l, leg) {
  if (!l || !leg) return "";
  if (l.stat === "game winner") return `${l.label || `${l.player} to win`} (game winner)`;
  if (l.stat === "spread") return `${l.label || `${l.player} ${leg.side === "over" ? "-" : "+"}${leg.threshold}`} (spread)`;
  if (l.stat === "total pts") return `${l.label || `${leg.side === "over" ? "Over" : "Under"} ${leg.threshold}`} (total points)`;
  if (l.stat === "anytime TD") return `${l.player}: ${tdLegWords(leg, "Yes, scores a TD", "No TD")}`;
  const side = leg.side === "over" ? "Over" : "Under";
  const phrase = STAT_PHRASE[l.stat] || String(STAT_LABEL[l.stat] || l.stat).toLowerCase();
  return `${l.player}: ${side} ${leg.threshold} ${phrase}`;
}
function toastLabel(l, leg) {
  if (isGameLine(l) && l.label) return l.label;
  return legTitle(l, leg);
}


// Same formulas as dashboard/game_bets.py: Normal(margin, 13.5) and Normal(total, total_sd). Football numbers only.
const P_WIN_SD = 13.5, TOTAL_SD_DEFAULT = 13.7, TOTAL_LADDER = [-2, -1, 0, 1, 2];
function erf(x) { // Abramowitz & Stegun 7.1.26
  const s = x < 0 ? -1 : 1, a = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * a);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a);
  return s * y;
}
function phi(z) { return 0.5 * (1 + erf(z / Math.SQRT2)); }
function pCoverFav(margin, spread, sd = P_WIN_SD) {
  if (margin == null || spread == null || !isFinite(margin) || !isFinite(spread) || sd <= 0) return null;
  return clamp(1 - phi((spread - margin) / sd));
}
function pTotalAtLeast(pred, thresh, sd = TOTAL_SD_DEFAULT) {
  if (pred == null || thresh == null || !isFinite(pred) || !isFinite(thresh) || sd <= 0) return null;
  return clamp(1 - phi(((thresh - 0.5) - pred) / sd));
}
function canonThr(threshold) {
  const t = Number(threshold);
  if (!Number.isFinite(t)) return String(threshold);
  if (Math.abs(t - Math.round(t)) < 1e-9) return String(Math.round(t));
  return t.toFixed(1);
}
function fmtSpread(x) { return canonThr(x); }
function spreadStrikes(margin, deltas = [-2, -1, 0, 1, 2]) {
  if (margin == null || !isFinite(margin) || margin <= 0) return [];
  const center = Math.floor(margin) + 0.5, out = [], seen = new Set();
  for (const d of deltas) {
    const s = center + d;
    if (s <= 0 || seen.has(s)) continue;
    seen.add(s); out.push(s);
  }
  return out;
}
function makeGameBets(g, totalSd = TOTAL_SD_DEFAULT) {
  if (!g || !g.game_id) return [];
  const gid = g.game_id, away = g.away, home = g.home, winner = g.winner, margin = g.margin, total = g.total_pts;
  const out = [];
  const bet = (stat, team, side, threshold, model_p, label) => {
    const p = model_p == null ? null : +Number(model_p).toFixed(4);
    out.push({ line_id: `${gid}|game|${stat}|${team}|${side}|${canonThr(threshold)}`, game_id: gid, team, player: team, stat, side,
      threshold, model_p: p, kind: "game", label, floor: null, prediction: null, ceiling: null, td_prob: null, lower_prob: false });
  };
  let pw = g.p_win;
  if (pw == null && margin != null && isFinite(margin)) pw = clamp(phi(margin / P_WIN_SD));
  if (winner && winner !== "TIE" && pw != null) {
    const dog = winner === away ? home : away;
    bet("game winner", winner, "over", 1, pw, `${winner} to win`);
    if (dog) bet("game winner", dog, "over", 1, 1 - pw, `${dog} to win`);
  }
  if (winner && winner !== "TIE" && margin != null && isFinite(margin) && margin > 0) {
    const dog = winner === away ? home : away;
    for (const spr of spreadStrikes(margin)) {
      const pFav = pCoverFav(margin, spr);
      if (pFav == null) continue;
      bet("spread", winner, "over", spr, pFav, `${winner} -${fmtSpread(spr)}`);
      if (dog) bet("spread", winner, "under", spr, 1 - pFav, `${dog} +${fmtSpread(spr)}`);
    }
  }
  if (total != null && isFinite(total)) {
    const center = Math.max(1, Math.round(total));
    const seen = new Set();
    for (const d of TOTAL_LADDER) {
      const thr = center + d;
      if (thr < 1 || seen.has(thr)) continue;
      seen.add(thr);
      const pOver = pTotalAtLeast(total, thr, totalSd);
      if (pOver == null) continue;
      bet("total pts", "GAME", "over", thr, pOver, `Over ${thr}`);
      bet("total pts", "GAME", "under", thr, 1 - pOver, `Under ${thr}`);
    }
  }
  return out;
}
function ensureGameBets() {
  const sd = (S.slate && S.slate.total_sd) || TOTAL_SD_DEFAULT;
  for (const g of S.games.values()) {
    if (!(g.bets && g.bets.length)) g.bets = makeGameBets(g, sd);
    for (const b of g.bets || []) S.lines.set(b.line_id, { ...b, game_id: g.game_id, kind: "game" });
  }
}

function isDisplayOnly(l) { return l && (l.sendable === false || l.role_uncertain === true); }

const STRONG_NO = 0.65;
function primaryUnderP(l) {
  if (isGameLine(l)) return l.side === "under" ? (l.model_p ?? 0) : (1 - (l.model_p ?? 0));
  if (l.stat === "anytime TD") return 1 - (l.td_prob ?? 0);
  const over = pAtLeast(l, l.prediction);
  return over == null ? 0 : 1 - over;
}
function bestSideP(l) {
  const u = primaryUnderP(l);
  return Math.max(u, 1 - u);
}
function calModel(l) {
  const c = (S.slate && S.slate.calibration && S.slate.calibration[l.stat]) || { p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15 };
  return { floor: l.floor, prediction: l.prediction, ceiling: l.ceiling, td_prob: l.td_prob,
    p_floor: c.p_floor, p_pred: c.p_pred, p_ceil: c.p_ceil };
}
function isStrongNo(l) { return primaryUnderP(l) >= STRONG_NO; }

// ---------- filters ----------
const F = { game: "", stat: "" };
function chip(text, active, onclick, extra = "") { return el("button", { type: "button", class: `chip${active ? " on" : ""} ${extra}`, "aria-pressed": String(active), onclick, text }); }
function renderFilters() {
  const gc = $("gameChips"); gc.replaceChildren();
  gc.append(chip("All games", !F.game, () => { F.game = ""; renderFilters(); renderBoard(); }));
  for (const g of S.games.values()) {
    if (!$("fOpen").checked && isOver(g)) continue;
    const live = isInProgress(g);
    gc.append(chip(`${live ? "● " : ""}${g.away} @ ${g.home}`, F.game === g.game_id, () => { F.game = F.game === g.game_id ? "" : g.game_id; renderFilters(); renderBoard(); }, isLocked(g) ? "dim" : ""));
  }
  const sc = $("statChips"); sc.replaceChildren();
  const playerStats = [...new Set([...S.lines.values()].filter(l => !isGameLine(l)).map(l => l.stat))]
    .sort((a, b) => STAT_ORDER.indexOf(a) - STAT_ORDER.indexOf(b));
  const gameStats = STAT_ORDER.filter(s => GAME_STATS.has(s) && [...S.lines.values()].some(l => l.stat === s));
  sc.append(chip("All stats", !F.stat, () => { F.stat = ""; renderFilters(); renderBoard(); }));
  for (const s of gameStats) sc.append(chip(STAT_LABEL[s] || s, F.stat === s, () => { F.stat = F.stat === s ? "" : s; renderFilters(); renderBoard(); }));
  for (const s of playerStats) sc.append(chip(STAT_LABEL[s] || s, F.stat === s, () => { F.stat = F.stat === s ? "" : s; renderFilters(); renderBoard(); }));
  syncChipOverflow();
}
function syncChipOverflow() {
  for (const id of ["statChips", "gameChips"]) {
    const row = $(id), wrap = $(id + "Wrap");
    if (!row || !wrap) continue;
    wrap.classList.toggle("has-overflow", row.scrollWidth - row.clientWidth > 8);
  }
}

// ---------- board ----------

// ---------- FIB-35 (Dec 10 2026, James 6:49 PM ET): open sections survive background re-renders; accordion; "Keep sections open" ----------
// Root cause of "pop open stuff automatically closes": renderBoard() rebuilds the whole board (board.replaceChildren()), and the
// 60 s background pulls call it: loadStrikes() (every pull; 401 when not signed in for slips), loadStatus() / loadMarketFlags()
// (when the data changes). Every <details> was recreated closed. Now each collapsible has a stable key and its open state
// is kept in OS.open, restored after every render; the scroll position is restored too.
const OS = { open: new Set(), keep: false, restoring: false, wired: false };
const OS_LS = "fiq_keep_sections_open";
// [css selector, attribute that holds the stable id]
const OS_KINDS = [["details.game-bets", "data-gb"], ["details.gb-sec", "data-gbsec"], ["details.player", "data-player"],
  ["details.line", "data-line"], ["details.mkt", "data-mkt"], ["details.team-lines", "data-tl"]];
function osKey(d) {
  for (const [sel, attr] of OS_KINDS) if (d.matches(sel) && d.hasAttribute(attr)) return sel + "#" + d.getAttribute(attr);
  return null;
}
function osLevel(d) {
  // siblings at the same level: same kind, same parent scope
  for (const [sel] of OS_KINDS) if (d.matches(sel)) return sel;
  return null;
}
function osScope(d) {
  if (d.matches("details.line")) return d.closest("details.player") || document;
  if (d.matches("details.gb-sec")) return d.closest("details.game-bets") || document;
  return document;   // players, game-bets, market panels: one open across the board
}
function osCapture() {
  for (const [sel] of OS_KINDS) for (const d of document.querySelectorAll(sel)) {
    const k = osKey(d); if (!k) continue;
    if (d.open) OS.open.add(k); else OS.open.delete(k);
  }
}
function osRestore() {
  OS.restoring = true;
  for (const [sel] of OS_KINDS) for (const d of document.querySelectorAll(sel)) {
    const k = osKey(d); if (k) d.open = OS.open.has(k);
  }
  OS.restoring = false;
}
function osAccordion(d) {
  if (OS.keep || !d.open) return;
  const sel = osLevel(d); if (!sel) return;
  const scope = osScope(d);
  for (const o of scope.querySelectorAll(sel)) {
    if (o === d || !o.open) continue;
    if (d.contains(o) || o.contains(d)) continue;        // never close a parent or a child of the one just opened
    if (osScope(o) !== scope) continue;                  // same scope only (e.g. lines only within the same player)
    o.open = false;
    const k = osKey(o); if (k) OS.open.delete(k);
  }
}
function osWire() {
  if (OS.wired) return; OS.wired = true;
  try { OS.keep = localStorage.getItem(OS_LS) === "1"; } catch { /* private mode */ }
  const t = $("fKeepOpen");
  if (t) { t.checked = OS.keep; t.addEventListener("change", () => { OS.keep = t.checked; try { localStorage.setItem(OS_LS, OS.keep ? "1" : "0"); } catch { /* ignore */ } }); }
  // toggle does not bubble, so listen in the capture phase on the document.
  document.addEventListener("toggle", ev => {
    const d = ev.target;
    if (!(d instanceof HTMLDetailsElement) || OS.restoring) return;
    const k = osKey(d); if (!k) return;
    if (d.open) {
      OS.open.add(k);
      osAccordion(d);
    } else {
      OS.open.delete(k);
      // a closed section forgets its open children, so reopening it starts collapsed
      for (const c of d.querySelectorAll("details")) { const ck = osKey(c); if (ck) { OS.open.delete(ck); c.open = false; } }
    }
  }, true);
}

function renderBoard() {
  osWire();
  osCapture();
  const scrollY = window.scrollY;
  const board = $("board"); board.replaceChildren();
  if (!B.idx) buildLegIndex();
  const q = $("fSearch").value.trim().toLowerCase(), showFinished = $("fOpen").checked;
  let shown = 0;
  for (const g of S.games.values()) {
    if (F.game && g.game_id !== F.game) continue;
    const locked = isLocked(g), over = isOver(g), live = locked && !over;
    if (over && !showFinished) continue;
    const teamHit = !q || g.away.toLowerCase() === q || g.home.toLowerCase() === q
      || `${g.away} @ ${g.home}`.toLowerCase().includes(q) || `${g.away}@${g.home}`.toLowerCase() === q;
    const wantGame = GAME_STATS.has(F.stat);
    let lines = [...S.lines.values()].filter(l => l.game_id === g.game_id && !isGameLine(l) && (!F.stat || l.stat === F.stat) &&
      (!q || l.player.toLowerCase().includes(q) || l.team.toLowerCase() === q));
    if (wantGame) lines = [];
    if ($("fStrongNo") && $("fStrongNo").checked) lines = lines.filter(isStrongNo);
    if ($("fBest") && $("fBest").checked) lines.sort((a, b) => bestSideP(b) - bestSideP(a) || (a.player || "").localeCompare(b.player || ""));
    const gbRows = (g.bets || []).filter(b => !wantGame || b.stat === F.stat);
    const showGb = (!F.stat || wantGame) && gbRows.length;
    if (!lines.length && !showGb && !teamHit) continue;
    const byPlayer = new Map();
    for (const l of lines) { const k = `${l.team}|${l.player}`; if (!byPlayer.has(k)) byPlayer.set(k, []); byPlayer.get(k).push(l); }
    const inSlip = B.games.has(g.game_id);
    const card = el("article", { class: `game${over ? " locked" : live ? " live" : ""}${inSlip ? " has-leg" : ""}`, "data-game": g.game_id });
    const h = el("header", { class: "game-head" }, el("h3", { text: `${g.away} @ ${g.home}` }));
    if (g.frozen === false && !locked) h.firstChild.append(el("span", { class: "badge",
      title: "Published numbers. The game is frozen 60-90 min before kickoff and the numbers can change then (inactives).", text: "not frozen yet" }));
    const fr = globalThis.__FIQ_FRESH ? globalThis.__FIQ_FRESH.gameFresh(g, S.slate) : null;
    if (fr && fr.stale && !S.sample) h.firstChild.append(el("span", { class: "badge stale", title: fr.text, text: "\u26a0 not updated after inactives" }));
    for (const b of stakesBadges(g)) h.firstChild.append(el("span", { class: "badge", title: b.title, text: b.text }));   // v1.6
    if (live) h.firstChild.append(el("span", { class: "badge live", title: "In progress. Legs can still be added until the game is final.", text: "LIVE" }));
    if (over) h.firstChild.append(el("span", { class: "badge final", text: "FINAL" }));
    const gr = over ? gradeFor(g.game_id) : null;
    if (over) h.firstChild.append(gr
      ? el("span", { class: "badge checked", title: "After the game, the numbers published before kickoff were checked against what actually happened.", text: "\u2713 checked vs actual" })
      : el("span", { class: "badge unchecked", title: "The results check runs automatically after each game (usually within a few hours of the final).", text: "results check pending" }));
    if (inSlip) h.firstChild.append(el("span", { class: "badge inslip", text: "leg in slip" }));
    const winTxt = g.winner ? `Model: ${g.winner} by ${fmtNum(g.margin)} · total ${fmtNum(g.total_pts)}` : "";
    const sub = el("div", { class: "game-sub" }, el("span", { text: over ? "Final" : live ? `Live${statusDetail(g)} · legs open until final` : fmtKick(g) }), el("span", { text: winTxt }));
    if (fr && !S.sample) sub.append(el("span", { class: `game-fresh${fr.stale ? " stale" : ""}`, text: fr.text }));
    if (g.why && g.why.text) sub.append(el("button", { type: "button", class: "why-btn", text: "Why these numbers",
      onclick: ev => { ev.stopPropagation(); openWhy(g, null, null, []); } }));
    h.append(sub);
    if (gr) h.append(el("div", { class: "grade-sub small", text: gradeLine(gr) }));
    card.append(h);
    const mp = renderMarketPanel(g);   // market activity warning labels: display only, separate from the model sections below
    if (mp) card.append(mp);
    const gb = showGb ? renderGameBets(g, !canAddLeg(g, isCombo()), wantGame ? F.stat : "") : null;
    if (gb) card.append(gb);
    const tlb = !F.stat ? renderTeamLines(g) : null;
    if (tlb) card.append(tlb);
    if (F.stat === "anytime TD") {
      card.append(el("p", { class: "atd-note muted small", text: "Anytime TD lists every player the model projected a TD chance for, including below 50%. No is often the stronger side. A badge marks No or Under at 65% or higher." }));
    }
    for (const [k, ls] of byPlayer) {
      const [team, player] = k.split("|");
      // FIB-32 (Dec 10 2026): every player and every stat line starts collapsed on every load (nothing remembered).
      const nameRow = el("summary", { class: "player-name" }, el("b", { text: player }), el("span", { class: "team", text: team }),
        el("span", { class: "psum muted", text: playerSummary(ls) }), el("span", { class: "chev", text: "\u25be" }));
      const p = el("details", { class: "player", "data-player": `${g.game_id}|${k}` }, nameRow);
      p.append(el("button", { type: "button", class: "why-btn", text: "All stats for this player",
        title: "One tab per stat line. Each stat line also has its own Why these numbers button.",
        onclick: ev => { ev.stopPropagation(); openWhy(g, player, team, ls); } }));
      ls.sort((a, b) => STAT_ORDER.indexOf(a.stat) - STAT_ORDER.indexOf(b.stat));
      for (const l of ls) p.append(renderLine(l, !canAddLeg(g, isCombo())));
      card.append(p);
    }
    board.append(card); shown++;
  }
  if (!shown) board.append(el("div", { class: "empty", text: S.games.size ? "No lines match these filters." : "No slate loaded." }));
  osRestore();
  if (window.scrollY !== scrollY) window.scrollTo(0, scrollY);
}

// ---------- market activity panel (Linemate): DISPLAY ONLY ----------
// Warning labels from GET /api/market-flags. This block, loadMarketFlags() and the CSS are the only places that touch the
// data. It is never merged into S.slate / S.games / S.lines and never read by pAtLeast, legP, bestSideP, isStrongNo,
// enforceRules, ensureGameBets, toggleLeg or submit (dashboard/tests/market_flags_test.mjs checks that).
const MF_LABELS = ["high_volume", "large_trade", "big_mover", "exchanges_disagree", "heavy_activity"];
function mfMoney(v) {
  v = Number(v) || 0;
  if (v >= 1e6) return `$${(v / 1e6).toFixed(1)}M`;
  if (v >= 1e5) return `$${Math.round(v / 1e3)}K`;
  if (v >= 1e3) return `$${(v / 1e3).toFixed(1).replace(/\.0$/, "")}K`;
  return `$${Math.round(v)}`;
}
const mfPts = x => `${Math.round(Number(x) * 100)}`;
const mfInt = n => Number(n).toLocaleString("en-US");
function mfEt(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return "";
  return `${d.toLocaleString("en-US", { timeZone: "America/New_York", weekday: "short", hour: "numeric", minute: "2-digit" })} ET`;
}
function mfAge(sec) {
  sec = Math.max(0, Math.round(sec));
  if (sec < 90) return "under a minute";
  if (sec < 5400) return `${Math.round(sec / 60)} min`;
  if (sec < 172800) return `${(sec / 3600).toFixed(1).replace(/\.0$/, "")} hours`;
  return `${Math.round(sec / 86400)} days`;
}
// One plain-English threshold sentence per label, built from the config the data was made with (so it always matches).
function mfRule(label, c) {
  const L = c.labels[label], g = L.game_line, p = L.prop;
  if (label === "high_volume") return { flag: `Game lines: ${mfMoney(g.min_volume)}+ traded. Player props: ${mfMoney(p.min_volume)}+ traded.`, strong: `Strong at ${mfMoney(g.strong_at)}+ (props ${mfMoney(p.strong_at)}+).` };
  if (label === "large_trade") return { flag: `Game lines: one trade of ${mfMoney(g.min_trade)}+, in a market with at least ${mfMoney(g.min_market_volume)} traded. Player props: ${mfMoney(p.min_trade)}+ and ${mfMoney(p.min_market_volume)} traded.`, strong: `Strong at ${mfMoney(g.strong_at)}+ (props ${mfMoney(p.strong_at)}+).` };
  if (label === "big_mover") return { flag: `The price moved ${mfPts(g.min_move)}+ points on one exchange, and that exchange has at least ${mfMoney(g.min_exchange_volume)} traded and ${g.min_exchange_trades}+ trades (props: ${mfMoney(p.min_exchange_volume)} traded).`, strong: `Strong at ${mfPts(g.strong_at)}+ points.` };
  if (label === "exchanges_disagree") return { flag: `Two exchanges are ${mfPts(g.min_gap)}+ points apart on the same line, and each has at least ${mfMoney(g.min_exchange_volume)} traded (props: ${mfMoney(p.min_exchange_volume)}).`, strong: `Strong at ${mfPts(g.strong_at)}+ points apart.` };
  return { flag: `Game lines: ${mfInt(g.min_trades)}+ trades, with at least ${mfMoney(g.min_market_volume)} traded. Player props: ${mfInt(p.min_trades)}+ trades, with ${mfMoney(p.min_market_volume)} traded.`, strong: `Strong at ${mfInt(g.strong_at)}+ trades (props ${mfInt(p.strong_at)}+).` };
}
function renderMarketHow(c) {
  const box = el("details", { class: "mkt-how" }, el("summary", { text: "How these are measured" }));
  box.open = S.mfHow;
  box.addEventListener("toggle", () => { S.mfHow = box.open; });
  box.append(el("p", { class: "muted small", text: "Numbers come from Linemate's public Prediction Market Hub lists, which track Kalshi, Polymarket and Novig. These are labels only: they never change our projections, floors, ceilings, picks or scores. Thin markets are skipped using minimum-money floors, and markets that are already decided (every exchange at 2% or 98%) are ignored." }));
  for (const lab of MF_LABELS) {
    const L = c.labels[lab]; if (!L) continue;
    const r = mfRule(lab, c);
    box.append(el("div", { class: `mkt-rule lab-${lab}` },
      el("b", { text: L.title }), el("span", { class: "muted small", text: ` · Linemate list: ${L.list}` }),
      el("div", { class: "small", text: `Reads: ${L.reads || L.field}` }),
      el("div", { class: "small", text: `Flag when: ${r.flag} ${r.strong}` }),
      el("div", { class: "muted small", text: `Why: ${L.why}` })));
  }
  return box;
}
function renderMarketPanel(g) {
  if (S.sample || S.mflagsState === "idle" || S.mflagsState === "none") return null;
  if (S.mflagsState === "error" && !S.mflags) return el("div", { class: "mkt-off muted small", text: "Market activity (display only): unavailable right now." });
  const d = S.mflags, e = d && d.games && d.games[g.game_id];
  if (!e) return null;
  const frozen = !!e.frozen;
  const age = (d.age_s ?? 0) + (Date.now() - S.mflagsAt) / 1000;
  const stale = !frozen && (S.mflagsState === "error" || age > (d.stale_after_s || 2700));
  const flags = e.flags || [], counts = e.counts || {};
  const box = el("details", { class: `mkt${stale ? " stale" : ""}${frozen ? " frozen" : ""}`, "data-mkt": g.game_id });
  box.open = S.mfOpen.has(g.game_id);
  box.addEventListener("toggle", () => { if (box.open) S.mfOpen.add(g.game_id); else S.mfOpen.delete(g.game_id); });
  const chips = el("span", { class: "mkt-chips" });
  for (const lab of MF_LABELS) {
    const top = flags.find(f => f.label === lab);
    if (!top) continue;
    const more = (counts[lab] || 1) - 1;
    chips.append(el("span", { class: `mchip ${top.strength} lab-${lab}`, title: `${top.subject}: ${top.value_text}`,
      text: `${top.title} · ${top.value_text}${more > 0 ? ` +${more}` : ""}` }));
  }
  if (!flags.length) chips.append(el("span", { class: "muted small", text: frozen && !e.frozen_at ? "none captured" : (!frozen && e.note) || "nothing unusual on Linemate's lists" }));
  box.append(el("summary", {},
    el("span", { class: "mkt-title", text: "Market activity" }), chips,
    el("span", { class: "mkt-note", text: "Display only · does not change our projections" })));
  const body = el("div", { class: "mkt-body" });
  const status = frozen
    ? `Locked at kickoff${e.frozen_at ? ` · last update ${mfEt(e.frozen_at)}` : " · no market data was captured before kickoff"}`
    : `Updated ${mfEt(e.as_of || d.fetched_at)} · refreshes about every ${Math.round((d.cadence_s || 900) / 60)} min · ${e.tracked || 0} lines checked`;
  body.append(el("div", { class: "mkt-status small muted", text: status }));
  if (stale) body.append(el("div", { class: "mkt-stale", text: `Stale: the last update was ${mfAge(age)} ago (normally every ${Math.round((d.cadence_s || 900) / 60)} min). Showing the last good numbers.` }));
  if (!frozen && d.last_error && d.last_error.message) body.append(el("div", { class: "mkt-err small", text: `Last pull had a problem: ${d.last_error.message}` }));
  for (const f of flags) {
    body.append(el("div", { class: `mflag ${f.strength} lab-${f.label}` },
      el("span", { class: "mtag", text: f.title }),
      el("span", { class: "msubj", text: f.subject }),
      el("span", { class: "mval num", text: f.value_text }),
      el("span", { class: "mdet muted small", text: `${f.detail ? f.detail + " · " : ""}${f.threshold_text}${f.strength === "strong" ? " · strong" : ""}` })));
  }
  const hidden = MF_LABELS.reduce((n, lab) => n + Math.max(0, (counts[lab] || 0) - flags.filter(f => f.label === lab).length), 0);
  if (hidden > 0) body.append(el("div", { class: "muted small", text: `+${hidden} more lines flagged (top 3 per label shown).` }));
  if (d.config && d.config.labels) body.append(renderMarketHow(d.config));
  box.append(body);
  return box;
}

function markBest(container) {
  if (!container) return container;
  const btns = [...container.querySelectorAll(":scope > button.pick")];
  if (btns.length < 2) return container;
  const ps = btns.map(b => (b.dataset.p === "" || b.dataset.p == null) ? NaN : Number(b.dataset.p));
  const finite = ps.filter(Number.isFinite);
  if (!finite.length) return container;
  const max = Math.max(...finite);
  const winners = btns.filter((_, i) => ps[i] === max);
  if (winners.length === 1) winners[0].classList.add("best");
  return container;
}
function pickButton(l, pk, locked) {
  const act = activeSlip();
  const leg = act && act.legs.find(x => x.line_id === l.line_id);
  const on = !!leg && leg.side === pk.side && Number(leg.threshold) === Number(pk.t);
  const inSlips = pickChips(l.line_id, pk.side, pk.t), others = inSlips.filter(s => !act || s.id !== act.id);
  const p = legP(l, pk.side, pk.t);
  const noP = p == null;
  const strong = !noP && pk.side === "under" && p >= STRONG_NO;
  const strongWording = isGameLine(l) ? "Strong pick" : (l.stat === "anytime TD" ? "Strong No" : "Strong Under");
  // TIER_LABEL.game is "" — use hasOwnProperty so we don't fall through to "Over".
  const tierLabel = Object.prototype.hasOwnProperty.call(TIER_LABEL, pk.tier)
    ? TIER_LABEL[pk.tier]
    : (pk.side === "over" ? "Over" : "Under");
  const btn = el("button", { type: "button", class: `pick t-${pk.tier}${on ? " on" : ""}${others.length ? " in-other" : ""}${strong ? " strong-no" : ""}`,
    disabled: locked || noP, "aria-pressed": String(on), "data-side": pk.side, "data-p": noP ? "" : String(p),
    title: `${l.player || l.label} ${STAT_LABEL[l.stat] || l.stat}: ${pickText(l, pk)}${strong ? " · " + strongWording.toLowerCase() : ""}${noP ? " · no model chance, not sendable" : ""}`,
    onclick: () => toggleLeg(l, pk) },
    tierLabel ? el("span", { class: "tier", text: tierLabel }) : null,
    el("span", { class: "val", text: pickText(l, pk) }),
    el("span", { class: "p", text: pct(p) }));
  if (strong) btn.append(el("span", { class: "strong-tag", text: strongWording }));
  if (inSlips.length) btn.append(el("span", { class: "ins", title: `In: ${inSlips.map(x => x.name).join(", ")}`, text: inSlips.map(slipTag).join("·") }));
  return btn;
}

function renderGameBets(g, locked, onlyStat) {
  const bets = (g.bets || []).filter(b => !onlyStat || b.stat === onlyStat);
  if (!bets.length) return null;
  // FIB-32b (Dec 10 2026, James 4:23 PM): game-bets block starts collapsed as one compact row (matchup + total prediction); nothing remembered.
  const tot = g.total_pts != null ? `total ${fmtNum(g.total_pts)}` : "";
  const box = el("details", { class: "game-bets", "data-gb": g.game_id },
    el("summary", { class: "gb-head" }, el("span", { class: "stat", text: `Game bets · ${g.away} @ ${g.home}` }),
      tot ? el("span", { class: "psum num", text: tot }) : null, el("span", { class: "chev", text: "▾" })));
  // FIB-33: every listed Kalshi strike + a +-10 model grid, so the spread and total sections are their own collapsed rows.
  const group = (stat, title) => {
    const rows = bets.filter(b => b.stat === stat);
    if (!rows.length) return;
    const wide = stat !== "game winner";
    const nRows = new Set(rows.map(b => `${b.team}|${b.threshold}`)).size;
    const sdTxt = stat === "total pts" && g.total_sd != null ? ` · width ${fmtNum(g.total_sd)}` : (stat !== "total pts" && g.margin_sd != null ? ` · width ${fmtNum(g.margin_sd)}` : "");
    const sec = wide ? el("details", { class: "gb-sec", "data-gbsec": `${g.game_id}|${stat}` }, el("summary", { class: "stat" }, `${title} (${nRows})${sdTxt}`))
      : el("div", { class: "gb-sec" }, el("div", { class: "stat", text: title }));
    const why = whyButton(g, { line_id: `${g.game_id}|game|${stat}|why`, game_id: g.game_id, stat, kind: "game", player: `${g.away} @ ${g.home}`, team: "" });
    if (wide) sec.append(el("div", { class: "gb-why" }, why)); else sec.firstChild.append(why);
    if (stat === "total pts") {
      const by = new Map();
      for (const b of rows) { if (!by.has(b.threshold)) by.set(b.threshold, []); by.get(b.threshold).push(b); }
      for (const [thr, pair] of [...by].sort((x, y) => x[0] - y[0])) {
        const r = el("div", { class: "ou-row" }, el("span", { class: "ou-thr num", text: canonThr(Number(thr) - 0.5) }));
        for (const side of ["over", "under"]) {
          const b = pair.find(x => x.side === side);
          if (b) r.append(pickButton(b, { tier: side, side: b.side, t: b.threshold }, locked));
        }
        markBest(r);
        sec.append(r);
      }
    } else if (stat === "spread") {
      const by = new Map();
      for (const b of rows) { const k = `${b.team}|${b.threshold}`; if (!by.has(k)) by.set(k, []); by.get(k).push(b); }
      // favorite's rows first (smallest strike up), then the underdog's
      const fav = g.winner;
      const keys = [...by.keys()].sort((x, y) => {
        const [tx, sx] = x.split("|"), [ty, sy] = y.split("|");
        if (tx !== ty) return tx === fav ? -1 : (ty === fav ? 1 : tx.localeCompare(ty));
        return Number(sx) - Number(sy);
      });
      for (const k of keys) {
        const r = el("div", { class: "ou-row gb-spread-row" });
        for (const b of by.get(k).sort((x, y) => (x.side === "over" ? -1 : 1) - (y.side === "over" ? -1 : 1))) r.append(pickButton(b, { tier: "game", side: b.side, t: b.threshold }, locked));
        markBest(r);
        sec.append(r);
      }
    } else {
      const picks = el("div", { class: "picks gb-picks" });
      for (const b of rows) picks.append(pickButton(b, { tier: "game", side: b.side, t: b.threshold }, locked));
      markBest(picks);
      sec.append(picks);
    }
    box.append(sec);
  };
  group("game winner", "Game winner");
  group("spread", "Spread lines");
  group("total pts", "Total points");
  return box;
}

// ---------- team lines and game props (P2 item 6, Dec 18 2026): DISPLAY ONLY, from slate games[].team_lines / game_props ----------
const TEAM_STAT_LABEL = { "team points": "Points", "team FGs": "Field goals", "team sacks": "Sacks by defense", "team total yards": "Total yards" };
const TEAM_STAT_ORDER = Object.keys(TEAM_STAT_LABEL);
function teamLineRows(g) {
  return [...((g && g.team_lines) || [])].filter(t => t && TEAM_STAT_LABEL[t.stat])
    .sort((a, b) => (a.team === g.away ? 0 : 1) - (b.team === g.away ? 0 : 1) || TEAM_STAT_ORDER.indexOf(a.stat) - TEAM_STAT_ORDER.indexOf(b.stat))
    .map(t => ({ ...t, line_id: `${g.game_id}|team|${t.team}|${t.stat}`, game_id: g.game_id, player: t.team, kind: "team",
      label: TEAM_STAT_LABEL[t.stat], nums: t.floor == null ? `${fmtNum(t.prediction)}` : `${fmtNum(t.floor)} / ${fmtNum(t.prediction)} / ${fmtNum(t.ceiling)}` }));
}
function renderTeamLines(g) {
  const rows = teamLineRows(g), props = (g && g.game_props) || [];
  if (!rows.length && !props.length) return null;
  const box = el("details", { class: "game-bets team-lines", "data-tl": g.game_id },
    el("summary", { class: "gb-head" }, el("span", { class: "stat", text: `Team lines and game props · ${g.away} @ ${g.home}` }),
      el("span", { class: "psum muted small", text: `${rows.length} team lines · ${props.length} props` }), el("span", { class: "chev", text: "\u25be" })));
  if (rows.length) {
    const sec = el("div", { class: "gb-sec" }, el("div", { class: "stat muted small", text: "Floor / prediction / ceiling. Display only: not sendable." }));
    for (const t of rows) {
      sec.append(el("div", { class: "tl-row" }, el("b", { text: t.team }), el("span", { text: ` ${t.label} ` }),
        el("span", { class: "num", text: t.nums }), " ", whyButton(g, { ...t, why: t.why }, "Why")));
    }
    box.append(sec);
  }
  if (props.length) {
    const ul = el("ul", { class: "gb-sec tl-props" });
    for (const p of props) ul.append(el("li", { text: String(p) }));
    box.append(el("div", { class: "stat muted small", text: "Game props (leaders and yes / no calls from the published list)" }), ul);
  }
  return box;
}

function playerSummary(ls) {
  const parts = [];
  for (const l of [...ls].sort((a, b) => STAT_ORDER.indexOf(a.stat) - STAT_ORDER.indexOf(b.stat))) {
    if (l.stat === "anytime TD") { if (l.td_prob != null) parts.push(`TD ${pct(l.td_prob)}`); }
    else if (l.prediction != null) parts.push(`${STAT_LABEL[l.stat] || l.stat} ${fmtNum(l.prediction)}`);
  }
  return parts.slice(0, 4).join(" \u00b7 ") + (parts.length > 4 ? ` \u00b7 +${parts.length - 4}` : "");
}

function renderLine(l, locked) {
  const displayOnly = isDisplayOnly(l);
  const rowLocked = locked || displayOnly;
  // FIB-32: the stat line starts collapsed (one compact summary row); tapping it opens the Yes/No boxes and the why button.
  const row = el("details", { class: "line" + (displayOnly ? " display-only" : ""), "data-line": l.line_id });
  const nums = l.stat === "anytime TD" ? el("span", { class: "nums" }, "TD ", el("b", { text: pct(l.td_prob) }),
      (l.td_floor != null && l.td_ceiling != null ? ` \u00b7 range ${pct(l.td_floor)}\u2013${pct(l.td_ceiling)}` : ""))
    : el("span", { class: "nums num" }, `F ${fmtNum(l.floor)} \u00b7 `, el("b", { text: `P ${fmtNum(l.prediction)}` }), ` \u00b7 C ${fmtNum(l.ceiling)}`);
  const gForWhy = S.games.get(l.game_id);
  row.append(el("summary", { class: "line-head" }, el("span", { class: "stat", text: STAT_LABEL[l.stat] || l.stat }), nums,
    l.lower_prob ? el("span", { class: "flag", title: "Model marked this line lower probability", text: "\u25bd lower prob" }) : null,
    displayOnly ? el("span", { class: "badge role-uncertain", title: "This player was blanked or absent on the published list, so this line is display-only.",
      text: "role uncertain" }) : null,
    !displayOnly && isStrongNo(l) ? el("span", { class: "badge strong-no", title: "The No or Under side is 65% or higher on our model",
      text: l.stat === "anytime TD" ? "Strong No" : "Strong Under" }) : null,
    el("span", { class: "chev", text: "\u25be" })));
  row.append(el("div", { class: "line-tools" }, whyButton(gForWhy, l)));
  if (l.stat === "anytime TD") {
    const box = el("div", { class: "picks atd-picks" });
    for (const pk of picksFor(l)) box.append(pickButton(l, pk, rowLocked));
    markBest(box);
    row.append(box);
    return row;
  }
  const live = liveStrikesFor(l);
  if (Array.isArray(live) && !live.length) {
    row.classList.add("no-market");
    row.append(el("div", { class: "no-mkt", text: "No Kalshi market" }));
    return row;
  }
  const thrs = (live && live.length) ? live : standardThresholds(l);
  for (const thr of thrs) {
    const r = el("div", { class: "ou-row" }, el("span", { class: "ou-thr num", text: String(thr) }));
    r.append(pickButton(l, { tier: "over", side: "over", t: thr }, rowLocked));
    r.append(pickButton(l, { tier: "under", side: "under", t: thr }, rowLocked));
    markBest(r);
    row.append(r);
  }
  return row;
}


// ---------- per-line write-ups: every line shown has its own "Why these numbers" ----------
// The publish builds a rich write-up for each line (l.why, with the arithmetic chain). A line from an older publish has none,
// so the page builds a plain one from the line's own numbers and says what it could not show. It never invents a number.
const WHY_NOUN = { "pass att": "pass attempts", "completions": "completions", "pass yds": "passing yards", "pass TD": "passing TDs", "INT": "interceptions",
  "rush att": "rush attempts", "rush yds": "rushing yards", "receptions": "receptions", "rec yds": "receiving yards",
  "rush+rec yds": "rush + receiving yards", "anytime TD": "anytime touchdown", "game winner": "game winner", "spread": "margin (spread)", "total pts": "total points" };
const whyN = v => v == null ? "–" : (Math.abs(v - Math.round(v)) < 0.05 ? String(Math.round(v)) : (Math.round(v * 10) / 10).toString());
const whyPct = (p, d = 0) => p == null ? "–" : `${(p * 100).toFixed(d)}%`;
function whyTeamPoints(g, team) {
  if (!g || g.margin == null || g.total_pts == null || !g.winner) return null;
  const hi = (g.total_pts + g.margin) / 2, lo = (g.total_pts - g.margin) / 2;
  return team === g.winner ? hi : lo;
}
function fallbackTdWhy(l, g) {
  const yes = l.td_prob, no = yes == null ? null : 1 - yes;
  const L = [`${l.player} (${l.team}): anytime touchdown`];
  if (yes == null) { L.push("No TD chance is published for this player yet, so there is nothing to explain."); return { text: L.join("\n") + "\n", math: { ok: false, flag: "gap", summary: "No TD chance on this line." } }; }
  const strong = no >= STRONG_NO;
  L.push(`Chance he scores: ${whyPct(yes)} · Chance he does not: ${whyPct(no)}${strong ? ` · Strong No` : ""}`, "",
    "## What the two percentages mean",
    `- Yes ${whyPct(yes, 1)} = our chance he scores at least one rushing or receiving TD in this game.`,
    `- No ${whyPct(no, 1)} = 100% − ${whyPct(yes, 1)}. It is not a separate forecast: No is always 100% minus Yes.`,
    `- ${strong ? `Strong No: the No side is ${whyPct(no)}, at or above the ${whyPct(STRONG_NO)} cutoff.` : `No tag: the No side is ${whyPct(no)}, under the ${whyPct(STRONG_NO)} cutoff for a 'Strong No'.`} Only the No (or Under) side is ever tagged. The dashboard has no 'Strong Yes' label, so a high Yes chance shows no tag.`, "",
    "## How the number was built",
    "This build did not record the step-by-step inputs for this line, so only the last two steps can be checked. Nothing below is estimated.");
  if (l.td_floor != null && l.td_ceiling != null) {
    const r = l.td_range || {};
    L.push("", `## How sure is this chance? Range ${whyPct(l.td_floor)}–${whyPct(l.td_ceiling)}, prediction ${whyPct(yes)}`,
      `- Range ${whyPct(l.td_floor, 1)} to ${whyPct(l.td_ceiling, 1)} (10th to 90th percentile). The prediction is unchanged and the range is display only; it does not change any pick or its grading.`,
      r.pts_sd != null ? `- Built from ${l.team}'s projected points (${whyN(r.pts)}) with the model's game-total spread ${whyN(r.total_sd)} ÷ √2 = ${Number(r.pts_sd).toFixed(2)} points per team: 10th/90th percentile points ${whyN(r.lo_step && r.lo_step.pts)} and ${whyN(r.hi_step && r.hi_step.pts)}, run through the same team-TD and calibration steps. Flagged: his shares and the pass/rush mix carry no recorded spread, so the real uncertainty is wider.` : "- The step-by-step range arithmetic was not attached to this line.", "");
  }
  const etd = -Math.log(1 - Math.min(yes, 0.99));
  L.push(`- Chance of at least one TD = 1 − e^(−expected TDs). Working back from ${whyPct(yes, 1)}: expected TDs = −ln(1 − ${yes.toFixed(4)}) = ${etd.toFixed(3)} (exact).`);
  L.push(`- Same expected TDs give the multi-TD picks: 2+ TDs ${whyPct(tdAtLeast(yes, 2), 1)}, 3+ TDs ${whyPct(tdAtLeast(yes, 3), 1)} (1 − chance of 0 or 1, or 0 to 2, TDs).`);
  for (const x of [2, 3]) {
    const py = tdAtLeast(yes, x), pn = py == null ? null : 1 - py;
    if (py == null) continue;
    L.push(`- ${x}+ TDs: Yes ${whyPct(py, 1)} (chance of ${x} or more TDs). No, under ${x} TDs ${whyPct(pn, 1)} = 100% − ${whyPct(py, 1)}.` +
      (pn >= STRONG_NO ? ` Strong No: the No side is ${whyPct(pn)}, at or above the ${whyPct(STRONG_NO)} cutoff.` : ` No tag: the No side is ${whyPct(pn)}, under the ${whyPct(STRONG_NO)} cutoff.`));
  }
  const pts = whyTeamPoints(g, l.team);
  if (pts != null) {
    const tds = pts / 6.95;
    L.push(`- ${l.team} is projected at ${whyN(pts)} points. At 6.95 points per touchdown that is at most ${tds.toFixed(2)} team touchdowns before field goals come out, so his ${etd.toFixed(3)} is about ${Math.round(etd / tds * 100)}% of ${l.team}'s touchdown potential.`);
  }
  L.push("- Not recorded in this build: field goals taken out, the pass/rush split, his share of rush yards, receiving yards, goal-line carries and red-zone targets. The next scheduled publish records all of them.", "",
    "## Inputs that go into the TD chance, and ones that do not",
    "- Used: the team's projected points (which already carry the opponent, game script and weather), the team's pass-vs-rush touchdown mix, his share of projected yards, his share of red-zone and goal-line work this season.",
    "- Not used here: the opponent's red-zone defense as its own input (it only enters through the team's projected points), the player's own TD history beyond the red-zone shares, and a separate quarterback-status adjustment (the only quarterback effect is a cap on the team's passing TDs for some quarterbacks).",
    "- Not feeding this number: the display-only TD model and any betting or money-flow data.", "",
    "> Football data only. A flagged line means the model did not record a step; the missing step is listed, never filled in.");
  return { text: L.join("\n") + "\n", math: { ok: true, flag: "gap", summary: "Step-by-step inputs were not recorded for this line, so the arithmetic cannot be shown past the Poisson step.", kind: "td" } };
}
function fallbackStatWhy(l) {
  const noun = WHY_NOUN[l.stat] || l.stat, cal = (S.slate && S.slate.calibration && S.slate.calibration[l.stat]) || null;
  const L = [`${l.player} (${l.team}): ${noun}`];
  if (l.floor != null && l.prediction != null && l.ceiling != null) L.push(`Floor ${whyN(l.floor)} · Prediction ${whyN(l.prediction)} · Ceiling ${whyN(l.ceiling)}`);
  const unpub = (isDisplayOnly(l) || String(l.line_id || "").includes("|dist|")) && l.band !== "p10_p90";  // Fix C: dist lines with band p10_p90 use the 10th/90th
  L.push("", "## What the three numbers mean",
    `- Prediction ${whyN(l.prediction)}: the model's most likely single number for his ${noun}.`,
    unpub ? `- Floor ${whyN(l.floor)} and ceiling ${whyN(l.ceiling)}: for this line they are the model's 20th and 80th percentile (about 1 game in 5 below the floor and 1 in 5 above the ceiling).`
          : `- Floor ${whyN(l.floor)}: the model's 10th percentile. About 1 game in 10 should come in below it.`,
    unpub ? "- Flagged: published lines use the wider 10th and 90th percentile. This line is not on the published list, so its floor is higher and its ceiling lower than a published floor and ceiling would be."
          : `- Ceiling ${whyN(l.ceiling)}: the model's 90th percentile. About 1 game in 10 should come in above it.`);
  if (hasChance(l)) L.push(`- The Over/Under percentages on the buttons are not read off that range. They start from ${whyN(l.chance_center)}: half the model's prediction and half his recent games in this stat (newest games count most). How far real results landed from that kind of number on our graded past lines sets the chance at each number (chance model v2).`);
  else if (cal) L.push(`- The Over/Under percentages on the buttons are not read off that range. They come from graded past weeks (n=${cal.n}): at the floor ${whyPct(cal.p_floor)} of players got there, at the prediction ${whyPct(cal.p_pred)}, at the ceiling ${whyPct(cal.p_ceil)}, joined with straight lines in between. A model floor that really is a 10th percentile would show about 90% at the floor and about 10% at the ceiling; where the graded numbers differ, the range is too narrow or too wide for this stat.`);
  L.push(`- 'Strong Under' tag: shown when the Under side of the prediction button is ${whyPct(STRONG_NO)} or more. It reads the graded-results curve above, not the model range. Only the Under side is ever tagged; there is no 'Strong Over'.`, "",
    "## The arithmetic",
    "This build did not attach this line's step-by-step record (start value, each adjustment with its number, running total), so the numbers above are what the model published and they have not been recomputed here. The next scheduled publish attaches it.", "",
    "> Football data only: play-by-play, usage, injuries, weather and travel, never betting lines.");
  return { text: L.join("\n") + "\n", math: { ok: false, flag: "gap", summary: "Step-by-step record not attached to this line.", kind: "stat" } };
}
function fallbackBetWhy(g, stat) {
  const L = [`${g.away} @ ${g.home}: ${WHY_NOUN[stat] || stat}`, "", "## Our numbers",
    `- Projected margin: ${g.winner} by ${whyN(g.margin)}; projected total: ${whyN(g.total_pts)} points.`, "", "## How the percentages are built"];
  if (stat === "game winner") L.push("- Chance a team wins = the normal-curve chance that the true margin is above zero, with a spread of 13.5 points: P(win) = Φ(projected margin ÷ 13.5). The other team's chance is 100% minus that.");
  else if (stat === "spread") L.push("- Chance a team covers a spread = 1 − Φ((spread − projected margin) ÷ 13.5). The Under side of a spread line is simply 100% minus the Over side.");
  else L.push(`- Chance of at least N total points = 1 − Φ(((N − 0.5) − projected total) ÷ ${whyN(g.total_sd || (S.slate && S.slate.total_sd) || TOTAL_SD_DEFAULT)}). The Under side is 100% minus the Over side.`);
  L.push("- The 13.5-point margin spread (and the total-points spread) is a fixed width, not a per-game forecast. Flagged: it does not widen for games with more uncertain quarterbacks or weather.",
    "- 'Strong No/Under' means the No or Under side is at or above 65%.", "", "## Where the projected margin and total come from",
    "See the game overview for each team's drives, points per drive and adjustments. The projected score there is the source for both numbers above.", "",
    "> Football data only. These are our model's probabilities, not betting lines.");
  return { text: L.join("\n") + "\n", math: { ok: true, flag: null, summary: "Adds up.", kind: "game" } };
}
const BETS_WHY_KEY = { "game winner": "winner", "spread": "margin", "total pts": "total" };   // g.bets_why keys (a "spread" key is banned from the slate)
// One write-up per line, always: the publish's own when present, else the plain fallback.
function whyFor(l, g) {
  if (l && l.why && l.why.text) return l.why;
  if (!l) return null;
  if (isGameLine(l)) { const k = BETS_WHY_KEY[l.stat]; return g && g.bets_why && g.bets_why[k] ? g.bets_why[k] : fallbackBetWhy(g || {}, l.stat); }
  return l.stat === "anytime TD" ? fallbackTdWhy(l, g) : fallbackStatWhy(l);
}
// The flag shown on the line: a non-reconciling chain is "math doesn't add up yet"; a missing step is "steps missing".
function whyFlag(w) {
  const f = w && w.math && w.math.flag;
  return f === "break" ? { cls: "break", text: "math doesn't add up yet" } : f === "gap" ? { cls: "gap", text: "some steps missing" } : null;
}
function whyButton(g, l, label) {
  const w = whyFor(l, g), fl = whyFlag(w);
  const b = el("button", { type: "button", class: "why-btn why-line", "data-why-line": l.line_id, text: label || "Why these numbers",
    onclick: ev => { ev.stopPropagation(); openWhy(g, l.player, l.team, [l], l.line_id); } });
  if (fl) b.append(el("span", { class: `why-flag ${fl.cls}`, title: w.math.summary || "", text: fl.text }));
  return b;
}

// ---------- why these numbers (deterministic write-ups from the model; no betting data) ----------
function openWhy(g, player, team, lines, activeId) {
  closeWhy();
  const tabs = [];
  const single = !!activeId && (lines || []).length === 1;   // one line's own write-up: show it first, game overview as a second tab
  if (!single && g && g.why && g.why.text) tabs.push({ id: "game", label: "Game overview", text: g.why.text, tech: g.why.tech || null });
  for (const l of lines || []) {
    const w = whyFor(l, g);
    if (!(w && w.text)) continue;
    const fl = l.floor, pr = l.prediction, ce = l.ceiling;
    const nums = l.stat === "anytime TD" ? "" : ` F/P/C ${fmtNum(fl)}/${fmtNum(pr)}/${fmtNum(ce)}`;
    tabs.push({ id: l.line_id, label: `${STAT_LABEL[l.stat] || l.stat}${nums}`, text: w.text });
  }
  if (single && g && g.why && g.why.text) tabs.push({ id: "game", label: "Game overview", text: g.why.text, tech: g.why.tech || null });
  if (!tabs.length) return;
  let on = activeId && tabs.find(t => t.id === activeId) ? activeId : player ? (tabs.find(t => t.id !== "game") || tabs[0]).id : tabs[0].id;
  const overlay = el("div", { class: "why-overlay", role: "presentation", onclick: ev => { if (ev.target === overlay) closeWhy(); } });
  const dlg = el("div", { class: "why-dialog", role: "dialog", "aria-modal": "true", "aria-labelledby": "whyTitle" });
  const title = single ? `Why these numbers — ${player}, ${(lines[0].stat && (STAT_LABEL[lines[0].stat] || lines[0].stat)) || ""}` : player ? `Why these numbers — ${player}` : `Why these numbers — ${g.away} @ ${g.home}`;
  dlg.append(el("header", { class: "why-head" },
    el("h2", { id: "whyTitle", text: title }),
    el("button", { type: "button", class: "why-close", "aria-label": "Close", text: "Close", onclick: closeWhy })));
  const tabbar = el("div", { class: "why-tabs", role: "tablist" });
  const body = el("div", { class: "why-body", id: "whyBody", tabindex: "0" });
  const paint = () => {
    for (const b of tabbar.querySelectorAll("button")) b.classList.toggle("on", b.dataset.id === on);
    const tab = tabs.find(t => t.id === on) || tabs[0];
    renderWhyText(body, tab.text);
    // Engineering detail (rule codes, fitted weights, source notes) is collapsed by default: James, Dec 4 2026.
    if (tab.tech) {
      const det = el("details", { class: "why-tech" }, el("summary", { text: "Technical details" }));
      det.append(el("pre", { class: "why-tech-body", text: tab.tech }));
      body.append(det);
    }
    body.scrollTop = 0;
  };
  for (const tab of tabs) {
    tabbar.append(el("button", { type: "button", class: "why-tab", role: "tab", "data-id": tab.id, text: tab.label,
      onclick: () => { on = tab.id; paint(); } }));
  }
  dlg.append(tabbar, body);
  overlay.append(dlg);
  document.body.append(overlay);
  paint();
  const onKey = ev => { if (ev.key === "Escape") closeWhy(); };
  overlay._onKey = onKey;
  document.addEventListener("keydown", onKey);
  tabbar.querySelector("button.on, button")?.focus();
}
// Write-up text is plain text with light structure: "## " heading, "- " bullet, "> " small print, blank line = new paragraph.
// Everything is set with textContent (never innerHTML), so model text can never inject markup.
function renderWhyText(container, text) {
  container.replaceChildren();
  let list = null;
  for (const raw of String(text || "").split("\n")) {
    const line = raw.trimEnd();
    if (line.startsWith("- ")) {
      if (!list) { list = el("ul", { class: "why-list" }); container.append(list); }
      list.append(el("li", { text: line.slice(2) }));
      continue;
    }
    list = null;
    if (!line.trim()) continue;
    if (line.startsWith("## ")) container.append(el("h3", { class: "why-h", text: line.slice(3) }));
    else if (line.startsWith("> ")) container.append(el("p", { class: "why-small", text: line.slice(2) }));
    else container.append(el("p", { class: "why-p", text: line }));
  }
}
function closeWhy() {
  const overlay = document.querySelector(".why-overlay");
  if (!overlay) return;
  if (overlay._onKey) document.removeEventListener("keydown", overlay._onKey);
  overlay.remove();
}

// ---------- active slip helpers (the queued slips themselves live in slips.js) ----------
const isCombo = () => { const s = activeSlip(); return !s || s.mode === "combo"; };
const isLive = () => { const s = activeSlip(); return !!s && !s.paper; };
function statusDetail(g) { const st = S.status.get(g.game_id); return st && st.detail ? ` · ${st.detail}` : ""; }

// ---------- My bets (James t179u): list from GET /api/slips using the stored Send passcode ----------
const BETS_POLL_MS = 45000;
function betBadge(slip) {
  const st = String(slip && slip.status || "received");
  if (st === "needs_review") return { cls: "st-review", label: "Needs review" };
  if (st === "rejected") return { cls: "st-rejected", label: "Rejected" };
  if (st === "dropped") return { cls: "st-dropped", label: "Dropped" };
  if (st === "partially_placed" || st === "paper_partial") return { cls: "st-partial", label: "Partially placed" };
  if (st === "placed" || st === "paper_filled" || st === "filled" || st === "executed") return { cls: "st-placed", label: "Placed" };
  if (st === "settled") {
    const pnl = slip.pnl_usd;
    if (typeof pnl === "number" && Number.isFinite(pnl) && pnl > 0) return { cls: "st-won", label: "Won" };
    if (typeof pnl === "number" && Number.isFinite(pnl) && pnl < 0) return { cls: "st-lost", label: "Lost" };
    return { cls: "st-settled", label: "Settled" };
  }
  return { cls: "st-pending", label: "Pending" };
}
function betFallbackMsg(st) {
  if (st === "received" || st === "matching" || st === "pending_live") return "Waiting for the trade bot.";
  if (st === "placed" || st === "paper_filled" || st === "filled" || st === "executed") return "Placed.";
  if (st === "partially_placed" || st === "paper_partial") return "Some legs were placed; others were not.";
  if (st === "rejected") return "The trade bot did not place this slip.";
  if (st === "needs_review") return "Needs a look before anything else is tried.";
  if (st === "settled") return "Settled.";
  return "";
}
function fmtWhenEt(iso) {
  const d = new Date(iso);
  if (isNaN(d)) return iso || "";
  return d.toLocaleString("en-US", { timeZone: "America/New_York", weekday: "short", month: "short", day: "numeric",
    hour: "numeric", minute: "2-digit" }) + " ET";
}
function fmtUsd(n) {
  if (typeof n !== "number" || !Number.isFinite(n)) return null;
  const sign = n < 0 ? "-" : "";
  return sign + "$" + Math.abs(n).toFixed(2);
}
function showView(name) {
  const picker = name === "picker";
  $("viewPicker").hidden = !picker;
  $("viewBets").hidden = picker;
  $("tabPicker").classList.toggle("on", picker);
  $("tabBets").classList.toggle("on", !picker);
  $("tabPicker").setAttribute("aria-selected", String(picker));
  $("tabBets").setAttribute("aria-selected", String(!picker));
  if (!picker) loadBets(true);
}
function unlockBets() {
  const c = ($("betsPass").value || "").trim();
  const msg = $("betsGateMsg");
  if (!c) { msg.hidden = false; msg.textContent = "Enter your slip passcode."; return; }
  try { localStorage.setItem(LS_PASS, c); } catch { /* private mode */ }
  loadBets(true);
}
let betsInflight = false, betsBound = false;
function bindBetsUi() {
  if (betsBound) return;
  betsBound = true;
  $("tabPicker").addEventListener("click", () => showView("picker"));
  $("tabBets").addEventListener("click", () => showView("bets"));
  $("betsUnlock").addEventListener("click", unlockBets);
  $("betsPass").addEventListener("keydown", e => { if (e.key === "Enter") unlockBets(); });
  document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("viewBets").hidden) loadBets(false); });
  setInterval(() => { if (!document.hidden && !$("viewBets").hidden) loadBets(false); }, BETS_POLL_MS);
}
async function loadBets(showBusy) {
  if (betsInflight) return;
  const status = $("betsStatus"), gate = $("betsGate"), list = $("betsList");
  if (!S.config.intake_url) {
    gate.hidden = true; list.replaceChildren();
    status.textContent = "Send isn't connected on this page, so there's no live bet list.";
    return;
  }
  let code = "";
  try { code = localStorage.getItem(LS_PASS) || ""; } catch { /* private mode */ }
  if (!code) code = ($("betsPass").value || "").trim();
  if (!code) {
    gate.hidden = false; list.replaceChildren(); status.textContent = "";
    return;
  }
  gate.hidden = true;
  if (showBusy) status.textContent = "Loading bets…";
  betsInflight = true;
  try {
    const r = await fetch(`${S.config.intake_url}?limit=50`, {
      headers: { "X-Slip-Passcode": code }, cache: "no-store", credentials: "same-origin" });
    if (r.status === 401) {
      try { localStorage.removeItem(LS_PASS); } catch { /* private mode */ }
      $("betsPass").value = "";
      gate.hidden = false;
      $("betsGateMsg").hidden = false;
      $("betsGateMsg").textContent = "Wrong or missing slip passcode. Try again.";
      list.replaceChildren(); status.textContent = "";
      return;
    }
    if (!r.ok) throw new Error("HTTP " + r.status);
    const body = await r.json();
    const slips = Array.isArray(body.slips) ? body.slips : [];
    renderBets(slips);
    $("betsGateMsg").hidden = true;
    const now = new Date().toLocaleString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" });
    status.textContent = slips.length ? `Updated ${now} ET · refreshes about every 45 seconds` : "No dashboard bets yet.";
  } catch {
    status.textContent = "Could not load bets. Will retry shortly.";
  } finally { betsInflight = false; }
}
function renderBets(slips) {
  const box = $("betsList"); box.replaceChildren();
  for (const s of slips) {
    const badge = betBadge(s);
    const kind = `${s.mode === "combo" ? "Combo" : "Singles"} · ${s.paper ? "Paper" : "Live"}`;
    const money = $elMoney(s);
    const msg = s.message || betFallbackMsg(s.status);
    const card = el("article", { class: "bet" },
      el("div", { class: "bet-top" },
        el("div", {},
          el("div", { class: "st " + badge.cls, text: badge.label }),
          el("div", { class: "bet-when", text: fmtWhenEt(s.created_at) }),
          el("div", { class: "bet-kind", text: kind })),
        money),
      msg ? el("p", { class: "bet-msg", text: msg }) : null,
      $elLegs(s.legs || []));
    box.append(card);
  }
}
function $elMoney(s) {
  const wrap = el("div", { class: "bet-money" });
  const stake = fmtUsd(s.stake_usd);
  if (stake) wrap.append(el("div", { class: "bet-stake", text: stake }));
  const cost = fmtUsd(s.paper_cost_usd);
  if (cost) wrap.append(el("div", { class: "muted small", text: "Cost " + cost }));
  const pay = fmtUsd(s.paper_payout_usd);
  if (pay) wrap.append(el("div", { class: "muted small", text: "Payout " + pay }));
  const pnl = fmtUsd(s.pnl_usd);
  if (pnl) wrap.append(el("div", { class: "bet-pnl " + (s.pnl_usd > 0 ? "ok" : s.pnl_usd < 0 ? "err" : ""), text: "P&L " + pnl }));
  return wrap;
}
function $elLegs(legs) {
  const ol = el("ol", { class: "bet-legs" });
  for (const l of legs) {
    const side = l.side === "under" ? "under" : "over";
    let line = `${STAT_LABEL[l.stat] || l.stat} · ${side === "under" ? "Under" : "Over"} ${l.threshold}`;
    if (l.snap) line = `${STAT_LABEL[l.stat] || l.stat} · ${l.snap}`;
    else if (l.matched_threshold != null && Number(l.matched_threshold) !== Number(l.threshold))
      line = `${STAT_LABEL[l.stat] || l.stat} · ${side === "under" ? "Under" : "Over"} ${l.threshold} → ${side === "under" ? "Under" : "Over"} ${l.matched_threshold}`;
    const lb = betBadge({ status: l.status, pnl_usd: null });
    const li = el("li", { class: "bet-leg " + side },
      el("div", { class: "who", text: l.player || "" }),
      el("div", { class: "what", text: line }),
      el("div", { class: "bet-leg-st" }, el("span", { class: "st " + lb.cls, text: lb.label })),
      l.reason ? el("div", { class: "bet-reason", text: l.reason }) : null);
    ol.append(li);
  }
  return ol;
}

// ---------- boot ----------
async function getJSON(url) { const r = await fetch(url, { cache: "no-store", credentials: "same-origin" }); if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`); return r.json(); }


// Header build/model label (under the Football IQ title). Build SHA comes from version.json
// (Netlify COMMIT_REF or local git via scripts/stamp-version.mjs). Model versions come from the live slate.
function shortSha(ver) {
  if (!ver) return "";
  const s = String(ver.commit_full || ver.commit || "").trim().toLowerCase().replace(/[^0-9a-f]/g, "");
  return s.length >= 7 ? s.slice(0, 7) : "";
}
function modelVersions(slate) {
  const seen = [], set = new Set();
  for (const g of (slate && slate.games) || []) {
    const mv = g && g.model_version;
    if (mv && !set.has(mv)) { set.add(mv); seen.push(String(mv)); }
  }
  return seen;
}
function prettyModel(mv) { return String(mv).replace(/_post_inactives$/, " post-inactives"); }
function formatBuildLabel(ver, slate) {
  const sha = shortSha(ver);
  const build = sha ? `build ${sha}` : "build dev";
  const models = modelVersions(slate);
  if (!models.length) return build;
  const shown = models.slice(0, 2).map(prettyModel);
  const extra = models.length > 2 ? ` +${models.length - 2}` : "";
  return `${build} · model ${shown.join(" · ")}${extra}`;
}
async function loadBuildLabel(slate) {
  const node = $("buildLabel");
  if (!node) return;
  let ver = null;
  try { ver = await getJSON("version.json"); } catch { ver = { source: "dev" }; }
  node.textContent = formatBuildLabel(ver, slate);
}

// Dec 20 2026 (James: "updates ... should be automatically updating and then re updating our legs if it changes the football
// metrics"): the page loaded the slate once. Now it checks /data/slate.json?meta=1 every 2 minutes; when the published slate
// changes (new generated_at / export / full-dist), it reloads the slate, redraws, and re-picks open Quick slips (autoslip.js).
// v1.6 (Dec 28 2026, James: playoff stakes): one badge per team whose stakes change what Quick slips pick (autoslip.js 2.2
// rules; backtest/LATE_SEASON_FACTORS_20261228.md). Alive teams get none. Pure; [] for older slates without stakes.
const STAKES_BADGE = {
  locked: ["seed settled", "In the playoffs with its seed settled: in 2022-2025, 9 of 10 such teams sat most starters in week 18. Quick slips leave this team's legs out."],
  clinched: ["clinched", "In the playoffs, seed still at stake. Before week 18 these teams played their starters as usual; in week 18 Quick slips leave out Yes (over) legs on this team."],
  must_win: ["must win", "A win moves its playoff chance 30+ points. These teams beat our numbers more often, so Quick slips leave out No (under) legs at 55%+ on this team."],
  out: ["eliminated", "Out of the playoff race. Their starters still played 87% of usual snaps and beat our numbers slightly; no Quick slip rule."],
};
function stakesBadges(g) {
  const st = g && g.stakes; if (!st) return [];
  const out = [];
  for (const t of [g.away, g.home]) {
    const r = st[t], b = r && STAKES_BADGE[r.status];
    if (b) out.push({ team: t, status: r.status, text: `${t} ${b[0]}`, title: `${b[1]} (${r.record || ""}, playoff chance ${Math.round((r.p_playoff || 0) * 100)}%)` });
  }
  return out;
}
const APP_JS_VERSION = "1.6";   // v1.6 (Dec 28 2026): playoff stakes badges on each game card (slate games[].stakes, football/playoff_stakes.py). v1.5 (Dec 27 2026): "Why we missed" panel adds slip results by bucket from /api/slip-grades (plain code). v1.4 v1.4 (Dec 26 2026): "Why we missed" panel from grades.json miss_review (tools/miss_review.py, plain code)
// v1.3:   // v1.3 (Dec 21 2026): chance v2, pAtLeast reads line.chance_at (anytime TD too, 1-3 TDs)
const SLATE_POLL_MS = 120000;
const slateSig = s => (s ? `${s.generated_at || ""}|${s.export_version || ""}|${s.week || ""}` : "");
function applySlateData(s) {
  S.games.clear(); S.lines.clear();
  for (const g of s.games) {
    S.games.set(g.game_id, g);
    for (const b of g.bets || []) S.lines.set(b.line_id, { ...b, game_id: g.game_id, kind: "game" });
  }
  for (const l of s.lines) if (S.games.has(l.game_id) && !isGameLine(l)) S.lines.set(l.line_id, l);
  ensureGameBets();
  $("weekLabel").textContent = `${s.season} · Week ${s.week}`;
  const gen = new Date(s.generated_at);
  $("meta").textContent = `${S.lines.size} player lines · ${S.games.size} games · updated ${isNaN(gen) ? s.generated_at : gen.toLocaleString()}`;
  loadBuildLabel(s);
  renderFreshness();
}
// v1.2 (Dec 20 2026, James: "make it available on the dashboard when the last update was run so a user can confirm the
// latest data is present before placing a slip"): header line with the projection update time and the last check, plus a
// red stale flag (freshness.js). Display only: it never blocks Send.
function renderFreshness() {
  const node = $("freshness"), F2 = globalThis.__FIQ_FRESH;
  if (!node || !F2 || !S.slate || S.sample) return null;
  const f = F2.slateFresh(S.slate, [...S.games.values()], S.lastCheck);
  node.textContent = f.stale ? `${f.text} · \u26a0 Stale: ${f.why.join("; ")}` : `${f.text} · \u2713 Up to date`;
  node.className = `fresh small${f.stale ? " stale" : " ok"}`;
  node.hidden = false;
  return f;
}
async function checkSlate() {
  if (S.sample || !S.slate || (typeof document !== "undefined" && document.hidden)) return false;
  let m; try { m = await getJSON("data/slate.json?meta=1"); } catch { renderFreshness(); return false; }
  if (m) S.lastCheck = Date.now();
  if (!m || slateSig(m) === slateSig(S.slate)) { renderFreshness(); return false; }
  let s; try { s = await getJSON("data/slate.json"); } catch { return false; }
  if (!s || !Array.isArray(s.lines) || slateSig(s) === slateSig(S.slate)) return false;
  S.slate = s; applySlateData(s);
  const n = globalThis.__FIQ_AUTO && globalThis.__FIQ_AUTO.autoRefreshSlips ? globalThis.__FIQ_AUTO.autoRefreshSlips() : 0;
  try { renderFilters(); renderBoard(); renderSlip({ board: true }); } catch { /* page parts not drawn yet */ }
  const gen = new Date(s.generated_at);
  toast(`New projections loaded (${isNaN(gen) ? "now" : gen.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "America/New_York" })} ET)${n ? `; re-picked ${n} Quick slip${n > 1 ? "s" : ""}` : ""}.`);
  return true;
}

async function boot() {
  try { Object.assign(S.config, await getJSON("config.json")); } catch { /* defaults */ }
  bindBetsUi();
  loadBuildLabel(null);
  // 103b (Nov 22 2026): sample data only for local layout work. On the live site a failed slate load is an error on screen,
  // never a silent switch to made-up players (the page showed SAMPLE DATA all weekend while the real slate was in Blobs).
  const local = ["localhost", "127.0.0.1", ""].includes(location.hostname) || location.protocol === "file:";
  try { S.slate = await getJSON("data/slate.json"); }
  catch (err) {
    if (!local) {
      const signin = /HTTP 401/.test(String(err && err.message));
      const b = $("banner"); b.hidden = false;
      b.textContent = signin ? "Not signed in: open the site signed in to Netlify (the project is Private), then reload." : `Could not load the live slate (${err && err.message}). Nothing shown; reload in a minute.`;
      $("weekLabel").textContent = "Live slate not loaded";
      $("board").append(el("div", { class: "empty", text: signin ? "Sign in to Netlify, then reload to see this week's projections." : "The live slate did not load. No sample data is shown on the live site." }));
      return;
    }
    try { S.slate = await getJSON("sample/slate.sample.json"); S.sample = true; }
    catch (e) { $("weekLabel").textContent = "No slate found"; $("board").append(el("div", { class: "empty", text: "No data/slate.json yet. Run export_slate.py on the box." })); return; }
  }
  S.lastCheck = Date.now();
  if (S.sample) { const b = $("banner"); b.hidden = false; b.textContent = "SAMPLE DATA: made-up players for layout only. Not model output; Send is disabled."; }
  applySlateData(S.slate);
  
  renderFilters(); slipsInit();
  window.addEventListener("resize", syncChipOverflow);
  $("fSearch").addEventListener("input", renderBoard);
  $("fOpen").addEventListener("change", () => { renderFilters(); renderBoard(); });
  if ($("fBest")) $("fBest").addEventListener("change", renderBoard);
  if ($("fStrongNo")) $("fStrongNo").addEventListener("change", renderBoard);
  $("slipToggle").addEventListener("click", () => { const s = $("slip"); const o = s.classList.toggle("open"); $("slipToggle").setAttribute("aria-expanded", String(o)); });
  loadStatus(); setInterval(loadStatus, 60000);
  setInterval(checkSlate, SLATE_POLL_MS);
  loadStrikes(); setInterval(loadStrikes, 60000);
  loadMarketFlags(); setInterval(loadMarketFlags, 60000);
  loadGrades(); setInterval(loadGrades, 300000);
  loadSlipGrades(); setInterval(loadSlipGrades, 300000);   // v1.5
  let lockSig = lockSignature();
  setInterval(() => { // re-check kickoff locks each minute; redraw only when a game has kicked off
    renderFreshness();
    const s = lockSignature();
    if (s !== lockSig) { lockSig = s; const why = enforceRules(); renderFilters(); renderSlip({ board: true }); if (why.length) toast(why.join(" · "), true); }
  }, 60000);
}
function lockSignature() { return [...S.games.values()].map(g => (isLocked(g) ? 1 : 0) + (isOver(g) ? 2 : 0)).join("");
}
// Live / final flags (display only). On failure keep the last good status; isOver() falls back to kickoff + 4.5 h.
async function loadStatus() {
  if (S.sample || !S.slate) return;
  try {
    const d = await getJSON(`data/game-status.json?season=${S.slate.season}&week=${S.slate.week}`);
    const before = JSON.stringify([...S.status]);
    S.status = new Map(Object.entries(d.games || {}));
    if (JSON.stringify([...S.status]) !== before) { renderFilters(); renderBoard(); }
  } catch { if (S.status.size) { S.status.clear(); renderFilters(); renderBoard(); } /* no status: kickoff + 4.5 h */ }
}

// ---------- post-game results check (football-grade -> /data/grades.json): DISPLAY ONLY ----------
function gradeWeek() {
  const ws = (S.grades && S.grades.weeks) || [];
  return ws.find(w => w.week === S.slate.week && (w.season == null || w.season === S.slate.season)) || null;
}
function gradeFor(gid) { const w = gradeWeek(); return (w && w.games && w.games[gid]) || null; }
function gradePct(x) { return x && x.rate != null && x.n ? `${Math.round(x.rate * 100)}% of ${x.n}` : "-"; }
function gradeTime(s) {   // "2026-12-15 12:54" (ET) -> "Tue 12:54 PM ET"
  const m = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})/.exec(s || "");
  if (!m) return s || "";
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3], 12));
  const h = +m[4], ap = h >= 12 ? "PM" : "AM", h12 = h % 12 || 12;
  return `${d.toLocaleDateString("en-US", { weekday: "short", timeZone: "UTC" })} ${h12}:${m[5]} ${ap} ET`;
}
function gradeLine(r) {
  const win = r.winner_right == null ? "" : r.winner_right ? `winner right (${r.actual_winner})` : `winner missed (picked ${r.pred_winner}, ${r.actual_winner} won)`;
  return [`Checked ${gradeTime(r.graded_at_et)}`, win, `floor reached ${gradePct(r.floor_hit)} lines`, `prediction reached ${gradePct(r.pred_hit)}`,
    r.margin_abs_err != null ? `margin off by ${r.margin_abs_err}` : ""].filter(Boolean).join(" \u00b7 ");
}
function renderGradeMeta() {
  const m = $("gradeMeta"); if (!m) return;
  const w = gradeWeek();
  const finals = [...S.games.values()].filter(isOver);
  if (!w) { m.textContent = finals.length ? `Results check: none yet for Week ${S.slate.week} (runs automatically after each game).` : ""; return; }
  const done = finals.filter(g => w.games && w.games[g.game_id]).length;
  m.textContent = `Results check: ${done} of ${finals.length} finished games checked vs actual \u00b7 last ${gradeTime(w.last_graded_at_et)}`
    + (w.winner_right ? ` \u00b7 winners ${w.winner_right}` : "") + (w.totals && w.totals.floor_hit ? ` \u00b7 floors reached ${gradePct(w.totals.floor_hit)} lines` : "");
}
// v1.4: weekly miss review from tools/miss_review.py (football-grade). Display only; football metrics only.
function missLines(mr) {
  if (!mr || !mr.n) return [];
  const p = x => `${Math.round((x || 0) * 100)}%`, out = [];
  out.push(`Week ${mr.week}: ${mr.n} lines checked. ${p(mr.below)} finished under the floor and ${p(mr.above)} over the ceiling (we aim for about 10% each).`);
  for (const t of mr.patterns || []) out.push(`Repeat: ${t}`);
  for (const w of mr.worst_stats || []) out.push(`${w.stat}: ${p(w.below)} under, ${p(w.above)} over (${w.n} lines)`);
  for (const b of mr.biggest || []) out.push(`Big miss: ${b}`);
  const L = mr.legs || {};
  for (const k of ["High", "Medium", "Low"]) if (L[k] && L[k].n) out.push(`${k} slip legs: ${L[k].hit} of ${L[k].n} hit (model expected ${L[k].expected})`);
  return out;
}
// v1.5: slip results by bucket + missed legs and why (netlify/lib/slip_grades.mjs, same text as slipGradeLines there)
function slipLines(rep) {
  if (!rep || !rep.totals || !rep.totals.slips) return [];
  const money = x => `${x < 0 ? "-" : "+"}$${Math.abs(x).toFixed(2)}`, out = [];
  out.push(`Week ${rep.week} slips: ${rep.totals.won} of ${rep.totals.slips} won, ${money(rep.totals.pnl)} on $${rep.totals.cost.toFixed(2)}`);
  for (const k of ["High", "Medium", "Low", "Game winners", "Stack", "Other"]) {
    const b = rep.buckets && rep.buckets[k]; if (!b || !b.slips) continue;
    out.push(`${k}: ${b.won} of ${b.slips} won${b.open ? ` (${b.open} open)` : ""}, ${money(b.pnl)}; legs ${b.legs_hit} of ${b.legs_graded} hit (model expected ${b.legs_expected} of ${b.legs})`);
  }
  if (rep.repeats && rep.repeats.slips) out.push(`Sent twice: ${rep.repeats.slips} slips repeated an earlier slip's legs (${money(rep.repeats.pnl)})`);
  for (const p of rep.patterns || []) out.push(`Keeps missing: ${p.side === "under" ? "No/under" : "Yes/over"} ${p.stat} hit ${p.hit} of ${p.n} (model expected ${p.expected})`);
  for (const l of (rep.lost_legs || []).slice(0, 8)) out.push(`Missed: ${l.why}`);
  return out;
}
async function loadSlipGrades() {
  if (S.sample || !S.slate) return;
  let code = ""; try { code = localStorage.getItem(LS_PASS) || ""; } catch { /* private mode */ }
  if (!code) return;
  try {
    const r = await fetch("/api/slip-grades", { cache: "no-store", credentials: "same-origin", headers: { "X-Slip-Passcode": code } });
    if (!r.ok) return;
    S.slipGrades = await r.json(); renderMiss();
  } catch { /* keep the last report */ }
}
function renderMiss() {
  const box = $("missBox"), body = $("missBody"); if (!box || !body) return;
  const lines = [...slipLines(S.slipGrades), ...missLines(S.grades && S.grades.miss_review)];
  box.hidden = !lines.length; body.textContent = "";
  for (const t of lines) body.append(el("div", { text: t }));
}
async function loadGrades() {
  if (S.sample || !S.slate) return;
  try {
    const next = await getJSON("data/grades.json");
    const changed = JSON.stringify(next) !== JSON.stringify(S.grades);
    S.grades = next;
    if (changed) { renderGradeMeta(); renderMiss(); renderBoard(); }
  } catch { renderGradeMeta(); /* keep the last good check; 404 = none yet */ }
}

async function loadStrikes() {
  // Execution-layer only. On sample preview or a fetch miss, the board keeps model floor/proj/ceil buttons.
  if (S.sample || !S.slate) return;
  if (S.marketsState === "idle") S.marketsState = "loading";
  try {
    const headers = {};
    try { const c = localStorage.getItem(LS_PASS); if (c) headers["X-Slip-Passcode"] = c; } catch { /* private mode */ }
    const r = await fetch("/api/kalshi-strikes", { cache: "no-store", credentials: "same-origin", headers });
    if (r.status === 401) { if (S.marketsState !== "ready") S.marketsState = "auth"; return; }   // Quick slips then ask for the passcode
    if (!r.ok) throw new Error("HTTP " + r.status);
    S.markets = await r.json();
    S.marketsState = "ready";
    renderBoard();
  } catch {
    if (S.marketsState !== "ready") S.marketsState = "error";
  }
}

async function loadMarketFlags() {
  // Display only. A failed pull keeps the last good data (the panel then shows its own stale banner).
  if (S.sample || !S.slate) return;
  try {
    const r = await fetch("/api/market-flags", { cache: "no-store", credentials: "same-origin" });
    if (r.status === 404) { if (!S.mflags) S.mflagsState = "none"; return; }
    if (!r.ok) throw new Error("HTTP " + r.status);
    const next = await r.json();
    const changed = JSON.stringify(next) !== JSON.stringify(S.mflags) || S.mflagsState !== "ready";
    S.mflags = next; S.mflagsAt = Date.now(); S.mflagsState = "ready";
    if (changed) renderBoard();
  } catch {
    if (S.mflagsState !== "error") { S.mflagsState = "error"; renderBoard(); }
  }
}

// Test hook for ui_sweep / unit checks. Not used by the page itself.
globalThis.__FIQ = {
  legP, isGameLine, clamp, liveStrikesFor, normPlayerName,
  injectMissingGameP() {
    const g = [...S.games.values()].find(x => x && (x.bets || []).length && !isOver(x))
      || [...S.games.values()].find(x => x && (x.bets || []).length);
    if (!g) return null;
    F.stat = ""; F.game = ""; F.q = "";
    const search = $("fSearch"); if (search) search.value = "";
    const strong = $("fStrongNo"); if (strong) strong.checked = false;
    const line = {
      line_id: `${g.game_id}|game|spread|TEST|under|99.5`,
      game_id: g.game_id, team: g.away, player: g.away, stat: "spread",
      side: "under", threshold: 99.5, model_p: null, kind: "game",
      label: `${g.away} +99.5`, floor: null, prediction: null, ceiling: null, td_prob: null,
    };
    g.bets = [...(g.bets || []), line];
    S.lines.set(line.line_id, line);
    renderFilters(); renderSlip({ board: true });
    return { line_id: line.line_id, label: line.label };
  },
  removeInjected(id) {
    const l = S.lines.get(id);
    if (!l) return;
    const g = S.games.get(l.game_id);
    if (g) g.bets = (g.bets || []).filter(b => b.line_id !== id);
    S.lines.delete(id); for (const sl of B.slips) sl.legs = sl.legs.filter(x => x.line_id !== id);
    renderFilters(); renderSlip({ board: true });
  },
  slipHas(id) { const a = activeSlip(); return !!a && a.legs.some(x => x.line_id === id); },
  tryToggle(id) {
    const l = S.lines.get(id);
    if (!l) return { added: false, toast: "" };
    toggleLeg(l, { side: l.side, t: l.threshold, tier: "game" });
    return { added: this.slipHas(id), toast: ($("toast") && !$("toast").hidden) ? $("toast").textContent : "" };
  },
};
boot();
