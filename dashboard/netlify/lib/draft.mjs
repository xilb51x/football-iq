// Queued slips ("book"): a LIST of draft slips kept server-side in Netlify Blobs (store "slip-draft", key "book"), so James's phone and
// desktop show the same slips and a bot can pre-load them. One document holds every slip so moving a leg between slips, creating and
// deleting are atomic (one conditional write); each slip still has its OWN revision, so an edit to Slip 1 on the phone never collides
// with an edit to Slip 2 on the desktop. Pure state transitions, no storage and no network: tests/slip_draft_test.mts runs them directly.
// The HTTP layer is netlify/functions/slip_draft.mts. The old single draft ("current", v1) is migrated into slip "Slip 1" on first read
// and left untouched in Blobs (inert; rollback).
//
// Book: { v:2, rev, seq, slips:[slip], updated_at }
// Slip: { id, name, auto_name, rev, season, week, mode, paper, stake_usd, note, legs:[leg],
//         status: "open" | "submitting" | "sent", pending:{slip_id,created_at,at}|null,
//         sent:{slip_id, at, legs, mode, paper, stake_usd, outcome}|null, created_at, updated_at, updated_by, loaded_note }
// Leg:  { line_id, key, side, threshold, tier, player?, team?, stat?, game_id?, label? }   (the optional fields are a display snapshot so a
//         sent slip stays readable after the slate moves on)
// Lifecycle of one slip:  open --claim--> submitting --done--> sent (read-only, kept in the Sent section)
//                                                    \--release--> open (legs kept; the intake refused it or it timed out)
// Double-submit guard (per slip): claim hands out ONE slip_id. A second tap or a second device gets the SAME slip_id back, and the slip
// intake is idempotent on slip_id (plus its own 5-minute duplicate-content check), so it cannot become two bets. A claim older than
// CLAIM_TTL_MS is treated as abandoned (the page crashed): edits and a fresh claim are allowed again.
// Football numbers only: nothing here reads prices.
import { randomUUID } from "node:crypto";
import { allSlateLines, validateAgainstSlate, pAtLeast, GAME_STATS } from "./slips.mjs";
import { normName, findExportLine, isDistLineId } from "./full_dist.mjs";

export const DRAFT_STORE = "slip-draft";
export const BOOK_KEY = "book";
export const LEGACY_KEY = "current";
export const CLAIM_TTL_MS = 3 * 60e3;
export const MAX_LEGS = 200;
export const MAX_OPEN = 40;
export const MAX_SENT = 60;
export const DEFAULT_STAKE = 0.5;   // James's usual exact-stake $0.50 combos; new slips (page and loader) start here
const SIDES = ["over", "under"];
const TIERS = ["floor", "pred", "under", "over", "ceil", "td_yes", "td_no", "td_multi", "td_multi_no", "game"];
const ID_RE = /^[A-Za-z0-9-]{3,40}$/;

const isNum = v => typeof v === "number" && Number.isFinite(v);
const clip = (s, n) => String(s ?? "").slice(0, n);
const iso = now => new Date(now).toISOString();
const refuse = (status, code, error, book) => ({ error, status, code, book });

export const newBook = (now = Date.now()) => ({ v: 2, rev: 0, seq: 0, slips: [], updated_at: iso(now) });
export const claimLive = (sl, now) => !!(sl && sl.status === "submitting" && sl.pending && now - sl.pending.at < CLAIM_TTL_MS);
export const isSent = sl => !!sl && sl.status === "sent";
const find = (book, id) => book.slips.find(x => x.id === id);
const nameKey = n => String(n || "").trim().toLowerCase();

