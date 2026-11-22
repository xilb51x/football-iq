// Football IQ dashboard. Static page: loads data/slate.json (our frozen projections, plus published numbers for games
// not frozen yet, + graded calibration),
// lets you pick Over / Under on player lines, and sends the slip to the trade bot's intake (config.json intake_url).
// Football metrics only: nothing here reads or shows prices. The trade bot does market matching on its side.
"use strict";

const STAT_LABEL = {
  "pass att": "Pass att", "completions": "Completions", "pass yds": "Pass yds", "pass TD": "Pass TDs", "INT": "INTs",
  "rush att": "Rush att", "rush yds": "Rush yds", "receptions": "Receptions", "rec yds": "Rec yds",
  "rush+rec yds": "Rush+rec yds", "anytime TD": "Anytime TD",
};
const STAT_ORDER = Object.keys(STAT_LABEL);
const YARD_STATS = new Set(["pass yds", "rush yds", "rec yds", "rush+rec yds"]);
const DEFAULT_CAL = { p_floor: 0.80, p_pred: 0.50, p_ceil: 0.15, n: 0, source: "default" };
const LS_SLIP = "fiq.slip.v1", LS_HIST = "fiq.history.v1";

const S = {
  config: { intake_url: "", default_paper: true, max_legs: 10, max_stake_usd: 250 },
  slate: null, sample: false,
  games: new Map(), lines: new Map(),
  thr: new Map(),        // line_id -> threshold currently shown
  slip: new Map(),       // line_id -> { side, threshold }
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
function legP(line, side, t) { const p = pAtLeast(line, t); return p == null ? null : side === "over" ? p : 1 - p; }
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
const isLocked = g => !S.sample && Date.now() >= kickoffMs(g);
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

// ---------- board ----------
function defaultThreshold(l) {
  if (l.stat === "anytime TD") return 1;
  const base = l.prediction ?? l.floor ?? 1;
  return Math.max(1, Math.round(base));
}

// Quick picks: one tap sets the number and adds the leg. Chances come from the curve above (our graded history).
//   Floor:   Over floor (built to hit most of the time)
//   Proj:    Over the projection, rounded
//   Ceiling: Under the ceiling, i.e. the ceiling or less = "Under ceiling + 1"
function quickOptions(l) {
  if (l.stat === "anytime TD") return l.td_prob == null ? [] : [{ key: "td", label: "TD yes", side: "over", t: 1 }];
  const o = [];
  if (l.floor != null) o.push({ key: "floor", label: "Floor", side: "over", t: Math.max(1, Math.ceil(l.floor)) });
  if (l.prediction != null) o.push({ key: "proj", label: "Proj", side: "over", t: Math.max(1, Math.round(l.prediction)) });
  if (l.ceiling != null) o.push({ key: "ceil", label: "Ceiling", side: "under", t: Math.max(1, Math.floor(l.ceiling) + 1) });
  for (const q of o) q.p = legP(l, q.side, q.t);
  return o;
}
function quickText(l, q) {
  if (l.stat === "anytime TD") return "Scores a TD";
  return q.side === "over" ? `Over ${q.t}+` : `Under ${q.t} (≤${q.t - 1})`;
}
function addQuick(l, q) {
  const cur = S.slip.get(l.line_id);
  if (cur && cur.side === q.side && cur.threshold === q.t) { S.slip.delete(l.line_id); afterSlipChange(l); return; }
  if (!cur && S.slip.size >= S.config.max_legs) { flash(`Max ${S.config.max_legs} legs per slip.`, true); return; }
  S.thr.set(l.line_id, q.t);
  S.slip.set(l.line_id, { side: q.side, threshold: q.t, key: `${l.game_id}|${l.player}|${l.stat}` });
  const row = document.querySelector(`.line[data-line="${CSS.escape(l.line_id)}"]`);
  if (row) { const inp = row.querySelector(".stepper input"); if (inp) inp.value = q.t; }
  afterSlipChange(l); renderBest();
}

// ---------- best legs (parlay builder) ----------
function bestLegs() {
  const min = +$("bMin").value / 100, kind = $("bKind").value, fg = $("fGame").value, fs = $("fStat").value;
  const out = [];
  for (const l of S.lines.values()) {
    const g = S.games.get(l.game_id);
    if (!g || isLocked(g) || (fg && l.game_id !== fg) || (fs && l.stat !== fs)) continue;
    let best = null;
    for (const q of quickOptions(l)) {
      if (kind !== "any" && q.key !== kind && !(kind === "floor" && q.key === "td")) continue;
      if (q.p != null && q.p >= min && (!best || q.p > best.p)) best = q;
    }
    if (best) out.push({ l, q: best });
  }
  return out.sort((a, b) => b.q.p - a.q.p).slice(0, +$("bCount").value);
}
function renderBest() {
  const list = $("bestList"); if (!list) return;
  list.replaceChildren();
  const rows = bestLegs();
  for (const { l, q } of rows) {
    const leg = S.slip.get(l.line_id), on = !!leg && leg.side === q.side && leg.threshold === q.t;
    list.append(el("li", {}, el("button", { type: "button", class: `qp ${q.side}`, "aria-pressed": String(on), onclick: () => addQuick(l, q) },
      el("span", { class: "who", text: `${l.player} (${l.team})` }),
      el("span", { class: "what", text: `${quickText(l, q)} ${STAT_LABEL[l.stat] || l.stat}` }),
      el("span", { class: "tag", text: q.label }),
      el("b", { class: "num", text: pct(q.p) }))));
  }
  if (!rows.length) list.append(el("li", { class: "muted small", text: "No open legs at this chance. Lower the minimum." }));
  $("bAddAll").disabled = !rows.length;
}
function addAllBest() {
  for (const { l, q } of bestLegs()) {
    if (S.slip.size >= S.config.max_legs && !S.slip.has(l.line_id)) break;
    S.thr.set(l.line_id, q.t);
    S.slip.set(l.line_id, { side: q.side, threshold: q.t, key: `${l.game_id}|${l.player}|${l.stat}` });
  }
  save(LS_SLIP, [...S.slip]); renderBoard(); renderSlip(); renderBest();
}

// ---------- how the chances are made ----------
function renderModelInfo() {
  const cal = (S.slate && S.slate.calibration) || {};
  const tb = $("calRows"); tb.replaceChildren();
  for (const st of STAT_ORDER) {
    if (st === "anytime TD" || !cal[st]) continue;
    const c = cal[st];
    tb.append(el("tr", {}, el("td", { text: STAT_LABEL[st] }),
      el("td", { class: "num", text: c.source === "graded" ? String(c.n) : "–" }),
      el("td", { class: "num", text: pct(c.p_floor) }), el("td", { class: "num", text: pct(c.p_pred) }),
      el("td", { class: "num", text: pct(1 - c.p_ceil) }),
      el("td", { class: "muted", text: c.source === "graded" ? "graded" : "default (too few graded)" })));
  }
}

function renderFilters() {
  const gSel = $("fGame"), sSel = $("fStat");
  for (const g of S.games.values()) gSel.append(el("option", { value: g.game_id, text: `${g.away} @ ${g.home}` }));
  const stats = [...new Set([...S.lines.values()].map(l => l.stat))].sort((a, b) => Object.keys(STAT_LABEL).indexOf(a) - Object.keys(STAT_LABEL).indexOf(b));
  for (const s of stats) sSel.append(el("option", { value: s, text: STAT_LABEL[s] || s }));
  for (const id of ["fGame", "fStat", "fSearch", "fOpen"]) $(id).addEventListener("input", () => { renderBoard(); renderBest(); });
  for (const id of ["bMin", "bKind", "bCount"]) $(id).addEventListener("input", renderBest);
  $("bMinOut").textContent = $("bMin").value + "%";
  $("bMin").addEventListener("input", () => { $("bMinOut").textContent = $("bMin").value + "%"; });
  $("bAddAll").addEventListener("click", addAllBest);
}

function renderBoard() {
  const board = $("board"); board.replaceChildren();
  const fg = $("fGame").value, fs = $("fStat").value, q = $("fSearch").value.trim().toLowerCase(), hideLocked = $("fOpen").checked;
  let shown = 0;
  for (const g of S.games.values()) {
    if (fg && g.game_id !== fg) continue;
    const locked = isLocked(g);
    if (locked && hideLocked) continue;
    const lines = [...S.lines.values()].filter(l => l.game_id === g.game_id && (!fs || l.stat === fs) &&
      (!q || l.player.toLowerCase().includes(q) || l.team.toLowerCase() === q));
    if (!lines.length) continue;
    const byPlayer = new Map();
    for (const l of lines) { const k = `${l.team}|${l.player}`; if (!byPlayer.has(k)) byPlayer.set(k, []); byPlayer.get(k).push(l); }
    const card = $("tplGame").content.firstElementChild.cloneNode(true);
    if (locked) card.classList.add("locked");
    card.querySelector("h3").textContent = `${g.away} @ ${g.home}`;
    const winTxt = g.winner ? ` · model: ${g.winner} by ${fmtNum(g.margin)}, total ${fmtNum(g.total_pts)}` : "";
    card.querySelector(".game-head span").textContent = (locked ? "Locked (kicked off)" : fmtKick(g)) + winTxt;
    if (g.frozen === false && !locked) card.querySelector(".game-head h3").append(el("span", { class: "badge",
      title: "Published numbers. The game is frozen 60-90 min before kickoff and the numbers can change then (inactives).",
      text: "not frozen yet" }));
    const box = card.querySelector(".players");
    for (const [k, ls] of byPlayer) {
      const [team, player] = k.split("|");
      const p = el("div", { class: "player" }, el("div", { class: "player-name" }, player, el("span", { class: "team", text: team })));
      ls.sort((a, b) => STAT_ORDER.indexOf(a.stat) - STAT_ORDER.indexOf(b.stat));
      for (const l of ls) p.append(renderLine(l, locked));
      box.append(p);
    }
    board.append(card); shown++;
  }
  if (!shown) board.append(el("div", { class: "empty", text: S.games.size ? "No lines match these filters." : "No slate loaded." }));
}

function renderLine(l, locked) {
  const t = S.thr.get(l.line_id) ?? defaultThreshold(l);
  S.thr.set(l.line_id, t);
  const row = el("div", { class: "line", "data-line": l.line_id });
  row.append(el("div", { class: "stat", text: STAT_LABEL[l.stat] || l.stat }));
  const range = el("div", { class: "range num" });
  if (l.stat === "anytime TD") range.append("TD chance ", el("b", { text: pct(l.td_prob) }));
  else range.append(`floor ${fmtNum(l.floor)} · `, el("b", { text: `proj ${fmtNum(l.prediction)}` }), ` · ceil ${fmtNum(l.ceiling)}`);
  if (l.lower_prob) range.append(el("span", { class: "flag", title: "Model marked this line lower probability", text: "▽" }));
  row.append(range);

  if (l.stat === "anytime TD") row.append(el("span", { class: "stepper" }, el("span", { class: "fixed", text: "1+ TD" })));
  else {
    const step = YARD_STATS.has(l.stat) ? 5 : 1;
    const inp = el("input", { type: "number", min: "1", step: "1", value: String(t), inputmode: "numeric", "aria-label": `${l.player} ${STAT_LABEL[l.stat]} number` });
    const set = v => { v = Math.max(1, Math.round(+v || 1)); inp.value = v; S.thr.set(l.line_id, v); updatePicks(row, l); syncLegThreshold(l, v); };
    inp.addEventListener("change", () => set(inp.value));
    row.append(el("span", { class: "stepper" },
      el("button", { type: "button", "aria-label": "lower", onclick: () => set((+inp.value || 1) - step), text: "−" }),
      inp,
      el("button", { type: "button", "aria-label": "higher", onclick: () => set((+inp.value || 0) + step), text: "+" })));
  }
  const picks = el("span", { class: "picks" });
  for (const side of ["over", "under"]) {
    picks.append(el("button", { type: "button", class: `pick ${side}`, "data-side": side, disabled: locked, "aria-pressed": "false",
      onclick: () => toggleLeg(l, side) }));
  }
  row.append(picks);
  const qs = quickOptions(l);
  if (qs.length && !locked) {
    const quick = el("div", { class: "quick" });
    for (const q of qs) quick.append(el("button", { type: "button", class: `qp ${q.side}`, "data-q": q.key,
      title: `${l.player}: ${quickText(l, q)} ${STAT_LABEL[l.stat] || l.stat}`, onclick: () => addQuick(l, q) },
      el("span", { class: "tag", text: q.label }), el("span", { text: quickText(l, q) }), el("b", { class: "num", text: pct(q.p) })));
    row.append(quick);
  }
  updatePicks(row, l);
  return row;
}

function updatePicks(row, l) {
  const t = S.thr.get(l.line_id), leg = S.slip.get(l.line_id);
  for (const b of row.querySelectorAll(".pick")) {
    const side = b.dataset.side;
    const label = l.stat === "anytime TD" ? (side === "over" ? "Yes" : "No") : side === "over" ? `Over ${t}+` : `Under ${t}`;
    b.replaceChildren(el("small", { text: label }), el("span", { class: "p", text: pct(legP(l, side, t)) }));
    b.setAttribute("aria-pressed", String(!!leg && leg.side === side));
    b.title = side === "over" ? `${l.player}: ${t} or more` : `${l.player}: fewer than ${t}`;
  }
  const qmap = new Map(quickOptions(l).map(q => [q.key, q]));
  for (const b of row.querySelectorAll(".quick .qp")) {
    const q = qmap.get(b.dataset.q);
    b.setAttribute("aria-pressed", String(!!leg && !!q && leg.side === q.side && leg.threshold === q.t));
  }
}

// ---------- slip ----------
function toggleLeg(l, side) {
  const cur = S.slip.get(l.line_id);
  if (cur && cur.side === side) S.slip.delete(l.line_id);
  else {
    if (!cur && S.slip.size >= S.config.max_legs) { flash(`Max ${S.config.max_legs} legs per slip.`, true); return; }
    S.slip.set(l.line_id, { side, threshold: S.thr.get(l.line_id), key: `${l.game_id}|${l.player}|${l.stat}` });
  }
  afterSlipChange(l);
}
function syncLegThreshold(l, v) { const leg = S.slip.get(l.line_id); if (leg) { leg.threshold = v; afterSlipChange(l); } }
function afterSlipChange(l) {
  save(LS_SLIP, [...S.slip]);
  if (l) { const row = document.querySelector(`.line[data-line="${CSS.escape(l.line_id)}"]`); if (row) updatePicks(row, l); }
  renderSlip(); renderBest();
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

function renderSlip() {
  const ol = $("legs"); ol.replaceChildren();
  for (const [id, leg] of S.slip) {
    const l = S.lines.get(id); if (!l) continue;
    const g = S.games.get(l.game_id);
    const what = l.stat === "anytime TD" ? (leg.side === "over" ? "Scores a TD" : "No TD")
      : `${leg.side === "over" ? "Over" : "Under"} ${leg.threshold}${leg.side === "over" ? "+" : ""} ${STAT_LABEL[l.stat]}`;
    ol.append(el("li", { class: "leg" },
      el("div", {}, el("div", { class: "who", text: `${l.player} (${l.team})` }),
        el("div", { class: `what ${leg.side}`, text: what }),
        el("div", { class: "muted small", text: g ? `${g.away} @ ${g.home}${isLocked(g) ? " · LOCKED" : g.frozen === false ? " · not frozen yet" : ""}` : "" })),
      el("span", { class: "num", text: pct(legP(l, leg.side, leg.threshold)) }),
      el("button", { class: "x", type: "button", "aria-label": `Remove ${l.player}`, text: "×", onclick: () => { S.slip.delete(id); afterSlipChange(l); } })));
  }
  const n = S.slip.size, st = slipStats();
  $("slipCount").textContent = n;
  $("emptySlip").hidden = n > 0;
  $("slipSummary").hidden = n === 0;
  const combo = document.querySelector("input[name=mode]:checked").value === "combo";
  $("slipP").textContent = n ? (combo ? pct(st.p) : "per leg") : "–";
  $("slipPHandle").textContent = n && combo ? pct(st.p) : "";
  $("corrWarn").hidden = !(combo && st.sameGame);
}

function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16)); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
  const h = [...b].map(x => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

function buildSlip() {
  const legs = [];
  for (const [id, leg] of S.slip) {
    const l = S.lines.get(id), g = S.games.get(l.game_id), c = calFor(l.stat);
    if (isLocked(g)) throw new Error(`${l.player}: ${g.away} @ ${g.home} has kicked off. Remove that leg.`);
    legs.push({
      line_id: l.line_id, game_id: l.game_id, kickoff_et: g.kickoff_et, team: l.team, player: l.player, stat: l.stat,
      side: leg.side, threshold: leg.threshold, model_p: +legP(l, leg.side, leg.threshold).toFixed(4),
      model: { model_version: g.model_version, floor: l.floor, prediction: l.prediction, ceiling: l.ceiling, td_prob: l.td_prob,
               p_floor: c.p_floor, p_pred: c.p_pred, p_ceil: c.p_ceil, calibration_n: c.n },
    });
  }
  const stake = +$("stake").value;
  if (!(stake > 0)) throw new Error("Enter a stake above 0.");
  if (stake > S.config.max_stake_usd) throw new Error(`Stake is above this page's limit ($${S.config.max_stake_usd}).`);
  const st = slipStats(), mode = document.querySelector("input[name=mode]:checked").value;
  const slip = {
    schema_version: 1, slip_id: uuid(), created_at: new Date().toISOString(), season: S.slate.season, week: S.slate.week,
    slate_generated_at: S.slate.generated_at, mode, paper: $("paper").checked, stake_usd: stake,
    model_p_combined: +st.p.toFixed(4), same_game_legs: st.sameGame, legs,
  };
  const note = $("note").value.trim(); if (note) slip.note = note;
  return slip;
}

function flash(msg, err) { const m = $("submitMsg"); m.textContent = msg; m.className = "small " + (err ? "err" : "ok"); }

async function submit() {
  let slip;
  try { slip = buildSlip(); } catch (e) { flash(e.message, true); return; }
  if (S.sample) { flash("Sample data: nothing was sent.", true); return; }
  if (!slip.paper && !confirm(`Send a LIVE slip: ${slip.legs.length} leg(s), $${slip.stake_usd}? The trade bot will place real orders if its own live switch is on.`)) return;
  const btn = $("submit"); btn.disabled = true;
  let status = "saved-file", detail = "";
  try {
    if (!S.config.intake_url) throw new Error("no intake");
    const r = await fetch(S.config.intake_url, { method: "POST", credentials: "same-origin",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(slip) });
    const body = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(body.error || `HTTP ${r.status}`), { rejected: true });
    status = body.status || "received"; detail = body.message || "";
    flash(`Sent. Trade bot status: ${status}${detail ? " — " + detail : ""}`);
  } catch (e) {
    if (e.rejected) { flash(`Trade bot refused the slip: ${e.message}`, true); btn.disabled = false; return; }
    download(slip);
    flash("Trade bot intake not reachable, so the slip was saved as a file instead. Nothing was placed.", true);
  }
  btn.disabled = false;
  S.history.unshift({ slip_id: slip.slip_id, at: slip.created_at, legs: slip.legs.length, paper: slip.paper, stake: slip.stake_usd, status });
  S.history = S.history.slice(0, 30); save(LS_HIST, S.history); renderHistory();
  if (status !== "saved-file") { S.slip.clear(); afterSlipChange(); renderBoard(); }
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
      el("span", { text: `${new Date(h.at).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} · ${h.legs} leg${h.legs > 1 ? "s" : ""} · $${h.stake}${h.paper ? " · paper" : ""}` }),
      el("button", { class: "link", type: "button", text: h.status, title: "Refresh status", onclick: () => refreshStatus(h) })));
  }
}

