// node tests/chance_v2_test.mjs   exit 0 = pass. Chance v2 (Dec 21 2026): app.js pAtLeast reads line.chance_at, and the
// slip intake (netlify/lib/slips.mjs) computes model_p from the same ladder, same numbers.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { chanceAt as serverChanceAt, applySlateModel, chanceWindow, validateShape, CHANCE_AT_MAX } from "../netlify/lib/slips.mjs";

const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "../web/app.js"), "utf8");
const grab = (re, label) => { const m = src.match(re); if (!m) throw new Error("could not extract " + label); return m[0]; };
const pieces = [
  grab(/function chanceAt\([^)]*\) \{[\s\S]*?\n\}/, "chanceAt"),
  grab(/const hasChance = [^;]+;/, "hasChance"),
  grab(/function pAtLeast\([^)]*\) \{[\s\S]*?\n\}/, "pAtLeast"),
  grab(/function clamp\([^)]*\) \{[^}]+\}/, "clamp"),
].join("\n");
const api = new Function("calFor", "tdAtLeast", `"use strict"; ${pieces}; return { chanceAt, pAtLeast, hasChance };`)(
  () => ({ p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15 }), () => 0.42);

let fails = 0;
const t = (ok, m) => { console.log((ok ? "ok   " : "FAIL ") + m); if (!ok) fails++; };
const near = (a, b) => Math.abs(a - b) < 1e-9;
const lad = [[5, 0.95], [10, 0.8], [15, 0.6], [20, 0.4], [25, 0.2], [30, 0.01]];
const line = { stat: "rec yds", floor: 8, prediction: 18, ceiling: 30, chance_at: lad };

t(near(api.pAtLeast(line, 10), 0.8), "reads the ladder at a listed step");
t(near(api.pAtLeast(line, 12.5), 0.7), "straight line between two steps");
t(near(api.pAtLeast(line, 0), 0.99), "0 or less: 99%");
t(near(api.pAtLeast(line, 2.5), 0.975), "below the first step: line from 100% at 0");
t(near(api.pAtLeast(line, 60), 0.01), "past the last step: last chance (1%)");
t(near(api.pAtLeast({ ...line, chance_at: undefined }, 18), 0.5), "no chance_at: old curve (prediction = p_pred)");
t(near(api.pAtLeast({ ...line, chance_at: [] }, 18), 0.5), "empty chance_at: old curve");
const tdLad = [[1, 0.31], [2, 0.06], [3, 0.01]];
t(near(api.pAtLeast({ stat: "anytime TD", td_prob: 0.05, chance_at: tdLad }, 1), 0.31), "anytime TD reads its ladder (v2.1)");
t(near(api.pAtLeast({ stat: "anytime TD", td_prob: 0.05, chance_at: tdLad }, 2), 0.06), "anytime TD 2+ from the ladder");
t(api.pAtLeast({ stat: "anytime TD", td_prob: 0.3, chance_at: tdLad }, 4) === 0.42, "anytime TD past 3: old td_prob path");
t(api.pAtLeast({ stat: "anytime TD", td_prob: 0.3 }, 1) === 0.42, "anytime TD without a ladder keeps td_prob");
let same = true;
for (const x of [0, 1, 2.5, 5, 7, 10, 12.5, 22, 30, 31, 99]) same = same && near(api.chanceAt(lad, x), serverChanceAt(lad, x));
t(same, "page and slip intake read the ladder the same way");

// slip intake: model_p comes from the slate line's chance_at
const slate = { calibration: { "rec yds": { p_floor: 0.8, p_pred: 0.5, p_ceil: 0.15, n: 100 } },
  games: [{ game_id: "2030_01_AAA_BBB", kickoff_et: "2030-01-01T13:00:00", model_version: "mv" }],
  lines: [{ line_id: "L1", game_id: "2030_01_AAA_BBB", team: "AAA", player: "P", stat: "rec yds", floor: 8, prediction: 18, ceiling: 30, chance_at: lad },
          { line_id: "L2", game_id: "2030_01_AAA_BBB", team: "AAA", player: "Q", stat: "rec yds", floor: 8, prediction: 18, ceiling: 30 }] };