// Shape check for legs coming from the page or a loader. Returns {legs} or {error}.
export function cleanLegs(raw) {
  if (!Array.isArray(raw)) return { error: "legs must be a list" };
  if (raw.length > MAX_LEGS) return { error: `too many legs (max ${MAX_LEGS})` };
  const seen = new Set(), legs = [];
  for (const l of raw) {
    if (!l || typeof l !== "object" || Array.isArray(l)) return { error: "each leg must be an object" };
    if (typeof l.line_id !== "string" || !l.line_id || l.line_id.length > 200) return { error: "leg needs a line_id" };
    if (!SIDES.includes(l.side)) return { error: `leg ${l.line_id}: side must be over or under` };
    if (!isNum(l.threshold) || !(l.threshold > 0)) return { error: `leg ${l.line_id}: threshold must be a number above 0` };
    if (seen.has(l.line_id)) continue;                 // one leg per line, same as the page
    seen.add(l.line_id);
    const leg = { line_id: l.line_id, key: clip(l.key, 200), side: l.side, threshold: l.threshold, tier: TIERS.includes(l.tier) ? l.tier : l.side };
    for (const k of ["player", "team", "stat", "game_id", "label"]) if (typeof l[k] === "string" && l[k]) leg[k] = clip(l[k], 120);
    legs.push(leg);
  }
  return { legs };
}

function settings(body, base) {
  const out = {};
  if ("mode" in body) { if (body.mode !== "combo" && body.mode !== "singles") return { error: "mode must be combo or singles" }; out.mode = body.mode; }
  if ("paper" in body) { if (typeof body.paper !== "boolean") return { error: "paper must be true or false" }; out.paper = body.paper; }
  if ("stake_usd" in body) { if (!isNum(body.stake_usd) || !(body.stake_usd > 0) || body.stake_usd > 100000) return { error: "stake_usd must be a number above 0" }; out.stake_usd = body.stake_usd; }
  if ("note" in body) { if (typeof body.note !== "string") return { error: "note must be text" }; out.note = body.note.slice(0, 200); }
  for (const k of ["season", "week"]) if (k in body) { if (!Number.isInteger(body[k])) return { error: `${k} must be a whole number` }; out[k] = body[k]; }
  return { set: { ...base, ...out } };
}

// A unique, tidy name. `want` may be empty (auto "Slip N"); a taken explicit name gets " (2)", " (3)" ...
function uniqueName(book, want, skipId) {
  const taken = new Set(book.slips.filter(x => x.id !== skipId).map(x => nameKey(x.name)));
  let base = clip(String(want || "").trim().replace(/\s+/g, " "), 40);
  if (!base) { let n = book.seq; do { n++; base = `Slip ${n}`; } while (taken.has(nameKey(base))); book.seq = n; return { name: base, auto: true }; }
  let name = base, i = 2;
  while (taken.has(nameKey(name))) name = `${clip(base, 34)} (${i++})`;
  return { name, auto: false };
}

function blankSlip(book, id, want, now, by) {
  const { name, auto } = uniqueName(book, want);
  return { id, name, auto_name: auto, rev: 1, season: null, week: null, mode: "combo", paper: true, stake_usd: DEFAULT_STAKE, note: "", legs: [],
    status: "open", pending: null, sent: null, created_at: iso(now), updated_at: iso(now), updated_by: by, loaded_note: "" };
}
const touch = (sl, by, now, extra = {}) => ({ ...sl, ...extra, rev: sl.rev + 1, updated_at: iso(now), updated_by: by });
const withSlip = (book, sl, now) => ({ ...book, rev: (book.rev || 0) + 1, updated_at: iso(now), slips: book.slips.map(x => x.id === sl.id ? sl : x) });
const withBook = (book, now, slips, seq) => ({ ...book, rev: (book.rev || 0) + 1, updated_at: iso(now), seq: seq ?? book.seq, slips });
const openCount = book => book.slips.filter(x => !isSent(x)).length;
function prune(slips) {      // keep the newest MAX_SENT sent slips
  const sent = slips.filter(isSent).sort((a, b) => String(b.sent?.at).localeCompare(String(a.sent?.at)));
  const drop = new Set(sent.slice(MAX_SENT).map(x => x.id));
  return slips.filter(x => !drop.has(x.id));
}
const newId = () => "s" + randomUUID().replace(/-/g, "").slice(0, 7);