// ---------- boot ----------
async function getJSON(url) { const r = await fetch(url, { cache: "no-store", credentials: "same-origin" }); if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`); return r.json(); }

async function boot() {
  try { Object.assign(S.config, await getJSON("config.json")); } catch { /* defaults */ }
  try { S.slate = await getJSON("data/slate.json"); }
  catch {
    try { S.slate = await getJSON("sample/slate.sample.json"); S.sample = true; }
    catch (e) { $("weekLabel").textContent = "No slate found"; $("board").append(el("div", { class: "empty", text: "No data/slate.json yet. Run export_slate.py on the box." })); return; }
  }
  if (S.sample) { const b = $("banner"); b.hidden = false; b.textContent = "SAMPLE DATA: made-up players for layout only. Not model output; Send is disabled."; }
  for (const g of S.slate.games) S.games.set(g.game_id, g);
  for (const l of S.slate.lines) if (S.games.has(l.game_id)) S.lines.set(l.line_id, l);
  $("weekLabel").textContent = `${S.slate.season} · Week ${S.slate.week}`;
  const gen = new Date(S.slate.generated_at);
  $("meta").textContent = `${S.lines.size} player lines · ${S.games.size} games · updated ${isNaN(gen) ? S.slate.generated_at : gen.toLocaleString()}`;
  $("paper").checked = S.config.default_paper !== false;

  // saved legs: same line_id, or (after the game froze / re-froze) the same game + player + stat on its new line
  const byKey = new Map([...S.lines.values()].map(l => [`${l.game_id}|${l.player}|${l.stat}`, l.line_id]));
  for (const [id, leg] of load(LS_SLIP, [])) {
    const nid = S.lines.has(id) ? id : leg.key && byKey.get(leg.key);
    if (nid) { S.slip.set(nid, leg); S.thr.set(nid, leg.threshold); }
  }
  S.history = load(LS_HIST, []);

  renderFilters(); renderBoard(); renderSlip(); renderHistory(); renderBest(); renderModelInfo();
  for (const r of document.querySelectorAll("input[name=mode]")) r.addEventListener("change", renderSlip);
  $("clearSlip").addEventListener("click", () => { S.slip.clear(); afterSlipChange(); renderBoard(); });
  $("submit").addEventListener("click", submit);
  $("slipToggle").addEventListener("click", () => { const s = $("slip"); const o = s.classList.toggle("open"); $("slipToggle").setAttribute("aria-expanded", String(o)); });
  let lockSig = lockSignature();
  setInterval(() => { // re-check kickoff locks each minute; redraw only when a game has kicked off
    const s = lockSignature();
    if (s !== lockSig) { lockSig = s; renderBoard(); renderSlip(); renderBest(); }
  }, 60000);
}
function lockSignature() { return [...S.games.values()].map(g => isLocked(g) ? 1 : 0).join("");
}
boot();
