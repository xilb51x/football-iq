// GET /data/game-status.json?season=2026&week=11 - live / final flags for the board (display only, not gated:
// football status only). Reads ESPN's public scoreboard server-side and returns only state / final / short detail.
// The page hides a game only once it is final; if this fails it falls back to kickoff + 4.5 h.
import type { Config } from "@netlify/functions";
import { json } from "../lib/auth.mjs";
import { ESPN_SCOREBOARD, statusFromScoreboard } from "../lib/game_status.mjs";

export default async (req: Request) => {
  const u = new URL(req.url);
  const season = Number(u.searchParams.get("season")), week = Number(u.searchParams.get("week"));
  if (!Number.isInteger(season) || season < 2000 || season > 2100 || !Number.isInteger(week) || week < 1 || week > 23)
    return json({ error: "season and week must be integers" }, 400);
  try {
    const r = await fetch(`${ESPN_SCOREBOARD}?seasontype=2&week=${week}&dates=${season}`,
      { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) return json({ error: `scoreboard HTTP ${r.status}` }, 502);
    const games = statusFromScoreboard(await r.json(), season, week);
    return new Response(JSON.stringify({ source: "espn scoreboard", fetched_at: new Date().toISOString(), games }), {
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store", "Netlify-CDN-Cache-Control": "public, max-age=30", "Netlify-Vary": "query=season|week",
        "X-Robots-Tag": "noindex, nofollow" } });
  } catch (e) {
    return json({ error: "scoreboard unreachable" }, 502);
  }
};

export const config: Config = { path: "/data/game-status.json", method: "GET" };
