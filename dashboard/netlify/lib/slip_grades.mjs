// Slip grader (v1.0, Dec 27 2026). Plain code, no AI.
// James (Dec 27 2026): "Grade again this should be automatically running correct" and (Dec 26) "why didn't our model
// predict the things that did happen". Grades every dashboard slip of a week by bucket (High / Medium / Low / Game winners /
// Stack / Other): slips won, legs hit vs the model's expected legs, cost and P&L from the trade bot's settle, and for every
// lost leg what actually happened next to our published range (floor / prediction / ceiling) with the grader's cause tags.
// Inputs: Netlify Blobs "trade-slips" rows (slip_json + the bot's public result_json) and the public football-results
// grades_lines.csv / grades_games.csv (tools/football_grade.py). Pure functions; I/O lives in functions/slip_grades*.mts.
// Leg result: the bot's own leg "won" (bot 2.7.2+, Kalshi settlement) first, else our actual vs the leg's threshold.

import { normName } from "./full_dist.mjs";

export const SLIP_GRADES_VERSION = "1.1";   // 1.1 (Dec 31 2026): leg hit rate by prop type and by cushion band, thin-cushion tag on misses
// v1.1 cushion = how far the Kalshi strike sat from our projection, as a share of our floor-to-ceiling range (same formula as
// autoslip.js v2.5). Bands let the weekly job show, with no AI, whether legs right on top of our projection keep missing.
export const CUSHION_BANDS = [["under 0", -Infinity, 0], ["0-0.10", 0, 0.10], ["0.10-0.20", 0.10, 0.20], ["0.20-0.35", 0.20, 0.35], ["0.35+", 0.35, Infinity]];
export function legCushion(leg, thr) {
  const m = leg && leg.model || {}, fl = num(m.floor), pr = num(m.prediction), ce = num(m.ceiling), t = num(thr ?? leg.threshold);
  if (fl === null || pr === null || ce === null || t === null || !(ce > fl)) return null;
  return (leg.side === "under" ? t - 0.5 - pr : pr - t) / (ce - fl);
}
const cushionBand = c => c === null ? "no range" : (CUSHION_BANDS.find(([, lo, hi]) => c >= lo && c < hi) || ["?"])[0];
// Same chance bands as web/autoslip.js AUTO_TIERS (High 78%+, Medium 55-78%, Low 30-55%).
export const TIERS = [["High", 0.78, 1.01], ["Medium", 0.55, 0.78], ["Low", 0.30, 0.55]];
export const BUCKET_ORDER = ["High", "Medium", "Low", "Game winners", "Stack", "Other"];
const NOTE_BUCKET = { high: "High", medium: "Medium", low: "Low", winners: "Game winners", stack: "Stack" };
const LIVE_DONE = new Set(["settled"]);
const LIVE_OPEN = new Set(["placed", "partially_placed", "filled", "executed", "matching"]);
const PAPER = new Set(["paper_filled", "paper_partial"]);

const asObj = v => { if (v && typeof v === "object") return v; try { return JSON.parse(v); } catch { return null; } };
const num = v => { const x = typeof v === "string" ? Number(v) : v; return typeof x === "number" && Number.isFinite(x) ? x : null; };
const r2 = x => Math.round(x * 100) / 100;

// ---- CSV (quotes allowed) -> array of objects
export function parseCsv(text) {
  const rows = []; let row = [], f = "", q = false;
  const s = String(text || "");
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (q) { if (c === '"') { if (s[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; continue; }
    if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else if (c !== "\r") f += c;
  }
  if (f !== "" || row.length) { row.push(f); rows.push(row); }
  if (!rows.length) return [];
  const h = rows[0];
  return rows.slice(1).filter(r => r.length > 1).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] ?? ""])));
}

