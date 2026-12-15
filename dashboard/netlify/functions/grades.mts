// GET /data/grades.json - post-game results check (published pre-kickoff numbers vs what happened), for the page's
// "Checked vs actual" badges. Written by .github/workflows/football-grade.yml (tools/football_grade.py merge-status ->
// Netlify Blobs store "football", key "grades.json"). Football metrics only: no betting data. Display only.
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { json, HEADERS } from "../lib/auth.mjs";

export default async (_req: Request, _context: Context) => {
  const store = getStore({ name: "football", consistency: "strong" });
  const raw = await store.get("grades.json");
  if (raw === null) return json({ error: "no results check yet" }, 404);
  return new Response(typeof raw === "string" ? raw : JSON.stringify(raw), { headers: HEADERS });
};

export const config: Config = { path: "/data/grades.json", method: "GET" };
