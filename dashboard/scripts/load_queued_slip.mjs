#!/usr/bin/env node
// Pre-load (or list / delete) James's QUEUED SLIPS on the Football IQ dashboard, from a bot or a script.
// It writes the SAME Blobs document the page reads (store "slip-draft", key "book") through the same rules as
// POST /api/slip-draft/load (netlify/lib/draft.mjs): every leg is checked against the live slate with the intake's own checks,
// anything that would be refused at Send is refused here with the reason. It never sends a slip and never kicks the trade bot:
// James reviews the slips on his phone and presses Send himself.
//
//   node scripts/load_queued_slip.mjs spec.json [--slip "Sunday early"] [--dry-run] [--preview]   load one slip, or several (see below)
//   node scripts/load_queued_slip.mjs --show [--preview]                                          list ALL slips (open and sent) with their legs
//   node scripts/load_queued_slip.mjs --delete "Sunday early" [--preview]                         delete one slip by name or id
//   cat spec.json | node scripts/load_queued_slip.mjs - ...
// ONE slip:   { "slip":"Sunday early", "legs":[ ... ], "mode":"combo", "paper":true, "stake_usd":0.50, "replace":true, "strict":false,
//               "by":"Football bot", "loaded_note":"4 legs from the model" }
// SEVERAL:    { "slips":[ {"slip":"Sunday early","legs":[...]}, {"slip":"Night games","legs":[...],"paper":true} ], "by":"Football bot" }
//   "slip" = a slip NAME or id. An existing open slip with that name/id is updated (legs replaced; "replace":false adds instead); a new name
//   creates a new slip; no name makes a new auto-named "Slip N". A slip that was already sent is read-only: load into a new name.
// legs:       {"player":"Jared Goff","stat":"pass yds","side":"over","threshold":250}
//             {"player":"Amon-Ra St. Brown","stat":"anytime TD","side":"over"}          (Yes; "under" = No)
//             {"stat":"game winner","team":"DET"}   {"stat":"spread","team":"DET","side":"over","threshold":2.5}   {"line_id":"...","side":"under","threshold":3}
//   paper defaults to the slip's current value (a new slip starts as paper). Stake defaults to the slip's current value (a new slip starts at $0.50). "paper": false pre-selects Live; the page still asks James to confirm a live send.
// Credentials: NETLIFY_TOKEN_FILE (default /workspace/.secrets/netlify_teadaddy_token, read at run time, never printed) and
// NETLIFY_SITE_ID (default Tea Daddy football-iq-dash 36d4d633-...). Tests set NETLIFY_BLOBS_CONTEXT instead.
// --preview uses the "slip-draft-preview" store (what a deploy preview reads), so tests never touch the real slips.
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { getStore } from "@netlify/blobs";
import { SLATE_KEY } from "../netlify/lib/slips.mjs";
import { loadFullDist } from "../netlify/lib/full_dist.mjs";
import { BOOK_KEY, LEGACY_KEY, newBook, migrateLegacy, opLoad, opDelete, resolveLegs, publicBook } from "../netlify/lib/draft.mjs";

const hasProxy = ["HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"].some(k => process.env[k]);
if (hasProxy && !process.env.NODE_USE_ENV_PROXY) {
  const r = spawnSync(process.execPath, process.argv.slice(1), { stdio: "inherit", env: { ...process.env, NODE_USE_ENV_PROXY: "1" } });
  process.exit(r.status ?? 1);
}
const die = (m, c = 1) => { console.error("load_queued_slip: " + m); process.exit(c); };
const args = process.argv.slice(2), flag = f => args.includes(f);
const val = f => { const i = args.indexOf(f); return i >= 0 ? args[i + 1] : undefined; };
const preview = flag("--preview");
const file = args.find((a, i) => !a.startsWith("--") && !["--slip", "--delete"].includes(args[i - 1] || ""));
if (!flag("--show") && !val("--delete") && !file) die("usage: load_queued_slip.mjs spec.json|- [--slip NAME] [--dry-run] [--preview] | --show | --delete NAME", 2);

