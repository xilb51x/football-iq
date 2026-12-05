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
const LS_SLIP = "fiq.slip.v2", LS_HIST = "fiq.history.v1";

const S = {
  config: { intake_url: "", default_paper: true },
  slate: null, sample: false,
  games: new Map(), lines: new Map(),
  status: new Map(),     // game_id -> { state: pre|in|post, final, detail } from data/game-status.json (display only)
  markets: null,         // GET /api/kalshi-strikes: games[game_id][stat][normName] -> [thresholds]. Execution only.
  marketsState: "idle",  // idle | loading | ready | error
  mflags: null,          // GET /api/market-flags (Linemate market-activity labels). DISPLAY ONLY: never read by any projection or pick code.
  mflagsState: "idle",   // idle | ready | none | error
  mflagsAt: 0,           // Date.now() when mflags was fetched (the page ages the server's age_s with this)
  mfOpen: new Set(),     // game_ids whose market panel is open (kept across redraws)
  mfHow: false,          // "How these are measured" open
  slip: new Map(),       // line_id -> { side, threshold, tier, key }
  history: [],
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

function pAtLeast(line, x) {
  if (line.stat === "anytime TD") return x <= 1 ? clamp(line.td_prob ?? 0) : null;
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
// Anytime TD: Yes / No.
const TIER_LABEL = { floor: "Floor", pred: "Proj", under: "Under", over: "Over", ceil: "Ceiling", td_yes: "Yes", td_no: "No", game: "" };
function standardThresholds(l) {
  if (isGameLine(l)) return [];
  if (l.stat === "anytime TD") return l.td_prob == null ? [] : [1];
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
    return [{ tier: "td_yes", side: "over", t: 1 }, { tier: "td_no", side: "under", t: 1 }];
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
// undefined = markets not applied (still loading, error, or a game/ATD line). [] = loaded and no market.
function liveStrikesFor(l) {
  if (!l || isGameLine(l) || l.stat === "anytime TD") return undefined;
  if (S.marketsState !== "ready" || !S.markets) return undefined;
  const g = S.markets.games && S.markets.games[l.game_id];
  const rec = g && g[l.stat] && g[l.stat][normPlayerName(l.player)];
  return Array.isArray(rec) ? rec : [];
}

function pickText(l, pk) {
  if (pk.tier === "td_yes") return "Yes, scores a TD";
  if (pk.tier === "td_no") return "No TD";
  if (isGameLine(l) && l.label) return l.label;
  return pk.side === "over" ? `Over ${pk.t}` : `Under ${pk.t}`;
}
function legWhat(l, leg) {
  if (isGameLine(l) && l.label) return l.label;
  if (l.stat === "anytime TD") return leg.side === "over" ? "Scores a TD" : "No TD";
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
  if (l.stat === "anytime TD") return `${l.player}: ${leg.side === "over" ? "Yes, scores a TD" : "No TD"}`;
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
function renderBoard() {
  const board = $("board"); board.replaceChildren();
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
    const inSlip = [...S.slip.keys()].some(id => S.lines.get(id)?.game_id === g.game_id);
    const card = el("article", { class: `game${over ? " locked" : live ? " live" : ""}${inSlip ? " has-leg" : ""}`, "data-game": g.game_id });
    const h = el("header", { class: "game-head" }, el("h3", { text: `${g.away} @ ${g.home}` }));
    if (g.frozen === false && !locked) h.firstChild.append(el("span", { class: "badge",
      title: "Published numbers. The game is frozen 60-90 min before kickoff and the numbers can change then (inactives).", text: "not frozen yet" }));
    if (live) h.firstChild.append(el("span", { class: "badge live", title: "In progress. Legs can still be added until the game is final.", text: "LIVE" }));
    if (over) h.firstChild.append(el("span", { class: "badge final", text: "FINAL" }));
    if (inSlip) h.firstChild.append(el("span", { class: "badge inslip", text: "leg in slip" }));
    const winTxt = g.winner ? `Model: ${g.winner} by ${fmtNum(g.margin)} · total ${fmtNum(g.total_pts)}` : "";
    const sub = el("div", { class: "game-sub" }, el("span", { text: over ? "Final" : live ? `Live${statusDetail(g)} · legs open until final` : fmtKick(g) }), el("span", { text: winTxt }));
    if (g.why && g.why.text) sub.append(el("button", { type: "button", class: "why-btn", text: "Why these numbers",
      onclick: ev => { ev.stopPropagation(); openWhy(g, null, null, []); } }));
    h.append(sub);
    card.append(h);
    const mp = renderMarketPanel(g);   // market activity warning labels: display only, separate from the model sections below
    if (mp) card.append(mp);
    const gb = showGb ? renderGameBets(g, !canAddLeg(g, isCombo()), wantGame ? F.stat : "") : null;
    if (gb) card.append(gb);
    if (F.stat === "anytime TD") {
      card.append(el("p", { class: "atd-note muted small", text: "Anytime TD lists every player the model projected a TD chance for, including below 50%. No is often the stronger side. A badge marks No or Under at 65% or higher." }));
    }
    for (const [k, ls] of byPlayer) {
      const [team, player] = k.split("|");
      const nameRow = el("div", { class: "player-name" }, el("b", { text: player }), el("span", { class: "team", text: team }));
      if (ls.some(l => l.why && l.why.text) || (g.why && g.why.text)) {
        nameRow.append(el("button", { type: "button", class: "why-btn", text: "Why these numbers",
          onclick: ev => { ev.stopPropagation(); openWhy(g, player, team, ls); } }));
      }
      const p = el("div", { class: "player" }, nameRow);
      ls.sort((a, b) => STAT_ORDER.indexOf(a.stat) - STAT_ORDER.indexOf(b.stat));
      for (const l of ls) p.append(renderLine(l, !canAddLeg(g, isCombo())));
      card.append(p);
    }
    board.append(card); shown++;
  }
  if (!shown) board.append(el("div", { class: "empty", text: S.games.size ? "No lines match these filters." : "No slate loaded." }));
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
  const leg = S.slip.get(l.line_id);
  const on = !!leg && leg.side === pk.side && Number(leg.threshold) === Number(pk.t);
  const p = legP(l, pk.side, pk.t);
  const noP = p == null;
  const strong = !noP && pk.side === "under" && p >= STRONG_NO;
  const strongWording = isGameLine(l) ? "Strong pick" : (l.stat === "anytime TD" ? "Strong No" : "Strong Under");
  // TIER_LABEL.game is "" — use hasOwnProperty so we don't fall through to "Over".
  const tierLabel = Object.prototype.hasOwnProperty.call(TIER_LABEL, pk.tier)
    ? TIER_LABEL[pk.tier]
    : (pk.side === "over" ? "Over" : "Under");
  const btn = el("button", { type: "button", class: `pick t-${pk.tier}${on ? " on" : ""}${strong ? " strong-no" : ""}`,
    disabled: locked || noP, "aria-pressed": String(on), "data-side": pk.side, "data-p": noP ? "" : String(p),
    title: `${l.player || l.label} ${STAT_LABEL[l.stat] || l.stat}: ${pickText(l, pk)}${strong ? " · " + strongWording.toLowerCase() : ""}${noP ? " · no model chance, not sendable" : ""}`,
    onclick: () => toggleLeg(l, pk) },
    tierLabel ? el("span", { class: "tier", text: tierLabel }) : null,
    el("span", { class: "val", text: pickText(l, pk) }),
    el("span", { class: "p", text: pct(p) }));
  if (strong) btn.append(el("span", { class: "strong-tag", text: strongWording }));
  return btn;
}

function renderGameBets(g, locked, onlyStat) {
  const bets = (g.bets || []).filter(b => !onlyStat || b.stat === onlyStat);
  if (!bets.length) return null;
  const box = el("div", { class: "game-bets" }, el("h4", { text: "Game bets — our model only" }));
  const group = (stat, title) => {
    const rows = bets.filter(b => b.stat === stat);
    if (!rows.length) return;
    const sec = el("div", { class: "gb-sec" }, el("div", { class: "stat", text: title }));
    if (stat === "total pts") {
      const by = new Map();
      for (const b of rows) { if (!by.has(b.threshold)) by.set(b.threshold, []); by.get(b.threshold).push(b); }
      for (const [thr, pair] of by) {
        const r = el("div", { class: "ou-row" }, el("span", { class: "ou-thr num", text: String(thr) }));
        for (const side of ["over", "under"]) {
          const b = pair.find(x => x.side === side);
          if (b) r.append(pickButton(b, { tier: side, side: b.side, t: b.threshold }, locked));
        }
        markBest(r);
        sec.append(r);
      }
    } else if (stat === "spread") {
      const by = new Map();
      for (const b of rows) { if (!by.has(b.threshold)) by.set(b.threshold, []); by.get(b.threshold).push(b); }
      for (const [, pair] of by) {
        const r = el("div", { class: "ou-row gb-spread-row" });
        for (const b of pair) r.append(pickButton(b, { tier: "game", side: b.side, t: b.threshold }, locked));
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
  group("spread", "Spread lines near our predicted margin");
  group("total pts", "Total points");
  return box;
}

function renderLine(l, locked) {
  const displayOnly = isDisplayOnly(l);
  const rowLocked = locked || displayOnly;
  const row = el("div", { class: "line" + (displayOnly ? " display-only" : ""), "data-line": l.line_id });
  const nums = l.stat === "anytime TD" ? el("span", { class: "nums" }, "TD chance ", el("b", { text: pct(l.td_prob) }))
    : el("span", { class: "nums num" }, `F ${fmtNum(l.floor)} · `, el("b", { text: `P ${fmtNum(l.prediction)}` }), ` · C ${fmtNum(l.ceiling)}`);
  row.append(el("div", { class: "line-head" }, el("span", { class: "stat", text: STAT_LABEL[l.stat] || l.stat }), nums,
    l.lower_prob ? el("span", { class: "flag", title: "Model marked this line lower probability", text: "▽ lower prob" }) : null,
    displayOnly ? el("span", { class: "badge role-uncertain", title: "This player was blanked or absent on the published list, so this line is display-only.",
      text: "role uncertain, not on published list" }) : null,
    !displayOnly && isStrongNo(l) ? el("span", { class: "badge strong-no", title: "The No or Under side is 65% or higher on our model",
      text: l.stat === "anytime TD" ? "Strong No" : "Strong Under" }) : null));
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


// ---------- why these numbers (deterministic write-ups from the model; no betting data) ----------
function openWhy(g, player, team, lines) {
  closeWhy();
  const tabs = [];
  if (g && g.why && g.why.text) tabs.push({ id: "game", label: "Game overview", text: g.why.text, tech: g.why.tech || null });
  for (const l of lines || []) {
    if (!(l.why && l.why.text)) continue;
    const fl = l.floor, pr = l.prediction, ce = l.ceiling;
    const nums = l.stat === "anytime TD" ? "" : ` F/P/C ${fmtNum(fl)}/${fmtNum(pr)}/${fmtNum(ce)}`;
    tabs.push({ id: l.line_id, label: `${STAT_LABEL[l.stat] || l.stat}${nums}`, text: l.why.text });
  }
  if (!tabs.length) return;
  let on = player ? (tabs.find(t => t.id !== "game") || tabs[0]).id : tabs[0].id;
  const overlay = el("div", { class: "why-overlay", role: "presentation", onclick: ev => { if (ev.target === overlay) closeWhy(); } });
  const dlg = el("div", { class: "why-dialog", role: "dialog", "aria-modal": "true", "aria-labelledby": "whyTitle" });
  const title = player ? `Why these numbers — ${player}` : `Why these numbers — ${g.away} @ ${g.home}`;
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

// ---------- playbook rules (client side; the trade bot and combo_check.py still run their own price-side checks) ----------
// Betting rules: none on the page since t173 (James, Nov 22 2026 8:49 PM ET, "Lift all rules except the cash/400").
// v2.4: James's dashboard live slips have no cash/400 cap; only available cash. Mechanics kept: a combo is 2+ legs
// (Kalshi's minimum), one leg per line, no legs on finished games, stake > 0.
const COMBO_MIN = 2;                         // Kalshi combo minimum (KXMVECROSSCATEGORY size_min 2)
const isCombo = () => document.querySelector("input[name=mode]:checked").value === "combo";
const isLive = () => document.querySelector("input[name=money]:checked").value === "live";

// Games that still take new legs in the current mode and have lines.
function openGames(combo = isCombo()) {
  const withLines = new Set([...S.lines.values()].map(l => l.game_id));
  return [...S.games.values()].filter(g => withLines.has(g.game_id) && canAddLeg(g, combo));
}
function statusDetail(g) { const st = S.status.get(g.game_id); return st && st.detail ? ` · ${st.detail}` : ""; }

// Removes every leg that breaks a rule. Returns the list of reasons. `keep` = line_id that just got tapped (it wins ties).
function enforceRules(_keep) {
  const reasons = [];
  const drop = (id, why) => { const l = S.lines.get(id); S.slip.delete(id); reasons.push(`${l ? l.player : "Leg"} removed: ${why}`); };
  for (const [id] of [...S.slip]) {
    const l = S.lines.get(id), g = l && S.games.get(l.game_id);
    if (!l || !g) { S.slip.delete(id); continue; }
    if (isDisplayOnly(l)) drop(id, "role uncertain, not on published list");
    if (isOver(g)) drop(id, `${g.away} @ ${g.home} is over`);
    const leg = S.slip.get(id);
    if (leg && legP(l, leg.side, leg.threshold) == null) drop(id, "this line has no model chance, so it can't be sent");
  }
  return reasons;
}

// ---------- slip ----------
function toggleLeg(l, pk) {
  const cur = S.slip.get(l.line_id);
  if (cur && cur.side === pk.side && cur.threshold === pk.t) { S.slip.delete(l.line_id); afterSlipChange(); toast(`Removed ${toastLabel(l, cur)}`); return; }
  if (isDisplayOnly(l)) { toast(`${l.player}: role uncertain, not on published list. This line can't be sent.`, true); return; }
  if (legP(l, pk.side, pk.t) == null) {
    toast(`${toastLabel(l, { side: pk.side, threshold: pk.t, tier: pk.tier })}: this line has no model chance, so it can't be added.`, true);
    return;
  }
  S.slip.set(l.line_id, { side: pk.side, threshold: pk.t, tier: pk.tier, key: `${l.game_id}|${l.player}|${l.stat}` });
  const reasons = enforceRules(l.line_id);
  afterSlipChange();
  const added = `Added ${toastLabel(l, S.slip.get(l.line_id))}`;
  toast(reasons.length ? `${added}. ${reasons.join(" · ")}` : added, reasons.length > 0);
}
function afterSlipChange(noSync) {
  save(LS_SLIP, [...S.slip]);
  renderBoard(); renderSlip();
  if (!noSync) queueSync();
}

function slipStats() {
  let p = 1; const games = new Map();
  for (const [id, leg] of S.slip) {
    const l = S.lines.get(id); if (!l) continue;
    p *= legP(l, leg.side, leg.threshold) ?? 0;
    games.set(l.game_id, (games.get(l.game_id) || 0) + 1);
  }
  return { p, sameGame: [...games.values()].some(n => n > 1) };
}

// Why Send would be refused, in plain words (null = OK to send). Bot-side caps are copied into config.json for display only.
function sendBlocker() {
  const n = S.slip.size, combo = isCombo();
  if (!n) return "Add a leg first.";
  if (combo && n < COMBO_MIN) {
    return "A combo needs at least 2 legs (Kalshi's minimum). Add another leg or switch to Singles.";
  }
  for (const [id] of S.slip) {
    const l = S.lines.get(id);
    if (isDisplayOnly(l)) return `${l.player}: role uncertain, not on published list`;
    const leg = S.slip.get(id);
    if (leg && legP(l, leg.side, leg.threshold) == null) {
      return `${l.player || l.label}: this line has no model chance, so it can't be sent`;
    }
  }
  return null;
}

function renderSlip() {
  const ol = $("legs"); ol.replaceChildren();
  for (const [id, leg] of S.slip) {
    const l = S.lines.get(id); if (!l) continue;
    const g = S.games.get(l.game_id);
    ol.append(el("li", { class: `leg ${leg.side}` },
      el("div", { class: "leg-main" }, el("div", { class: "who", text: legTitle(l, leg) }),
        el("div", { class: "muted small", text: g ? `${g.away} @ ${g.home} · ${fmtKick(g)}${g.frozen === false ? " · not frozen yet" : ""}` : "" })),
      el("span", { class: "num legp", text: pct(legP(l, leg.side, leg.threshold)) }),
      el("button", { class: "x", type: "button", "aria-label": `Remove ${legTitle(l, leg)}`, text: "✕", onclick: () => { S.slip.delete(id); afterSlipChange(); } })));
  }
  const n = S.slip.size, st = slipStats(), combo = isCombo();
  $("slipCount").textContent = n;
  $("emptySlip").hidden = n > 0;
  $("slipSummary").hidden = n === 0;
  $("modeRules").textContent = combo ? `Combo: all legs must hit. 2 or more legs; any game that isn't final, same game OK.`
    : "Singles: each leg is its own bet. Any game that isn't final.";
  $("slipPLabel").textContent = combo ? "Model chance (all legs hit)" : "Singles: chance shown per leg";
  $("slipP").textContent = n ? (combo ? pct(st.p) : "per leg") : "–";
  $("slipPHandle").textContent = n && combo ? pct(st.p) : "";
  $("slipModeHandle").textContent = combo ? "Combo" : "Singles";
  const live = isLive();
  $("slip").classList.toggle("is-live", live);
  $("submit").textContent = S.sending ? "Sending…" : live ? `Send LIVE ${combo ? "combo" : "singles"}` : `Send paper ${combo ? "combo" : "singles"}`;
  const why = sendBlocker();
  $("sendBlock").hidden = !why || n === 0; $("sendBlock").textContent = why || "";
  $("submit").disabled = !!why || !!S.sending;
}

let toastTimer = 0;
function toast(msg, warn) {
  const t = $("toast"); t.textContent = msg; t.className = `toast${warn ? " warn" : ""}`; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, warn ? 4000 : 2000);
}

function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16)); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
  const h = [...b].map(x => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

function buildSlip() {
  const why = sendBlocker(); if (why) throw new Error(why);
  const legs = [];
  for (const [id, leg] of S.slip) {
    const l = S.lines.get(id), g = S.games.get(l.game_id), c = calFor(l.stat);
    if (isOver(g)) throw new Error(`${l.player}: ${g.away} @ ${g.home} is over. Remove that leg.`);
    const modelP = legP(l, leg.side, leg.threshold);
    if (modelP == null) throw new Error(`${l.player || l.label}: this line has no model chance, so it can't be sent.`);
    legs.push({
      line_id: l.line_id, game_id: l.game_id, kickoff_et: g.kickoff_et, team: l.team, player: l.player, stat: l.stat,
      side: leg.side, threshold: leg.threshold, model_p: +modelP.toFixed(4),
      model: { model_version: g.model_version, floor: l.floor, prediction: l.prediction, ceiling: l.ceiling, td_prob: l.td_prob,
               p_floor: c.p_floor, p_pred: c.p_pred, p_ceil: c.p_ceil, calibration_n: c.n },
    });
  }
  const stake = +$("stake").value;
  if (!(stake > 0)) throw new Error("Enter a stake above 0.");
  const st = slipStats(), mode = isCombo() ? "combo" : "singles";
  const slip = {
    schema_version: 1, slip_id: uuid(), created_at: new Date().toISOString(), season: S.slate.season, week: S.slate.week,
    slate_generated_at: S.slate.generated_at, mode, paper: !isLive(), stake_usd: stake,
    model_p_combined: +st.p.toFixed(4), same_game_legs: st.sameGame, legs,
  };
  const note = $("note").value.trim(); if (note) slip.note = note;
  return slip;
}

function flash(msg, err) { const m = $("submitMsg"); m.textContent = msg; m.className = "small " + (err ? "err" : "ok"); }

// Plain-words reasons for the intake's refusals.
function explainRefusal(status, msg, code) {
  if (status === 401 && code === "passcode_unset") return "Sending is switched off: the site's slip passcode has not been set up yet. Nothing was placed.";
  if (status === 401 && code === "passcode") return "Wrong or missing slip passcode, so nothing was sent. Tap Send again to re-enter it.";
  if (status === 401) return `Not allowed to send slips: ${msg}. Nothing was placed.`;
  if (status === 409 && code === "duplicate") return `Not sent again: ${msg} Nothing new was placed.`;
  return `Trade bot refused the slip: ${msg}`;
}

// The slip intake needs a passcode (site secret SLIP_PASSCODE). Asked once, then kept on this device only.
const LS_PASS = "fiq.slipPasscode";
function slipPasscode() {
  let c = localStorage.getItem(LS_PASS);
  if (c) return c;
  c = (prompt("Slip passcode (asked once on this device):") || "").trim();
  if (c) localStorage.setItem(LS_PASS, c);
  return c;
}

// CTO r2 (Nov 22 2026): one send at a time, and a retry after a timeout reuses the SAME slip_id (the intake is idempotent on it),
// so a slow network can never create two slips. Content duplicates from other slip ids are refused server-side (409, 5 min).
const LS_PENDING = "fiq.pendingSlip";
const SEND_TIMEOUT_MS = (globalThis.__FIQ_SEND_TIMEOUT_MS || 15000);   // override is for the headless phone test only
function slipSignature(slip) {           // same key as netlify/lib/slips.mjs slipSignature()
  const legs = slip.legs.map(l => [String(l.line_id), String(l.side), String(l.threshold)]);
  legs.sort((a, b) => (a.join("\u0000") < b.join("\u0000") ? -1 : a.join("\u0000") > b.join("\u0000") ? 1 : 0));
  return JSON.stringify([slip.mode, legs]);
}
async function submit() {
  if (S.sending) return;
  let slip;
  try { slip = buildSlip(); } catch (e) { flash(e.message, true); return; }
  if (S.sample) { flash("Sample data: nothing was sent.", true); return; }
  const sig = slipSignature(slip), pending = load(LS_PENDING, null);
  const retry = !!(pending && pending.sig === sig && pending.paper === slip.paper && pending.stake_usd === slip.stake_usd);
  if (retry) { slip.slip_id = pending.slip_id; slip.created_at = pending.created_at; }
  if (!slip.paper && !retry && !confirm(slip.mode === "combo"
      ? `Send a LIVE combo: ${slip.legs.length} legs, $${slip.stake_usd}? The trade bot asks Kalshi for a combo quote and buys if one comes back (limited only by the cash in the account).`
      : `Send LIVE singles: ${slip.legs.length} leg(s), $${slip.stake_usd} total? The trade bot will place real orders if its own live switch is on.`)) return;
  const btn = $("submit");
  S.sending = true; btn.disabled = true; btn.textContent = retry ? "Retrying…" : "Sending…";
  let status = "saved-file", detail = "", keep = false, claim = null;
  try {
    if (!S.config.intake_url) throw new Error("no intake");
    const code = slipPasscode();
    if (!code) { flash("No passcode entered, so nothing was sent.", true); return; }
    // Queued slip: take the one slip_id the server hands out for this draft (a second tap or a second device gets the same id back).
    const c = await draftClaim();
    if (c.stale) { flash("The queued slip was changed on another device. Review it, then tap Send again. Nothing was sent.", true); return; }
    if (c.claim) { claim = c.claim; slip.slip_id = claim.slip_id; slip.created_at = claim.created_at; }
    save(LS_PENDING, { sig, slip_id: slip.slip_id, created_at: slip.created_at, paper: slip.paper, stake_usd: slip.stake_usd });
    const ac = new AbortController(), timer = setTimeout(() => ac.abort(), SEND_TIMEOUT_MS);
    let r;
    try {
      r = await fetch(S.config.intake_url, { method: "POST", credentials: "same-origin", signal: ac.signal,
        headers: { "Content-Type": "application/json", "X-Slip-Passcode": code }, body: JSON.stringify(slip) });
    } catch (netErr) {
      keep = true;                       // unknown outcome: keep the pending slip_id so the retry is the same slip
      flash("No answer from the trade bot intake. The slip may or may not have arrived; tap Send again to retry safely (same slip, it can't be sent twice).", true);
      return;
    } finally { clearTimeout(timer); }
    const body = await r.json().catch(() => ({}));
    localStorage.removeItem(LS_PENDING);  // got a real answer: this slip_id is settled one way or the other
    if (r.status === 401 && body.code === "passcode") localStorage.removeItem(LS_PASS);
    if (!r.ok) { await draftSettle(claim, "release"); flash(explainRefusal(r.status, body.error || `HTTP ${r.status}`, body.code), true); return; }
    status = body.status || "received"; detail = body.message || "";
    await draftSettle(claim, "done", body.duplicate ? "duplicate" : status);
    flash(`${body.duplicate ? "Already received earlier" : "Sent"}. Trade bot status: ${status}${detail ? " — " + detail : ""}`);
  } catch (e) {
    download(slip);
    flash("Trade bot intake not set up, so the slip was saved as a file instead. Nothing was placed.", true);
  } finally {
    S.sending = false; renderSlip();
  }
  if (keep) return;
  if (status === "saved-file" || !S.history.some(h => h.slip_id === slip.slip_id)) {
    S.history.unshift({ slip_id: slip.slip_id, at: slip.created_at, legs: slip.legs.length, paper: slip.paper, stake: slip.stake_usd, status });
    S.history = S.history.slice(0, 30); save(LS_HIST, S.history); renderHistory();
  }
  if (status !== "saved-file") { S.slip.clear(); afterSlipChange(!!claim); }
}

function download(slip) {
  const a = el("a", { href: URL.createObjectURL(new Blob([JSON.stringify(slip, null, 1)], { type: "application/json" })), download: `slip-${slip.slip_id.slice(0, 8)}.json` });
  document.body.append(a); a.click(); a.remove();
}

async function refreshStatus(h) {
  if (!S.config.intake_url) return;
  try {
    const r = await fetch(`${S.config.intake_url}/${encodeURIComponent(h.slip_id)}`, { credentials: "same-origin" });
    if (r.ok) { const b = await r.json(); h.status = b.status || h.status; save(LS_HIST, S.history); renderHistory(); }
  } catch { /* offline */ }
}

function renderHistory() {
  const ol = $("history"); ol.replaceChildren();
  $("historyBox").hidden = !S.history.length;
  for (const h of S.history) {
    ol.append(el("li", {},
      el("span", { text: `${new Date(h.at).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} · ${h.legs} leg${h.legs > 1 ? "s" : ""} · $${h.stake}${h.paper ? " · paper" : " · LIVE"}` }),
      el("button", { class: "link", type: "button", text: h.status, title: "Refresh status", onclick: () => refreshStatus(h) })));
  }
}


// ---------- Queued slip: the basket above, kept on the server so phone, desktop and a bot share one slip ----------
// Server side: /api/slip-draft (netlify/functions/slip_draft.mts, store "slip-draft"). Needs the same slip passcode as Send
// (already on this device if you have ever sent or opened My bets); without it the basket stays on this device only, as before.
// Rules: the server copy wins when it changed somewhere else (a bot pre-loaded legs, or your other device edited);
// your own edits are saved ~0.7 s after the last tap. Submit takes ONE slip_id from the server (claim), so a second tap or a
// second device re-sends the same slip and the intake cannot make two bets of it. Sending itself is unchanged (POST /api/slips).
const LS_DRAFT = "fiq.draft.v1", LS_SETTLE = "fiq.draft.settle";
const D = { rev: 0, dirty: false, edit: 0, ready: false, pushing: false, adopting: false, timer: 0, info: null, env: null, state: "off" };
function draftPass() { try { return localStorage.getItem(LS_PASS) || ""; } catch { return ""; } }
const draftOn = () => !!draftPass() && !S.sample && !!S.config.intake_url;
function saveDraftMeta() { save(LS_DRAFT, { rev: D.rev, dirty: D.dirty }); }
function mapLegId(id, leg) {
  if (S.lines.has(id)) return id;
  if (!leg || !leg.key) return null;
  if (!mapLegId.idx || mapLegId.n !== S.lines.size) {
    mapLegId.idx = new Map([...S.lines.values()].map(l => [`${l.game_id}|${l.player}|${l.stat}`, l.line_id])); mapLegId.n = S.lines.size;
  }
  return mapLegId.idx.get(leg.key) || null;
}
async function draftCall(method, path, body) {
  const code = draftPass(); if (!code) throw new Error("nopass");
  const r = await fetch(`/api/slip-draft${path}`, { method, cache: "no-store", credentials: "same-origin",
    headers: { "X-Slip-Passcode": code, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(10000) });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && j.code === "passcode") { try { localStorage.removeItem(LS_PASS); } catch { /* private mode */ } }
  if (j && j.env) D.env = j.env;
  return { status: r.status, body: j };
}
function draftPayload() {
  return {
    base_rev: D.rev, season: S.slate.season, week: S.slate.week, by: "page",
    legs: [...S.slip].map(([id, l]) => ({ line_id: id, key: l.key || "", side: l.side, threshold: l.threshold, tier: l.tier })),
    mode: isCombo() ? "combo" : "singles", paper: !isLive(), stake_usd: +$("stake").value > 0 ? +$("stake").value : 10, note: $("note").value.trim(),
  };
}
const clock = iso => { const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }); };
function setQueueState(state) { D.state = state; renderQueueBar(); }
function renderQueueBar() {
  if (!$("queueState")) return;
  const info = D.info, preview = D.env && D.env.preview;
  const txt = { off: "Saved on this device only.", saving: "Saving…", offline: "Offline: kept here, will sync when it can.",
    bad: "Sync passcode was wrong. Saved on this device only.", ok: `Saved for all your devices${info && info.updated_at ? " · " + clock(info.updated_at) : ""}` }[D.state] || "";
  $("queueState").textContent = txt;
  $("queueState").className = "small " + (D.state === "offline" || D.state === "bad" ? "err" : "muted");
  $("queueSync").hidden = !(D.state === "off" || D.state === "bad");
  $("queuePreview").hidden = !preview;
  const bot = info && info.legs.length && info.updated_by && info.updated_by.startsWith("loader");
  $("queueLoaded").hidden = !bot; $("queueLoaded").textContent = bot ? `Pre-loaded for you${info.loaded_note ? ": " + info.loaded_note : ""}. Add or remove anything, then Send.` : "";
  const ls = info && info.last_submitted;
  $("lastSent").hidden = !ls;
  if (ls) $("lastSent").textContent = `Last sent ${clock(ls.at)}: ${ls.legs} leg${ls.legs === 1 ? "" : "s"}, ${ls.mode}, $${ls.stake_usd}${ls.paper ? " paper" : " LIVE"} (${ls.outcome}).`;
}
function adoptDraft(d, quiet) {
  D.adopting = true;
  try {
    S.slip.clear();
    const dropped = [], sameWeek = !d.week || (d.season === S.slate.season && d.week === S.slate.week);
    if (sameWeek) for (const l of d.legs) {
      const nid = mapLegId(l.line_id, l), line = nid && S.lines.get(nid);
      if (line) S.slip.set(nid, { side: l.side, threshold: l.threshold, tier: l.tier, key: `${line.game_id}|${line.player}|${line.stat}` });
      else dropped.push(l.key || l.line_id);
    }
    const mode = document.querySelector(`input[name=mode][value=${d.mode === "singles" ? "singles" : "combo"}]`); if (mode) mode.checked = true;
    const money = document.querySelector(`input[name=money][value=${d.paper === false ? "live" : "paper"}]`); if (money) money.checked = true;
    if (d.stake_usd > 0) { $("stake").value = d.stake_usd; $("stake").dispatchEvent(new Event("input")); }
    $("note").value = d.note || "";
    D.rev = d.rev; D.dirty = false; D.info = d; D.state = "ok";
    const why = enforceRules();
    save(LS_SLIP, [...S.slip]); saveDraftMeta();
    renderFilters(); renderBoard(); renderSlip(); renderQueueBar();
    const msgs = [...why, ...(dropped.length ? [`${dropped.length} saved leg(s) are not on this week's slate and were dropped`] : [])];
    if (msgs.length) { D.adopting = false; queueSync(); toast(msgs.join(" · "), true); }
    else if (!quiet) toast(`Queued slip updated: ${S.slip.size} leg${S.slip.size === 1 ? "" : "s"}`);
  } finally { D.adopting = false; }
}
function queueSync() {
  if (D.adopting || !S.slate) return;
  D.dirty = true; D.edit++; saveDraftMeta();
  if (!draftOn()) { if (D.state !== "off" && D.state !== "bad") setQueueState("off"); return; }
  clearTimeout(D.timer);
  D.timer = setTimeout(() => { if (D.ready) pushDraft(); }, 700);
}
// -> "ok" | "adopted" (the server copy won; the page now shows it) | "busy" | "fail"
async function pushDraft(force) {
  if (!draftOn() || (S.sending && !force)) return "fail";
  if (D.pushing) { D.again = true; return "busy"; }
  D.pushing = true; const v = D.edit;
  try {
    setQueueState("saving");
    const r = await draftCall("PUT", "", draftPayload());
    if (r.status === 200) { D.rev = r.body.draft.rev; D.info = r.body.draft; D.dirty = D.edit !== v; saveDraftMeta(); setQueueState("ok"); return "ok"; }
    if (r.status === 409 && r.body.draft) {
      adoptDraft(r.body.draft, true);
      toast(r.body.code === "submitting" ? "That slip is being sent from another device." : "The queued slip was changed elsewhere. Showing the latest.", true);
      return "adopted";
    }
    setQueueState(r.status === 401 ? "bad" : "offline"); return "fail";
  } catch { setQueueState(draftPass() ? "offline" : "off"); return "fail"; }
  finally { D.pushing = false; if (D.again) { D.again = false; if (D.dirty) queueSync(); } }
}
// Finish a claimed send: "done" (intake took it: legs clear, remembered as last sent) or "release" (intake refused: keep the legs).
// Written to local storage first, so a dropped connection is retried on the next sync instead of leaving the slip stuck.
async function trySettle() {
  const st = load(LS_SETTLE, null); if (!st) return true;
  try {
    const r = await draftCall("POST", `/${st.kind}`, { slip_id: st.slip_id, outcome: st.outcome });
    if (r.status === 200) { try { localStorage.removeItem(LS_SETTLE); } catch { /* private mode */ } if (r.body.draft) { D.rev = r.body.draft.rev; D.info = r.body.draft; D.dirty = false; saveDraftMeta(); renderQueueBar(); } return true; }
    if (r.status === 400 || r.status === 404) { try { localStorage.removeItem(LS_SETTLE); } catch { /* private mode */ } return true; }
  } catch { /* offline: try again on the next sync */ }
  return false;
}
async function draftClaim() {          // -> {claim} | {stale:true} | {off:true}
  if (!draftOn()) return { off: true };
  try {
    clearTimeout(D.timer);
    for (let i = 0; i < 30 && D.pushing; i++) await new Promise(res => setTimeout(res, 100));   // let an in-flight save land first
    if (D.dirty || !D.ready) {
      const p = await pushDraft(true);
      if (p === "adopted") return { stale: true };
      if (p !== "ok") return { off: true };
    }
    const r = await draftCall("POST", "/claim", { rev: D.rev });
    if (r.status === 200 && r.body.claim) { if (r.body.draft) { D.rev = r.body.draft.rev; D.info = r.body.draft; saveDraftMeta(); } return { claim: r.body.claim }; }
    if (r.status === 409 && r.body.draft) { adoptDraft(r.body.draft, true); return { stale: true }; }
  } catch { /* fall through: old send path, local retry guard still applies */ }
  return { off: true };
}
async function draftSettle(claim, kind, outcome) {
  if (!claim) return;
  save(LS_SETTLE, { slip_id: claim.slip_id, kind, outcome: outcome || "" });
  await trySettle();
}
async function pullDraft() {
  if (!draftOn() || S.sending || D.pushing || !S.slate) return;
  if (!(await trySettle())) return;
  let r;
  try { r = await draftCall("GET", ""); } catch { setQueueState(draftPass() ? "offline" : "off"); return; }
  if (r.status === 401) { setQueueState("bad"); return; }
  if (r.status !== 200) { setQueueState("offline"); return; }
  const d = r.body.draft;
  if (!d) { D.ready = true; if (S.slip.size || D.dirty) { await pushDraft(); } else setQueueState("ok"); return; }
  if (D.rev === d.rev) {
    D.ready = true; D.info = d;
    if (D.dirty) pushDraft(); else setQueueState("ok");
    return;
  }
  const lost = D.dirty && D.ready;
  adoptDraft(d, !D.ready);              // the server copy changed elsewhere (or this is the first sync): it wins
  D.ready = true;
  if (lost) toast("Your last edits were replaced by a newer queued slip.", true);
  else if (S.slip.size && !(d.updated_by || "").startsWith("page")) toast(`Queued slip loaded: ${S.slip.size} leg${S.slip.size === 1 ? "" : "s"}`);
}
function draftInit() {
  const m = load(LS_DRAFT, { rev: 0, dirty: false });
  D.rev = Number.isInteger(m.rev) ? m.rev : 0; D.dirty = !!m.dirty;
  D.state = draftOn() ? "saving" : "off";
  $("queueSync").addEventListener("click", () => {
    const c = (prompt("Slip passcode (asked once on this device):") || "").trim();
    if (!c) return;
    try { localStorage.setItem(LS_PASS, c); } catch { /* private mode */ }
    D.ready = false; setQueueState("saving"); pullDraft();
  });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) pullDraft(); });
  setInterval(pullDraft, 20000);
  renderQueueBar();
  if (draftOn()) pullDraft();
}

// ---------- My bets (James t179u): list from GET /api/slips using the stored Send passcode ----------
const BETS_POLL_MS = 45000;
function betBadge(slip) {
  const st = String(slip && slip.status || "received");
  if (st === "needs_review") return { cls: "st-review", label: "Needs review" };
  if (st === "rejected") return { cls: "st-rejected", label: "Rejected" };
  if (st === "dropped") return { cls: "st-dropped", label: "Dropped" };
  if (st === "partially_placed" || st === "paper_partial") return { cls: "st-partial", label: "Partially placed" };
  if (st === "placed" || st === "paper_filled") return { cls: "st-placed", label: "Placed" };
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
  if (st === "placed" || st === "paper_filled") return "Placed.";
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
  if (S.sample) { const b = $("banner"); b.hidden = false; b.textContent = "SAMPLE DATA: made-up players for layout only. Not model output; Send is disabled."; }
  for (const g of S.slate.games) {
    S.games.set(g.game_id, g);
    for (const b of g.bets || []) S.lines.set(b.line_id, { ...b, game_id: g.game_id, kind: "game" });
  }
  for (const l of S.slate.lines) if (S.games.has(l.game_id) && !isGameLine(l)) S.lines.set(l.line_id, l);
  ensureGameBets();
  $("weekLabel").textContent = `${S.slate.season} · Week ${S.slate.week}`;
  const gen = new Date(S.slate.generated_at);
  $("meta").textContent = `${S.lines.size} player lines · ${S.games.size} games · updated ${isNaN(gen) ? S.slate.generated_at : gen.toLocaleString()}`;
  loadBuildLabel(S.slate);
  document.querySelector(`input[name=money][value=${S.config.default_paper === false ? "live" : "paper"}]`).checked = true;

  // saved legs: same line_id, or (after the game froze / re-froze) the same game + player + stat on its new line
  for (const [id, leg] of load(LS_SLIP, [])) {
    const nid = mapLegId(id, leg);
    if (nid && leg.tier) S.slip.set(nid, leg);
  }
  S.history = load(LS_HIST, []);

  const startReasons = enforceRules();
  renderFilters(); renderBoard(); renderSlip(); renderHistory();
  if (startReasons.length) toast(startReasons.join(" · "), true);
  window.addEventListener("resize", syncChipOverflow);
  $("fSearch").addEventListener("input", renderBoard);
  $("fOpen").addEventListener("change", () => { renderFilters(); renderBoard(); });
  if ($("fBest")) $("fBest").addEventListener("change", renderBoard);
  if ($("fStrongNo")) $("fStrongNo").addEventListener("change", renderBoard);
  for (const r of document.querySelectorAll("input[name=mode]")) r.addEventListener("change", () => {
    const why = enforceRules(); save(LS_SLIP, [...S.slip]); queueSync(); renderBoard(); renderSlip(); if (why.length) toast(why.join(" · "), true); });
  for (const r of document.querySelectorAll("input[name=money]")) r.addEventListener("change", () => { renderSlip(); queueSync(); });
  const syncStakeChips = () => {
    const v = String($("stake").value || "");
    for (const b of document.querySelectorAll("[data-stake]")) b.classList.toggle("on", b.dataset.stake === v);
  };
  for (const b of document.querySelectorAll("[data-stake]")) b.addEventListener("click", () => { $("stake").value = b.dataset.stake; syncStakeChips(); queueSync(); });
  $("stake").addEventListener("input", () => { syncStakeChips(); queueSync(); });
  $("note").addEventListener("input", queueSync);
  syncStakeChips();
  $("clearSlip").addEventListener("click", () => { S.slip.clear(); afterSlipChange(); });
  $("submit").addEventListener("click", submit);
  $("slipToggle").addEventListener("click", () => { const s = $("slip"); const o = s.classList.toggle("open"); $("slipToggle").setAttribute("aria-expanded", String(o)); });
  draftInit();
  loadStatus(); setInterval(loadStatus, 60000);
  loadStrikes(); setInterval(loadStrikes, 60000);
  loadMarketFlags(); setInterval(loadMarketFlags, 60000);
  let lockSig = lockSignature();
  setInterval(() => { // re-check kickoff locks each minute; redraw only when a game has kicked off
    const s = lockSignature();
    if (s !== lockSig) { lockSig = s; const why = enforceRules(); save(LS_SLIP, [...S.slip]); queueSync(); renderFilters(); renderBoard(); renderSlip(); if (why.length) toast(why.join(" · "), true); }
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

async function loadStrikes() {
  // Execution-layer only. On sample preview or a fetch miss, the board keeps model floor/proj/ceil buttons.
  if (S.sample || !S.slate) return;
  if (S.marketsState === "idle") S.marketsState = "loading";
  try {
    const headers = {};
    try { const c = localStorage.getItem(LS_PASS); if (c) headers["X-Slip-Passcode"] = c; } catch { /* private mode */ }
    const r = await fetch("/api/kalshi-strikes", { cache: "no-store", credentials: "same-origin", headers });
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
    renderFilters(); renderBoard(); renderSlip();
    return { line_id: line.line_id, label: line.label };
  },
  removeInjected(id) {
    const l = S.lines.get(id);
    if (!l) return;
    const g = S.games.get(l.game_id);
    if (g) g.bets = (g.bets || []).filter(b => b.line_id !== id);
    S.lines.delete(id); S.slip.delete(id);
    renderFilters(); renderBoard(); renderSlip();
  },
  slipHas(id) { return S.slip.has(id); },
  tryToggle(id) {
    const l = S.lines.get(id);
    if (!l) return { added: false, toast: "" };
    toggleLeg(l, { side: l.side, t: l.threshold, tier: "game" });
    return { added: S.slip.has(id), toast: ($("toast") && !$("toast").hidden) ? $("toast").textContent : "" };
  },
};
boot();
