// Combo $1 minimum stake (James Dec 3 2026 10:26 PM ET).
//   cd dashboard && node tests/combo_min_stake_test.mjs      exit 0 = pass
import { validateShape, COMBO_MIN_STAKE_USD } from "../netlify/lib/slips.mjs";

const errs = [];
const t = (ok, msg) => { console.log((ok ? "ok   " : "FAIL ") + msg); if (!ok) errs.push(msg); };
const leg = { line_id: "L1", game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00-05:00",
  team: "KC", player: "Patrick Mahomes", stat: "pass att", side: "under", threshold: 39, model_p: 0.5,
  model: { model_version: "x", floor: 1, prediction: 1, ceiling: 1, td_prob: null, p_floor: 0.5, p_pred: 0.5, p_ceil: 0.5, calibration_n: 1 } };
const base = { schema_version: 1, slip_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", created_at: "2026-12-04T03:16:07.901Z",
  season: 2026, week: 13, mode: "combo", paper: false, stake_usd: 1, legs: [leg, { ...leg, line_id: "L2", player: "Matthew Stafford" }] };

t(COMBO_MIN_STAKE_USD === 1, "COMBO_MIN_STAKE_USD is 1");
t(validateShape(base) === null, "$1.00 combo is valid");
t(validateShape({ ...base, stake_usd: 1.00 }) === null, "$1.00 exact is valid");
t(validateShape({ ...base, stake_usd: 10 }) === null, "$10 combo is valid");
const half = validateShape({ ...base, stake_usd: 0.5 }) || "";
t(/stake too small/i.test(half) && /\$1/.test(half), `$0.50 combo rejected with clear $1 floor message (${half})`);
t(/stake too small/i.test(validateShape({ ...base, stake_usd: 0.99 }) || ""), "$0.99 combo rejected");
t(validateShape({ ...base, mode: "singles", stake_usd: 0.5, legs: [leg] }) === null, "$0.50 singles still allowed");
t(/above 0/.test(validateShape({ ...base, stake_usd: 0 }) || ""), "$0 still rejected as not above 0");

console.log(errs.length ? `FAILED ${errs.length}` : "COMBO MIN STAKE TESTS OK");
process.exit(errs.length ? 1 : 0);
