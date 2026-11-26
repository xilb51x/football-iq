// node tests/max_combo_price_test.mjs   exit 0 = pass. Optional slip field max_combo_price (t161, trade bot v2.2 live combos).
import { validateShape } from "../netlify/lib/slips.mjs";
const leg = { line_id: "L1", game_id: "G", kickoff_et: "2030-01-01T13:00:00", team: "T", player: "P", stat: "rush yds", side: "over", threshold: 10, model_p: 0.6, model: { floor: 5, prediction: 10, ceiling: 20 } };
const base = { schema_version: 1, slip_id: "abcdef12-3456", created_at: new Date().toISOString(), season: 2026, week: 11, mode: "combo", paper: false, stake_usd: 10, legs: [leg, { ...leg, line_id: "L2", game_id: "H" }] };
let fails = 0; const t = (ok, m) => { console.log((ok ? "ok   " : "FAIL ") + m); if (!ok) fails++; };
t(validateShape(base) === null, "no max_combo_price: still valid");
const many = Array.from({ length: 13 }, (_, i) => ({ ...leg, line_id: "L" + (i + 1), game_id: "G" + i }));
t(validateShape({ ...base, legs: many }) === null, "13 unique legs accepted (no max-legs cap)");
t(validateShape({ ...base, legs: Array.from({ length: 20 }, (_, i) => ({ ...leg, line_id: "L" + (i + 1), game_id: "G" + i })) }) === null, "20 unique legs accepted (no max-legs cap)");
t(validateShape({ ...base, max_combo_price: 0.35 }) === null, "0.35 accepted");
for (const bad of [0, 1, -0.1, 1.5, "0.3", null, NaN]) t(/max_combo_price/.test(validateShape({ ...base, max_combo_price: bad }) || ""), `rejects ${String(bad)}`);
t(/only for combo/.test(validateShape({ ...base, mode: "singles", max_combo_price: 0.3 }) || ""), "rejected on singles");
process.exit(fails ? 1 : 0);
