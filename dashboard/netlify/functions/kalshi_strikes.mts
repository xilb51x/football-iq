// GET /api/kalshi-strikes - BETTING LAYER ONLY. Listed Kalshi "N+" strikes per player + stat for upcoming slate games, so
// the slip picker shows only bettable buttons. Never written to the slate, model files, grading or backtests; no prices.
// Gated like the slip list (X-Slip-Passcode): it is execution data, not football numbers.
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { SLATE_KEY } from "../lib/slips.mjs";
import { gamesForStrikes, strikesForGames } from "../lib/kalshi_strikes.mjs";

const CACHE_KEY = "kalshi-strikes.json";
const MAX_AGE_MS = 90e3;

export default async (req: Request, context: Context) => {
  const denied = gate(context, req, { list: true });
  if (denied) return denied;
  const football = getStore({ name: "football", consistency: "strong" });
  const raw = await football.get(SLATE_KEY);
  if (raw === null) return json({ error: "no slate loaded yet" }, 404);
  let slate: any;
  try { slate = JSON.parse(raw); } catch { return json({ error: "slate unreadable" }, 503); }
  const now = Date.now();
  // kickoff_et is Eastern wall-clock with no offset (same rule as the page). Date.parse would
  // treat Thursday 20:15 as UTC and drop the game before it kicks off.
  const games = gamesForStrikes(slate.games || [], now);
  // Betting-side cache store, separate from "football" so it can never be mistaken for model data.
  const cache = getStore({ name: "betting-picker", consistency: "strong" });
  const sig = "v2:" + games.map((g: any) => g.game_id).join(",");
  try {
    const c: any = await cache.get(CACHE_KEY, { type: "json" });
    if (c && c.sig === sig && now - c.at < MAX_AGE_MS) return json({ ...c.data, fetched_at: new Date(c.at).toISOString(), cached: true });
  } catch { /* refetch */ }
  try {
    const data = await strikesForGames(games);
    await cache.setJSON(CACHE_KEY, { sig, at: now, data });
    return json({ ...data, fetched_at: new Date(now).toISOString(), cached: false });
  } catch (e: any) {
    return json({ error: "kalshi unreachable", detail: String(e?.message || e).slice(0, 120) }, 502);
  }
};

export const config: Config = { path: "/api/kalshi-strikes", method: "GET" };
