// Queued slips: a LIST of draft slips kept server-side so phone, desktop (and a bot) see the same slips.
//   GET  /api/slip-draft                the whole book {book:{rev, seq, slips:[...]}} (empty book if none). Passcode required (it shows his picks).
//   PUT  /api/slip-draft                the page saved ONE slip: {id, base_rev, name?, legs, mode, paper, stake_usd, note, season, week}.
//                                       base_rev 0 = a new slip the page made. 409 stale / sent / submitting, 404 gone (deleted elsewhere).
//   POST /api/slip-draft/create         {name?, from?}  new empty slip, or a copy of slip `from` (a sent slip too)
//   POST /api/slip-draft/delete         {id}
//   POST /api/slip-draft/merge        {from, to, delete_source?}  copy ALL legs of from into open slip to in one write; delete_source = merge (source deleted)
//   POST /api/slip-draft/move           {from, to (slip id or "new"), line_id, copy?}  move or copy one leg between slips
//   POST /api/slip-draft/load           a bot/script loads legs: {slip?: id-or-name, legs:[{player,stat,side,threshold,team?,game_id?} | {line_id,side,threshold}],
//                                        mode?, paper?, stake_usd?, note?, replace?, strict?, by?, loaded_note?}
//   POST /api/slip-draft/claim          Send pressed on one slip: {id, rev}. Returns the one slip_id/created_at to send through POST /api/slips.
//   POST /api/slip-draft/done           the intake took it: {id, slip_id, outcome}. The slip moves to Sent (read-only).
//   POST /api/slip-draft/release        the intake refused it: {id, slip_id}. Keeps the legs, frees the slip.
// Sending itself is NOT here: the page posts the slip to the unchanged /api/slips (the instant trade-bot trigger). Nothing in
// this file places or kicks anything. Preview deploys use store "slip-draft-preview" (netlify/lib/env_guard.mjs).
import type { Config, Context } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { gate, json } from "../lib/auth.mjs";
import { SLATE_KEY } from "../lib/slips.mjs";
import { loadFullDist } from "../lib/full_dist.mjs";
import { storeName, isPreview } from "../lib/env_guard.mjs";
import { BOOK_KEY, LEGACY_KEY, newBook, migrateLegacy, opPut, opCreate, opDelete, opMove, opMerge, opLoad, opClaim, opDone, opRelease, resolveLegs, publicBook } from "../lib/draft.mjs";

const MAX_BODY = 64 * 1024;
const OPS: Record<string, any> = { put: opPut, create: opCreate, delete: opDelete, move: opMove, merge: opMerge, claim: opClaim, done: opDone, release: opRelease };

// The book, or the migrated v1 single draft, or an empty book. `exists` is false until the book has been written once.
async function readBook(store: any) {
  const got: any = await store.getWithMetadata(BOOK_KEY, { type: "json" });
  if (got) return { book: got.data, exists: true, etag: got.etag as string };
  const legacy: any = await store.get(LEGACY_KEY, { type: "json" });
  return { book: legacy ? migrateLegacy(legacy) : newBook(), exists: false, etag: undefined as string | undefined };
}

export default async (req: Request, context: Context) => {
  const action = (context.params && context.params.action) || "";
  const denied = gate(context, req, req.method === "GET" ? { list: true } : { write: true });
  if (denied) return denied;
  const store = getStore({ name: storeName("slip-draft", context), consistency: "strong" });
  const env = { preview: isPreview(context), context: context?.deploy?.context ?? null };
  const reply = (obj: any, status = 200) => json({ ...obj, env }, status);

  if (req.method === "GET") {
    if (action) return json({ error: "not found" }, 404);
    return reply({ book: publicBook((await readBook(store)).book) });
  }

  let body: any = {};
  const raw = await req.text();
  if (raw.length > MAX_BODY) return json({ error: "body too large" }, 413);
  try { body = raw ? JSON.parse(raw) : {}; } catch { return json({ error: "body is not valid JSON" }, 400); }

  const kind = req.method === "PUT" && !action ? "put" : req.method === "POST" ? action : "";
  if (kind !== "load" && !OPS[kind]) return json({ error: "not found" }, 404);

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
  for (let attempt = 0; attempt < 5; attempt++) {
    const { book: cur, exists, etag } = await readBook(store), now = Date.now();
    const res: any = kind === "load" ? opLoad(cur, body, resolved, slate, now) : OPS[kind](cur, body, now);
    if (res.error) return reply({ error: res.error, code: res.code, book: publicBook(res.book) }, res.status);
    const out: any = { book: publicBook(res.book), slip_id: res.slip ? res.slip.id : undefined };
    if (res.ignored) return reply({ ...out, ignored: true });
    if (res.claim) out.claim = { slip_id: res.claim.slip_id, created_at: res.claim.created_at, again: !!res.again };
    if (res.again) return reply(out);                          // live claim: hand the same id back, write nothing
    const w = exists ? await store.setJSON(BOOK_KEY, res.book, { onlyIfMatch: etag }) : await store.setJSON(BOOK_KEY, res.book, { onlyIfNew: true });
    if (!w.modified) continue;      // lost a race: re-read and re-apply (a stale rev then comes back as 409)
    if (resolved) out.rejected = resolved.rejected;
    if (res.created) out.created = true;
    if (res.merge) out.merge = res.merge;
    return reply(out);
  }
  return reply({ error: "the queued slips are busy, try again", code: "busy" }, 409);
};

export const config: Config = { path: ["/api/slip-draft", "/api/slip-draft/:action"], method: ["GET", "PUT", "POST"] };