const SITE_ID = process.env.NETLIFY_SITE_ID || "36d4d633-e8b6-411c-a9a6-5f492192dba4";
const open = name => {
  if (process.env.NETLIFY_BLOBS_CONTEXT) return getStore({ name, consistency: "strong" });
  let token = "";
  try { token = readFileSync(process.env.NETLIFY_TOKEN_FILE || "/workspace/.secrets/netlify_teadaddy_token", "utf8").trim(); } catch { die("token file not readable", 3); }
  if (!token) die("token file empty", 3);
  return getStore({ name, siteID: SITE_ID, token, consistency: "strong" });
};
const store = open(preview ? "slip-draft-preview" : "slip-draft");

function show(book) {
  const b = publicBook(book);
  console.log(`${b.slips.length} slip(s), book rev ${b.rev}`);
  for (const sl of b.slips) {
    const st = sl.status === "sent" ? `SENT ${sl.sent.at} (${sl.sent.outcome})` : sl.status;
    console.log(`\n- ${sl.name}  [id ${sl.id}]  ${st} · ${sl.mode} · ${sl.paper ? "paper" : "LIVE"} · $${sl.stake_usd} · rev ${sl.rev} · ${sl.legs.length} leg(s)${sl.loaded_note ? " · " + sl.loaded_note : ""}`);
    for (const l of sl.legs) console.log(`    ${l.player || l.label || l.key || l.line_id} · ${l.stat || ""} ${l.side} ${l.threshold}`);
  }
}

try {
  const got = await store.getWithMetadata(BOOK_KEY, { type: "json" });
  let cur = got ? got.data : null;
  if (!cur) { const legacy = await store.get(LEGACY_KEY, { type: "json" }); cur = legacy ? migrateLegacy(legacy) : newBook(); }
  if (flag("--show")) { show(cur); process.exit(0); }
  const now = Date.now();
  let book = cur, summary = [];
  if (val("--delete")) {
    const want = val("--delete"), sl = cur.slips.find(x => x.id === want || x.name.toLowerCase() === want.toLowerCase());
    if (!sl) die(`no slip called "${want}"`, 4);
    const r = opDelete(cur, { id: sl.id }, now);
    if (r.error) die(`${r.error} (${r.code})`, 4);
    book = r.book; summary.push(`deleted "${sl.name}"`);
  } else {
    let spec;
    try { spec = JSON.parse(file === "-" ? readFileSync(0, "utf8") : readFileSync(file, "utf8")); } catch { die("spec is not readable JSON", 2); }
    const football = open("football");
    const slateRaw = await football.get(SLATE_KEY);
    if (slateRaw === null) die("no slate loaded");
    const slate = JSON.parse(slateRaw);
    const dist = await loadFullDist(football, slate);
    const items = Array.isArray(spec.slips) ? spec.slips.map(s => ({ by: spec.by, ...s })) : [spec];
    if (!items.length) die("spec has no slips", 2);
    for (const item of items) {
      if (val("--slip") && !Array.isArray(spec.slips)) item.slip = val("--slip");
      const resolved = resolveLegs(item.legs, slate, dist, now);
      for (const r of resolved.rejected) console.error(`refused [${item.slip || "new slip"}]: ${JSON.stringify(r.spec)} -> ${r.reason}`);
      const res = opLoad(book, item, resolved, slate, now);
      if (res.error) die(`[${item.slip || "new slip"}] ${res.error} (${res.code})`, 4);
      book = res.book;
      summary.push(`${res.created ? "created" : "updated"} "${res.slip.name}" with ${res.slip.legs.length} leg(s) (${resolved.rejected.length} refused)`);
    }
  }
  if (flag("--dry-run")) { console.log("dry run: nothing written"); summary.forEach(s => console.log("would have " + s)); show(book); process.exit(0); }
  const w = got ? await store.setJSON(BOOK_KEY, book, { onlyIfMatch: got.etag }) : await store.setJSON(BOOK_KEY, book, { onlyIfNew: true });
  if (!w.modified) die("the slips changed while loading; run again", 5);
  summary.forEach(s => console.log(s + (preview ? " [PREVIEW store]" : "")));
  show(book);
} catch (e) { die(`error ${e?.name || "Error"}${e?.status ? " " + e.status : ""}: ${String(e?.message || "").slice(0, 120)}`); }
