// tools/quickslip_split.mjs v1.0 (Dec 19 2026): Yes / No split of each Quick slip tier on real data, read-only.
// Usage: node tools/quickslip_split.mjs <slate.json> <kalshi-strikes.json> [game_id]
//   slate.json = the live dashboard data/slate.json; kalshi-strikes.json = the /api/kalshi-strikes body (strike lists only).
// Loads the dashboard's own code (kalshi_combo.js, slips.js, app.js, autoslip.js) in a sandbox, so the numbers are what the
// page would build. Prints counts only; no prices, no network, no secrets.
import fs from "node:fs"; import vm from "node:vm";
const [slateF, strikesF, gameId = ""] = process.argv.slice(2);
if (!slateF || !strikesF) { console.error("usage: node tools/quickslip_split.mjs <slate.json> <kalshi-strikes.json> [game_id]"); process.exit(2); }
const rd = f => fs.readFileSync(new URL(`../dashboard/web/${f}`, import.meta.url), "utf8");
const document = { getElementById: () => null, querySelector: () => null, querySelectorAll: () => [],
  createElement: () => ({ append() {}, setAttribute() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {}, dataset: {} }), createTextNode: t => ({ textContent: t }), addEventListener() {} };
const c = vm.createContext({ console, crypto: globalThis.crypto, document, localStorage: { getItem: () => "", setItem() {}, removeItem() {} }, fetch: async () => ({ ok: false, status: 500 }) });
vm.runInContext(rd("kalshi_combo.js") + "\n" + rd("slips.js") + "\n" + rd("app.js").replace(/boot\(\);/g, "") + "\n" + rd("autoslip.js"), c);
c.__slate = JSON.parse(fs.readFileSync(slateF, "utf8")); c.__mk = JSON.parse(fs.readFileSync(strikesF, "utf8")); c.__gid = gameId;
const out = vm.runInContext(`(() => {
  S.slate = __slate;
  for (const g of S.slate.games || []) S.games.set(g.game_id, g);
  for (const l of S.slate.lines || []) if (S.games.has(l.game_id) && !isGameLine(l)) S.lines.set(l.line_id, l);
  S.markets = __mk; S.marketsState = "ready";
  const r = __FIQ_AUTO.autoBuild({ lines: [...S.lines.values()].filter(l => !isGameLine(l)), games: [...S.games.values()],
    strikesFor: liveStrikesFor, pFor: legP, gameId: __gid, isOver, isLocked, marketsState: "ready" });
  const row = (name, legs) => { const y = legs.filter(x => x.side === "over").length; return name + ": " + legs.length + " legs, " + y + " Yes / " + (legs.length - y) + " No"; };
  const lines = ["autoslip " + __FIQ_AUTO.AUTO_VERSION + ", scope " + (__gid || "all upcoming games") + ", " + r.games + " games" + (r.note ? " (" + r.note + ")" : "")];
  for (const [k, t] of Object.entries(r.tiers)) lines.push(row(k, t.legs));
  for (const s of r.stacks) lines.push(row("stack " + s.kind + " " + s.game.away + "@" + s.game.home, s.legs));
  return lines.join("\\n");
})()`, c);
console.log(out);
