// GET /api/market-flags - MARKET ACTIVITY WARNING LABELS ONLY (Linemate prediction-market lists: Kalshi, Polymarket, Novig).
// Display only: never written to the slate, model files, grading or backtests, and never read by them. Written by the
// Notte function football-market-flags into its own Blobs store "market-flags" (not the "football" store).
// Not gated: public market numbers, no prices to trade on and no football projections (same as /data/slate.json).
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { json } from "../lib/auth.mjs";
import { FLAGS_STORE, FLAGS_KEY, shapeForPage } from "../lib/market_flags.mjs";

export default async (_req: Request, _context: Context) => {
  const store = getStore({ name: FLAGS_STORE, consistency: "strong" });
  let raw: string | null;
  try { raw = await store.get(FLAGS_KEY); } catch { return json({ error: "market flags store unreachable" }, 502); }
  if (raw === null) return json({ error: "no market flags yet" }, 404);
  let blob: any;
  try { blob = JSON.parse(raw); } catch { return json({ error: "market flags unreadable" }, 503); }
  const shaped = shapeForPage(blob);
  if (!shaped) return json({ error: "market flags have an unknown format" }, 503);
  return json(shaped);
};

export const config: Config = { path: "/api/market-flags", method: "GET" };