// The v1 single draft becomes "Slip 1" (only when it has legs or a live claim). Deterministic, so every reader agrees before the first write.
export function migrateLegacy(legacy, now = Date.now()) {
  const book = newBook(now);
  if (legacy && Array.isArray(legacy.legs) && legacy.legs.length) {
    const c = cleanLegs(legacy.legs);
    if (!c.error) {
      const sl = blankSlip(book, "s-legacy", "", now, "migrated");
      const s = settings({ mode: legacy.mode, paper: legacy.paper, stake_usd: legacy.stake_usd, note: legacy.note, season: legacy.season, week: legacy.week }, sl);
      book.slips.push({ ...(s.set || sl), legs: c.legs, loaded_note: clip(legacy.loaded_note, 200), updated_by: "migrated" });
    }
  }
  return book;
}

// ---- operations. Each returns { book (new, to be written), slip?, claim?, again?, ignored? } or { error, status, code, book }.

// The page saved one slip. base_rev = the slip revision it last saw (0 = a brand-new slip the page made itself).
export function opPut(cur, body, now = Date.now()) {
  const book = cur ? { ...cur } : newBook(now);
  if (!body || typeof body !== "object") return refuse(400, "bad_body", "body must be a JSON object");
  if (typeof body.id !== "string" || !ID_RE.test(body.id)) return refuse(400, "bad_body", "id (3-40 letters, digits, dashes) is required");
  if (!Number.isInteger(body.base_rev) || body.base_rev < 0) return refuse(400, "bad_body", "base_rev (whole number) is required");
  let sl = find(book, body.id), creating = false;
  const by = clip(body.by, 40) || "page";
  if (!sl) {
    if (body.base_rev !== 0) return refuse(404, "gone", "this slip was deleted somewhere else", book);
    if (openCount(book) >= MAX_OPEN) return refuse(409, "too_many", `too many open slips (max ${MAX_OPEN})`, book);
    sl = blankSlip(book, body.id, body.name, now, by); creating = true;
  } else {
    if (body.base_rev !== sl.rev) return refuse(409, "stale", "this slip changed somewhere else; reload it", book);
    if (isSent(sl)) return refuse(409, "sent", "this slip was already sent and is read-only", book);
    if (claimLive(sl, now)) return refuse(409, "submitting", "this slip is being sent right now", book);
  }
  const c = cleanLegs(body.legs ?? sl.legs);
  if (c.error) return refuse(400, "bad_body", c.error);
  const s = settings(body, sl);
  if (s.error) return refuse(400, "bad_body", s.error);
  let name = sl.name, auto = sl.auto_name;
  if (!creating && typeof body.name === "string" && nameKey(body.name) !== nameKey(sl.name)) {
    const n = clip(body.name.trim().replace(/\s+/g, " "), 40);
    if (!n) return refuse(400, "bad_body", "name cannot be empty");
    if (book.slips.some(x => x.id !== sl.id && nameKey(x.name) === nameKey(n))) return refuse(409, "name_taken", `another slip is already called "${n}"`, book);
    name = n; auto = false;
  }
  const next = creating ? { ...s.set, name, auto_name: auto, legs: c.legs, rev: 1, updated_by: by, updated_at: iso(now) }
    : touch({ ...s.set, name, auto_name: auto, legs: c.legs, status: "open", pending: null, loaded_note: c.legs.length ? sl.loaded_note : "" }, by, now);
  const slips = creating ? [...book.slips, next] : book.slips.map(x => x.id === next.id ? next : x);
  return { book: withBook(book, now, slips), slip: next };
}

