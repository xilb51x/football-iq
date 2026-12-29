// lib/slips.mjs 1.2 lineupGate (Dec 28 2026 MNF NYG@DET). Run: node dashboard/tests/lineup_gate_test.mjs
import { lineupGate, kickoffMs, SLIPS_LIB_VERSION, LINEUP_GATE_MIN, LINEUP_FRESH_MIN } from "../netlify/lib/slips.mjs";
let n = 0; const check = (c, m) => { if (!c) { console.error("FAIL " + m); process.exit(1); } n++; };
check(SLIPS_LIB_VERSION === "1.2" && LINEUP_GATE_MIN === 45 && LINEUP_FRESH_MIN === 20, "version and limits");
const slate = { games: [{ game_id: "2026_16_NYG_DET", away: "NYG", home: "DET", kickoff_et: "2026-12-28T20:15:00" }] };
const ko = kickoffMs("2026-12-28T20:15:00");
const slip = { legs: [{ game_id: "2026_16_NYG_DET", player: "J.J. McCarthy", stat: "pass att" }] };
const iso = ms => new Date(ms).toISOString();
const at = (minBefore) => ko - minBefore * 60000;
const L = (checkedMinBefore) => ({ games: { "2026_16_NYG_DET": { checked_at: iso(at(checkedMinBefore)) } } });
// Dec 28: last check 7:33 PM (42 min before), slip at 8:05 PM (10 min before) -> refused
check(/last checked 32 min ago/.test(lineupGate(slip, slate, L(42), at(10)) || ""), "stale check refused");
// fresh check (8:01 PM) -> allowed
check(lineupGate(slip, slate, L(14), at(10)) === null, "fresh check allowed");
// no stamp at all inside the window -> refused (fail closed)
check(/not been re-checked/.test(lineupGate(slip, slate, null, at(10)) || ""), "no stamp refused");
check(/not been re-checked/.test(lineupGate(slip, slate, { games: {} }, at(10)) || ""), "game missing refused");
// more than 45 min out: not gated
check(lineupGate(slip, slate, null, at(60)) === null, "early slip not gated");
// after kickoff: in-game legs not gated
check(lineupGate(slip, slate, null, ko + 5 * 60000) === null, "in-game not gated");
// exactly 20 min old still allowed, 21 refused
check(lineupGate(slip, slate, L(30), at(10)) === null, "20 min ok");
check(lineupGate(slip, slate, L(31), at(10)) !== null, "21 min refused");
console.log(`lineup_gate_test: ${n} checks passed`);
