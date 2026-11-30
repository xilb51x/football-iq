// Betting / execution layer ONLY. Listed Kalshi strikes for the slip picker.
// Hard rule: nothing here may feed projections, model files, the slate, grading or backtests. The output is strike
// availability (which "N+" lines exist per player + stat) and is used only to choose which Over/Under buttons to show.
// No prices are returned to the page.
export const KALSHI_BASE = "https://api.elections.kalshi.com/trade-api/v2";
export const STAT_SERIES = {
  "pass att": "KXNFLPASSATT", "completions": "KXNFLPASSCOMP", "pass yds": "KXNFLPASSYDS", "pass TD": "KXNFLPASSTDS",
  "INT": "KXNFLPASSINT", "rush att": "KXNFLRSHATT", "rush yds": "KXNFLRSHYDS", "receptions": "KXNFLREC",
  "rec yds": "KXNFLRECYDS", "rush+rec yds": "KXNFLRRYDS",
};
const TEAM_ALIAS = { WAS: ["WAS", "WSH"], JAX: ["JAX", "JAC"], LA: ["LAR", "LA"], LAR: ["LAR", "LA"], ARI: ["ARI", "AZ"],
  LV: ["LV", "LVR"], NE: ["NE", "NWE"], NO: ["NO", "NOR"], SF: ["SF", "SFO"], TB: ["TB", "TAM"], KC: ["KC", "KAN"], GB: ["GB", "GNB"] };
const aliases = t => TEAM_ALIAS[t] || [t];
const MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];

export function normName(s) {
  let x = String(s || "").toLowerCase().trim().replace(/[.'`’]/g, "");
  x = x.replace(/\b(jr|sr|ii|iii|iv|v)\b/g, "");
  return x.replace(/[^a-z ]/g, " ").split(/\s+/).filter(Boolean).join(" ");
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

// markets (Kalshi /markets rows for one series) -> Map(normName -> sorted thresholds)
export function strikesFromMarkets(markets, tails) {
  const by = new Map();
  for (const m of markets || []) {
    const ev = String(m.event_ticker || "");
    const tail = ev.includes("-") ? ev.split("-").slice(1).join("-") : ev;
    if (!tails.has(tail)) continue;
    if (m.strike_type !== "greater" || m.floor_strike == null) continue;
    const t = Number(m.floor_strike) + 0.5;
    if (!Number.isFinite(t)) continue;
    const who = normName(String(m.yes_sub_title || "").split(":")[0]);
    if (!who) continue;
    if (!by.has(who)) by.set(who, new Set());
    by.get(who).add(t);
  }
  const out = new Map();
  for (const [k, s] of by) out.set(k, [...s].sort((a, b) => a - b));
  return out;
}

export async function fetchSeries(series, fetchImpl = fetch) {
  const out = []; let cursor = "";
  for (let i = 0; i < 10; i++) {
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
  for (const [stat, series] of Object.entries(STAT_SERIES)) {
    const mk = await fetchSeries(series, fetchImpl);
    for (const g of games) {
      const m = strikesFromMarkets(mk, tails.get(g.game_id));
      out[g.game_id] ??= {};
      out[g.game_id][stat] = Object.fromEntries(m);
    }
  }
  return { games: out, stats_checked: Object.keys(STAT_SERIES) };
}