// New empty slip, or a copy of an existing one (including a sent one: "copy to a new slip").
export function opCreate(cur, body, now = Date.now()) {
  const book = cur || newBook(now);
  if (openCount(book) >= MAX_OPEN) return refuse(409, "too_many", `too many open slips (max ${MAX_OPEN})`, book);
  const b = { ...book }; const base = (body && body.from) ? find(book, body.from) : null;
  if (body && body.from && !base) return refuse(404, "gone", "the slip to copy was not found", book);
  const sl = blankSlip(b, newId(), body && body.name, now, clip(body && body.by, 40) || "page");
  if (base) { sl.legs = base.legs.map(l => ({ ...l })); sl.mode = base.mode; sl.paper = base.paper; sl.stake_usd = base.stake_usd; sl.season = base.season; sl.week = base.week; }
  return { book: withBook(b, now, [...book.slips, sl], b.seq), slip: sl };
}

export function opDelete(cur, body, now = Date.now()) {
  const book = cur || newBook(now), sl = body && find(book, body.id);
  if (!sl) return { book, ignored: true };
  if (claimLive(sl, now)) return refuse(409, "submitting", "this slip is being sent right now", book);
  return { book: withBook(book, now, book.slips.filter(x => x.id !== sl.id)), deleted: sl.id };
}

// Move or copy one leg between slips. `to` may be "new" (a fresh slip). Op-based (no base_rev) so it never loses to a stale page.
export function opMove(cur, body, now = Date.now()) {
  const book = cur || newBook(now);
  const from = body && find(book, body.from);
  if (!from) return refuse(404, "gone", "the slip to take the leg from was not found", book);
  const leg = from.legs.find(l => l.line_id === body.line_id);
  if (!leg) return refuse(404, "gone", "that leg is no longer in the slip", book);
  let b = { ...book }, to = null, slips = [...book.slips];
  if (body.to === "new") {
    if (openCount(book) >= MAX_OPEN) return refuse(409, "too_many", `too many open slips (max ${MAX_OPEN})`, book);
    to = blankSlip(b, newId(), body.name, now, "page"); to.season = from.season; to.week = from.week; to.mode = from.mode; to.paper = from.paper; to.stake_usd = from.stake_usd;
    slips.push(to);
  } else to = find(book, body.to);
  if (!to) return refuse(404, "gone", "the slip to move the leg to was not found", book);
  if (to.id === from.id) return { book, slip: from, ignored: true };
  for (const x of [from, to]) {
    if (isSent(x)) return refuse(409, "sent", `"${x.name}" was already sent and is read-only`, book);
    if (claimLive(x, now)) return refuse(409, "submitting", `"${x.name}" is being sent right now`, book);
  }
  const copy = !!body.copy;
  const nTo = touch({ ...to, legs: [...to.legs.filter(l => l.line_id !== leg.line_id), { ...leg }], status: "open", pending: null }, "page", now);
  const nFrom = copy ? from : touch({ ...from, legs: from.legs.filter(l => l.line_id !== leg.line_id) }, "page", now);
  const out = slips.map(x => x.id === nTo.id ? nTo : x.id === nFrom.id ? nFrom : x);
  return { book: withBook(b, now, out, b.seq), slip: nTo, from: nFrom };
}

