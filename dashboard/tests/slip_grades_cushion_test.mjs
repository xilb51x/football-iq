// Dec 31 2026: slip grader v1.1 - leg hit rate by prop type and cushion band. Run: node dashboard/tests/slip_grades_cushion_test.mjs
import assert from "node:assert/strict";
import { gradeSlips, legCushion, slipGradeLines, SLIP_GRADES_VERSION } from "../netlify/lib/slip_grades.mjs";
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
ok(SLIP_GRADES_VERSION === "1.1", "v1.1");
const G = "2026_16_NYG_DET";
const leg = (player, stat, side, threshold, model_p, m) => ({ line_id: `${G}|${player}|${stat}|${side}|${threshold}`, game_id: G, team: "DET", player, stat, side, threshold, model_p, model: m });
const rng = { floor: 20, prediction: 60, ceiling: 120 };
ok(Math.abs(legCushion(leg("A", "rec yds", "over", 40, 0.8, rng)) - 0.2) < 1e-9, "Yes cushion");
ok(Math.abs(legCushion(leg("A", "rec yds", "under", 90.5, 0.8, rng)) - 0.3) < 1e-9, "No cushion");
ok(legCushion(leg("A", "anytime TD", "under", 1, 0.8, {})) === null, "no range -> null");
const legs = [leg("A", "rec yds", "over", 58, 0.8, rng), leg("B", "rec yds", "over", 30, 0.9, rng), leg("C", "anytime TD", "under", 1, 0.85, {})];
const row = { slip_id: "s1", created_at: "2026-12-29T01:00:00Z", paper: false, status: "settled", stake_usd: 0.5,
  slip_json: JSON.stringify({ week: 16, season: 2026, slip_id: "s1", legs }),
  result_json: { legs: [{ line_id: legs[0].line_id, won: false }, { line_id: legs[1].line_id, won: true }, { line_id: legs[2].line_id, won: true }], pnl_usd: -0.5, paper_cost_usd: 0.5 } };
const rep = gradeSlips([row], { season: 2026, week: 16 });
const band = b => rep.cushion.find(c => c.band === b);
ok(band("0-0.10").n === 1 && band("0-0.10").hit === 0, "thin leg counted as a miss");
ok(band("0.20-0.35").n === 1 && band("0.20-0.35").hit === 1, "leg with room counted as a hit");
ok(band("no range").n === 1, "TD leg in no range");
ok(rep.props.find(p => p.stat === "rec yds" && p.side === "over").n === 2, "props table counts every graded leg kind");
ok(rep.lost_legs[0].why.includes("thin cushion"), "why text tags thin cushion");
ok(slipGradeLines(rep).some(x => x.startsWith("Cushion: legs on top of our projection hit 0 of 1; legs with room hit 1 of 1")), "panel line");
console.log(`slip_grades_cushion_test: ${n} checks passed`);
