// Betting / execution layer ONLY. Listed Kalshi strikes for the slip picker.
// Hard rule: nothing here may feed projections, model files, the slate, grading or backtests. The output is strike
// availability (which "N+" lines exist per player + stat) and is used only to choose which Over/Under buttons to show.
// No prices are returned to the page.
import { kickoffMs } from "./slips.mjs";

export const KALSHI_BASE = "https://api.elections.kalshi.com/trade-api/v2";
// Live series tickers (the short forms KXNFLPASSTD and KXNFLINT have no open markets).
export const STAT_SERIES = {
  "pass att": "KXNFLPASSATT", "completions": "KXNFLPASSCOMP", "pass yds": "KXNFLPASSYDS", "pass TD": "KXNFLPASSTDS",
  "INT": "KXNFLPASSINT", "rush att": "KXNFLRSHATT", "rush yds": "KXNFLRSHYDS", "receptions": "KXNFLREC",
  "rec yds": "KXNFLRECYDS", "rush+rec yds": "KXNFLRRYDS", "anytime TD": "KXNFLTD",
};
// nflverse abbr -> event-ticker codes. First code is the one on current tails; extras are codes that also show up.
// Rams are both LAR (26DEC03KCLAR) and LA (TBLA / LASEA). Jacksonville is JAC (JACCHI). Chargers stay LAC.
const CODES = {
  ARI: ["ARI", "AZ"], ATL: ["ATL"], BAL: ["BAL"], BUF: ["BUF"], CAR: ["CAR"], CHI: ["CHI"], CIN: ["CIN"], CLE: ["CLE"],
  DAL: ["DAL"], DEN: ["DEN"], DET: ["DET"], GB: ["GB", "GNB"], HOU: ["HOU"], IND: ["IND"], JAX: ["JAC", "JAX"],
  KC: ["KC", "KAN"], LA: ["LAR", "LA"], LAC: ["LAC"], LV: ["LV", "LVR"], MIA: ["MIA"], MIN: ["MIN"], NE: ["NE", "NWE"],
  NO: ["NO", "NOR"], NYG: ["NYG"], NYJ: ["NYJ"], PHI: ["PHI"], PIT: ["PIT"], SEA: ["SEA"], SF: ["SF", "SFO"],
  TB: ["TB", "TAM"], TEN: ["TEN"], WAS: ["WAS", "WSH"],
};
CODES.JAC = CODES.JAX;
CODES.LAR = CODES.LA;
CODES.WSH = CODES.WAS;
export const TEAM_CODES = CODES;
const aliases = t => TEAM_CODES[t] || [t];
const MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
// Same window the page uses when a game has no final flag: keep strikes until kickoff + 4.5h.
export const STRIKE_WINDOW_MS = 4.5 * 3600e3;
const MAX_PAGES = 25;