// Copy ALL legs of one slip into another open slip in ONE book write (atomic). delete_source: true = "Merge into" (the source is
// deleted in the same write); otherwise "Copy into" (the source is kept). Op-based (no base_rev): never loses to a stale page.
// Rules: both slips must exist and differ; neither may be sent or being sent (live claim); the target keeps its own leg when both
// slips hold the same line_id (the source's leg is skipped, even if side/threshold differ); the target keeps its mode, paper/live and
// stake; the result may not exceed MAX_LEGS. Returns { added, skipped, conflicts, deleted }.
export function opMerge(cur, body, now = Date.now()) {
  const book = cur || newBook(now);
  if (!body || typeof body.from !== "string" || typeof body.to !== "string") return refuse(400, "bad_body", "from and to (slip ids) are required", book);
  const from = find(book, body.from), to = find(book, body.to);
  if (!from) return refuse(404, "gone", "the slip to copy from was not found", book);
  if (!to) return refuse(404, "gone", "the slip to copy into was not found", book);
  if (from.id === to.id) return refuse(400, "same_slip", "pick a different slip to copy into", book);
  for (const x of [from, to]) {
    if (isSent(x)) return refuse(409, "sent", `"${x.name}" was already sent and is read-only`, book);
    if (claimLive(x, now)) return refuse(409, "submitting", `"${x.name}" is being sent right now`, book);
  }
  const have = new Map(to.legs.map(l => [l.line_id, l]));
  const legs = to.legs.map(l => ({ ...l }));
  let added = 0, skipped = 0, conflicts = 0;
  for (const l of from.legs) {
    const t = have.get(l.line_id);
    if (t) { skipped++; if (t.side !== l.side || Number(t.threshold) !== Number(l.threshold)) conflicts++; continue; }
    legs.push({ ...l }); have.set(l.line_id, l); added++;
  }
  if (legs.length > MAX_LEGS) return refuse(422, "too_many_legs", `"${to.name}" would have ${legs.length} legs (max ${MAX_LEGS}); remove some first`, book);
  const del = !!body.delete_source;
  const nTo = added ? touch({ ...to, legs, status: "open", pending: null }, clip(body.by, 40) || "page", now) : to;
  let slips = book.slips.map(x => x.id === nTo.id ? nTo : x);
  if (del) slips = slips.filter(x => x.id !== from.id);
  const changed = added || del;
  return { book: changed ? withBook(book, now, slips) : book, slip: nTo, merge: { added, skipped, conflicts, deleted: del ? from.id : null } };
}

// Find a slate line for a loader leg spec. Returns {line} or {error}.
export function resolveSpec(spec, slate, dist) {
  if (!spec || typeof spec !== "object") return { error: "not an object" };
  const all = allSlateLines(slate);
  const games = slate.games || [];
  if (typeof spec.line_id === "string" && spec.line_id) {
    const line = all.find(l => l.line_id === spec.line_id) || findExportLine(dist, spec.line_id);
    return line ? { line } : { error: `unknown line_id ${spec.line_id}` };
  }
  const stat = spec.stat;
  if (typeof stat !== "string" || !stat) return { error: "needs a stat (or a line_id)" };
  const gameOk = l => !spec.game_id || l.game_id === spec.game_id;
  const teamOk = l => !spec.team || normName(l.team) === normName(spec.team);
  if (GAME_STATS.includes(stat)) {
    const want = normName(spec.team || spec.player || "");
    let hits = all.filter(l => l.kind === "game" && l.stat === stat && gameOk(l));
    if (stat !== "total pts") hits = hits.filter(l => normName(l.team) === want);
    else if (spec.game) hits = hits.filter(l => { const g = games.find(x => x.game_id === l.game_id); return g && [g.away, g.home, g.game_id].some(v => normName(v) === normName(spec.game)); });
    if (SIDES.includes(spec.side)) hits = hits.filter(l => l.side === spec.side);
    if (isNum(spec.threshold)) hits = hits.filter(l => Number(l.threshold) === spec.threshold);
    if (hits.length === 1) return { line: hits[0] };
    return { error: hits.length ? `${hits.length} game bets match; add game_id, side or threshold` : `no ${stat} game bet matches` };
  }
  const want = normName(spec.player || "");
  if (!want) return { error: "needs a player (or a line_id)" };
  const pool = [...all.filter(l => l.kind !== "game"), ...((dist && dist.lines) || [])];
  const hits = pool.filter(l => l.stat === stat && normName(l.player) === want && gameOk(l) && teamOk(l));
  const pub = hits.filter(l => !isDistLineId(l.line_id));
  const pick = pub.length ? pub : hits;
  if (pick.length === 1) return { line: pick[0] };
  return { error: pick.length ? `${pick.length} lines match ${spec.player} ${stat}; add team or game_id` : `no ${stat} line for ${spec.player} on the slate` };
}

