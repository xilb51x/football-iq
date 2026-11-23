// Merge the model's full prediction distribution into a slate. Published lines win and are not changed.
// Sendable vs display-only is decided from the published slate (players blanked or absent cannot be sent).
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
// Import so esbuild inlines the export into the Netlify function bundle.
// readFileSync of a sibling path is not packed unless included_files is set, and even then
// import.meta.url points at the compiled function, not this lib file.
import bundledDist from "./full_dist_data.json" with { type: "json" };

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

export function distExportReady(dist, slate) {
  if (!dist || !Array.isArray(dist.lines)) return false;
  if (dist.season != null && slate && slate.season != null && Number(dist.season) !== Number(slate.season)) return false;
  if (dist.week != null && slate && slate.week != null && Number(dist.week) !== Number(slate.week)) return false;
  return true;
}

export function mergeFullDist(slate, dist) {
  if (!slate || !dist || !Array.isArray(dist.lines)) return slate;
  if (dist.season != null && slate.season != null && Number(dist.season) !== Number(slate.season)) return slate;
  if (dist.week != null && slate.week != null && Number(dist.week) !== Number(slate.week)) return slate;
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

export function loadBundledFullDist() {
  try {
    if (bundledDist && typeof bundledDist === "object" && Array.isArray(bundledDist.lines)) return bundledDist;
  } catch { /* fall through to a sibling-file read (local tests / included_files) */ }
  try {
    const p = fileURLToPath(new URL("./full_dist_data.json", import.meta.url));
    return JSON.parse(readFileSync(p, "utf8"));
  } catch {
    return null;
  }
}
