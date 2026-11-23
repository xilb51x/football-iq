// Slip intake for the trade bot.
//   POST /api/slips       body = slip (slip.schema.json). Checked against the current slate; model numbers replaced with
//                         the slate's; stored in Netlify Blobs store "trade-slips" under the slip_id, status "received".
//   GET  /api/slips/:id   page-visible status (no prices). The trade bot on the box reads "received" rows and writes
//                         status + a public result back into the same row (dashboard/README.md, "Intake contract").
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { SLATE_KEY, validateShape, validateAgainstSlate, applySlateModel, publicSlip, kickoffMs } from "../lib/slips.mjs";
import { ESPN_SCOREBOARD, statusFromScoreboard } from "../lib/game_status.mjs";

// Scoreboard status, read only when a slip has a leg on a game that already kicked off. Any failure -> null, and
// validateAgainstSlate falls back to kickoff + 4.5 h.
async function scoreboardStatus(slate: any): Promise<any> {
  try {
    const r = await fetch(`${ESPN_SCOREBOARD}?seasontype=2&week=${slate.week}&dates=${slate.season}`,
      { headers: { "User-Agent": "Mozilla/5.0" }, signal: AbortSignal.timeout(5000) });
    return r.ok ? statusFromScoreboard(await r.json(), slate.season, slate.week) : null;
  } catch { return null; }
}

const MAX_BODY = 64 * 1024;
const SLIP_ID_RE = /^[A-Za-z0-9-]{8,64}$/;

export default async (req: Request, context: Context) => {
  const denied = gate(context, req, { write: req.method !== "GET" });
  if (denied) return denied;
  const slips = getStore({ name: "trade-slips", consistency: "strong" });

  if (req.method === "GET") {
    const id = context.params.id;
    if (!id || !SLIP_ID_RE.test(id)) return json({ error: "bad slip id" }, 400);
    const row = await slips.get(id, { type: "json" });
    return row === null ? json({ error: "not found" }, 404) : json(publicSlip(row));
  }

  const raw = await req.text();
  if (raw.length > MAX_BODY) return json({ error: "body too large" }, 413);
  let body: any;
  try { body = JSON.parse(raw); } catch { return json({ error: "schema: body is not valid JSON" }, 400); }
  const bad = validateShape(body);
  if (bad) return json({ error: bad }, 400);

  const existing = await slips.get(body.slip_id, { type: "json" });
  if (existing !== null) return json({ ...publicSlip(existing), duplicate: true });

  const slateRaw = await getStore({ name: "football", consistency: "strong" }).get(SLATE_KEY);
  if (slateRaw === null) return json({ error: "no slate loaded yet" }, 503);
  let slate: any;
  try { slate = JSON.parse(slateRaw); } catch { return json({ error: "slate unreadable" }, 503); }
  const now = Date.now(), games = new Map((slate.games || []).map((g: any) => [g.game_id, g]));
  const started = body.legs.some((l: any) => { const t = kickoffMs(games.get(l.game_id)?.kickoff_et); return Number.isFinite(t) && now >= t; });
  const bad2 = validateAgainstSlate(body, slate, now, started ? await scoreboardStatus(slate) : null);
  if (bad2) return json({ error: bad2 }, 422);
  applySlateModel(body, slate);

  const row = { slip_id: body.slip_id, created_at: new Date().toISOString(), paper: body.paper, mode: body.mode,
    stake_usd: body.stake_usd, status: "received", slip_json: body, result_json: null,
    submitted_by: context.user?.id ?? "passcode" };
  const { modified } = await slips.setJSON(body.slip_id, row, { onlyIfNew: true });
  if (!modified) {
    const again = await slips.get(body.slip_id, { type: "json" });
    return json({ ...publicSlip(again), duplicate: true });
  }
  return json({ slip_id: row.slip_id, status: "received", message: row.paper ? "paper slip queued for the trade bot" : "live slip queued; the trade bot's own live switch decides" });
};

export const config: Config = { path: ["/api/slips", "/api/slips/:id"], method: ["GET", "POST"] };
