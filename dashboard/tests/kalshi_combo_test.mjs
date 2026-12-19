// node dashboard/tests/kalshi_combo_test.mjs : Kalshi combo check (dashboard/web/kalshi_combo.js)
import fs from "node:fs"; import assert from "node:assert/strict";
new Function(fs.readFileSync(new URL("../web/kalshi_combo.js", import.meta.url), "utf8"))();
const { comboConflicts, comboFilter, KALSHI_COMBO_VERSION } = globalThis.__FIQ_COMBO;
let n = 0; const ok = (c, m) => { assert.ok(c, m); n++; };
const leg = (player, stat, side, threshold, team = "CHI", game_id = "2026_15_CHI_BUF") => ({ player, team, stat, side, threshold, game_id });
ok(KALSHI_COMBO_VERSION === "1.1", "kalshi_combo v1.1");
// the two slips Kalshi refused on Dec 19 2026 (duplicated_legs)
const swift = [leg("D'Andre Swift", "rush+rec yds", "under", 120), leg("Khalil Shakir", "rec yds", "under", 80, "BUF"),
  leg("D'Andre Swift", "rec yds", "under", 60), leg("D'Andre Swift", "receptions", "under", 7), leg("D'Andre Swift", "rush yds", "under", 40)];
const cs = comboConflicts(swift);
ok(cs.length && cs.some(c => c.code === "duplicated_legs" && c.i === 0), "Swift U60 rec yds + U40 rush yds already decide U120 rush+rec (duplicated_legs)");
ok(/already guarantee D'Andre Swift fewer than 120 rush\+rec yds/.test(cs.find(c => c.i === 0).text), "message names the legs like Kalshi does");
const ek = [leg("Austin Ekeler", "rush+rec yds", "under", 80, "WAS", "g2"), leg("Austin Ekeler", "rec yds", "under", 25, "WAS", "g2"), leg("Austin Ekeler", "rush yds", "under", 40, "WAS", "g2")];
ok(comboConflicts(ek).some(c => c.code === "duplicated_legs" && c.i === 0), "Ekeler U25 rec + U40 rush already decide U80 rush+rec");
// filter keeps the first legs, drops the one that closes the loop
const f = comboFilter(swift);
ok(f.dropped.length === 1 && f.dropped[0] === swift[4] && comboConflicts(f.kept).length === 0, "filter drops Swift U40 rush yds (the leg that makes it a duplicate)");
// not decided: wide enough sum stays valid
ok(comboConflicts([leg("A", "rush+rec yds", "under", 120), leg("A", "rec yds", "under", 60), leg("A", "rush yds", "under", 70)]).length === 0, "59 + 69 can still reach 120: allowed");
// overs: 60+ rec and 60+ rush guarantee 120+ rush+rec
ok(comboConflicts([leg("A", "rec yds", "over", 60), leg("A", "rush yds", "over", 60), leg("A", "rush+rec yds", "over", 120)]).some(c => c.i === 2 && c.code === "duplicated_legs"), "60+ rec and 60+ rush already guarantee 120+ rush+rec");
// conflicting: 100+ rec yds with fewer than 80 rush+rec can't both win
ok(comboConflicts([leg("A", "rec yds", "over", 100), leg("A", "rush+rec yds", "under", 80)]).some(c => c.code === "conflicting_leg_outcomes"), "100+ rec yds vs under 80 rush+rec: conflicting_leg_outcomes");
// completions vs attempts
ok(comboConflicts([leg("Q", "pass att", "under", 25), leg("Q", "completions", "under", 26)]).some(c => c.i === 1 && c.code === "duplicated_legs"), "fewer than 25 attempts already guarantees fewer than 26 completions");
ok(comboConflicts([leg("Q", "pass att", "under", 25), leg("Q", "completions", "over", 26)]).some(c => c.code === "conflicting_leg_outcomes"), "26+ completions can't happen on fewer than 25 attempts");
ok(comboConflicts([leg("Q", "pass att", "under", 36), leg("Q", "completions", "under", 26)]).length === 0, "U36 att + U26 cmp is fine");
ok(comboConflicts([leg("Q", "pass TD", "over", 2), leg("Q", "completions", "under", 2)]).some(c => c.code === "conflicting_leg_outcomes"), "2+ pass TD needs 2+ completions");
// zero links: no catch -> no receiving yards
ok(comboConflicts([leg("W", "receptions", "under", 1), leg("W", "rec yds", "under", 25)]).some(c => c.code === "duplicated_legs"), "0 catches already guarantees fewer than 25 rec yds");
ok(comboConflicts([leg("W", "receptions", "under", 7), leg("W", "rec yds", "under", 60)]).length === 0, "U7 rec + U60 rec yds is fine (Swift's two other legs)");
// different players never clash; same name on another team is another player
ok(comboConflicts([leg("A", "rec yds", "under", 60), leg("A", "rush yds", "under", 40), leg("B", "rush+rec yds", "under", 120)]).length === 0, "other players don't decide each other");
ok(comboConflicts([leg("A", "rec yds", "under", 60, "CHI"), leg("A", "rush yds", "under", 40, "CHI"), leg("A", "rush+rec yds", "under", 120, "BUF")]).length === 0, "same name on the other team is another player");
// game lines: one winner-or-spread leg per game
ok(comboConflicts([{ player: "BUF", stat: "game winner", side: "over", threshold: 1, game_id: "g" }, { player: "BUF", stat: "spread", side: "over", threshold: 4.5, game_id: "g" }]).length === 1, "winner + spread on one game is refused");
// Quick-slip pick shape {line, side, t}
ok(comboConflicts([{ line: { player: "A", team: "T", stat: "rec yds", game_id: "g" }, side: "under", t: 60 },
  { line: { player: "A", team: "T", stat: "rush yds", game_id: "g" }, side: "under", t: 40 },
  { line: { player: "A", team: "T", stat: "rush+rec yds", game_id: "g" }, side: "under", t: 120 }]).length >= 1, "works on Quick-slip picks too");
// ---- v1.1: same player + same category blocked; same player + different categories allowed; anytime TD multi-TD rules
ok(comboConflicts([leg("R", "rush yds", "over", 20), leg("R", "rush yds", "under", 100)]).some(c => c.code === "duplicated_legs" && c.i === 1), "same player same category (O20 + U100 rush yds) is refused");
ok(comboFilter([leg("R", "rush yds", "over", 20), leg("R", "rush yds", "under", 100)]).kept.length === 1, "comboFilter keeps 1 leg for same player + same category");
ok(comboConflicts([leg("R", "rush yds", "over", 20), leg("R", "rec yds", "over", 30), leg("R", "anytime TD", "over", 1)]).length === 0, "same player across different categories (rush yds + rec yds + anytime TD) is allowed");
ok(comboConflicts([leg("R", "anytime TD", "over", 2), leg("R", "anytime TD", "over", 1)]).some(c => c.code === "duplicated_legs"), "2+ TD already guarantees 1+ TD");
ok(comboConflicts([leg("R", "anytime TD", "under", 1), leg("R", "anytime TD", "over", 2)]).some(c => c.code === "conflicting_leg_outcomes"), "No 1+ TD rules out 2+ TD");
ok(comboConflicts([leg("R", "anytime TD", "over", 1), leg("R", "anytime TD", "under", 2)]).some(c => c.code === "duplicated_legs"), "1+ TD Yes and 2+ TD No are the same player's anytime TD category");
console.log(`kalshi_combo_test: ${n} checks passed`);
