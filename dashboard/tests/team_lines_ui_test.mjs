// P2 item 6 (Dec 18 2026): team lines and game props box on the game card. Display only, never a pick button.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
const code = fs.readFileSync(new URL("../web/slips.js", import.meta.url), "utf8") + "\n" +
  fs.readFileSync(new URL("../web/app.js", import.meta.url), "utf8").replace(/boot\(\);/g, "");
function node(tag) {
  return { tag, kids: [], attrs: {}, className: "", textContent: "",
    append(...k) { for (const x of k) this.kids.push(typeof x === "string" ? { tag: "#text", textContent: x, kids: [] } : x); },
    appendChild(x) { this.kids.push(x); return x; }, setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k]; },
    hasAttribute(k) { return k in this.attrs; }, addEventListener() {}, set onclick(f) { this._click = f; }, get onclick() { return this._click; },
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } }, style: {}, dataset: {} };
}
const document = { getElementById: () => null, querySelector: () => ({ value: "combo" }), querySelectorAll: () => [],
  createElement: node, createTextNode: t => ({ tag: "#text", textContent: t, kids: [] }), addEventListener() {} };
const c = vm.createContext({ console, crypto: globalThis.crypto, document });
vm.runInContext(code, c);
vm.runInContext(`
  globalThis.result = {};
  const g = { game_id: '2026_15_MIN_SF', away: 'MIN', home: 'SF',
    team_lines: [
      { team: 'SF', stat: 'team sacks', floor: 1, prediction: 3, ceiling: 5, why: { text: 'SF sacks write-up' } },
      { team: 'SF', stat: 'team points', floor: 17, prediction: 26, ceiling: 35, why: { text: 'SF points write-up' } },
      { team: 'MIN', stat: 'team total yards', floor: 260, prediction: 330, ceiling: 400, why: { text: 'MIN yards write-up' } },
      { team: 'MIN', stat: 'pass yds', floor: 1, prediction: 2, ceiling: 3 } ],
    game_props: ['First-half leader: SF', 'Both teams kick a field goal: yes'] };
  const rows = teamLineRows(g);
  result.awayFirstThenStatOrder = rows.map(r => r.team + ' ' + r.stat).join(',') === 'MIN team total yards,SF team points,SF team sacks';
  result.unknownStatDropped = !rows.some(r => r.stat === 'pass yds');
  result.stableIds = rows[1].line_id === '2026_15_MIN_SF|team|SF|team points';
  result.numbers = rows[1].nums === '17 / 26 / 35';
  result.whyFromSlate = whyFor(rows[1], g).text === 'SF points write-up';
  const box = renderTeamLines(g);
  const flat = n => [n, ...(n.kids || []).flatMap(flat)];
  const all = flat(box);
  result.isDetailsBox = box.tag === 'details' && box.attrs['data-tl'] === g.game_id;
  result.threeWhyButtons = all.filter(n => n.tag === 'button' && /why-btn/.test(n.className)).length === 3;
  result.noPickButtons = !all.some(n => n.tag === 'button' && !/why-btn/.test(n.className));
  result.propsListed = all.filter(n => n.tag === 'li').map(n => n.textContent).join('|') === 'First-half leader: SF|Both teams kick a field goal: yes';
  result.emptyGameHasNoBox = renderTeamLines({ game_id: 'x', away: 'A', home: 'B' }) === null;
`, c);
for (const [k, v] of Object.entries(c.result)) { assert.equal(v, true, k); console.log("ok", k); }
console.log("TEAM LINES UI TESTS OK");
