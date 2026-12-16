// Football IQ dashboard: QUICK SLIPS (James, Dec 16 2026). One tap fills a new slip from the model's own chances.
// Loaded after app.js (uses its globals: S, F, $, el, legP, liveStrikesFor, isOver, isLocked, isGameLine) and slips.js
// (createSlip, snapOf, touch, toast). The pure part, autoBuild(), has no DOM and is unit-tested (tests/autoslip_test.mjs).
//
// Rules:
//  * Chances are our model's own (legP = football data only). Kalshi is used ONLY to check that a strike is listed, so every
//    leg is one the market will take. Prices are never read. If the Kalshi list has not loaded, nothing is built.
//  * Scope: every upcoming game, or only the game picked in the game filter (single-game tab).
//  * Tiers by our chance for that leg: High >= 78%, Medium 55-78%, Low (upside, toward the ceiling) 30-55%.
//  * Stacks: game-script combos that tend to happen together (shootout, lopsided game, bad weather). The combined chance shown
//    multiplies the legs as if independent; stacked legs move together, so the real chance of a stack is usually higher.
"use strict";

const AUTO_TIERS = {
  high: { lo: 0.78, hi: 1.01, legs: 4, label: "High chance", pick: "max_thr" },
  medium: { lo: 0.55, hi: 0.78, legs: 3, label: "Medium", pick: "near", target: 0.66 },
  low: { lo: 0.30, hi: 0.55, legs: 2, label: "Low (upside)", pick: "max_p" },
};
const AUTO_STATS = new Set(["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds"]);
const AUTO_MAX_PER_GAME = 2;   // all-games mode: spread legs over games

// weather from the game write-up text (the publish writes e.g. "49°F, very windy, 73-96% chance of light rain")
function autoWeather(g) {
  const t = String((g && g.why && g.why.text) || (g && g.why) || "");
  if (/\bdome\b|played indoors|retractable roof closed/i.test(t)) return { bad: false, why: "indoors" };
  const fc = (t.match(/[^\n]*-?\d+°F[^\n]*/) || [""])[0];   // the forecast sentence only (other lines mention "rain or snow" generically)
  if (!fc) return { bad: false, why: "" };
  const why = [];
  if (/very windy|strong wind|high wind|gale/i.test(fc)) why.push("very windy");
  const m = [...fc.matchAll(/(\d+)(?:-(\d+))?% chance of ([a-z ]*?)(rain|snow|thunderstorm|showers|sleet)/gi)];
  for (const x of m) { const hi = Number(x[2] || x[1]); if (hi >= 60) { why.push(`${hi}% chance of ${x[4].toLowerCase()}`); break; } }
  const temp = fc.match(/(-?\d+)°F/);
  if (temp && Number(temp[1]) <= 25) why.push(`${temp[1]}°F`);
  return { bad: why.length > 0, why: why.join(", ") };
}

// every listed-strike leg for one line: [{line, t, p}]; null = Kalshi list not loaded
function autoCands(l, strikesFor, pFor) {
  const ks = strikesFor(l);
  if (ks === undefined) return null;
  const out = [];
  for (const t of ks || []) {
    const p = pFor(l, "over", t);
    if (p != null && isFinite(p)) out.push({ line: l, t: Number(t), p });
  }
  return out;
}
function choose(cands, tier) {
  const c = cands.filter(x => x.p >= tier.lo && x.p < tier.hi);
  if (!c.length) return null;
  if (tier.pick === "max_thr") return c.reduce((a, b) => (b.t > a.t ? b : a));
  if (tier.pick === "max_p") return c.reduce((a, b) => (b.p > a.p ? b : a));
  return c.reduce((a, b) => (Math.abs(b.p - tier.target) < Math.abs(a.p - tier.target) ? b : a));
}