const lkey = (g, team, player, stat) => `${g}|${team}|${normName(player)}|${stat}`;
// grades_lines.csv rows -> Map(key -> row); also a team-less key for legs whose team is missing.
export function actualsIndex(lines) {
  const m = new Map();
  for (const l of lines || []) {
    if (l.actual === "" || l.actual == null) continue;
    m.set(lkey(l.game_id, l.team, l.player, l.stat), l);
    m.set(lkey(l.game_id, "", l.player, l.stat), l);
  }
  return m;
}
export function gamesIndex(games) { return new Map((games || []).map(g => [g.game_id, g])); }

export function bucketOf(slip) {
  const note = String(slip.note || "").trim().toLowerCase();
  const m = /^quick:(high|medium|low|winners|stack)\b/.exec(note);
  if (m) return NOTE_BUCKET[m[1]];
  const legs = slip.legs || [];
  if (legs.length && legs.every(l => l.stat === "game winner")) return "Game winners";
  const ps = legs.map(l => num(l.model_p)).filter(p => p !== null);
  if (!ps.length || ps.length !== legs.length) return "Other";
  for (const [name, lo, hi] of TIERS) if (ps.every(p => p >= lo && p < hi)) return name;
  return "Other";
}

// One leg: {won: true|false|null, source, actual, why}
export function gradeLeg(leg, res, acts, games) {
  const thr = num(res && res.matched_threshold) ?? num(leg.threshold);
  const g = acts.get(lkey(leg.game_id, leg.team, leg.player, leg.stat)) || acts.get(lkey(leg.game_id, "", leg.player, leg.stat)) || null;
  let won = res && typeof res.won === "boolean" ? res.won : null, source = won === null ? null : "kalshi";
  let actual = g ? num(g.actual) : null;
  if (leg.stat === "game winner") {
    const gm = games.get(leg.game_id);
    if (gm && gm.actual_winner) { actual = null; if (won === null) { won = (gm.actual_winner === leg.team) === (leg.side !== "under"); source = "actual"; } }
  } else if (won === null && actual !== null && thr !== null) {
    won = leg.side === "under" ? actual < thr : actual >= thr; source = "actual";
  }
  return { won, source, actual, thr, line: g };
}

const sideWord = (leg, thr) => leg.stat === "game winner" ? `${leg.team} to win`
  : leg.stat === "anytime TD" ? (leg.side === "under" ? (thr > 1 ? `under ${thr} TDs` : "no TD") : (thr > 1 ? `${thr}+ TDs` : "a TD"))
  : leg.side === "under" ? `under ${thr} ${leg.stat}` : `${thr}+ ${leg.stat}`;

// Why the model missed this leg, in plain words, from the published range and the grader's tags.
export function whyMissed(leg, gl) {
  const t = gl.thr ?? leg.threshold, l = gl.line, who = `${leg.player || leg.team} ${sideWord(leg, t)}`;
  const chance = `${Math.round((num(leg.model_p) || 0) * 100)}%`;
  const c = legCushion(leg, t), thin = c !== null && c < 0.10 ? ". Strike sat right on our projection (thin cushion)" : "";   // v1.1
  if (!l) return `${who} (${chance}): lost; no graded line for this player yet${thin}.`;
  const a = num(l.actual), fl = num(l.floor), pr = num(l.prediction), ce = num(l.ceiling);
  let where = "";
  if (a !== null && pr !== null) {
    if (ce !== null && a > ce) where = `above our whole range ${fl}-${ce}`;
    else if (fl !== null && a < fl) where = `below our whole range ${fl}-${ce}`;
    else where = `inside our range ${fl ?? "?"}-${ce ?? "?"} (projection ${pr})`;
  }
  const tags = [l.tags, l.cause_summary].filter(Boolean).join("; ");
  return `${who} (${chance}): got ${a ?? "?"}${where ? `, ${where}` : ""}${tags ? `. Cause: ${tags}` : ""}${thin}.`;
}

const legSig = l => `${l.line_id}|${l.side}|${l.threshold}`;
const emptyB = () => ({ slips: 0, won: 0, lost: 0, open: 0, legs: 0, legs_hit: 0, legs_graded: 0, legs_expected: 0, cost: 0, pnl: 0 });