// Turn loader specs into draft legs. Reuses the intake's own slate checks (validateAgainstSlate) so a leg that would be
// refused at Send is refused here, with the reason. Returns {legs, rejected:[{spec, reason}]}.
export function resolveLegs(specs, slate, dist, now = Date.now(), status = null) {
  const legs = [], rejected = [], seen = new Set();
  for (const spec of Array.isArray(specs) ? specs : []) {
    const r = resolveSpec(spec, slate, dist);
    if (r.error) { rejected.push({ spec, reason: r.error }); continue; }
    const l = r.line, isGame = GAME_STATS.includes(l.stat) || l.kind === "game";
    let side, threshold;
    if (isGame) { side = l.side; threshold = Number(l.threshold); }
    else {
      side = spec.side === undefined ? "over" : spec.side;
      // FIB-32: anytime TD may be 1 (anytime), 2 (2+) or 3 (3+); default 1.
      threshold = l.stat === "anytime TD" ? (spec.threshold === undefined ? 1 : spec.threshold) : spec.threshold;
      if (!SIDES.includes(side)) { rejected.push({ spec, reason: "side must be over or under" }); continue; }
      if (!Number.isInteger(threshold) || threshold < 1) { rejected.push({ spec, reason: "threshold must be a whole number of 1 or more" }); continue; }
    }
    const probe = { season: slate.season, week: slate.week, legs: [{ line_id: l.line_id, game_id: l.game_id, team: l.team, player: l.player, stat: l.stat, side, threshold }] };
    const bad = validateAgainstSlate(probe, slate, now, status, dist);
    if (bad) { rejected.push({ spec, reason: bad }); continue; }
    if (!isGame) {
      const c = (slate.calibration && slate.calibration[l.stat]) || { p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15 };
      if (pAtLeast({ floor: l.floor ?? null, prediction: l.prediction ?? null, ceiling: l.ceiling ?? null, td_prob: l.td_prob ?? null, ...c }, l.stat, threshold) === null) {
        rejected.push({ spec, reason: "this line has no model chance at that number" }); continue;
      }
    }
    if (seen.has(l.line_id)) { rejected.push({ spec, reason: "already in this load" }); continue; }
    seen.add(l.line_id);
    legs.push({ line_id: l.line_id, key: `${l.game_id}|${l.player}|${l.stat}`, side, threshold,
      player: l.player, team: l.team, stat: l.stat, game_id: l.game_id, label: l.label || "",
      tier: isGame ? "game" : l.stat === "anytime TD" ? (threshold > 1 ? (side === "over" ? "td_multi" : "td_multi_no") : (side === "over" ? "td_yes" : "td_no")) : side });
  }
  return { legs, rejected };
}

