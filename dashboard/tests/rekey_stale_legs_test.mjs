// A slip built before a republish (r5 -> r7 post-inactives) must still validate: stale line_ids are re-pointed by content.
import { rekeyStaleLegs, validateAgainstSlate, allSlateLines } from "../netlify/lib/slips.mjs";
let fails = 0; const check = (c, m) => { console.log((c ? "ok  " : "FAIL") + " " + m); if (!c) fails++; };
const G = "2026_14_PIT_JAX", V5 = "live-x_r5_post_inactives", V7 = "live-x_r7_post_inactives";
const slate = { season: 2026, week: 14,
  games: [{ game_id: G, away: "PIT", home: "JAX", kickoff_et: "2026-12-14T20:15:00",
    bets: [{ line_id: `${G}|game|game winner|JAX|over|1`, game_id: G, team: "JAX", player: "JAX", stat: "game winner", side: "over", threshold: 1, model_p: 0.61, kind: "game" }] }],
  lines: [
    { line_id: `${G}|${V7}|047`, game_id: G, team: "JAX", player: "Brian Thomas Jr.", stat: "rec yds", floor: 0, prediction: 15, ceiling: 30 },
    { line_id: `${G}|${V7}|052`, game_id: G, team: "PIT", player: "Roman Wilson", stat: "anytime TD", td_prob: 0.2 },
  ] };
const leg = (id, player, team, stat, side, threshold) => ({ line_id: id, game_id: G, kickoff_et: "2026-12-14T20:15:00", team, player, stat, side, threshold, model_p: 0.5, model: {} });
const slip = () => ({ season: 2026, week: 14, legs: [
  leg(`${G}|${V5}|060`, "Roman Wilson", "PIT", "anytime TD", "under", 2),     // old index differs from the new one
  leg(`${G}|${V5}|047`, "Brian Thomas Jr.", "JAX", "rec yds", "over", 10),
  leg(`${G}|game|game winner|JAX|over|1`, "JAX", "JAX", "game winner", "over", 1) ] });
const pre = Date.parse("2026-12-14T23:00:00Z");
let s = slip();
check(rekeyStaleLegs(s, slate) === 2, "two stale legs re-pointed");
check(s.legs[0].line_id === `${G}|${V7}|052` && s.legs[1].line_id === `${G}|${V7}|047`, "re-pointed by player+stat, not by old index");
check(validateAgainstSlate(slip(), slate, pre) === null, "stale slip validates after a republish");
const bad = slip(); bad.legs[0].player = "Nobody";
check(/unknown line_id/.test(validateAgainstSlate(bad, slate, pre) || ""), "no matching player -> still refused");
const dup = JSON.parse(JSON.stringify(slate)); dup.lines.push({ ...slate.lines[1], line_id: `${G}|${V7}|099` });
const amb = slip(); rekeyStaleLegs(amb, dup);
check(amb.legs[0].line_id === `${G}|${V5}|060`, "ambiguous match -> left alone");
const wrongTeam = slip(); wrongTeam.legs[1].team = "PIT";
check(/unknown line_id/.test(validateAgainstSlate(wrongTeam, slate, pre) || ""), "team mismatch -> refused");
check(allSlateLines(slate).length === 3, "slate untouched");
if (fails) { console.error(`${fails} failed`); process.exit(1); } else console.log("all passed");
