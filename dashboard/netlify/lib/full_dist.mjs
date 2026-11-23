// Merge the model's full prediction distribution into a slate. Published lines win and are not changed.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function normName(s) {
  if (!s) return "";
  return String(s).toLowerCase().replace(/[.'`’]/g, "").replace(/\b(jr|sr|ii|iii|iv|v)\b/g, "")
    .replace(/[^a-z0-9 ]/g, " ").trim().replace(/\s+/g, " ");
}

export function lineKey(l) {
  return `${l.game_id}|${l.team}|${normName(l.player)}|${l.stat}`;
}

export function mergeFullDist(slate, dist) {
  if (!slate || !dist || !Array.isArray(dist.lines)) return slate;
  if (dist.season != null && slate.season != null && Number(dist.season) !== Number(slate.season)) return slate;
  if (dist.week != null && slate.week != null && Number(dist.week) !== Number(slate.week)) return slate;
  const have = new Set((slate.lines || []).map(lineKey));
  const extra = [];
  for (const l of dist.lines) {
    const k = lineKey(l);
    if (have.has(k)) continue;
    have.add(k);
    extra.push(l);
  }
  if (!slate.lines) slate.lines = [];
  slate.lines.push(...extra);
  slate.full_dist = true;
  slate.full_dist_added = extra.length;
  return slate;
}

export function loadBundledFullDist() {
  try {
    const p = fileURLToPath(new URL("./full_dist_data.json", import.meta.url));
    return JSON.parse(readFileSync(p, "utf8"));
  } catch {
    return null;
  }
}
