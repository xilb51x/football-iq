// Small combo stakes are accepted: no floor (James Dec 3 2026 10:36 PM ET, the trade bot now sizes by stake).
//   cd dashboard && node tests/combo_small_stake_test.mjs      exit 0 = pass
import { validateShape } from "../netlify/lib/slips.mjs";
const errs = [];
const t = (ok, msg) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };
const leg = { line_id: "L1", game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00-05:00",
  team: "KC", player: "Patrick Mahomes", stat: "pass att", side: "under", threshold: 39, model_p: 0.5,
  model: { model_version: "x", floor: 1, prediction: 1, ceiling: 1, td_prob: null, p_floor: 0.5, p_pred: 0.5, p_ceil: 0.5, calibration_n: 1 } };
const base = { schema_version: 1, slip_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", created_at: "2026-12-04T03:16:07.901Z",
  season: 2026, week: 13, mode: "combo", paper: false, stake_usd: 1, legs: [leg, { ...leg, line_id: "L2", player: "Matthew Stafford" }] };
for (const s of [0.5, 0.01, 1, 10]) t(validateShape({ ...base, stake_usd: s }) === null, `$${s} combo is valid`);
t(validateShape({ ...base, stake_usd: 0 }) !== null, "$0 combo is rejected");
t(validateShape({ ...base, stake_usd: -1 }) !== null, "negative stake is rejected");
if (errs.length) { console.log("FAILED: " + errs.length); process.exit(1); }
console.log("COMBO SMALL STAKE TESTS OK");
