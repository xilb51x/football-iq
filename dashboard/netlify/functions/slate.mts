// GET /data/slate.json - the current Football IQ slate (our projections only). Written by the box job
// (export_slate.py -> Netlify Blobs store "football", key "slate.json"); see dashboard/README.md.
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { json, HEADERS } from "../lib/auth.mjs";
import { SLATE_KEY } from "../lib/slips.mjs";
import { mergeFullDist, loadBundledFullDist } from "../lib/full_dist.mjs";

export default async (req: Request, _context: Context) => {
  // Not gated: the slate is our football projections only (no betting data), and the page needs it to show real
  // games. Netlify's Private setting still blocks anonymous visitors at the edge once it is on.
  const raw = await getStore({ name: "football", consistency: "strong" }).get(SLATE_KEY);
  if (raw === null) return json({ error: "no slate loaded yet" }, 404);
  const dist = loadBundledFullDist();
  if (!dist) return new Response(raw, { headers: HEADERS });
  try {
    const slate = typeof raw === "string" ? JSON.parse(raw) : raw;
    mergeFullDist(slate, dist);
    return new Response(JSON.stringify(slate), { headers: HEADERS });
  } catch {
    return new Response(raw, { headers: HEADERS });
  }
};

export const config: Config = { path: "/data/slate.json", method: "GET" };
