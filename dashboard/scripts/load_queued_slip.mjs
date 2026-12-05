#!/usr/bin/env node
// Pre-load (or show / clear) James's queued slip on the Football IQ dashboard, from a bot or a script.
// It writes the SAME Blobs row the page reads (store "slip-draft", key "current") through the same rules as
// POST /api/slip-draft/load (netlify/lib/draft.mjs): every leg is checked against the live slate with the intake's own checks,
// anything that would be refused at Send is refused here with the reason. It never sends a slip and never kicks the trade bot:
// James reviews the legs on his phone and presses Send himself.
//
//   node scripts/load_queued_slip.mjs spec.json [--dry-run] [--preview]      load (default: replace the whole basket)
//   node scripts/load_queued_slip.mjs --show [--preview]                     print the current queued slip
//   node scripts/load_queued_slip.mjs --clear [--preview]                    empty it
//   cat spec.json | node scripts/load_queued_slip.mjs - ...
// spec.json:
//   { "legs": [ {"player":"Jared Goff","stat":"pass yds","side":"over","threshold":250},
//               {"player":"Amon-Ra St. Brown","stat":"anytime TD","side":"over"},
//               {"stat":"game winner","team":"DET"},                       // game bets take no side/threshold
//               {"line_id":"...","side":"under","threshold":3} ],           // exact line_id also works
//     "mode":"combo", "paper":false, "stake_usd":10, "note":"", "replace":true, "strict":false,
//     "by":"Football bot", "loaded_note":"3 legs from the Sunday model" }
//   paper defaults to the draft's current value (a new draft starts as paper). Say "paper": false to pre-select Live; the page
//   still asks James to confirm a live send.
// Credentials: NETLIFY_TOKEN_FILE (default /workspace/.secrets/netlify_token, read at run time, never printed) and
// NETLIFY_SITE_ID (default Tea Daddy football-iq-dash 36d4d633-...). Tests set NETLIFY_BLOBS_CONTEXT instead.
// --preview uses the "slip-draft-preview" store (what a deploy preview reads), so tests never touch the real draft.
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { getStore } from "@netlify/blobs";
import { SLATE_KEY } from "../netlify/lib/slips.mjs";
import { loadFullDist } from "../netlify/lib/full_dist.mjs";
import { DRAFT_KEY, applyLoad, applyPut, resolveLegs, publicDraft, newDraft } from "../netlify/lib/draft.mjs";

const hasProxy = ["HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"].some(k => process.env[k]);
if (hasProxy && !process.env.NODE_USE_ENV_PROXY) {
  const r = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit", env: { ...process.env, NODE_USE_ENV_PROXY: "1" } });
  process.exit(r.status ?? 1);
}
const die = (m, c = 1) => { console.error("load_queued_slip: " + m); process.exit(c); };
const args = process.argv.slice(2), flag = f => args.includes(f);
const file = args.find(a => !a.startsWith("--"));
const preview = flag("--preview");
if (!flag("--show") && !flag("--clear") && !file) die("usage: load_queued_slip.mjs spec.json|- [--dry-run] [--preview] | --show | --clear", 2);

const SITE_ID = process.env.NETLIFY_SITE_ID || "36d4d633-e8b6-411c-a9a6-5f492192dba4";
const open = name => {
  if (process.env.NETLIFY_BLOBS_CONTEXT) return getStore({ name, consistency: "strong" });
  let token = "";
  try { token = readFileSync(process.env.NETLIFY_TOKEN_FILE || "/workspace/.secrets/netlify_teadaddy_token", "utf8").trim(); } catch { die("token file not readable", 3); }
  if (!token) die("token file empty", 3);
  return getStore({ name, siteID: SITE_ID, token, consistency: "strong" });
};
const store = open(preview ? "slip-draft-preview" : "slip-draft");
const show = d => console.log(JSON.stringify(publicDraft(d), null, 1));

try {
  const got = await store.getWithMetadata(DRAFT_KEY, { type: "json" });
  const cur = got ? got.data : null;
  if (flag("--show")) { show(cur); process.exit(0); }
  const now = Date.now();
  let res, rejected = [];
  if (flag("--clear")) {
    res = applyPut(cur, { base_rev: cur ? cur.rev : 0, legs: [], by: "loader" }, now);
  } else {
    let spec;
    try { spec = JSON.parse(file === "-" ? readFileSync(0, "utf8") : readFileSync(file, "utf8")); } catch { die("spec is not readable JSON", 2); }
    const football = open("football");
    const slateRaw = await football.get(SLATE_KEY);
    if (slateRaw === null) die("no slate loaded");
    const slate = JSON.parse(slateRaw);
    const dist = await loadFullDist(football, slate);
    const resolved = resolveLegs(spec.legs, slate, dist, now);
    rejected = resolved.rejected;
    res = applyLoad(cur, spec, resolved, slate, now);
  }
  for (const r of rejected) console.error(`refused: ${JSON.stringify(r.spec)} -> ${r.reason}`);
  if (res.error) die(`${res.error} (${res.code})`, 4);
  if (flag("--dry-run")) { console.log("dry run: nothing written"); show(res.draft); process.exit(0); }
  const w = got ? await store.setJSON(DRAFT_KEY, res.draft, { onlyIfMatch: got.etag }) : await store.setJSON(DRAFT_KEY, res.draft, { onlyIfNew: true });
  if (!w.modified) die("the draft changed while loading; run again", 5);
  console.log(`loaded ${res.draft.legs.length} leg(s) into the queued slip (rev ${res.draft.rev}${preview ? ", PREVIEW store" : ""}); ${rejected.length} refused`);
  show(res.draft);
} catch (e) { die(`error ${e?.name || "Error"}${e?.status ? " " + e.status : ""}: ${String(e?.message || "").slice(0, 120)}`); }