// A bot (or script) loads legs for James. target = slip id or name (case-insensitive); not found -> a new slip with that name; none given -> a
// new auto-named slip. replace=true (default) swaps that slip's legs; false adds to them.
export function opLoad(cur, body, resolved, slate, now = Date.now()) {
  const book = cur || newBook(now), b = { ...book };
  const want = body && typeof body.slip === "string" ? body.slip.trim() : "";
  let sl = want ? (find(book, want) || book.slips.find(x => nameKey(x.name) === nameKey(want))) : null;
  if (sl && isSent(sl)) return refuse(409, "sent", `"${sl.name}" was already sent and is read-only; load into a new name`, book);
  if (sl && claimLive(sl, now)) return refuse(409, "submitting", `"${sl.name}" is being sent right now`, book);
  if (body && body.strict && resolved.rejected.length) return refuse(422, "rejected_legs", `${resolved.rejected.length} leg(s) refused; nothing loaded`, book);
  if (!resolved.legs.length && !(body && body.allow_empty)) return refuse(422, "no_legs", "none of the legs could be loaded", book);
  const by = "loader" + (body && body.by ? ":" + clip(body.by, 30).replace(/[^\w .-]/g, "") : "");
  const creating = !sl;
  if (creating) {
    if (openCount(book) >= MAX_OPEN) return refuse(409, "too_many", `too many open slips (max ${MAX_OPEN})`, book);
    sl = blankSlip(b, newId(), want || (body && body.name), now, by);
  }
  const s = settings(body || {}, sl);
  if (s.error) return refuse(400, "bad_body", s.error);
  const keep = body && body.replace === false ? sl.legs : [];
  const ids = new Set(resolved.legs.map(l => l.line_id));
  const legs = [...keep.filter(l => !ids.has(l.line_id)), ...resolved.legs];
  const base = { ...s.set, season: slate.season, week: slate.week, legs, status: "open", pending: null, loaded_note: clip(body && body.loaded_note, 200) };
  const next = creating ? { ...base, updated_by: by, updated_at: iso(now) } : touch(base, by, now);
  const slips = creating ? [...book.slips, next] : book.slips.map(x => x.id === next.id ? next : x);
  return { book: withBook(b, now, slips, b.seq), slip: next, created: creating };
}

// Press Send on one slip. Hands out the one slip_id for it (idempotent while the claim is live).
export function opClaim(cur, body, now = Date.now()) {
  const book = cur || newBook(now), sl = body && find(book, body.id);
  if (!sl) return refuse(404, "gone", "this slip was not found", book);
  if (isSent(sl)) return refuse(409, "sent", "this slip was already sent", book);
  if (!sl.legs.length) return refuse(422, "empty", "the slip has no legs", book);
  if (claimLive(sl, now)) return { book, slip: sl, claim: sl.pending, again: true };
  if (!Number.isInteger(body.rev) || body.rev !== sl.rev) return refuse(409, "stale", "the slip changed; reload it before sending", book);
  if (sl.mode === "combo" && sl.legs.length < 2) return refuse(422, "combo_min", "a combo needs at least 2 legs", book);
  const pending = { slip_id: randomUUID(), created_at: iso(now), at: now };
  const next = touch({ ...sl, status: "submitting", pending }, "submit", now);
  return { book: withSlip(book, next, now), slip: next, claim: pending, again: false };
}

// The intake accepted (or already had) the slip: it moves to Sent, read-only, with when it was sent.
export function opDone(cur, body, now = Date.now()) {
  const book = cur || newBook(now), sl = body && find(book, body.id);
  if (!sl || !sl.pending || body.slip_id !== sl.pending.slip_id) return { book, slip: sl || null, ignored: true };
  const sent = { slip_id: sl.pending.slip_id, at: iso(now), legs: sl.legs.length, mode: sl.mode, paper: sl.paper, stake_usd: sl.stake_usd, outcome: clip(body.outcome, 20) || "received" };
  const next = touch({ ...sl, status: "sent", pending: null, sent }, "submit", now);
  return { book: withBook(book, now, prune(book.slips.map(x => x.id === next.id ? next : x))), slip: next };
}

// The intake refused it (or the page gave up): keep the legs, drop the claim so it can be edited and sent again.
export function opRelease(cur, body, now = Date.now()) {
  const book = cur || newBook(now), sl = body && find(book, body.id);
  if (!sl || !sl.pending || body.slip_id !== sl.pending.slip_id) return { book, slip: sl || null, ignored: true };
  const next = touch({ ...sl, status: "open", pending: null }, "submit", now);
  return { book: withSlip(book, next, now), slip: next };
}

// What the page and the loader see: the book with a live-claim flag per slip.
export function publicBook(book, now = Date.now()) {
  if (!book) return null;
  return { ...book, slips: book.slips.map(sl => ({ ...sl, claim_live: claimLive(sl, now) })) };
}