function autoBuild(o) {
  const { lines, games, strikesFor, pFor, gameId = "", now = Date.now(), isOver = () => false, isLocked = () => false } = o;
  const scope = [...games].filter(g => g && (gameId ? g.game_id === gameId && !isOver(g) : !isLocked(g) && !isOver(g)));
  const gids = new Set(scope.map(g => g.game_id));
  const res = { scope: gameId ? "game" : "all", games: scope.length, ready: true, tiers: {}, stacks: [], note: "" };
  if (!scope.length) { res.note = gameId ? "That game is over." : "No upcoming games."; return res; }
  const byLine = new Map();
  for (const l of lines) {
    if (!gids.has(l.game_id) || !AUTO_STATS.has(l.stat) || l.sendable === false || l.role_uncertain === true) continue;
    const c = autoCands(l, strikesFor, pFor);
    if (c === null) { res.ready = false; res.note = "Kalshi market list is still loading, so the market check can't run yet."; return res; }
    if (c.length) byLine.set(l, c);
  }
  // ---- tiers
  for (const [name, tier] of Object.entries(AUTO_TIERS)) {
    const picks = [];
    for (const [, c] of byLine) { const x = choose(c, tier); if (x) picks.push(x); }
    picks.sort((a, b) => b.p - a.p || b.t - a.t);
    const legs = [], players = new Set(), perGame = new Map();
    for (const x of picks) {
      const pk = `${x.line.team}|${x.line.player}`;
      if (players.has(pk)) continue;
      if (!gameId && (perGame.get(x.line.game_id) || 0) >= AUTO_MAX_PER_GAME) continue;
      legs.push(x); players.add(pk); perGame.set(x.line.game_id, (perGame.get(x.line.game_id) || 0) + 1);
      if (legs.length >= tier.legs) break;
    }
    if (legs.length >= 2) res.tiers[name] = { label: tier.label, legs, p: legs.reduce((a, x) => a * x.p, 1) };
  }
  // ---- stacks (per game, football logic)
  const lineFor = (g, team, stat, rank = 0) => [...byLine.keys()].filter(l => l.game_id === g.game_id && l.team === team && l.stat === stat)
    .sort((a, b) => (b.prediction || 0) - (a.prediction || 0))[rank] || null;
  const pickIn = (l, lo, hi, prefer = "max_thr") => l && choose(byLine.get(l) || [], { lo, hi, pick: prefer }) || null;
  const cands = [];
  for (const g of scope) {
    const fav = g.winner, dog = fav === g.home ? g.away : g.home, wx = autoWeather(g);
    if (wx.bad) {
      const legs = [pickIn(lineFor(g, g.home, "rush att"), 0.55, 1.01), pickIn(lineFor(g, g.away, "rush att"), 0.55, 1.01),
        pickIn(lineFor(g, g.home, "INT"), 0.40, 1.01, "max_p"), pickIn(lineFor(g, g.away, "INT"), 0.40, 1.01, "max_p")].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "weather", game: g, label: `Bad weather (${wx.why}): run more, more INTs`, legs });
    }
    if (g.total_pts != null && g.total_pts >= 47 && !wx.bad) {
      const q1 = lineFor(g, fav, "pass yds"), w1 = lineFor(g, fav, "rec yds"), q2 = lineFor(g, dog, "pass yds"), w2 = lineFor(g, dog, "rec yds");
      const legs = [pickIn(q1, 0.30, 0.60, "max_p"), pickIn(w1, 0.30, 0.60, "max_p"), pickIn(q2, 0.45, 0.80, "near"), pickIn(w2, 0.45, 0.80, "near")].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "shootout", game: g, label: `Shootout (${Math.round(g.total_pts)} projected points): QB + top WR ceilings`, legs });
    }
    if (g.margin != null && Math.abs(g.margin) >= 6) {
      const legs = [pickIn(lineFor(g, fav, "rush att"), 0.55, 1.01), pickIn(lineFor(g, dog, "pass att"), 0.55, 1.01),
        pickIn(lineFor(g, dog, "receptions"), 0.55, 1.01)].filter(Boolean);
      if (legs.length >= 2) cands.push({ kind: "script", game: g, label: `${fav} by ${Math.round(Math.abs(g.margin))}: ${fav} runs it, ${dog} throws`, legs });
    }
  }
  for (const c of cands) c.p = c.legs.reduce((a, x) => a * x.p, 1);
  // best stack of each kind (in single-game mode: every stack that game has)
  const best = new Map();
  for (const c of cands.sort((a, b) => b.p - a.p)) if (!best.has(c.kind)) best.set(c.kind, c);
  res.stacks = [...best.values()];
  return res;
}

// ---------- page ----------
function autoRun(kind) {
  const r = autoBuild({ lines: [...S.lines.values()].filter(l => !isGameLine(l)), games: [...S.games.values()],
    strikesFor: liveStrikesFor, pFor: legP, gameId: F.game || "", isOver, isLocked });
  if (!r.ready || r.note) { toast(r.note || "Nothing to build.", true); return; }
  const where = r.scope === "game" ? (() => { const g = S.games.get(F.game); return g ? `${g.away}@${g.home}` : "this game"; })() : "all games";
  const made = [];
  const fill = (name, legs, p) => {
    const sl = createSlip(name); if (!sl) return;
    sl.legs = legs.map(x => snapOf(x.line, "over", x.t, "over"));
    touch(sl, { board: true }); made.push(`${name} (${legs.length} legs, model ${Math.round(p * 100)}%)`);
  };
  if (kind === "stack") {
    if (!r.stacks.length) { toast(`No game-script stack with Kalshi markets in ${where} right now.`, true); return; }
    for (const s of r.stacks) fill(`Stack: ${s.label.split(":")[0]} ${s.game.away}@${s.game.home}`, s.legs, s.p);
  } else {
    const t = r.tiers[kind];
    if (!t) { toast(`Not enough ${AUTO_TIERS[kind].label.toLowerCase()} legs with Kalshi markets in ${where}.`, true); return; }
    fill(`${t.label} · ${where}`, t.legs, t.p);
  }
  if (made.length) toast(`Made ${made.join("; ")}. Every leg is a listed Kalshi strike.`);
}
function autoRender() {
  const box = $("quickSlips"); if (!box) return;
  const g = F.game && S.games.get(F.game);
  const scope = box.querySelector(".qs-scope");
  if (scope) scope.textContent = g ? `Using ${g.away} @ ${g.home} only` : "Using every upcoming game";
}
function autoInit() {
  const box = $("quickSlips"); if (!box) return;
  for (const b of box.querySelectorAll("button[data-auto]")) b.addEventListener("click", () => { autoRender(); autoRun(b.dataset.auto); });
  autoRender();
  document.addEventListener("click", () => setTimeout(autoRender, 0), true);   // follow the game filter chips
}
if (typeof document !== "undefined" && typeof S !== "undefined") autoInit();
globalThis.__FIQ_AUTO = { autoBuild, autoWeather, AUTO_TIERS };
