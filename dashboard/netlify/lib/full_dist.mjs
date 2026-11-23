// Merge the model's full prediction distribution into a slate. Published lines win and are not changed.
// Sendable vs display-only is decided from the published slate (players blanked or absent cannot be sent).
// The export lives in Netlify Blobs (store "football", key FULL_DIST_KEY), uploaded by the weekly publish
// (dashboard/football-deploy-box/publish_full_dist_blob.py, same pattern as slate.json). Nothing is inlined in the
// function bundle, so a new week never needs a site deploy. Anything missing, malformed or for another week fails
// closed: the page shows no extra lines and |dist| legs get a 422.
export const FULL_DIST_STORE = "football";
export const FULL_DIST_KEY = "full_dist.json";

export function normName(s) {
  if (!s) return "";
  return String(s).toLowerCase().replace(/[.'`’]/g, "").replace(/\b(jr|sr|ii|iii|iv|v)\b/g, "")
    .replace(/[^a-z0-9 ]/g, " ").trim().replace(/\s+/g, " ");
}

export function lineKey(l) {
  return `${l.game_id}|${l.team}|${normName(l.player)}|${l.stat}`;
}

export function isDistLineId(id) {
  return typeof id === "string" && id.split("|")[1] === "dist";
}

export function playerKey(l) {
  return `${l.game_id}|${l.team}|${normName(l.player)}`;
}

export function publishedPlayerKeys(slate) {
  const keys = new Set();
  for (const l of slate.lines || []) {
    if (isDistLineId(l.line_id) || l.kind === "game") continue;
    keys.add(playerKey(l));
  }
  return keys;
}

export function isPublishedPlayer(slate, line) {
  return publishedPlayerKeys(slate).has(playerKey(line));
}

export function findExportLine(dist, lineId) {
  if (!dist || !Array.isArray(dist.lines)) return null;
  return dist.lines.find(l => l.line_id === lineId) || null;
}

// Strict shape check shared with publish_full_dist_blob.py. Returns an error string, or null when the export is usable
// for the given season/week: lines is a non-empty Array, every line_id is a |dist| id, every game_id starts with
// {season}_{week:02d}_.
export function distExportError(dist, season, week) {
  if (!dist || typeof dist !== "object" || Array.isArray(dist)) return "export is not an object";
  if (!Array.isArray(dist.lines) || dist.lines.length === 0) return "export lines is not a non-empty list";
  const s = Number(dist.season), w = Number(dist.week);
  if (!Number.isInteger(s) || !Number.isInteger(w)) return "export has no season/week";
  if (season == null || week == null || s !== Number(season) || w !== Number(week))
    return `export is ${s} week ${w}, slate is ${season} week ${week}`;
  const prefix = `${s}_${String(w).padStart(2, "0")}_`;
  for (const l of dist.lines) {
    if (!l || typeof l !== "object" || !isDistLineId(l.line_id)) return "export line without a |dist| line_id";
    if (typeof l.game_id !== "string" || !l.game_id.startsWith(prefix)) return `export line ${l.line_id} is not a ${prefix} game`;
  }
  return null;
}

export function distExportReady(dist, slate) {
  return !!slate && distExportError(dist, slate.season, slate.week) === null;
}

// Read the export from Blobs for this slate. Returns null (fail closed) when missing, unreadable or not this week.
export async function loadFullDist(store, slate) {
  if (!store || !slate) return null;
  let raw;
  try { raw = await store.get(FULL_DIST_KEY, { type: "text" }); } catch { return null; }
  if (raw === null || raw === undefined) return null;
  let dist;
  try { dist = JSON.parse(raw); } catch { return null; }
  return distExportReady(dist, slate) ? dist : null;
}

export function mergeFullDist(slate, dist) {
  if (!distExportReady(dist, slate)) return slate;
  const published = publishedPlayerKeys(slate);
  const have = new Set((slate.lines || []).map(lineKey));
  const extra = [];
  for (const l of dist.lines) {
    const k = lineKey(l);
    if (have.has(k)) continue;
    have.add(k);
    const sendable = published.has(playerKey(l));
    extra.push({ ...l, sendable, role_uncertain: !sendable, published: false });
  }
  if (!slate.lines) slate.lines = [];
  slate.lines.push(...extra);
  slate.full_dist = true;
  slate.full_dist_added = extra.length;
  return slate;
}
