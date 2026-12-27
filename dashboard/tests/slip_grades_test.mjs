// Dec 27 2026: slip grader (netlify/lib/slip_grades.mjs v1.0) - buckets, leg results, repeats, patterns, why text.
// Run: node dashboard/tests/slip_grades_test.mjs
import assert from "node:assert/strict";
import { gradeSlips, bucketOf, parseCsv, slipGradeLines, SLIP_GRADES_VERSION } from "../netlify/lib/slip_grades.mjs";
let n = 0;
const G = "2026_16_CIN_IND";
const leg = (player, team, stat, side, threshold, model_p, id) => ({ line_id: id || `${G}|${player}|${stat}`, game_id: G, kickoff_et: "2026-12-26T16:30:00", team, player, stat, side, threshold, model_p, model: {} });
const row = (id, legs, o = {}) => ({ slip_id: id, created_at: o.at || "2026-12-26T20:53:25Z", paper: !!o.paper, mode: "combo", stake_usd: 0.5,
  status: o.status || "settled", slip_json: JSON.stringify({ week: 16, season: 2026, slip_id: id, note: o.note, legs }),
  result_json: { legs: (o.won || []).map((w, i) => ({ line_id: legs[i].line_id, status: "settled", ...(w === null ? {} : { won: w }) })),
    ...(o.pnl !== undefined ? { pnl_usd: o.pnl, paper_cost_usd: 0.5 } : {}) } });
const csv = `game_id,team,player,stat,floor,prediction,ceiling,actual,status,tags,cause_summary
${G},IND,Tyler Warren,receptions,1.0,3.0,5.0,8.0,ok,volume,"targets up, game script"
${G},CIN,Samaje Perine,rush+rec yds,20.0,45.0,70.0,96.0,ok,efficiency,
${G},CIN,Ja'Marr Chase,receptions,2.0,7.0,11.0,6.0,ok,,
${G},IND,Anthony Richardson,pass yds,120.0,160.0,210.0,232.0,ok,game_script,trailing all game`;
const lines = parseCsv(csv);
assert.equal(lines.length, 4); n++;
assert.equal(lines[0].cause_summary, "targets up, game script"); n++;

const hi = [leg("Dohnte Meyers", "CIN", "rec yds", "under", 40, 0.87), leg("Seth McGowan", "IND", "rush att", "under", 9, 0.87)];
const med = [leg("Tyler Warren", "IND", "receptions", "under", 6, 0.70), leg("Ja'Marr Chase", "CIN", "receptions", "under", 9, 0.69)];
const low = [leg("Joe Burrow", "CIN", "pass yds", "under", 275, 0.54), leg("Andrei Iosivas", "CIN", "rec yds", "under", 20, 0.54)];
assert.equal(bucketOf({ legs: hi }), "High"); n++;
assert.equal(bucketOf({ legs: med }), "Medium"); n++;
assert.equal(bucketOf({ legs: low }), "Low"); n++;
assert.equal(bucketOf({ legs: [...hi, ...low] }), "Other"); n++;
assert.equal(bucketOf({ legs: [...hi, ...low], note: "quick:low" }), "Low"); n++;
assert.equal(bucketOf({ legs: [{ ...hi[0], stat: "game winner" }] }), "Game winners"); n++;

const rows = [
  row("s1", hi, { won: [true, true], pnl: 0.21 }),
  row("s2", med, { won: [null, null], pnl: -0.5 }),             // old bot: no leg "won" -> graded from actuals
  row("s3", low, { won: [true, true], pnl: 1.25 }),
  row("s4", hi, { won: [true, true], pnl: 0.20, at: "2026-12-26T21:17:37Z" }),   // same legs again 24 min later
  row("s5", med, { status: "rejected" }),
  row("s6", med, { paper: true, status: "paper_filled", won: [false, true] }),
  row("s7", [leg("Jonathan Taylor", "IND", "rec yds", "over", 10, 0.70)], { status: "placed" }),
  { ...row("w15", hi, { won: [true, true], pnl: 0.2 }), slip_json: { week: 15, season: 2026, legs: hi } },
];
const rep = gradeSlips(rows, { season: 2026, week: 16, lines, games: [], now: "2026-12-27T15:00:00Z" });
assert.equal(rep.version, SLIP_GRADES_VERSION); n++;
assert.deepEqual([rep.buckets.High.slips, rep.buckets.High.won, rep.buckets.High.pnl], [2, 2, 0.41]); n++;
assert.equal(rep.buckets.High.legs_hit, 4); n++;
assert.deepEqual([rep.buckets.Medium.slips, rep.buckets.Medium.lost, rep.buckets.Medium.open], [2, 1, 1]); n++;   // s2 lost, s7 open
// s2 legs from actuals: Warren 8 receptions vs under 6 -> lost; Chase 6 vs under 9 -> won
assert.equal(rep.buckets.Medium.legs_hit, 1); n++;
assert.equal(rep.buckets.Medium.legs_graded, 2); n++;
assert.equal(rep.buckets.Low.won, 1); n++;
assert.equal(rep.refused.n, 1); n++;
assert.equal(rep.paper.slips, 1); n++;
assert.deepEqual([rep.repeats.slips, rep.repeats.pnl], [1, 0.2]); n++;
assert.equal(rep.totals.slips, 5); n++;
assert.equal(rep.totals.pnl, 1.16); n++;
assert.equal(rep.lost_legs.length, 1); n++;
assert.match(rep.lost_legs[0].why, /^Tyler Warren under 6 receptions \(70%\): got 8, above our whole range 1-5\. Cause: volume; targets up, game script\.$/); n++;
assert.ok(!rows.some(r => r.slip_id === "w15" && rep.totals.slips > 5)); n++;
// patterns: 4+ graded legs of one kind with 2+ fewer hits than expected
const many = [0, 1, 2, 3].map(i => row(`u${i}`, [leg(`P${i}`, "IND", "receptions", "under", 3, 0.8, `L${i}`), leg(`Q${i}`, "IND", "rush att", "under", 9, 0.8, `M${i}`)],
  { won: [false, true], pnl: -0.5 }));
const rep2 = gradeSlips(many, { season: 2026, week: 16 });
assert.deepEqual(rep2.patterns.map(p => `${p.stat}|${p.side}|${p.hit}/${p.n}`), ["receptions|under|0/4"]); n++;
assert.match(rep2.lost_legs[0].why, /no graded line for this player yet/); n++;
const L = slipGradeLines(rep);
assert.equal(L[0], "Week 16 slips: 3 of 5 won, +$1.16 on $2.50"); n++;
assert.ok(L.some(t => t.startsWith("High: 2 of 2 won, +$0.41; legs 4 of 4 hit"))); n++;
assert.ok(L.some(t => t.startsWith("Sent twice: 1 slips"))); n++;
assert.ok(slipGradeLines(rep2).some(t => t === "Keeps missing: No/under receptions hit 0 of 4 (model expected 3.2)")); n++;
assert.equal(slipGradeLines(null).length, 0); n++;
console.log(`slip_grades_test: ${n} checks passed`);
