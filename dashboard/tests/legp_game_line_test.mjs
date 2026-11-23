// node tests/legp_game_line_test.mjs   exit 0 = pass
// Game lines must use model_p (clamp when finite, null otherwise) and never fall through to pAtLeast().
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const src = readFileSync(join(dirname(fileURLToPath(import.meta.url)), "../web/app.js"), "utf8");

function extract(re, label) {
  const m = src.match(re);
  if (!m) throw new Error("could not extract " + label);
  return m[0];
}

const pieces = [
  extract(/const GAME_STATS = new Set\([^;]+;/, "GAME_STATS"),
  extract(/const isGameLine = [^;]+;/, "isGameLine"),
  extract(/function clamp\([^)]*\) \{[^}]+\}/, "clamp"),
  extract(/function legP\([^)]*\) \{[\s\S]*?\n\}/, "legP"),
].join("\n");

let calledPAtLeast = 0;
const api = new Function("pAtLeast", `"use strict";
  ${pieces}
  return { clamp, isGameLine, GAME_STATS, legP };
`)((...args) => {
  calledPAtLeast++;
  throw new Error("pAtLeast should not be called for game lines: " + JSON.stringify(args));
});
const { clamp, isGameLine, GAME_STATS, legP } = api;

let n = 0, failed = 0;
function t(cond, msg) {
  n++;
  if (!cond) { failed++; console.error("FAIL", msg); }
}

const game = (model_p, extra = {}) => ({ kind: "game", stat: "spread", model_p, ...extra });

t(GAME_STATS.has("spread") && isGameLine(game(0.5)), "spread is a game line");
t(legP(game(0.62), "under", 4.5) === clamp(0.62), "finite model_p is clamped");
t(legP(game(0), "under", 4.5) === 0.01, "model_p 0 clamps to 0.01");
t(legP(game(1), "over", 4.5) === 0.99, "model_p 1 clamps to 0.99");
t(legP(game(null), "under", 4.5) === null, "null model_p -> null");
t(legP(game(undefined), "under", 4.5) === null, "undefined model_p -> null");
t(legP(game(Number.NaN), "under", 4.5) === null, "NaN model_p -> null");
t(legP(game(Infinity), "under", 4.5) === null, "Infinity model_p -> null");
t(legP(game("nope"), "under", 4.5) === null, "non-numeric model_p -> null");
t(calledPAtLeast === 0, "pAtLeast was not called for game lines");

const player = { kind: "player", stat: "pass att", floor: 20, prediction: 30, ceiling: 40 };
const before = calledPAtLeast;
try { legP(player, "under", 30); } catch { /* pAtLeast stub throws; expected for player lines */ }
t(calledPAtLeast > before, "player lines still use pAtLeast");

if (failed) { console.error(`${failed}/${n} failed`); process.exit(1); }
console.log(`${n} passed`);