export function normName(s) {
  let x = String(s || "").toLowerCase().trim().replace(/[.'`’]/g, "");
  x = x.replace(/\b(jr|sr|ii|iii|iv|v)\b/g, "");
  return x.replace(/[^a-z ]/g, " ").split(/\s+/).filter(Boolean).join(" ");
}

// Slate kickoff_et is Eastern wall-clock (no offset), same as slips.mjs kickoffMs. Keep a game while the page
// still shows it. Date.parse without the offset treats 20:15 ET as 20:15 UTC and drops TNF before kickoff.
export function gamesForStrikes(games, now = Date.now()) {
  const out = [];
  for (const g of games || []) {
    if (!g || !g.game_id) continue;
    const t = kickoffMs(g.kickoff_et);
    if (!Number.isFinite(t) || !(now < t + STRIKE_WINDOW_MS)) continue;
    out.push({ game_id: g.game_id, kickoff_et: g.kickoff_et });
  }
  return out;
}

// Event tails like 26NOV30CARTB for kickoff day -1/0/+1 (Kalshi dates in ET).
export function eventTails(gameId, kickoffEt) {
  const p = String(gameId || "").split("_");
  if (p.length < 4) return new Set();
  const d0 = new Date(String(kickoffEt || "").slice(0, 10) + "T12:00:00Z");
  if (isNaN(d0)) return new Set();
  const out = new Set();
  for (const k of [-1, 0, 1]) {
    const d = new Date(d0.getTime() + k * 864e5);
    const tag = String(d.getUTCFullYear()).slice(2) + MON[d.getUTCMonth()] + String(d.getUTCDate()).padStart(2, "0");
    for (const a of aliases(p[2])) for (const h of aliases(p[3])) out.add(tag + a + h);
  }
  return out;
}

// "Patrick Mahomes: 1+" -> 1. The labeled N+ wins over floor_strike so a 1+ row is not shown as 1.5.
// floor_strike is x.5 on the live feed (0.5 -> 1+); floor+0.5 is only the fallback when the label has no N+.
export function thresholdOf(m) {
  const label = String((m && (m.yes_sub_title || m.title)) || "");
  const plus = label.match(/(\d+)\s*\+/);
  if (plus) {
    const n = Number(plus[1]);
    if (Number.isFinite(n) && n >= 1) return n;
  }
  if (m && m.strike_type === "greater" && m.floor_strike != null) {
    const t = Number(m.floor_strike) + 0.5;
    if (Number.isFinite(t)) return t;
  }
  return null;
}

function playerLabel(m) {
  const raw = String((m && m.yes_sub_title) || "").trim();
  if (!raw) return "";
  const head = raw.includes(":") ? raw.split(":")[0] : raw.replace(/\d+\s*\+.*$/, "");
  return normName(head);
}

// markets (Kalshi /markets rows for one series) -> Map(normName -> sorted thresholds)
export function strikesFromMarkets(markets, tails) {
  const by = new Map();
  for (const m of markets || []) {
    const ev = String(m.event_ticker || "");
    const tail = ev.includes("-") ? ev.split("-").slice(1).join("-") : ev;
    if (!tails.has(tail)) continue;
    const t = thresholdOf(m);
    if (t == null) continue;
    const who = playerLabel(m);
    if (!who) continue;
    if (!by.has(who)) by.set(who, new Set());
    by.get(who).add(t);
  }
  const out = new Map();
  for (const [k, s] of by) out.set(k, [...s].sort((a, b) => a - b));
  return out;
}

export async function fetchSeries(series, fetchImpl = fetch) {
  const out = [];
  const seen = new Set();
  let cursor = "";
  for (let i = 0; i < MAX_PAGES; i++) {
    if (cursor) {
      if (seen.has(cursor)) break;
      seen.add(cursor);
    }
    const u = new URL(KALSHI_BASE + "/markets");
    u.searchParams.set("series_ticker", series); u.searchParams.set("status", "open"); u.searchParams.set("limit", "1000");
    if (cursor) u.searchParams.set("cursor", cursor);
    const r = await fetchImpl(u, { headers: { "User-Agent": "football-iq-picker/1.0" }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(`kalshi ${series} HTTP ${r.status}`);
    const j = await r.json();
    out.push(...(j.markets || []));
    cursor = j.cursor || "";
    if (!cursor) break;
  }
  return out;
}

// -> { games: { [game_id]: { [stat]: { [normName]: [thresholds] } } }, stats_checked: [...] }
export async function strikesForGames(games, fetchImpl = fetch) {
  const out = {};
  const tails = new Map(games.map(g => [g.game_id, eventTails(g.game_id, g.kickoff_et)]));
  // FIB-8 nit 5: fetch the stat series in parallel (was one serial call chain per series on a cache miss).
  const fetched = await Promise.all(Object.entries(STAT_SERIES).map(async ([stat, series]) => [stat, await fetchSeries(series, fetchImpl)]));
  for (const [stat, mk] of fetched) {
    for (const g of games) {
      const m = strikesFromMarkets(mk, tails.get(g.game_id));
      out[g.game_id] ??= {};
      out[g.game_id][stat] = Object.fromEntries(m);
    }
  }
  return { games: out, stats_checked: Object.keys(STAT_SERIES) };
}
