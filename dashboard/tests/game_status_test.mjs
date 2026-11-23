import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { statusFromScoreboard } from "../netlify/lib/game_status.mjs";
const game = (a,h,state,completed) => ({ competitions: [{ competitors: [
  { homeAway: "away", team: { abbreviation: a } }, { homeAway: "home", team: { abbreviation: h } }],
  status: { type: { state, completed, shortDetail: "Football status", odds: "never copied" } }, odds: [{}] }] });
const statuses = statusFromScoreboard({ events: [game("MIN", "SF", "in", false), game("CIN", "WSH", "pre", false),
  game("LAR", "KC", "post", true), { competitions: [] }] }, 2026, 11);
assert.equal(statuses["2026_11_MIN_SF"].state, "in");
assert.equal(statuses["2026_11_CIN_WAS"].final, false);
assert.equal(statuses["2026_11_LA_KC"].final, true);
assert.equal(JSON.stringify(statuses).includes("odds"), false);
// Exercise the exact page functions, including display-vs-send separation; no copied implementation.
const code = fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8").replace(/boot\(\);\s*$/, "");
const c = vm.createContext({ console, document: { querySelector: () => ({ value: "combo" }) } });
vm.runInContext(code, c);
vm.runInContext(`
  S.slate = { season: 2026, week: 11 };
  const now = Date.now();
  const g = { game_id: 'live', away: 'MIN', home: 'SF', kickoff_et: new Date(now - 3600e3).toISOString() };
  S.games.set('live', g);
  globalThis.result = {};
  result.liveFallback = isInProgress(g) && !isOver(g) && isLocked(g);
  g.kickoff_et = new Date(now - 5*3600e3).toISOString();
  result.overFallback = isOver(g);
  S.status.set('live', { state: 'in', final: false });
  result.overtimeVisible = !isOver(g);
  S.status.set('live', { state: 'post', final: true });
  result.finalHidden = isOver(g);
  g.kickoff_et = new Date(now + 3600e3).toISOString();
  S.status.clear();
  result.futureVisible = !isOver(g) && !isLocked(g);
  const l = { line_id:'a', game_id:'live', player:'Player A', team:'MIN', stat:'rec yds' };
  const l2 = { ...l, line_id:'b', player:'Player B' };
  const mnf = { game_id:'mnf',away:'CIN',home:'WAS',kickoff_et:new Date(now+24*3600e3).toISOString() };
  S.games.set('mnf',mnf);
  const l3={...l,line_id:'c',game_id:'mnf',team:'CIN'};
  for (const line of [l,l2,l3]) S.lines.set(line.line_id,line);
  for (const id of ['a','b','c']) S.slip.set(id,{tier:'floor',side:'over',threshold:10});
  const why=enforceRules('b');
  result.twoGamesRetained=S.slip.size===2 && S.slip.has('b') && S.slip.has('c');
  result.replacementClear=why[0].includes('Replaced Player A') && why[0].includes('one leg per game');
  g.kickoff_et=new Date(now-3600e3).toISOString();
  enforceRules();
  result.startedRemoved=S.slip.size===1 && S.slip.has('c');
  result.oneGameExplained=comboImpossible(openGames()).includes('only CIN @ WAS') && comboImpossible(openGames()).includes('Switch to Singles');
`, c);
for (const [k,v] of Object.entries(c.result)) { assert.equal(v,true,k); console.log('ok', k); }
console.log("GAME STATUS TESTS OK");
