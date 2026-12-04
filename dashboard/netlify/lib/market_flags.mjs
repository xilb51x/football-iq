// Market-activity flags: DISPLAY ONLY. Read side of the Linemate warning labels (see docs/MARKET-FLAGS.md).
// The blob is written by the Notte function football-market-flags into its own Netlify Blobs store. Nothing here reads
// the slate, predictions, grading or any football table, and nothing in the projection / slate / export code may import
// this file (tests/test_market_flags_isolation.py and dashboard/tests/market_flags_test.mjs enforce that).
export const FLAGS_STORE = "market-flags";
export const FLAGS_KEY = "market_flags.json";
const LABELS = ["high_volume", "large_trade", "big_mover", "exchanges_disagree", "heavy_activity"];

// Add what the page needs to judge freshness without trusting its own clock: server time, age, stale. A game that has
// kicked off is frozen: its last pre-kickoff labels are shown as-is and never count as stale.
export function shapeForPage(blob, nowMs = Date.now()) {
  if (!blob || typeof blob !== "object" || blob.schema !== 1 || typeof blob.games !== "object" || blob.games === null) return null;
  const fetchedMs = Date.parse(blob.fetched_at || "");
  const age = Number.isFinite(fetchedMs) ? Math.max(0, Math.round((nowMs - fetchedMs) / 1000)) : null;
  const staleAfter = Number(blob.stale_after_s) > 0 ? Number(blob.stale_after_s) : 2700;
  const stale = age === null ? true : age > staleAfter;
  const games = {};
  for (const [id, g] of Object.entries(blob.games)) {
    if (!g || typeof g !== "object") continue;
    games[id] = { ...g, flags: Array.isArray(g.flags) ? g.flags.filter(f => f && LABELS.includes(f.label)) : [], stale: !g.frozen && stale };
  }
  return { ...blob, games, display_only: true, server_now: new Date(nowMs).toISOString(), age_s: age, stale };
}
