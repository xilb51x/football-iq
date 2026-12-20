// Dec 20 2026: freshness.js v1.0 (James: show when the last update ran, so he can confirm the latest data before a slip).
import assert from "node:assert/strict"; import fs from "node:fs";
new Function(fs.readFileSync(new URL("../web/freshness.js", import.meta.url), "utf8"))();
const F = globalThis.__FIQ_FRESH;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(F.FRESH_VERSION === "1.0", "freshness v1.0");
ok(F.etMs("2026-12-20T16:05:00") === Date.parse("2026-12-20T21:05:00Z"), "kickoff_et with no offset is Eastern (EST in December)");
ok(F.etMs("2026-10-04T13:00:00") === Date.parse("2026-10-04T17:00:00Z"), "Eastern daylight time in October");
ok(F.clock(Date.parse("2026-12-20T19:43:00Z")) === "Sun 2:43 PM ET", `clock in ET (${F.clock(Date.parse("2026-12-20T19:43:00Z"))})`);
const slate = { generated_at: "2026-12-20T19:43:00+00:00" };
const late = { game_id: "2026_15_NYJ_ARI", away: "NYJ", home: "ARI", kickoff_et: "2026-12-20T16:05:00", frozen: false, frozen_at_et: null, model_version: "published-x" };
const at = et => Date.parse(et);   // helper: an ISO time with offset
// 3 hours before kickoff, not updated after inactives: normal, not stale
let f = F.gameFresh(late, slate, at("2026-12-20T13:05:00-05:00"));
ok(!f.stale && /^Published Sun 2:43 PM ET\. After-inactives update ~2:35 PM ET$/.test(f.text), `early game text (${f.text})`);
// 60 min before kickoff and still not updated: stale
f = F.gameFresh(late, slate, at("2026-12-20T15:05:00-05:00"));
ok(f.stale && f.why === "NYJ@ARI not updated after inactives" && /due 2:35 PM ET/.test(f.text), `stale at K-60 (${f.text})`);
// updated after inactives
const done = { ...late, frozen: true, frozen_at_et: "2026-12-20T14:34:00", model_version: "live-1a22c1bc3b02_post_inactives" };
f = F.gameFresh(done, slate, at("2026-12-20T15:05:00-05:00"));
ok(!f.stale && f.after && f.text === "Updated Sun 2:34 PM ET after inactives", `after-inactives text (${f.text})`);
// kicked off without the update: never stale (nothing left to do), says so
f = F.gameFresh(late, slate, at("2026-12-20T16:30:00-05:00"));
ok(f.kicked && !f.stale && /no after-inactives update before kickoff/.test(f.text), "kicked-off game without the update");
// page level
const now = at("2026-12-20T15:05:00-05:00");
let s = F.slateFresh(slate, [done], now - 60e3, now);
ok(!s.stale && s.text === "Projections updated Sun 2:43 PM ET · checked 3:04 PM ET", `header up to date (${s.text})`);
s = F.slateFresh(slate, [done, late], now - 60e3, now);
ok(s.stale && s.why.join() === "NYJ@ARI not updated after inactives", "header stale when a game near kickoff wasn't updated");
s = F.slateFresh(slate, [done], now - 10 * 60e3, now);
ok(s.stale && /page last checked 2:55 PM ET; reload/.test(s.why[0]), "header stale when the page hasn't reached the server for 10 min");
// slip card
let sf = F.slipFresh([done, late], slate, now);
ok(sf.stale.join() === "NYJ@ARI" && /oldest game/.test(sf.text), "slip names the stale leg game");
sf = F.slipFresh([done], slate, now);
ok(sf.stale.length === 0 && sf.text === "Leg projections updated Sun 2:34 PM ET", `slip text (${sf.text})`);
console.log(`freshness_test: ${n} checks passed`);
