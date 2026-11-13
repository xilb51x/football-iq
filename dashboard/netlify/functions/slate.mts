// GET /data/slate.json - the current Football IQ slate (our projections only). Written by the box job
// (export_slate.py -> Netlify Blobs store "football", key "slate.json"); see dashboard/README.md.
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json, HEADERS } from "../lib/auth.mjs";
import { SLATE_KEY } from "../lib/slips.mjs";

export default async (req: Request, context: Context) => {
  const denied = gate(context);
  if (denied) return denied;
  const raw = await getStore({ name: "football", consistency: "strong" }).get(SLATE_KEY);
  if (raw === null) return json({ error: "no slate loaded yet" }, 404);
  return new Response(raw, { headers: HEADERS });
};

export const config: Config = { path: "/data/slate.json", method: "GET" };
