// Queued slip: one shared draft slip, kept server-side so phone and desktop (and a bot) see the same legs.
//   GET  /api/slip-draft                the draft (or {draft:null}). Passcode required (it shows his picks).
//   PUT  /api/slip-draft                the page saved its basket: {base_rev, legs, mode, paper, stake_usd, note}. 409 if stale.
//   POST /api/slip-draft/load           a bot/script loads legs: {legs:[{player,stat,side,threshold,team?,game_id?} | {line_id,side,threshold}],
//                                        mode?, paper?, stake_usd?, note?, replace?, strict?, by?, loaded_note?}
//   POST /api/slip-draft/claim          Submit pressed: {rev}. Returns the one slip_id/created_at to send through POST /api/slips.
//   POST /api/slip-draft/done           the intake took it: {slip_id, outcome}. Clears the legs, remembers last_submitted.
//   POST /api/slip-draft/release        the intake refused it: {slip_id}. Keeps the legs, frees the draft.
// Sending itself is NOT here: the page posts the slip to the unchanged /api/slips (the instant trade-bot trigger). Nothing in
// this file places or kicks anything. Preview deploys use store "slip-draft-preview" (netlify/lib/env_guard.mjs).
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { SLATE_KEY } from "../lib/slips.mjs";
import { loadFullDist } from "../lib/full_dist.mjs";
import { storeName, isPreview } from "../lib/env_guard.mjs";
import { DRAFT_KEY, applyPut, applyLoad, applyClaim, applyDone, applyRelease, resolveLegs, publicDraft } from "../lib/draft.mjs";

const MAX_BODY = 64 * 1024;

export default async (req: Request, context: Context) => {
  const action = (context.params && context.params.action) || "";
  const denied = gate(context, req, req.method === "GET" ? { list: true } : { write: true });
  if (denied) return denied;
  const store = getStore({ name: storeName("slip-draft", context), consistency: "strong" });
  const env = { preview: isPreview(context), context: context?.deploy?.context ?? null };
  const reply = (obj: any, status = 200) => json({ ...obj, env }, status);

  if (req.method === "GET") {
    if (action) return json({ error: "not found" }, 404);
    const cur: any = await store.get(DRAFT_KEY, { type: "json" });
    return reply({ draft: publicDraft(cur) });
  }

  let body: any = {};
  const raw = await req.text();
  if (raw.length > MAX_BODY) return json({ error: "body too large" }, 413);
  try { body = raw ? JSON.parse(raw) : {}; } catch { return json({ error: "body is not valid JSON" }, 400); }

  const kind = req.method === "PUT" && !action ? "put" : req.method === "POST" ? action : "";
  if (!["put", "load", "claim", "done", "release"].includes(kind)) return json({ error: "not found" }, 404);

  // Slate + full-dist only for "load" (a page PUT is trusted for shape only; the intake re-checks every leg at Send).
  let resolved: any = null, slate: any = null;
  if (kind === "load") {
    const football = getStore({ name: "football", consistency: "strong" });
    const slateRaw = await football.get(SLATE_KEY);
    if (slateRaw === null) return json({ error: "no slate loaded yet" }, 503);
    try { slate = JSON.parse(slateRaw); } catch { return json({ error: "slate unreadable" }, 503); }
    const dist = await loadFullDist(football, slate);
    resolved = resolveLegs(body.legs, slate, dist, Date.now());
  }

  // Read-modify-write with a conditional write, so two devices (or a device and a loader) can never overwrite each other blind.
  for (let attempt = 0; attempt < 4; attempt++) {
    const got: any = await store.getWithMetadata(DRAFT_KEY, { type: "json" });
    const cur = got ? got.data : null, now = Date.now();
    const res: any = kind === "put" ? applyPut(cur, body, now)
      : kind === "load" ? applyLoad(cur, body, resolved, slate, now)
      : kind === "claim" ? applyClaim(cur, body, now)
      : kind === "done" ? applyDone(cur, body, now)
      : applyRelease(cur, body, now);
    if (res.error) return reply({ error: res.error, code: res.code, draft: publicDraft(res.draft) }, res.status);
    if (res.ignored) return reply({ ignored: true, draft: publicDraft(res.draft) });
    if (res.again) return reply({ draft: publicDraft(res.draft), claim: { slip_id: res.claim.slip_id, created_at: res.claim.created_at, again: true } });   // live claim: hand the same id back, write nothing
    const w = got ? await store.setJSON(DRAFT_KEY, res.draft, { onlyIfMatch: got.etag }) : await store.setJSON(DRAFT_KEY, res.draft, { onlyIfNew: true });
    if (!w.modified) continue;      // lost a race: re-read and re-apply (a stale rev then comes back as 409)
    const out: any = { draft: publicDraft(res.draft) };
    if (res.claim) out.claim = { slip_id: res.claim.slip_id, created_at: res.claim.created_at, again: !!res.again };
    if (resolved) out.rejected = resolved.rejected;
    return reply(out);
  }
  return reply({ error: "the queued slip is busy, try again", code: "busy" }, 409);
};

export const config: Config = { path: ["/api/slip-draft", "/api/slip-draft/:action"], method: ["GET", "PUT", "POST"] };