// rows: trade-slips Blobs rows. Returns the week report (JSON for the page and the blob).
export function gradeSlips(rows, { season, week, lines = [], games = [], now = new Date().toISOString() } = {}) {
  const acts = actualsIndex(lines), gidx = gamesIndex(games);
  const slips = [];
  for (const row of rows || []) {
    const sj = asObj(row.slip_json) || {}, rj = asObj(row.result_json) || {};
    if (sj.week !== week || (season && sj.season !== season)) continue;
    slips.push({ row, sj, rj, t: Date.parse(row.created_at || sj.created_at) || 0 });
  }
  slips.sort((a, b) => a.t - b.t);
  const cush = new Map(), buckets = {}, paper = emptyB(), refused = { n: 0 }, repeats = { slips: 0, won: 0, pnl: 0 }, lost = [], groups = new Map(), seen = new Map();
  const out = { version: SLIP_GRADES_VERSION, generated_at: now, season, week, buckets, paper, refused, repeats, lost_legs: [], patterns: [], games: {} };
  for (const { row, sj, rj } of slips) {
    const st = String(row.status || ""), isPaper = row.paper === true || row.paper === 1 || PAPER.has(st);
    if (st === "rejected" || st === "needs_review" || st === "received") { if (st === "rejected") refused.n++; continue; }
    if (!isPaper && !LIVE_DONE.has(st) && !LIVE_OPEN.has(st)) continue;
    const b = bucketOf(sj), acc = isPaper ? paper : (buckets[b] ||= emptyB());
    const resLegs = new Map(((rj.legs) || []).map(x => [x.line_id, x]));
    const legs = (sj.legs || []).map(l => ({ l, g: gradeLeg(l, resLegs.get(l.line_id), acts, gidx) }));
    const sig = legs.map(x => legSig(x.l)).sort().join("~"), repeatOf = seen.get(sig) || null;
    if (!repeatOf) seen.set(sig, sj.slip_id || row.slip_id);
    const pnl = num(rj.pnl_usd), cost = num(rj.paper_cost_usd) ?? num(row.stake_usd) ?? 0;
    const anyLost = legs.some(x => x.g.won === false), allWon = legs.length && legs.every(x => x.g.won === true);
    const result = pnl !== null && st === "settled" ? (pnl > 0 ? "won" : "lost") : anyLost ? "lost" : allWon ? "won" : "open";
    acc.slips++; acc[result]++; acc.cost += cost;
    if (pnl !== null && st === "settled") acc.pnl += pnl;
    for (const { l, g } of legs) {
      acc.legs++; acc.legs_expected += num(l.model_p) || 0;
      if (g.won !== null) { acc.legs_graded++; if (g.won) acc.legs_hit++; }
      if (isPaper) continue;
      const gk = `${l.stat}|${l.side}`, gr = groups.get(gk) || { stat: l.stat, side: l.side, n: 0, hit: 0, exp: 0 };
      if (g.won !== null && !repeatOf) { gr.n++; gr.hit += g.won ? 1 : 0; gr.exp += num(l.model_p) || 0; groups.set(gk, gr); }
      if (g.won !== null && !repeatOf) { const cb = cushionBand(legCushion(l, g.thr)), e = cush.get(cb) || { band: cb, n: 0, hit: 0, exp: 0 };   // v1.1
        e.n++; e.hit += g.won ? 1 : 0; e.exp += num(l.model_p) || 0; cush.set(cb, e); }
      if (g.won === false && !repeatOf) lost.push({ bucket: b, game_id: l.game_id, player: l.player, stat: l.stat, side: l.side,
        threshold: g.thr, model_p: num(l.model_p), actual: g.actual, why: whyMissed(l, g) });
    }
    if (!isPaper) {
      const gids = new Set(legs.map(x => x.l.game_id)), gk = gids.size === 1 ? [...gids][0] : "multi-game";
      const gm = out.games[gk] ||= { slips: 0, won: 0, pnl: 0 };
      gm.slips++; gm.won += result === "won" ? 1 : 0; gm.pnl += pnl || 0;
      if (repeatOf) { repeats.slips++; repeats.won += result === "won" ? 1 : 0; repeats.pnl += pnl || 0; }
    }
  }
  for (const acc of [...Object.values(buckets), paper]) { acc.cost = r2(acc.cost); acc.pnl = r2(acc.pnl); acc.legs_expected = Math.round(acc.legs_expected * 10) / 10; }
  repeats.pnl = r2(repeats.pnl);
  for (const g of Object.values(out.games)) g.pnl = r2(g.pnl);
  out.totals = Object.values(buckets).reduce((t, a) => { for (const k of Object.keys(t)) t[k] += a[k]; return t; }, emptyB());
  out.totals.pnl = r2(out.totals.pnl); out.totals.cost = r2(out.totals.cost); out.totals.legs_expected = Math.round(out.totals.legs_expected * 10) / 10;
  // A leg kind that keeps missing: at least 4 graded legs and at least 2 fewer hits than the model expected.
  out.patterns = [...groups.values()].filter(g => g.n >= 4 && g.exp - g.hit >= 2)
    .sort((a, b) => (b.exp - b.hit) - (a.exp - a.hit))
    .map(g => ({ stat: g.stat, side: g.side, n: g.n, hit: g.hit, expected: Math.round(g.exp * 10) / 10 }));
  const rnd = g => ({ ...g, exp: undefined, expected: Math.round(g.exp * 10) / 10 });   // v1.1
  out.props = [...groups.values()].sort((a, b) => b.n - a.n).map(g => { const { exp, ...r } = rnd(g); return r; });
  const order = [...CUSHION_BANDS.map(b => b[0]), "no range"];
  out.cushion = [...cush.values()].sort((a, b) => order.indexOf(a.band) - order.indexOf(b.band)).map(g => { const { exp, ...r } = rnd(g); return r; });
  out.lost_legs = lost.sort((a, b) => (b.model_p || 0) - (a.model_p || 0)).slice(0, 40);
  out.lost_legs_total = lost.length;
  return out;
}

