// Queued slip ("draft"): ONE shared basket kept server-side in Netlify Blobs (store "slip-draft", key "current") so it
// is the same on James's phone and desktop, and so a bot can pre-load it. Pure state transitions, no storage and no
// network, so tests/slip_draft_test.mjs can run them directly. The HTTP layer is netlify/functions/slip_draft.mts.
//
// Draft row:
//   { v, rev, season, week, mode, paper, stake_usd, note, legs:[{line_id,key,side,threshold,tier}],
//     status: "open" | "submitting", pending: {slip_id, created_at, at} | null,
//     last_submitted: {slip_id, at, legs, mode, paper, stake_usd, outcome} | null,
//     updated_at, updated_by, loaded_note }
// Lifecycle:  open --claim--> submitting --done--> open (legs cleared, last_submitted set)
//                                         \--release--> open (legs kept; the intake refused it or it timed out)
// Double-submit guard: claim hands out ONE slip_id. A second tap or a second device gets the SAME slip_id back, and the
// slip intake is idempotent on slip_id (plus its own 5-minute duplicate-content check), so it cannot become two bets.
// A claim older than CLAIM_TTL_MS is treated as abandoned (the page crashed): edits and a fresh claim are allowed again.
// Football numbers only: nothing here reads prices.
import { randomUUID } from "node:crypto";
import { allSlateLines, validateAgainstSlate, pAtLeast, GAME_STATS } from "./slips.mjs";
import { normName, findExportLine, isDistLineId } from "./full_dist.mjs";

export const DRAFT_STORE = "slip-draft";
export const DRAFT_KEY = "current";
export const CLAIM_TTL_MS = 3 * 60e3;
export const MAX_LEGS = 200;
const SIDES = ["over", "under"];
const TIERS = ["floor", "pred", "under", "over", "ceil", "td_yes", "td_no", "game"];

const isNum = v => typeof v === "number" && Number.isFinite(v);
const clip = (s, n) => String(s ?? "").slice(0, n);

export function newDraft(now = Date.now()) {
  return { v: 1, rev: 0, season: null, week: null, mode: "combo", paper: true, stake_usd: 10, note: "", legs: [],
    status: "open", pending: null, last_submitted: null, updated_at: new Date(now).toISOString(), updated_by: "none", loaded_note: "" };
}

export const claimLive = (d, now) => !!(d && d.status === "submitting" && d.pending && now - d.pending.at < CLAIM_TTL_MS);

// Shape check for legs coming from the page. Returns {legs} or {error}.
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
    legs.push({ line_id: l.line_id, key: clip(l.key, 200), side: l.side, threshold: l.threshold,
      tier: TIERS.includes(l.tier) ? l.tier : l.side });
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

const bump = (d, by, now, extra = {}) => ({ ...d, ...extra, rev: (d.rev || 0) + 1, updated_at: new Date(now).toISOString(), updated_by: by });
const refuse = (status, code, error, draft) => ({ error, status, code, draft });

// The page saved its basket. base_rev = the revision it last saw; a mismatch means someone else changed the draft.
export function applyPut(cur, body, now = Date.now()) {
  const d = cur || newDraft(now);
  if (!body || typeof body !== "object") return refuse(400, "bad_body", "body must be a JSON object");
  if (!Number.isInteger(body.base_rev) || body.base_rev < 0) return refuse(400, "bad_body", "base_rev (whole number) is required");
  if (body.base_rev !== (d.rev || 0)) return refuse(409, "stale", "the queued slip changed somewhere else; reload it", d);
  if (claimLive(d, now)) return refuse(409, "submitting", "this slip is being sent right now", d);
  const c = cleanLegs(body.legs ?? []);
  if (c.error) return refuse(400, "bad_body", c.error);
  const s = settings(body, d);
  if (s.error) return refuse(400, "bad_body", s.error);
  return { draft: bump({ ...s.set, legs: c.legs, status: "open", pending: null, loaded_note: c.legs.length ? d.loaded_note : "" }, clip(body.by, 40) || "page", now) };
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
      threshold = l.stat === "anytime TD" ? 1 : spec.threshold;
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
      tier: isGame ? "game" : l.stat === "anytime TD" ? (side === "over" ? "td_yes" : "td_no") : side });
  }
  return { legs, rejected };
}

// A bot (or script) loads legs for James. replace=true (default) swaps the whole basket; false adds to it.
export function applyLoad(cur, body, resolved, slate, now = Date.now()) {
  const d = cur || newDraft(now);
  if (claimLive(d, now)) return refuse(409, "submitting", "this slip is being sent right now", d);
  const s = settings(body || {}, d);
  if (s.error) return refuse(400, "bad_body", s.error);
  if (body && body.strict && resolved.rejected.length) return refuse(422, "rejected_legs", `${resolved.rejected.length} leg(s) refused; nothing loaded`, d);
  if (!resolved.legs.length && !(body && body.allow_empty)) return refuse(422, "no_legs", "none of the legs could be loaded", d);
  const keep = body && body.replace === false ? d.legs : [];
  const ids = new Set(resolved.legs.map(l => l.line_id));
  const legs = [...keep.filter(l => !ids.has(l.line_id)), ...resolved.legs];
  const by = "loader" + (body && body.by ? ":" + clip(body.by, 30).replace(/[^\w .-]/g, "") : "");
  return { draft: bump({ ...s.set, season: slate.season, week: slate.week, legs, status: "open", pending: null, loaded_note: clip(body && body.loaded_note, 200) }, by, now) };
}

// Press Submit. Hands out the one slip_id for this draft (idempotent while the claim is live).
export function applyClaim(cur, body, now = Date.now()) {
  const d = cur;
  if (!d || !d.legs.length) return refuse(422, "empty", "the queued slip has no legs", d || undefined);
  if (claimLive(d, now)) return { draft: d, claim: d.pending, again: true };
  if (!Number.isInteger(body && body.rev) || body.rev !== d.rev) return refuse(409, "stale", "the queued slip changed; reload it before sending", d);
  if (d.mode === "combo" && d.legs.length < 2) return refuse(422, "combo_min", "a combo needs at least 2 legs", d);
  const pending = { slip_id: randomUUID(), created_at: new Date(now).toISOString(), at: now };
  return { draft: bump({ ...d, status: "submitting", pending }, "submit", now), claim: pending, again: false };
}

// The intake accepted (or already had) the slip: clear the legs and remember what was sent.
export function applyDone(cur, body, now = Date.now()) {
  const d = cur;
  if (!d || !d.pending || !body || d.pending.slip_id !== body.slip_id) return { draft: d || newDraft(now), ignored: true };
  const last = { slip_id: d.pending.slip_id, at: new Date(now).toISOString(), legs: d.legs.length, mode: d.mode, paper: d.paper,
    stake_usd: d.stake_usd, outcome: clip(body.outcome, 20) || "received" };
  return { draft: bump({ ...d, legs: [], status: "open", pending: null, note: "", last_submitted: last, loaded_note: "" }, "submit", now) };
}

// The intake refused it (or the page gave up): keep the legs, drop the claim so it can be edited and sent again.
export function applyRelease(cur, body, now = Date.now()) {
  const d = cur;
  if (!d || !d.pending || !body || d.pending.slip_id !== body.slip_id) return { draft: d || newDraft(now), ignored: true };
  return { draft: bump({ ...d, status: "open", pending: null }, "submit", now) };
}

// What the page and the loader see. Same row; the claim's slip_id is only needed by the sender.
export function publicDraft(d, now = Date.now()) {
  if (!d) return null;
  return { ...d, claim_live: claimLive(d, now) };
}
