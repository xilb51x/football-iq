// Slip intake for the trade bot.
//   POST /api/slips       body = slip (slip.schema.json). Checked against the current slate; model numbers replaced with
//                         the slate's; stored in Netlify Blobs store "trade-slips" under the slip_id, status "received".
//   GET  /api/slips       public list of recent dashboard slips, newest first (?limit=, default 50, max 100). Requires
//                         the X-Slip-Passcode header (fail closed). Same public view as GET by id (no prices/tickers).
//   GET  /api/slips?ids=a,b,...  the same public view for these slip ids only (max 100), whatever their age (Dec 18 2026).
//   GET  /api/slips/:id   page-visible status (no prices). The trade bot on the box reads "received" rows and writes
//                         status + a public result back into the same row (dashboard/README.md, "Intake contract").
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { SLATE_KEY, validateShape, validateAgainstSlate, lineupGate, applySlateModel, publicSlip, publicSlipList, parseListLimit, parseIdList, kickoffMs, slipSignature, DUP_WINDOW_MS } from "../lib/slips.mjs";
import { loadFullDist } from "../lib/full_dist.mjs";
import { createHash } from "node:crypto";
import { ESPN_SCOREBOARD, statusFromScoreboard } from "../lib/game_status.mjs";
import { kickTradeBot } from "../lib/trade_bot_kick.mjs";
import { isPreview, storeName } from "../lib/env_guard.mjs";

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

async function collectSlipRows(store: ReturnType<typeof getStore>) {
  const rows: any[] = [];
  let cursor: string | undefined;
  do {
    const page: any = await store.list(cursor ? { cursor } : {});
    for (const b of page.blobs || []) {
      try {
        const row = await store.get(b.key, { type: "json" });
        if (row && typeof row === "object" && row.slip_id) rows.push(row);
      } catch { /* skip unreadable keys */ }
    }
    cursor = page.cursor || undefined;
  } while (cursor);
  return rows;
}

export default async (req: Request, context: Context) => {
  const id = (context.params && context.params.id) || "";
  const isList = req.method === "GET" && !id;
  const denied = gate(context, req, { write: req.method !== "GET", list: isList });
  if (denied) return denied;
  const slips = getStore({ name: storeName("trade-slips", context), consistency: "strong" });

  if (req.method === "GET") {
    if (!id) {
      const ids = parseIdList(new URL(req.url).searchParams.get("ids"), SLIP_ID_RE);
      if (ids === null) return json({ error: "ids must be up to 100 slip ids, comma separated" }, 400);
      if (ids.length) {
        const rows = (await Promise.all(ids.map(k => slips.get(k, { type: "json" }).catch(() => null)))).filter((r: any) => r && r.slip_id);
        return json({ slips: publicSlipList(rows, ids.length) });
      }
      const limit = parseListLimit(new URL(req.url).searchParams.get("limit"));
      if (limit === null) return json({ error: "limit must be a whole number from 1 to 100" }, 400);
      return json({ slips: publicSlipList(await collectSlipRows(slips), limit) });
    }
    if (!SLIP_ID_RE.test(id)) return json({ error: "bad slip id" }, 400);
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

  const football = getStore({ name: "football", consistency: "strong" });
  const slateRaw = await football.get(SLATE_KEY);
  if (slateRaw === null) return json({ error: "no slate loaded yet" }, 503);
  let slate: any;
  try { slate = JSON.parse(slateRaw); } catch { return json({ error: "slate unreadable" }, 503); }
  const dist = await loadFullDist(football, slate);   // Blobs; null (fail closed -> |dist| legs 422) if missing or not this week
  const now = Date.now(), games = new Map((slate.games || []).map((g: any) => [g.game_id, g]));
  const started = body.legs.some((l: any) => { const t = kickoffMs(games.get(l.game_id)?.kickoff_et); return Number.isFinite(t) && now >= t; });
  const bad2 = validateAgainstSlate(body, slate, now, started ? await scoreboardStatus(slate) : null, dist);
  if (bad2) return json({ error: bad2 }, 422);
  // 1.2 (Dec 28 2026): pre-kickoff lineup gate (football/lineup_check.json, written by every post-inactives window run).
  let lineup: any = null;
  try { const lr = await football.get("lineup_check.json"); lineup = lr === null ? null : JSON.parse(lr); } catch { lineup = null; }
  const bad3 = lineupGate(body, slate, lineup, now);
  if (bad3) return json({ error: bad3, code: "lineup_not_checked" }, 422);
  try { applySlateModel(body, slate, dist); }
  catch (e: any) { return json({ error: String(e?.message || e) }, 422); }

  // Duplicate content within 5 min (another slip_id, same legs + sides + mode) -> 409, unless that slip was rejected by the bot.
  // One key per content in store "slip-dedupe" (not "trade-slips": the bot lists that store). Conditional writes make it atomic.
  const dedupe = getStore({ name: storeName("slip-dedupe", context), consistency: "strong" });
  const dkey = createHash("sha256").update(slipSignature(body)).digest("hex");
  const claim = { slip_id: body.slip_id, at: now };
  const blocking = async (cur: any) => {
    if (!cur || cur.slip_id === body.slip_id || !(now - cur.at < DUP_WINDOW_MS)) return null;
    const prev: any = await slips.get(cur.slip_id, { type: "json" });
    return prev && prev.status === "rejected" ? null : cur;
  };
  const held = await dedupe.getWithMetadata(dkey, { type: "json" });
  let claimed = false;
  if (held === null) claimed = (await dedupe.setJSON(dkey, claim, { onlyIfNew: true })).modified;
  else if (!(await blocking(held.data))) claimed = (await dedupe.setJSON(dkey, claim, { onlyIfMatch: held.etag })).modified;
  if (!claimed) {
    const cur: any = (await dedupe.get(dkey, { type: "json" })) || (held && held.data);
    const b = await blocking(cur);
    if (b || !cur || cur.slip_id !== body.slip_id)
      return json({ error: `duplicate: the same legs, sides and mode were sent ${Math.max(0, Math.round((now - (cur?.at ?? now)) / 1000))} s ago (slip ${String(cur?.slip_id).slice(0, 8)}). Wait 5 minutes or change a leg.`, code: "duplicate", duplicate_of: cur?.slip_id ?? null }, 409);
  }

  const row = { slip_id: body.slip_id, created_at: new Date().toISOString(), paper: body.paper, mode: body.mode,
    stake_usd: body.stake_usd, status: "received", slip_json: body, result_json: null,
    submitted_by: context.user?.id ?? "passcode" };
  const { modified } = await slips.setJSON(body.slip_id, row, { onlyIfNew: true });
  if (!modified) {
    const again = await slips.get(body.slip_id, { type: "json" });
    return json({ ...publicSlip(again), duplicate: true });
  }
  // New slip is stored. Kick the trade bot now (await only the 202 start, not the tick). On failure the 3-min schedule is the backup.
  if (!isPreview(context)) await kickTradeBot();   // previews write to "trade-slips-preview" (the bot never lists it) and never kick Notte
  if (isPreview(context)) return json({ slip_id: row.slip_id, status: "received", preview: true, message: "PREVIEW deploy: stored in the preview store only. The trade bot was not notified and cannot see it." });
  return json({ slip_id: row.slip_id, status: "received", message: row.paper ? "paper slip queued for the trade bot" : "live slip queued; the trade bot's own live switch decides" });
};

export const config: Config = { path: ["/api/slips", "/api/slips/:id"], method: ["GET", "POST"] };