// Short lines for the page panel.
export function slipGradeLines(rep) {
  if (!rep || !rep.totals || !rep.totals.slips) return [];
  const money = x => `${x < 0 ? "-" : "+"}$${Math.abs(x).toFixed(2)}`, out = [];
  out.push(`Week ${rep.week} slips: ${rep.totals.won} of ${rep.totals.slips} won, ${money(rep.totals.pnl)} on $${rep.totals.cost.toFixed(2)}`);
  for (const k of BUCKET_ORDER) {
    const b = rep.buckets[k]; if (!b || !b.slips) continue;
    out.push(`${k}: ${b.won} of ${b.slips} won${b.open ? ` (${b.open} open)` : ""}, ${money(b.pnl)}; legs ${b.legs_hit} of ${b.legs_graded} hit (model expected ${b.legs_expected} of ${b.legs})`);
  }
  if (rep.repeats && rep.repeats.slips) out.push(`Sent twice: ${rep.repeats.slips} slips repeated an earlier slip's legs (${money(rep.repeats.pnl)})`);
  for (const p of rep.patterns || []) out.push(`Keeps missing: ${p.side === "under" ? "No/under" : "Yes/over"} ${p.stat} hit ${p.hit} of ${p.n} (model expected ${p.expected})`);
  const thin = (rep.cushion || []).filter(c => c.band === "under 0" || c.band === "0-0.10").reduce((a, c) => ({ n: a.n + c.n, hit: a.hit + c.hit }), { n: 0, hit: 0 });
  const room = (rep.cushion || []).filter(c => ["0.20-0.35", "0.35+"].includes(c.band)).reduce((a, c) => ({ n: a.n + c.n, hit: a.hit + c.hit }), { n: 0, hit: 0 });
  if (thin.n && room.n) out.push(`Cushion: legs on top of our projection hit ${thin.hit} of ${thin.n}; legs with room hit ${room.hit} of ${room.n}`);   // v1.1
  for (const l of (rep.lost_legs || []).slice(0, 8)) out.push(`Missed: ${l.why}`);
  return out;
}
