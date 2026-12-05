// node tests/why_coverage_test.mjs   exit 0 = pass
// Every line the dashboard shows has its own "Why these numbers" write-up (published lines, full-distribution lines, anytime TD,
// game winner / spread / total), even when the publish attached none. Fails (and names them) if any line has no write-up.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

const code = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8").replace(/boot\(\);/g, "");
const c = vm.createContext({ console, document: { getElementById: () => null, querySelector: () => ({ value: "combo" }) } });
vm.runInContext(code, c);
const sample = JSON.parse(fs.readFileSync(new URL("../web/sample/slate.sample.json", import.meta.url), "utf8"));

const game = { game_id: "2026_13_CIN_CLE", away: "CIN", home: "CLE", winner: "CIN", margin: 6.6, total_pts: 45.3, bets: [] };
const extra = [
  { line_id: "a|dist|CLE|dylan-sampson|anytime TD", game_id: game.game_id, team: "CLE", player: "Dylan Sampson", stat: "anytime TD", td_prob: 0.1349, floor: null, prediction: null, ceiling: null },
  { line_id: "a|dist|CLE|dylan-sampson|rush yds", game_id: game.game_id, team: "CLE", player: "Dylan Sampson", stat: "rush yds", floor: 3, prediction: 12, ceiling: 20, sendable: false, role_uncertain: true },
  { line_id: "a|published|1", game_id: game.game_id, team: "CIN", player: "Chase Brown", stat: "rush att", floor: 3, prediction: 5, ceiling: 8 },
  { line_id: "a|published|td", game_id: game.game_id, team: "CIN", player: "Ja'Marr Chase", stat: "anytime TD", td_prob: 0.52, lower_prob: true },
];
const slate = { ...sample, games: [...(sample.games || []), game], lines: [...(sample.lines || []).map(l => { const x = { ...l }; delete x.why; return x; }), ...extra],
  calibration: { ...(sample.calibration || {}), "rush yds": { p_floor: 0.74, p_pred: 0.52, p_ceil: 0.17, n: 88, source: "graded" } } };
vm.runInContext("S.slate = " + JSON.stringify(slate) + ";", c);
const gameById = new Map(slate.games.map(g => [g.game_id, g]));

let total = 0;
const missing = [];
for (const l of slate.lines) {
  total++;
  const g = gameById.get(l.game_id) || game;
  const w = c.whyFor(l, g);
  if (!w || !w.text || w.text.length < 80) missing.push(`${l.player} ${l.stat}`);
  else {
    assert.ok(w.math && "flag" in w.math, `math state on ${l.player} ${l.stat}`);
    assert.ok(w.text.split("\n")[0].includes(l.player.split(" ")[0]), `write-up is about this player: ${l.player} ${l.stat}`);
    if (l.stat === "anytime TD") {
      assert.ok(w.text.includes("100% −"), "TD write-up says No = 100% minus Yes");
      assert.ok(w.text.includes("Strong No"), "TD write-up explains the Strong No label");
    } else {
      assert.ok(/Floor .* Prediction .* Ceiling/.test(w.text), "stat write-up gives floor, prediction, ceiling");
    }
  }
}
for (const g of gameById.values()) {
  for (const stat of ["game winner", "spread", "total pts"]) {
    total++;
    const w = c.whyFor({ line_id: `${g.game_id}|game|${stat}|why`, game_id: g.game_id, stat, kind: "game" }, g);
    if (!w || !w.text || !w.text.includes("100%")) missing.push(`${g.away}@${g.home} ${stat}`);
  }
}
console.log(`COVERAGE: ${total - missing.length}/${total} lines and game-bet groups have a write-up`);
assert.deepEqual(missing, [], "lines with no write-up: " + missing.join(", "));

// The TD fallback must reproduce the exact Poisson inverse, not an invented number.
const td = c.whyFor(extra[0], game);
assert.ok(td.text.includes("0.145"), "expected TDs = -ln(1-0.1349) = 0.145");
assert.ok(td.text.includes("87%") && td.text.includes("Strong No"), "87% No is labelled Strong No");
assert.equal(c.whyFlag({ math: { flag: "break" } }).text, "math doesn't add up yet");
assert.equal(c.whyFlag({ math: { flag: "gap" } }).cls, "gap");
assert.equal(c.whyFlag({ math: { flag: null } }), null);
console.log("ok");