const leg = (id, side, th) => ({ line_id: id, game_id: "2030_01_AAA_BBB", kickoff_et: "x", team: "AAA", player: "P", stat: "rec yds", side, threshold: th, model_p: 0.5, model: {} });
slate.lines.push({ line_id: "T1", game_id: "2030_01_AAA_BBB", team: "AAA", player: "P", stat: "anytime TD", td_prob: 0.05, chance_at: tdLad });
const tdLeg = { ...leg("T1", "under", 1), stat: "anytime TD" };
const slip = applySlateModel({ legs: [leg("L1", "over", 20), leg("L1", "under", 10), leg("L2", "over", 18), tdLeg] }, slate);
t(near(slip.legs[3].model_p, 0.69), "intake: anytime TD No = 1 - 31% from its ladder, not td_prob");
t(near(slip.legs[0].model_p, 0.4), "intake: Over 20 = 40% from chance_at");
t(near(slip.legs[1].model_p, 0.2), "intake: Under 10 = 1 - 80%");
t(near(slip.legs[2].model_p, 0.5), "intake: line without chance_at keeps the old curve");
// Dec 22 2026: the leg carries the ladder points around its threshold so the trade bot prices a snapped strike the same way
t(JSON.stringify(slip.legs[0].model.chance_at) === JSON.stringify([[10, 0.8], [15, 0.6], [20, 0.4], [25, 0.2], [30, 0.01]]),
  "intake: Over 20 leg carries chance_at from 14 to 26 plus one point each side");
t(JSON.stringify(slip.legs[1].model.chance_at) === JSON.stringify([[0 + 5, 0.95], [10, 0.8], [15, 0.6], [20, 0.4]]),
  "intake: Under 10 leg carries chance_at 4 to 16 plus one point each side");
t(JSON.stringify(slip.legs[3].model.chance_at) === JSON.stringify(tdLad), "intake: anytime TD leg carries its 1-3 TD ladder");
t(!("chance_at" in slip.legs[2].model), "intake: line without chance_at adds none");
let match = true;
for (const l of slip.legs.slice(0, 2)) for (const x of [l.threshold - 5, l.threshold, l.threshold + 5])
  match = match && near(serverChanceAt(l.model.chance_at, x), serverChanceAt(lad, x));
t(match, "the leg's window reads the same chance as the full ladder at a snap of up to 5");
const longLad = Array.from({ length: 60 }, (_, i) => [i + 1, Math.max(0.01, 1 - i / 60)]);
const w = chanceWindow(longLad, 30);
t(w.length === 13 && w[0][0] === 24 && w[12][0] === 36, "count stat: window keeps 24..36 for threshold 30");
const wide = chanceWindow(longLad.map(([x, p]) => [x / 10, p]), 3);
t(wide.length === CHANCE_AT_MAX && wide.some(r => r[0] === 3), "window capped at CHANCE_AT_MAX points around the threshold");
const shaped = { schema_version: 1, slip_id: "abcdefgh-1234", created_at: "2030-01-01T00:00:00Z", season: 2030, week: 1, mode: "combo",
  paper: true, stake_usd: 1, legs: [{ ...slip.legs[0], kickoff_et: "2030-01-01T13:00:00", model: { ...slip.legs[0].model, model_version: "mv" } }] };
t(validateShape(shaped) === null, "a stored leg with model.chance_at passes the intake schema check");
t(/chance_at/.test(validateShape({ ...shaped, legs: [{ ...shaped.legs[0], model: { ...shaped.legs[0].model, chance_at: [[1, "x", 3]] } }] }) || ""),
  "a bad chance_at is refused");
process.exit(fails ? 1 : 0);
