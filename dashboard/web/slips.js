// Football IQ dashboard: QUEUED SLIPS. Loaded before app.js (shares its globals: S, $, el, legP, isOver, ...).
// A list of draft slips, each with its own name, legs, mode, paper/live and stake. They are kept on the server
// (/api/slip-draft, netlify/functions/slip_draft.mts, Netlify Blobs) so phone, desktop and a bot share them; this device keeps a copy
// in local storage and works offline. The server copy wins when it changed somewhere else; your own edits are saved ~0.7 s after the
// last change. Send goes through the UNCHANGED /api/slips (the instant trade-bot trigger), one slip at a time: the server hands out ONE
// slip_id per slip (claim), so a second tap or a second device re-sends the same slip and the intake cannot make two bets of it.
// A sent slip moves to the Sent section (read-only). No prices anywhere: the page never sees them.
// v1.1 (Dec 18 2026): the Sent section asks /api/slips?ids= for its own sent slips, so a placed slip no longer keeps its
//   send-time "received" once it falls out of the store's newest 100.
"use strict";
const SLIPS_JS_VERSION = "1.8";   // 1.8 (Dec 31 2026, James: slips "stuck in received"): a sent slip the trade bot has not touched in 10+ min shows "waiting on bot" and a warning above the queue (the bot went quiet when its live permission ran out). 1.7 (Dec 31 2026, James): "All N slips" bar on Queued slips sets Paper/Live and the stake on every open slip at once (per-slip controls unchanged; never sends). 1.6 (Dec 27 2026): Quick slips send their bucket as note "quick:<tier>" for the slip grader. 1.5 1.5 (Dec 26 2026, James): a game-winner leg under 65% shows "weak leg" (backtest/GAME_WINNERS_BT_20261226.md).
// 1.4 (Dec 26 2026, James): Submit all sends every ready slip with no LIVE pop-up per slip; one tap = the OK.
// 1.3:   // 1.2 (Dec 19 2026): Send refuses a combo Kalshi would refuse (kalshi_combo.js)
// 1.3 (Dec 19 2026, branch, not deployed): Slip tab UX. Row PAPER/LIVE tag is a tap toggle; row "Add here" is a quick Submit
//   (same submit(id), same checks, same LIVE confirm); expanded slips get an action bar at the TOP (Rename, Duplicate, Copy into,
//   Merge into, Delete + mode / paper-live / stake); Copy into / Merge into whole slips go through the atomic /api/slip-draft/merge.

const LS_BOOK = "fiq.book.v2", LS_SETTLE = "fiq.draft.settle2", LS_PENDING = "fiq.pendingSlip2", LS_OPEN = "fiq.qs.open", LS_PASS = "fiq.slipPasscode";
const COMBO_MIN = 2;                         // Kalshi combo minimum (KXMVECROSSCATEGORY size_min 2)
const DEFAULT_STAKE = 0.5;                   // James's usual exact-stake $0.50 combos; new slips start here
const SEND_TIMEOUT_MS = (globalThis.__FIQ_SEND_TIMEOUT_MS || 15000);   // override is for the headless phone test only
const SHORT_STAT = { "pass att": "pass att", "completions": "cmp", "pass yds": "pass yds", "pass TD": "pass TD", "INT": "INT", "rush att": "rush att",
  "rush yds": "rush yds", "receptions": "rec", "rec yds": "rec yds", "rush+rec yds": "rush+rec yds", "anytime TD": "TD", "game winner": "to win", "spread": "spread", "total pts": "total" };

// B = the book on this device. slips[] mirror the server slips plus local flags: dirty (edits not saved yet), edit (change counter).
const B = {
  slips: [], rev: 0, active: null, tomb: [],            // tomb = ids deleted here that the server still has to hear about
  open: new Set(), ready: false, pushing: new Set(), again: new Set(), timers: new Map(), sending: new Set(),
  msgs: new Map(), bot: new Map(), botAt: 0, menu: null, pick: null, env: null, state: "off", sentOpen: false,
};

// ---------- small helpers ----------
const SLIP_ID_OK = /^[A-Za-z0-9-]{3,40}$/;
const newSlipId = () => "s" + uuid().replace(/-/g, "").slice(0, 7);
const slipById = id => B.slips.find(s => s.id === id) || null;
const openSlips = () => B.slips.filter(s => s.status !== "sent");
const sentSlips = () => B.slips.filter(s => s.status === "sent").sort((a, b) => String(b.sent && b.sent.at).localeCompare(String(a.sent && a.sent.at)));
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const clockET = iso => { const d = new Date(iso); return isNaN(d) ? "" : d.toLocaleString("en-US", { weekday: "short", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" }); };
const money = n => (typeof n === "number" && isFinite(n) ? (Number.isInteger(n) ? "$" + n : "$" + n.toFixed(2)) : "");
function passcode() { try { return localStorage.getItem(LS_PASS) || ""; } catch { return ""; } }
const syncOn = () => !!passcode() && !S.sample && !!S.config.intake_url;
function bookSave() { save(LS_BOOK, { slips: B.slips, active: B.active, rev: B.rev, tomb: B.tomb }); }
function toast(msg, warn) {
  const t = $("toast"); t.textContent = msg; t.className = `toast${warn ? " warn" : ""}`; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.hidden = true; }, warn ? 4000 : 2200);
}
function uuid() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const b = crypto.getRandomValues(new Uint8Array(16)); b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
  const h = [...b].map(x => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}
function download(slip) {
  const a = el("a", { href: URL.createObjectURL(new Blob([JSON.stringify(slip, null, 1)], { type: "application/json" })), download: `slip-${slip.slip_id.slice(0, 8)}.json` });
  document.body.append(a); a.click(); a.remove();
}

// a leg's line on THIS slate: same line_id, or (after a game froze / re-froze) the same game + player + stat on its new line
function mapLegId(id, leg) {
  if (S.lines.has(id)) return id;
  if (!leg || !leg.key) return null;
  if (!mapLegId.idx || mapLegId.n !== S.lines.size) {
    mapLegId.idx = new Map([...S.lines.values()].map(l => [`${l.game_id}|${l.player}|${l.stat}`, l.line_id])); mapLegId.n = S.lines.size;
  }
  return mapLegId.idx.get(leg.key) || null;
}
const lineOf = leg => { const id = mapLegId(leg.line_id, leg); return id ? S.lines.get(id) : null; };
const keyOf = l => `${l.game_id}|${l.player}|${l.stat}`;
const snapOf = (l, side, threshold, tier) => ({ line_id: l.line_id, key: keyOf(l), side, threshold, tier, player: l.player || "", team: l.team || "", stat: l.stat, game_id: l.game_id, label: isGameLine(l) && l.label ? l.label : "" });

// ---------- per-leg view and flags ----------
function slipTag(sl) {
  const m = /^slip\s*(\d+)$/i.exec(sl.name || "");
  if (m) return m[1];
  const w = String(sl.name || "?").trim().split(/\s+/);
  return (w.length > 1 ? w[0][0] + w[1][0] : String(sl.name || "?").slice(0, 2)).toUpperCase();
}
function gameText(leg, line) {
  const g = line && S.games.get(line.game_id);
  if (g) { const t = kickoffMs(g); const k = isFinite(t) ? new Date(t).toLocaleString("en-US", { weekday: "short", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" }).replace(" AM", "a").replace(" PM", "p") : ""; return `${g.away}@${g.home}${k ? " · " + k : ""}`; }
  const m = /^\d{4}_\d+_([A-Z]+)_([A-Z]+)/.exec(leg.game_id || (leg.line_id || ""));
  return m ? `${m[1]}@${m[2]}` : "";
}
function legView(leg) {
  const line = lineOf(leg), game = isGameLine(line || leg) || GAME_STATS.has(leg.stat);
  const stat = (line && line.stat) || leg.stat || "";
  const who = line ? (game ? (line.label || line.player) : line.player) : (leg.label || leg.player || leg.key || "Unknown leg");
  let pick;
  if (stat === "anytime TD") { const n = Number(leg.threshold) || 1; pick = leg.side === "over" ? (n > 1 ? `${n}+ TDs` : "Yes TD") : (n > 1 ? `No, under ${n} TDs` : "No TD"); }
  else if (game) pick = "";            // the label already says it ("BBB to win", "AAA +4.5 spread", "Over 46 total")
  else pick = `${leg.side === "over" ? "O" : "U"} ${leg.threshold} ${SHORT_STAT[stat] || stat}`;
  const p = line ? legP(line, leg.side, leg.threshold) : null;
  return { line, who, pick, p, stat, game: gameText(leg, line) };
}
// Flags for an open slip's leg. block = Send is refused until it is removed.
function legFlags(leg) {
  const line = lineOf(leg), out = [];
  if (!line) { out.push({ k: "gone", t: "not on slate", block: true }); return out; }
  const g = S.games.get(line.game_id);
  if (isDisplayOnly(line)) out.push({ k: "role", t: "role unsure", block: true });
  if (g && isOver(g)) out.push({ k: "final", t: "FINAL", block: true });
  else if (g && isLocked(g)) out.push({ k: "live", t: "LIVE", block: false });
  const lp = legP(line, leg.side, leg.threshold);
  if (lp == null) out.push({ k: "nop", t: "no model chance", block: true });
  else if (line.stat === "game winner" && lp < 0.65) out.push({ k: "weak", t: "weak leg", block: false });   // v1.5
  return out;
}
function slipStats(sl) {
  let p = 1, known = 0; const games = new Map();
  for (const leg of sl.legs) {
    const v = legView(leg); if (v.p == null) continue;
    p *= v.p; known++;
    const gid = v.line && v.line.game_id; if (gid) games.set(gid, (games.get(gid) || 0) + 1);
  }
  return { p: known ? p : null, known, sameGame: [...games.values()].some(n => n > 1) };
}
// Why Send would be refused, in plain words (null = OK to send).
function sendBlocker(sl) {
  const n = sl.legs.length;
  if (!n) return "Add a leg first.";
  if (sl.mode === "combo" && n < COMBO_MIN) return "A combo needs at least 2 legs (Kalshi's minimum). Add another leg or switch to Singles.";
  if (S.slate && sl.week && (sl.week !== S.slate.week || sl.season !== S.slate.season)) return `This slip is from week ${sl.week}; the slate is week ${S.slate.week}. Copy the legs to a new slip.`;
  for (const leg of sl.legs) {
    const bad = legFlags(leg).find(f => f.block);
    if (bad) { const v = legView(leg); return `${v.who}: ${bad.t === "FINAL" ? "that game is final" : bad.t}. Remove that leg.`; }
  }
  if (sl.mode === "combo" && globalThis.__FIQ_COMBO) {          // Kalshi refuses legs that other legs already decide
    const bad = globalThis.__FIQ_COMBO.comboConflicts(sl.legs)[0];
    if (bad) return `Kalshi would refuse this combo (${bad.code}): ${bad.text}. Remove one of those legs.`;
  }
  if (!(sl.stake_usd > 0)) return "Enter a stake above 0.";
  return null;
}
function enforceRules() {      // warnings for open slips (nothing is dropped silently any more; flagged legs block Send until removed)
  const out = [];
  for (const sl of openSlips()) { const bad = sl.legs.filter(l => legFlags(l).some(f => f.block)).length; if (bad) out.push(`${sl.name}: ${plural(bad, "leg")} need attention`); }
  return out;
}

// ---------- local book: load, migrate, mutate ----------
function autoName() {
  let n = 0; for (const s of B.slips) { const m = /^slip\s*(\d+)$/i.exec(s.name || ""); if (m) n = Math.max(n, +m[1]); }
  return `Slip ${n + 1}`;
}
function uniqueLocalName(want, skipId) {
  const taken = new Set(B.slips.filter(s => s.id !== skipId).map(s => s.name.toLowerCase()));
  let name = want, i = 2; while (taken.has(name.toLowerCase())) name = `${want.slice(0, 34)} (${i++})`; return name;
}
function makeSlip(name, extra = {}) {
  return { id: newSlipId(), name: name || autoName(), auto_name: !name, rev: 0, season: S.slate && S.slate.season, week: S.slate && S.slate.week,
    mode: "combo", paper: S.config.default_paper !== false, stake_usd: DEFAULT_STAKE, note: "", legs: [], status: "open", pending: null, sent: null,
    created_at: new Date().toISOString(), updated_at: new Date().toISOString(), updated_by: "page", loaded_note: "", dirty: true, edit: 1, ...extra };
}
function touch(sl, opts = {}) {            // call after any change to a slip
  sl.dirty = true; sl.edit = (sl.edit || 0) + 1; sl.updated_at = new Date().toISOString(); sl.updated_by = "page";
  bookSave(); queueSync(sl.id);
  renderSlip(opts);
}
function createSlip(name, extra) {
  if (openSlips().length >= 40) { toast("That's 40 open slips. Delete or send some first.", true); return null; }
  const sl = makeSlip(name ? uniqueLocalName(name) : "", extra); B.slips.push(sl); B.active = sl.id; B.open = new Set([sl.id]); saveOpen();   // new slip opens, the others fold up so the list stays short
  touch(sl, { board: true }); return sl;
}
function activeSlip() {
  let s = slipById(B.active);
  if (!s || s.status === "sent") { s = openSlips()[0] || null; B.active = s ? s.id : null; }
  return s;
}
const ensureActive = () => activeSlip() || createSlip("");
function setActive(id) { if (slipById(id) && B.active !== id) { B.active = id; bookSave(); renderSlip({ board: true }); } }
function saveOpen() { save(LS_OPEN, [...B.open]); }

function toggleLeg(l, pk) {
  const sl = ensureActive(); if (!sl) return;
  const cur = sl.legs.find(x => x.line_id === l.line_id);
  if (cur && cur.side === pk.side && cur.threshold === pk.t) {
    sl.legs = sl.legs.filter(x => x !== cur); touch(sl, { board: true }); toast(`Removed ${toastLabel(l, cur)} from ${sl.name}`); return;
  }
  if (isDisplayOnly(l)) { toast(`${l.player}: role uncertain, not on published list. This line can't be sent.`, true); return; }
  if (legP(l, pk.side, pk.t) == null) {
    toast(`${toastLabel(l, { side: pk.side, threshold: pk.t, tier: pk.tier })}: this line has no model chance, so it can't be added.`, true);
    return;
  }
  const leg = snapOf(l, pk.side, pk.t, pk.tier);
  sl.legs = [...sl.legs.filter(x => x.line_id !== l.line_id), leg];
  touch(sl, { board: true });
  toast(`Added ${toastLabel(l, leg)} to ${sl.name}`);
}
function removeLeg(sl, lineId) { sl.legs = sl.legs.filter(x => x.line_id !== lineId); B.menu = null; touch(sl, { board: true }); }
function moveLeg(from, lineId, toId, copy) {
  const leg = from.legs.find(x => x.line_id === lineId); if (!leg) return;
  let to = toId === "new" ? createSlip("", { mode: from.mode, paper: from.paper, stake_usd: from.stake_usd }) : slipById(toId);
  if (!to || to.id === from.id) return;
  to.legs = [...to.legs.filter(x => x.line_id !== lineId), { ...leg }]; touch(to);
  if (!copy) { from.legs = from.legs.filter(x => x.line_id !== lineId); touch(from); }
  B.menu = null; B.open.add(to.id); saveOpen(); renderSlip({ board: true });
  toast(`${copy ? "Copied" : "Moved"} to ${to.name}`);
}
function renameSlip(sl) {
  const v = (prompt("Slip name", sl.name) || "").trim().replace(/\s+/g, " ").slice(0, 40);
  if (!v || v === sl.name) return;
  sl.name = uniqueLocalName(v, sl.id); sl.auto_name = false; touch(sl);
}
function deleteSlip(sl) {
  const n = sl.legs.length;
  if (sl.status !== "sent" && n && !confirm(`Delete "${sl.name}" (${plural(n, "leg")})?`)) return;
  B.slips = B.slips.filter(s => s.id !== sl.id); B.open.delete(sl.id); B.msgs.delete(sl.id);
  if (sl.rev > 0 && syncOn() || sl.rev > 0) B.tomb = [...new Set([...B.tomb, sl.id])];
  bookSave(); saveOpen(); renderSlip({ board: true }); flushTomb();
}
function copySlip(sl) {
  const c = createSlip(`${sl.name} copy`, { mode: sl.mode, paper: sl.paper, stake_usd: sl.stake_usd, legs: sl.legs.map(l => ({ ...l })) });
  if (c) toast(`Copied to ${c.name}`);
}
const MAX_LEGS_UI = 200;
const isBusy = sl => sl.status === "submitting" || B.sending.has(sl.id);
// Row PAPER <-> LIVE toggle (and nothing else changes). Locked while the slip is being sent.
function togglePaper(sl) {
  if (sl.status === "sent" || isBusy(sl)) return;
  sl.paper = !sl.paper; touch(sl);
  toast(`${sl.name}: ${sl.paper ? "PAPER (practice, no real money)" : "LIVE (real money when sent)"}`, !sl.paper);
}
// Quick Submit on a collapsed row: exactly the expanded Send path (submit(id): sendBlocker checks, LIVE confirmation prompt,
// one server slip_id). A refusal is also shown as a toast, because the in-slip message is hidden while the slip is folded.
async function quickSubmit(id, opts) {
  const sl = slipById(id); if (!sl || sl.status === "sent") return;
  if (isBusy(sl)) { toast(`${sl.name} is being sent already.`, true); return; }
  const why = sendBlocker(sl);
  if (why) { toast(`${sl.name}: ${why}`, true); SENT_FLASH(id, why, true); return; }
  await submit(id, opts);
  const after = slipById(id), m = B.msgs.get(id);
  if (after && after.status !== "sent" && m && m.err) toast(`${sl.name}: ${m.text}`, true);
}
// v1.4 (James Dec 26 2026: "a submit all button and no more pop up warnings"): every open slip that Send would accept,
// one at a time, with no LIVE pop-up per slip. A slip Send would refuse (sendBlocker) is skipped and named.
function sendAllReady(slips) {
  return (slips || []).filter(sl => sl && sl.status !== "sent" && !sendBlocker(sl));
}
async function submitAllOpen() {
  const open = openSlips(), list = sendAllReady(open), skipped = open.length - list.length;
  if (!list.length) { toast(open.length ? `None of ${plural(open.length, "open slip")} can be sent yet (open each one to see why).` : "No open slips to send.", true); return; }
  for (const sl of list) await quickSubmit(sl.id, { noConfirm: true });
  const sent = list.filter(sl => (slipById(sl.id) || {}).status === "sent");
  const usd = sent.reduce((a, sl) => a + (Number(sl.stake_usd) || 0), 0);
  toast(`Sent ${sent.length} of ${list.length} slips ($${usd.toFixed(2)})` + (skipped ? `; ${plural(skipped, "slip")} not ready, left in the queue.` : "."), sent.length < list.length);
}
// v1.7 (Dec 31 2026, James: "switch all slips to live and adjust all slips price ... bulk editing"). The "All N slips" bar sets
// Paper/Live or the stake on EVERY open slip (not sent, not being sent) at once. Each slip keeps its own toggle and stake chips.
// Bulk edits never send anything; Submit stays its own tap. They save through the same path as a single edit (dirty + queueSync
// -> /api/slip-draft), so "Saved for all your devices" covers them. Switching to LIVE, or changing the stake while any slip is
// LIVE, asks once with the slip count and the total real-money stake.
const bulkTargets = () => openSlips().filter(sl => !isBusy(sl));
const usdSum = list => list.reduce((a, sl) => a + (Number(sl.stake_usd) || 0), 0);
function bulkTouch(list) {
  const now = new Date().toISOString();
  for (const sl of list) { sl.dirty = true; sl.edit = (sl.edit || 0) + 1; sl.updated_at = now; sl.updated_by = "page"; }
  bookSave(); for (const sl of list) queueSync(sl.id);
  renderSlip({ force: true });
}
function bulkSkipText() { const n = openSlips().length - bulkTargets().length; return n ? ` ${plural(n, "slip")} being sent left as is.` : ""; }
function bulkSetPaper(paper, opts = {}) {
  const list = bulkTargets(), change = list.filter(sl => !!sl.paper !== paper);
  if (!list.length) { toast("No open slips to change.", true); return 0; }
  if (!change.length) { toast(`All ${plural(list.length, "slip")} are already ${paper ? "paper" : "LIVE"}.`); return 0; }
  if (!paper && !opts.noConfirm && !confirm(`Switch ${plural(list.length, "queued slip")} to LIVE? Total stake $${usdSum(list).toFixed(2)} of real money once submitted. Nothing is sent until you tap Submit.`)) return 0;
  for (const sl of change) sl.paper = paper;
  bulkTouch(change);
  toast(`${plural(change.length, "slip")} switched to ${paper ? "PAPER (practice, no real money)" : "LIVE (real money when sent)"}.${bulkSkipText()}`, !paper);
  return change.length;
}
function bulkSetStake(v, opts = {}) {
  const n = Math.round(Number(v) * 100) / 100;
  if (!(n > 0) || n > 100000) { toast("Enter a stake above $0.", true); return 0; }
  const list = bulkTargets(), change = list.filter(sl => sl.stake_usd !== n);
  if (!list.length) { toast("No open slips to change.", true); return 0; }
  if (!change.length) { toast(`All ${plural(list.length, "slip")} already have ${money(n)}.`); return 0; }
  const live = list.filter(sl => !sl.paper);
  if (live.length && !opts.noConfirm && !confirm(`Set ${money(n)} on ${plural(list.length, "slip")}? ${plural(live.length, "LIVE slip")} then total $${(n * live.length).toFixed(2)} of real money once submitted. Nothing is sent until you tap Submit.`)) return 0;
  for (const sl of change) sl.stake_usd = n;
  bulkTouch(change);
  toast(`Stake ${money(n)} on ${plural(list.length, "slip")}.${bulkSkipText()}`);
  return change.length;
}
function bulkBar() {
  const list = bulkTargets(), all = openSlips();
  if (all.length < 2) return null;
  const allPaper = list.length > 0 && list.every(sl => sl.paper), allLive = list.length > 0 && list.every(sl => !sl.paper);
  const stakes = new Set(list.map(sl => sl.stake_usd)), same = stakes.size === 1 ? [...stakes][0] : null;
  const live = list.filter(sl => !sl.paper);
  const wrap = el("div", { class: "qs-bulk", role: "group", "aria-label": "Change all queued slips" });
  wrap.append(el("div", { class: "qbulk-head" },
    el("b", { text: `All ${plural(list.length, "slip")}` }),
    el("span", { class: "muted small", text: `${allPaper ? "all paper" : allLive ? "all LIVE" : `${live.length} LIVE, ${list.length - live.length} paper`} · ${same != null ? money(same) + " each" : "mixed stakes"} · $${usdSum(list).toFixed(2)} total · v${SLIPS_JS_VERSION}` })));
  wrap.append(seg("All slips paper or live", [["paper", "All paper"], ["live", "All live", "livebtn"]], allPaper ? "paper" : allLive ? "live" : "", v => bulkSetPaper(v === "paper")));
  const srow = el("div", { class: "qstake-row" }, el("span", { class: "muted", text: "Stake $" }));
  for (const v of [0.5, 5, 10, 25]) srow.append(el("button", { class: `qchip${same === v ? " on" : ""}`, type: "button", text: money(v), "aria-label": `Set ${money(v)} on all slips`, onclick: () => bulkSetStake(v) }));
  const inp = el("input", { id: "qsBulkStake", class: "qstake", type: "number", min: "0.01", step: "0.01", inputmode: "decimal", placeholder: "other", value: B.bulkStake || "", "aria-label": "Stake in dollars for all slips",
    oninput: e => { B.bulkStake = e.target.value; },
    onkeydown: e => { if (e.key === "Enter") { e.preventDefault(); if (bulkSetStake(e.target.value)) { B.bulkStake = ""; e.target.blur(); renderSlip({ force: true }); } } } });
  const crow = el("div", { class: "qstake-row" }, inp, el("button", { class: "qbtn txt", type: "button", text: "Set all", onclick: () => { if (bulkSetStake(B.bulkStake)) { B.bulkStake = ""; renderSlip({ force: true }); } } }));
  wrap.append(srow, crow);        // custom amount on its own row so "Set all" never wraps alone on a phone
  return wrap;
}
function renderBulk() {
  const box = $("qsBulk"); if (!box) return;
  const a = document.activeElement;
  if (a && a.id === "qsBulkStake") return;        // keep the box steady while typing a custom stake
  const bar = bulkBar(); box.hidden = !bar; box.replaceChildren(...(bar ? [bar] : []));
}
// What copying `from` into `to` would do (same rules as the server op): target keeps its leg on a line_id clash.
function mergePreview(from, to) {
  const have = new Map(to.legs.map(l => [l.line_id, l]));
  let added = 0, skipped = 0, conflicts = 0;
  for (const l of from.legs) {
    const t = have.get(l.line_id);
    if (t) { skipped++; if (t.side !== l.side || Number(t.threshold) !== Number(l.threshold)) conflicts++; } else { have.set(l.line_id, l); added++; }
  }
  return { added, skipped, conflicts, total: to.legs.length + added };
}
function mergeCountsText(to, r) {
  const bits = [`${plural(r.added, "leg")} added to ${to.name}`];
  if (r.skipped) bits.push(`${r.skipped} skipped (already in ${to.name}${r.conflicts ? `, ${r.conflicts} with a different pick, kept ${to.name}'s` : ""})`);
  return bits.join(", ");
}
// Copy into (keep source) / Merge into (delete source) the whole slip. Online: one atomic server write
// (POST /api/slip-draft/merge). Offline / no sync: done on this device and saved later like any other edit.
async function slipInto(fromId, toId, merge) {
  const from = slipById(fromId), to = slipById(toId);
  if (!from || !to || from.id === to.id) return;
  const verb = merge ? "Merge" : "Copy";
  for (const x of [from, to]) {
    if (x.status === "sent") { toast(`"${x.name}" was already sent and is read-only.`, true); return; }
    if (isBusy(x)) { toast(`"${x.name}" is being sent right now.`, true); return; }
  }
  const pv = mergePreview(from, to);
  if (pv.total > MAX_LEGS_UI) { toast(`${to.name} would have ${pv.total} legs (max ${MAX_LEGS_UI}). Remove some first.`, true); return; }
  const liveWarn = from.paper && !to.paper ? ` Note: "${to.name}" is LIVE, so these legs become part of a LIVE slip.` : "";
  if (merge && !confirm(`Merge "${from.name}" into "${to.name}"? "${from.name}" will be deleted. ${plural(pv.added, "leg")} will be added.${liveWarn}`)) return;
  if (!merge && liveWarn && !confirm(`Copy ${plural(from.legs.length, "leg")} from "${from.name}" into "${to.name}"?${liveWarn}`)) return;
  B.pick = null;
  if (syncOn()) {
    for (const x of [from, to]) { clearTimeout(B.timers.get(x.id)); if (x.dirty || x.rev === 0) await pushSlip(x.id); }
    const f2 = slipById(fromId), t2 = slipById(toId);
    if (!f2 || !t2) { toast("One of those slips was deleted somewhere else.", true); renderSlip({ board: true, force: true }); return; }
    if (f2.dirty || t2.dirty || f2.rev === 0 || t2.rev === 0) { toast("Could not save your latest edits first, so nothing was changed. Try again when online.", true); return; }
    let r;
    try { r = await draftCall("POST", "/merge", { from: fromId, to: toId, delete_source: !!merge, by: "page" }); }
    catch { toast("Offline: nothing was changed. Try again when online.", true); return; }
    if (r.status !== 200) { toast(r.body.error || `${verb} failed.`, true); if (r.body.book) await pullBook(); return; }
    const server = r.body.book, keep = new Map(B.slips.map(x => [x.id, x]));
    B.slips = server.slips.map(sv => { const lo = keep.get(sv.id); return lo && lo.rev === sv.rev && lo.status === sv.status ? Object.assign(lo, { updated_at: sv.updated_at }) : fromServer(sv); });
    const svIds = new Set(server.slips.map(x => x.id));
    for (const lo of keep.values()) if (lo.rev === 0 && !svIds.has(lo.id)) B.slips.push(lo);   // made here, not saved yet
    B.rev = server.rev; B.tomb = B.tomb.filter(x => x !== fromId);
    if (merge) { B.open.delete(fromId); B.msgs.delete(fromId); if (B.active === fromId) B.active = toId; }
    B.open.add(toId); saveOpen(); bookSave(); renderSlip({ board: true, force: true });
    const m = r.body.merge || pv;
    toast(`${merge ? `Merged "${from.name}" into ${to.name} (${from.name} deleted)` : `Copied from "${from.name}"`}: ${mergeCountsText(to, m)}. ${to.name} keeps its ${to.paper ? "paper" : "LIVE"} mode and stake.`, false);
    return;
  }
  to.legs = [...to.legs, ...from.legs.filter(l => !to.legs.some(t => t.line_id === l.line_id)).map(l => ({ ...l }))];
  touch(to);
  if (merge) {
    B.slips = B.slips.filter(s => s.id !== from.id); B.open.delete(from.id); B.msgs.delete(from.id);
    if (from.rev > 0) B.tomb = [...new Set([...B.tomb, from.id])];
    if (B.active === from.id) B.active = to.id;
  }
  B.open.add(to.id); saveOpen(); bookSave(); renderSlip({ board: true, force: true }); flushTomb();
  toast(`${merge ? `Merged "${from.name}" into ${to.name} (${from.name} deleted)` : `Copied from "${from.name}"`}: ${mergeCountsText(to, pv)}.`, false);
}
// The target picker under the top action bar.
function intoPicker(sl) {
  const merge = B.pick.kind === "merge", others = openSlips().filter(s => s.id !== sl.id && !isBusy(s));
  const box = el("div", { class: "qinto", role: "group", "aria-label": `${merge ? "Merge" : "Copy"} ${sl.name} into` });
  box.append(el("div", { class: "qinto-h" }, el("b", { text: `${merge ? "Merge" : "Copy"} "${sl.name}" into…` }),
    el("span", { class: "muted", text: merge ? " copies all its legs there, then deletes this slip" : " copies all its legs there and keeps this slip" }),
    el("button", { class: "qbtn txt", type: "button", text: "Cancel", onclick: () => { B.pick = null; renderSlip(); } })));
  if (!others.length) { box.append(el("p", { class: "muted", text: "No other open slip. Make one with + New first." })); return box; }
  const row = el("div", { class: "qinto-row" });
  for (const o of others) {
    const pv = mergePreview(sl, o);
    row.append(el("button", { class: `qchip into${o.paper ? "" : " live"}`, type: "button",
      text: `${o.name} · ${plural(o.legs.length, "leg")} · ${o.paper ? "paper" : "LIVE"}${sl.paper && !o.paper ? " ⚠" : ""} · +${pv.added}`,
      title: `${pv.added} would be added, ${pv.skipped} already there`, onclick: () => slipInto(sl.id, o.id, merge) }));
  }
  box.append(row);
  return box;
}

// ---------- rendering ----------
function pickChips(lineId, side, threshold) {           // which open slips already hold this exact pick (for the picker buttons)
  return B.idx ? (B.idx.get(`${lineId}|${side}|${threshold}`) || []) : [];
}
function buildLegIndex() {
  B.idx = new Map(); B.games = new Set();
  for (const sl of openSlips()) for (const leg of sl.legs) {
    const id = mapLegId(leg.line_id, leg) || leg.line_id, k = `${id}|${leg.side}|${leg.threshold}`;
    if (!B.idx.has(k)) B.idx.set(k, []); B.idx.get(k).push(sl);
    const ln = S.lines.get(id); if (ln) B.games.add(ln.game_id);
  }
}
function legRow(sl, leg, readOnly) {
  const v = legView(leg), flags = readOnly ? [] : legFlags(leg);
  const row = el("li", { class: `qleg ${leg.side}${flags.some(f => f.block) ? " bad" : ""}` });
  row.append(
    el("div", { class: "qmain" }, el("span", { class: "qwho", text: v.who }), v.pick ? " " : "", v.pick ? el("span", { class: `qpick ${leg.side}`, text: v.pick }) : null),
    el("span", { class: "qp num", text: v.p == null ? "–" : pct(v.p) }));
  if (!readOnly) row.append(
    el("button", { class: "qbtn qmv", type: "button", "aria-label": `Move or copy ${v.who}`, title: "Move or copy to another slip", text: "⇄",
      onclick: () => { B.menu = B.menu && B.menu.slip === sl.id && B.menu.line === leg.line_id ? null : { slip: sl.id, line: leg.line_id }; renderSlip(); } }),
    el("button", { class: "qbtn qx", type: "button", "aria-label": `Remove ${v.who}`, text: "✕", onclick: () => removeLeg(sl, leg.line_id) }));
  const meta = el("div", { class: "qmeta" }, el("span", { text: v.game }));
  for (const f of flags) meta.append(" ", el("span", { class: `qflag ${f.k}`, text: f.t }));
  row.append(meta);
  if (!readOnly && B.menu && B.menu.slip === sl.id && B.menu.line === leg.line_id) row.append(moveMenu(sl, leg));
  return row;
}
function moveMenu(sl, leg) {
  const others = openSlips().filter(s => s.id !== sl.id), box = el("div", { class: "qmenu" });
  for (const [label, copy] of [["Move to", false], ["Copy to", true]]) {
    const r = el("div", { class: "qmenu-row" }, el("span", { class: "muted", text: label }));
    for (const o of others) r.append(el("button", { class: "qchip", type: "button", text: o.name, onclick: () => moveLeg(sl, leg.line_id, o.id, copy) }));
    r.append(el("button", { class: "qchip new", type: "button", text: "+ new slip", onclick: () => moveLeg(sl, leg.line_id, "new", copy) }));
    box.append(r);
  }
  return box;
}
const modeText = sl => `${sl.mode === "combo" ? "Combo" : "Singles"} · ${sl.paper ? "paper" : "LIVE"} · ${money(sl.stake_usd)}`;
function seg(name, options, value, onPick) {
  const wrap = el("div", { class: "qseg", role: "radiogroup", "aria-label": name });
  for (const [val, text, cls] of options) wrap.append(el("button", { type: "button", role: "radio", "aria-checked": String(val === value), class: `${val === value ? "on " : ""}${cls || ""}`, text, onclick: () => onPick(val) }));
  return wrap;
}
function slipCard(sl) {
  const open = B.open.has(sl.id), active = B.active === sl.id, st = slipStats(sl), sending = sl.status === "submitting" || B.sending.has(sl.id);
  const bad = sl.legs.filter(l => legFlags(l).some(f => f.block)).length;
  const card = el("article", { class: `qs${active ? " active" : ""}${open ? " open" : ""}${sl.paper ? "" : " live"}`, "data-slip": sl.id });
  const tog = el("button", { class: "qs-tog", type: "button", "aria-expanded": String(open), onclick: () => { open ? B.open.delete(sl.id) : B.open.add(sl.id); saveOpen(); renderSlip(); } },
    el("span", { class: "qs-chev", "aria-hidden": "true", text: "▸" }),
    el("span", { class: "qs-name", text: sl.name }),
    el("span", { class: "qs-n", text: plural(sl.legs.length, "leg") }),
    el("b", { class: "qs-p num", text: sl.mode === "combo" ? (st.p == null ? "–" : pct(st.p)) : "per leg" }),
    sending ? el("span", { class: "qs-state sending", text: "sending…" }) : bad ? el("span", { class: "qs-state warn", text: `⚠ ${bad}` }) : sl.updated_by && sl.updated_by.startsWith("loader") ? el("span", { class: "qs-state bot", text: "bot" }) : null);
  const tag = el("button", { class: `qs-tag qtag-btn ${sl.paper ? "paper" : "live"}`, type: "button", disabled: sending,
    "aria-label": `${sl.name} is ${sl.paper ? "paper" : "LIVE"}. Tap to switch to ${sl.paper ? "LIVE" : "paper"}.`, title: `Tap to switch to ${sl.paper ? "LIVE" : "paper"}`,
    text: sl.paper ? "PAPER" : "LIVE", onclick: e => { e.stopPropagation(); togglePaper(sl); } });
  const whyQ = sendBlocker(sl);
  const qsend = el("button", { class: `qs-add qs-qsend${sl.paper ? "" : " live"}`, type: "button", disabled: sending,
    "aria-label": `Submit ${sl.name} ${sl.paper ? "paper" : "LIVE"} ${money(sl.stake_usd)}`, title: whyQ ? whyQ : `Submit this slip (${sl.paper ? "paper" : "LIVE"}, ${money(sl.stake_usd)})`,
    text: sending ? "Sending…" : `Submit${sl.paper ? "" : " LIVE"} ${money(sl.stake_usd)}`, onclick: e => { e.stopPropagation(); quickSubmit(sl.id); } });
  card.append(el("div", { class: "qs-sum" }, tog, tag, qsend));
  if (!open) return card;
  const body = el("div", { class: "qs-body" });
  if (sl.loaded_note && sl.updated_by && sl.updated_by.startsWith("loader")) body.append(el("p", { class: "qs-note-bot", text: `Pre-loaded: ${sl.loaded_note}` }));
  const lock = sending;
  body.append(el("div", { class: "qacts qtop" },
    el("button", { class: "qbtn txt", type: "button", text: "Rename", disabled: lock, onclick: () => renameSlip(sl) }),
    el("button", { class: "qbtn txt", type: "button", text: "Duplicate", disabled: lock, title: "Make a new slip with these legs", onclick: () => copySlip(sl) }),
    el("button", { class: `qbtn txt${B.pick && B.pick.slip === sl.id && B.pick.kind === "copy" ? " on" : ""}`, type: "button", text: "Copy into…", disabled: lock || !sl.legs.length, title: "Copy all legs into another slip (this slip stays)",
      onclick: () => { B.pick = B.pick && B.pick.slip === sl.id && B.pick.kind === "copy" ? null : { slip: sl.id, kind: "copy" }; renderSlip(); } }),
    el("button", { class: `qbtn txt${B.pick && B.pick.slip === sl.id && B.pick.kind === "merge" ? " on" : ""}`, type: "button", text: "Merge into…", disabled: lock || !sl.legs.length, title: "Copy all legs into another slip, then delete this slip",
      onclick: () => { B.pick = B.pick && B.pick.slip === sl.id && B.pick.kind === "merge" ? null : { slip: sl.id, kind: "merge" }; renderSlip(); } }),
    el("button", { class: "qbtn txt danger", type: "button", text: "Delete", disabled: lock, onclick: () => deleteSlip(sl) })));
  if (B.pick && B.pick.slip === sl.id) body.append(intoPicker(sl));
  body.append(el("div", { class: "qctl" },
    seg("Mode", [["combo", "Combo"], ["singles", "Singles"]], sl.mode, v => { sl.mode = v; touch(sl); }),
    seg("Paper or live", [["paper", "Paper"], ["live", "Live", "livebtn"]], sl.paper ? "paper" : "live", v => { sl.paper = v === "paper"; touch(sl); })));
  const stake = el("input", { class: "qstake", type: "number", min: "0.01", step: "0.01", inputmode: "decimal", value: String(sl.stake_usd), "aria-label": "Stake in dollars",
    oninput: e => { const n = +e.target.value; if (n > 0) { sl.stake_usd = n; sl.dirty = true; sl.edit++; bookSave(); queueSync(sl.id); } } });
  const srow = el("div", { class: "qstake-row" }, el("span", { class: "muted", text: "Stake $" }));
  for (const v of [0.5, 5, 10, 25]) srow.append(el("button", { class: `qchip${sl.stake_usd === v ? " on" : ""}`, type: "button", text: money(v), onclick: () => { sl.stake_usd = v; touch(sl); } }));
  srow.append(stake);
  body.append(srow);
  const ol = el("ol", { class: "qlegs" });
  for (const leg of sl.legs) ol.append(legRow(sl, leg, false));
  body.append(sl.legs.length ? ol : el("p", { class: "muted", text: "No legs yet. Tap any pick on the board to add it here." }));
  body.append(el("input", { class: "qnote", type: "text", maxlength: "200", placeholder: "note (optional)", value: sl.note || "", "aria-label": "Note",
    oninput: e => { sl.note = e.target.value; sl.dirty = true; sl.edit++; bookSave(); queueSync(sl.id); } }));
  const why = sendBlocker(sl);
  if (sl.mode === "combo" && st.p != null) body.append(el("div", { class: "qsum" }, el("span", { text: st.sameGame ? "Model chance (same-game legs are correlated)" : "Model chance, all legs hit" }), el("b", { class: "num", text: pct(st.p) })));
  if (why && sl.legs.length) body.append(el("p", { class: "qwarn", text: why }));
  const fresh = slipFreshNote(sl); if (fresh) body.append(fresh);
  const m = B.msgs.get(sl.id); if (m) body.append(el("p", { class: `qmsg ${m.err ? "err" : "ok"}`, role: "status", text: m.text }));
  const send = el("button", { class: `qsend${sl.paper ? "" : " live"}`, type: "button", disabled: !!why || lock, text: lock ? "Sending…" : `Send ${sl.paper ? "paper" : "LIVE"} ${sl.mode}`, onclick: () => submit(sl.id) });
  body.append(el("div", { class: "qacts" }, send));
  card.append(body);
  return card;
}
// Dec 20 2026 (freshness.js): when the projections behind this slip were last updated, when Quick slips picked its
// legs, and a warning when a leg's game hasn't had its after-inactives update yet. Display only; Send stays as it is.
function slipFreshNote(sl) {
  const F2 = globalThis.__FIQ_FRESH;
  if (!F2 || !sl.legs.length || typeof S === "undefined" || !S.slate || S.sample) return null;
  const seen = new Set(), games = [];
  for (const leg of sl.legs) { const ln = lineOf(leg), g = S.games.get((ln || {}).game_id || leg.game_id); if (g && !seen.has(g.game_id)) { seen.add(g.game_id); games.push(g); } }
  const f = F2.slipFresh(games, S.slate);
  const parts = [f.text];
  if (sl.auto_at) parts.push(`Quick slip legs picked ${F2.clock(Date.parse(sl.auto_at), false)}`);
  const p = el("p", { class: `qfresh small${f.stale.length ? " stale" : ""}`, text: parts.filter(Boolean).join(" · ") });
  if (f.stale.length) p.append(el("b", { text: ` \u26a0 Not updated after inactives yet: ${f.stale.join(", ")}` }));
  return parts.filter(Boolean).length || f.stale.length ? p : null;
}
// What the Sent card says. The send-time answer ("received") is only shown until the bot's own status is known.
// v1.8 (Dec 31 2026): the trade bot skipped every slip after its live permission (NCB lease) ran out at 6:59 PM ET, and the
// page kept saying "received" with no reason. A sent slip that is still received/matching with no bot message 10+ min after it
// was sent is "waiting on bot"; a banner says so. Display only: nothing is re-sent.
const BOT_STUCK_MIN = 10;
function botWaitMin(sl, bot, now = Date.now()) {
  const info = sl && sl.sent; if (!info || !info.at) return 0;
  const st = bot && bot.status ? String(bot.status) : "received";
  if ((st !== "received" && st !== "matching") || (bot && bot.message)) return 0;
  const t = Date.parse(info.at); if (!isFinite(t)) return 0;
  const m = Math.floor((now - t) / 60000);
  return m >= BOT_STUCK_MIN ? m : 0;
}
function stuckSent(now = Date.now()) {
  return sentSlips().filter(sl => botWaitMin(sl, B.bot.get(sl.sent && sl.sent.slip_id), now) > 0);
}
// Advance warning: the bot (2.7.4+) stamps its live-permission end on each slip it reports. Warn 5 days ahead and after.
const LEASE_WARN_DAYS = 5;
function leaseWarning(now = Date.now()) {
  let exp = null;
  for (const b of B.bot.values()) if (b && typeof b.bot_lease_expiry === "string" && (!exp || b.bot_lease_expiry > exp)) exp = b.bot_lease_expiry;
  const t = exp ? Date.parse(exp) : NaN; if (!isFinite(t)) return "";
  const days = (t - now) / 86400000;
  if (days > LEASE_WARN_DAYS) return "";
  const when = new Date(t).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZone: "America/New_York" });
  return days <= 0 ? `The trade bot's live permission ended ${when} ET. It won't place slips until it is renewed (NCB bettingdb, betting_meta lease:football_trade_bot).`
    : `The trade bot's live permission ends ${when} ET (${Math.max(1, Math.ceil(days))} day${Math.ceil(days) > 1 ? "s" : ""}). Renew it before then (NCB bettingdb, betting_meta lease:football_trade_bot).`;
}
function renderBotStuck() {
  const p = $("botStuck"); if (!p) return;
  const st = stuckSent(), lw = leaseWarning();
  if (!st.length) { p.hidden = !lw; p.textContent = lw; return; }
  const live = st.filter(sl => !sl.sent.paper).length;
  const oldest = Math.max(...st.map(sl => botWaitMin(sl, B.bot.get(sl.sent.slip_id))));
  p.textContent = `${plural(st.length, "sent slip")} (${live} LIVE) waiting on the trade bot for up to ${oldest} min. The bot may be paused (for example its live permission ran out). Nothing was bought for these yet.${lw ? " " + lw : ""}`;
  p.hidden = false;
}
function sentStatusText(bot, info) {
  if (bot && bot.status) {
    const st = String(bot.status);
    if (st === "filled" || st === "executed") return "placed";
    return st.replace(/_/g, " ");
  }
  const o = (info && info.outcome) || "sent";
  return o === "received" ? "sent, checking status" : o;
}
function sentCard(sl) {
  const open = B.open.has(sl.id), info = sl.sent || {}, bot = B.bot.get(info.slip_id);
  const card = el("article", { class: `qs sent${open ? " open" : ""}`, "data-slip": sl.id });
  const wait = botWaitMin(sl, bot), stText = wait ? `waiting on bot · ${wait} min` : sentStatusText(bot, info);
  card.append(el("div", { class: "qs-sum" },
    el("button", { class: "qs-tog", type: "button", "aria-expanded": String(open), onclick: () => { open ? B.open.delete(sl.id) : B.open.add(sl.id); saveOpen(); renderSlip(); } },
      el("span", { class: "qs-chev", "aria-hidden": "true", text: "▸" }), el("span", { class: "qs-name", text: sl.name }),
      el("span", { class: "qs-n", text: plural(info.legs || sl.legs.length, "leg") }),
      el("span", { class: `qs-tag ${info.paper ? "paper" : "live"}`, text: info.paper ? "PAPER" : "LIVE" }),
      el("span", { class: `qs-state ${/placed|filled|settled/.test(stText) ? "okst" : /reject|review|waiting on bot/.test(stText) ? "bad" : "sent"}`, text: stText }))));
  if (!open) return card;
  const body = el("div", { class: "qs-body" });
  body.append(el("div", { class: "qacts qtop" },
    el("button", { class: "qbtn txt", type: "button", text: "Duplicate", title: "Make a new open slip with these legs", onclick: () => copySlip(sl) }),
    el("button", { class: "qbtn txt danger", type: "button", text: "Remove from list", onclick: () => deleteSlip(sl) })));
  body.append(el("p", { class: "qs-sentline", text: `Sent ${clockET(info.at)} ET · ${info.mode || sl.mode} · ${money(info.stake_usd ?? sl.stake_usd)}${bot && bot.message ? " · " + bot.message : ""}` }));
  const ol = el("ol", { class: "qlegs" }); for (const leg of sl.legs) ol.append(legRow(sl, leg, true)); body.append(ol);
  card.append(body);
  return card;
}
function renderQueueBar() {
  if (!$("queueState")) return;
  const preview = B.env && B.env.preview;
  const txt = { off: "Saved on this device only.", saving: "Saving…", offline: "Offline: kept here, will sync when it can.",
    bad: "Sync passcode was wrong. Saved on this device only.", ok: `Saved for all your devices${B.at ? " · " + clockET(B.at).replace(/^\w+ /, "") : ""}` }[B.state] || "";
  $("queueState").textContent = txt;
  $("queueState").className = "small " + (B.state === "offline" || B.state === "bad" ? "err" : "muted");
  $("queueSync").hidden = !(B.state === "off" || B.state === "bad");
  $("queuePreview").hidden = !preview;
}
function setQueueState(state) { B.state = state; if (state === "ok") B.at = new Date().toISOString(); renderQueueBar(); }
function renderAddTo() {
  const sel = $("addToSel"); if (!sel) return;
  const open = openSlips(), act = activeSlip();
  sel.replaceChildren(...open.map(s => el("option", { value: s.id, text: `${s.name} (${s.legs.length})` })));
  if (act) sel.value = act.id;
  $("addTo").classList.toggle("none", !open.length);
}
function renderSlip(opts = {}) {
  if (!$("qsList")) return;
  const act = activeSlip(), open = openSlips(), sent = sentSlips();
  if (opts.board) { buildLegIndex(); renderBoard(); } else if (!B.idx) buildLegIndex();
  if (document.activeElement && document.activeElement.closest && document.activeElement.closest("#qsList") && document.activeElement.tagName === "INPUT" && !opts.force) { renderAddTo(); renderHandle(); renderBulk(); return; }
  $("qsList").replaceChildren(...open.map(slipCard));
  renderBulk();
  $("emptySlip").hidden = open.length > 0;
  $("sentBox").hidden = !sent.length; $("sentCount").textContent = sent.length ? `(${sent.length})` : "";
  $("sentList").replaceChildren(...sent.map(sentCard));
  renderAddTo(); renderHandle(); renderQueueBar(); renderBotStuck();
}
function renderHandle() {
  const act = activeSlip(), open = openSlips();
  $("slipCount").textContent = open.length;
  const st = act ? slipStats(act) : null;
  $("slipModeHandle").textContent = act ? `${act.name} · ${plural(act.legs.length, "leg")}` : "no slips yet";
  $("slipPHandle").textContent = act && act.mode === "combo" && st && st.p != null ? pct(st.p) : "";
  $("slip").classList.toggle("is-live", !!act && !act.paper);
}

// ---------- server sync ----------
async function draftCall(method, path, body) {
  const code = passcode(); if (!code) throw new Error("nopass");
  const r = await fetch(`/api/slip-draft${path}`, { method, cache: "no-store", credentials: "same-origin",
    headers: { "X-Slip-Passcode": code, ...(body ? { "Content-Type": "application/json" } : {}) }, body: body ? JSON.stringify(body) : undefined, signal: AbortSignal.timeout(10000) });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && j.code === "passcode") { try { localStorage.removeItem(LS_PASS); } catch { /* private mode */ } }
  if (j && j.env) B.env = j.env;
  return { status: r.status, body: j };
}
function payloadOf(sl) {
  return { id: sl.id, base_rev: sl.rev, name: sl.name, season: sl.season || S.slate.season, week: sl.week || S.slate.week, by: "page",
    legs: sl.legs.map(l => ({ line_id: l.line_id, key: l.key || "", side: l.side, threshold: l.threshold, tier: l.tier, player: l.player || "", team: l.team || "", stat: l.stat || "", game_id: l.game_id || "", label: l.label || "" })),
    mode: sl.mode, paper: sl.paper, stake_usd: sl.stake_usd > 0 ? sl.stake_usd : DEFAULT_STAKE, note: sl.note || "" };
}
// base = what the server last had for this slip, as this device knew it. If the server moved on while this device has unsaved edits,
// rebase() replays only THIS device's changes (legs added or removed, fields changed) on top of the newer server copy instead of losing them.
const legK = l => `${l.line_id}|${l.side}|${l.threshold}`;
const baseOf = s => ({ legs: s.legs.map(legK), name: s.name, mode: s.mode, paper: s.paper, stake_usd: s.stake_usd, note: s.note || "" });
const fromServer = sv => { const o = { ...sv, dirty: false, edit: 0 }; o.base = baseOf(sv); return o; };
function rebase(lo, sv) {
  const b = lo.base; if (!b) return fromServer(sv);
  const baseSet = new Set(b.legs), localSet = new Set(lo.legs.map(legK));
  const removed = new Set([...baseSet].filter(k => !localSet.has(k)));
  let legs = sv.legs.filter(l => !removed.has(legK(l)));
  for (const l of lo.legs.filter(x => !baseSet.has(legK(x)))) { legs = legs.filter(x => x.line_id !== l.line_id); legs.push({ ...l }); }
  const out = fromServer(sv); out.legs = legs;
  for (const f of ["name", "mode", "paper", "stake_usd"]) if (lo[f] !== b[f]) out[f] = lo[f];
  if ((lo.note || "") !== b.note) out.note = lo.note || "";
  out.dirty = JSON.stringify(baseOf(out)) !== JSON.stringify(out.base); out.edit = out.dirty ? 1 : 0;
  return out;
}
function queueSync(id) {
  if (!S.slate) return;
  if (!syncOn()) { if (B.state !== "off" && B.state !== "bad") setQueueState("off"); return; }
  clearTimeout(B.timers.get(id));
  B.timers.set(id, setTimeout(() => { if (B.ready) pushSlip(id); }, 700));
}
// Saves go one at a time from this device (a move touches two slips; two writes at once would only fight over the same stored book).
let pushChain = Promise.resolve();
function pushSlip(id, force) { const run = pushChain.then(() => pushNow(id, force)); pushChain = run.catch(() => {}); return run; }
// -> "ok" | "adopted" (the server copy won) | "busy" | "fail"
async function pushNow(id, force) {
  const sl = slipById(id); if (!sl || !syncOn() || (B.sending.has(id) && !force)) return "fail";
  if (sl.status === "sent" || (!sl.dirty && sl.rev > 0)) return "ok";      // nothing new to save (a queued save may already have covered it)
  if (B.pushing.has(id)) { B.again.add(id); return "busy"; }
  B.pushing.add(id); const v = sl.edit, snap = baseOf(sl);
  try {
    setQueueState("saving");
    const r = await draftCall("PUT", "", payloadOf(sl));
    if (r.status === 200) {
      const sv = (r.body.book.slips || []).find(x => x.id === id);
      if (sv) { sl.rev = sv.rev; sl.name = sv.name; sl.auto_name = sv.auto_name; sl.updated_at = sv.updated_at; B.rev = r.body.book.rev; snap.name = sv.name; }
      sl.base = snap;
      sl.dirty = sl.edit !== v; bookSave(); setQueueState("ok"); renderSlip(); return "ok";
    }
    const bk = r.body && r.body.book, sv = bk && (bk.slips || []).find(x => x.id === id);
    if (r.status === 404 && r.body.code === "gone") { B.slips = B.slips.filter(s => s.id !== id); bookSave(); renderSlip({ board: true }); toast(`${sl.name} was deleted on another device.`, true); return "adopted"; }
    if (r.status === 409 && sv) {
      const merged = r.body.code === "stale" ? rebase(sl, sv) : fromServer(sv);
      Object.assign(sl, merged); bookSave(); renderSlip({ board: true, force: true });
      if (r.body.code === "stale" && sl.dirty) { toast(`${sl.name} was changed on another device. Your edits were added on top.`); queueSync(id); }
      else toast(r.body.code === "sent" ? `${sl.name} was already sent.` : r.body.code === "submitting" ? `${sl.name} is being sent from another device.` : r.body.code === "name_taken" ? "That name is already used by another slip." : `${sl.name} was changed on another device. Showing the latest.`, true);
      return sl.dirty ? "ok" : "adopted";
    }
    if (r.status === 409 && r.body.code === "too_many") { toast(r.body.error, true); setQueueState("offline"); return "fail"; }
    setQueueState(r.status === 401 ? "bad" : "offline"); return "fail";
  } catch { setQueueState(passcode() ? "offline" : "off"); return "fail"; }
  finally { B.pushing.delete(id); if (B.again.delete(id)) { const s2 = slipById(id); if (s2 && s2.dirty) queueSync(id); } }
}
async function flushTomb() {
  if (!syncOn() || !B.tomb.length) return;
  for (const id of [...B.tomb]) {
    try { const r = await draftCall("POST", "/delete", { id }); if (r.status === 200 || r.status === 404) B.tomb = B.tomb.filter(x => x !== id); else if (r.status === 409) { B.tomb = B.tomb.filter(x => x !== id); } } catch { return; }
  }
  bookSave();
}
// Finish a claimed send: "done" (intake took it: the slip moves to Sent) or "release" (intake refused: keep the legs).
// Written to local storage first, so a dropped connection is retried on the next sync instead of leaving the slip stuck.
async function trySettle() {
  const st = load(LS_SETTLE, null); if (!st) return true;
  try {
    const r = await draftCall("POST", `/${st.kind}`, { id: st.id, slip_id: st.slip_id, outcome: st.outcome });
    if (r.status === 200 || r.status === 404 || r.status === 400) {
      try { localStorage.removeItem(LS_SETTLE); } catch { /* private mode */ }
      const sv = ((r.body.book && r.body.book.slips) || []).find(x => x.id === st.id), sl = slipById(st.id);
      if (sv && sl) { Object.assign(sl, fromServer(sv)); bookSave(); renderSlip({ board: true, force: true }); }
      return true;
    }
  } catch { /* offline: try again on the next sync */ }
  return false;
}
async function pullBook() {
  if (!syncOn() || B.sending.size || !S.slate) return;
  if (!(await trySettle())) return;
  await flushTomb();
  let r;
  try { r = await draftCall("GET", ""); } catch { setQueueState(passcode() ? "offline" : "off"); return; }
  if (r.status === 401) { setQueueState("bad"); return; }
  if (r.status !== 200) { setQueueState("offline"); return; }
  const server = r.body.book, svIds = new Set(server.slips.map(s => s.id)), next = [], toPush = [], bots = [];
  let changed = 0, lost = 0;
  for (const sv of server.slips) {
    if (B.tomb.includes(sv.id)) continue;
    const lo = slipById(sv.id);
    if (!lo) { next.push(fromServer(sv)); if (B.ready) { changed++; if ((sv.updated_by || "").startsWith("loader")) bots.push(sv.name); } continue; }
    if (lo.dirty && lo.rev === sv.rev && lo.status === sv.status) { next.push(lo); toPush.push(lo.id); continue; }
    if (lo.rev === sv.rev && lo.status === sv.status && !lo.dirty) { next.push(Object.assign(lo, { updated_at: sv.updated_at })); continue; }
    if (lo.dirty && lo.status === "open" && sv.status === "open") { const m = rebase(lo, sv); next.push(m); if (m.dirty) toPush.push(m.id); if (B.ready) changed++; continue; }
    if (lo.dirty) lost++;
    next.push(fromServer(sv)); if (B.ready) { changed++; if ((sv.updated_by || "").startsWith("loader")) bots.push(sv.name); }
  }
  for (const lo of B.slips) if (!svIds.has(lo.id)) {
    if (lo.rev === 0) { next.push(lo); toPush.push(lo.id); }           // made here, not saved to the server yet
    else if (B.ready) { changed++; }                                    // deleted on another device
  }
  B.slips = next; B.rev = server.rev; bookSave();
  const first = !B.ready; B.ready = true;
  setQueueState("ok"); renderSlip({ board: true, force: !document.activeElement || document.activeElement.tagName !== "INPUT" });
  for (const id of toPush) await pushSlip(id);
  if (!first && bots.length) toast(`Pre-loaded for you: ${bots.join(", ")}`);
  else if (!first && changed) toast("Slips updated from another device.");
  if (lost) toast("Your last edits were replaced by a newer copy.", true);
}

// ---------- Send (one slip at a time, through the unchanged /api/slips) ----------
const SENT_FLASH = (id, text, err) => { B.msgs.set(id, { text, err: !!err }); renderSlip({ force: true }); };
function explainRefusal(status, msg, code) {
  if (status === 401 && code === "passcode_unset") return "Sending is switched off: the site's slip passcode has not been set up yet. Nothing was placed.";
  if (status === 401 && code === "passcode") return "Wrong or missing slip passcode, so nothing was sent. Tap Send again to re-enter it.";
  if (status === 401) return `Not allowed to send slips: ${msg}. Nothing was placed.`;
  if (status === 409 && code === "duplicate") return `Not sent again: ${msg} Nothing new was placed.`;
  return `Trade bot refused the slip: ${msg}`;
}
function slipPasscode() {
  let c = passcode(); if (c) return c;
  c = (prompt("Slip passcode (asked once on this device):") || "").trim();
  if (c) { try { localStorage.setItem(LS_PASS, c); } catch { /* private mode */ } }
  return c;
}
function buildSlip(sl) {
  const why = sendBlocker(sl); if (why) throw new Error(why);
  const legs = [];
  for (const leg of sl.legs) {
    const l = lineOf(leg), g = S.games.get(l.game_id), c = calFor(l.stat);
    const modelP = legP(l, leg.side, leg.threshold);
    legs.push({
      line_id: l.line_id, game_id: l.game_id, kickoff_et: g.kickoff_et, team: l.team, player: l.player, stat: l.stat,
      side: leg.side, threshold: leg.threshold, model_p: +modelP.toFixed(4),
      model: { model_version: g.model_version, floor: l.floor, prediction: l.prediction, ceiling: l.ceiling, td_prob: l.td_prob,
               p_floor: c.p_floor, p_pred: c.p_pred, p_ceil: c.p_ceil, calibration_n: c.n },
    });
  }
  const st = slipStats(sl);
  const slip = {
    schema_version: 1, slip_id: uuid(), created_at: new Date().toISOString(), season: S.slate.season, week: S.slate.week,
    slate_generated_at: S.slate.generated_at, mode: sl.mode, paper: !!sl.paper, stake_usd: sl.stake_usd,
    model_p_combined: +(st.p ?? 0).toFixed(4), same_game_legs: st.sameGame, legs,
  };
  const note = (sl.note || "").trim(); if (note) slip.note = note;
  else { const t = quickTag(sl.name); if (t) slip.note = t; }   // v1.6: the slip grader buckets by this tag
  return slip;
}
// v1.6 (Dec 27 2026): a Quick slip carries its bucket in the note ("quick:high" ... "quick:winners", "quick:stack") so the
// slip grader (netlify/lib/slip_grades.mjs) grades it in the right bucket. A note the user typed is kept as it is.
function quickTag(name) {
  const a = globalThis.__FIQ_AUTO && globalThis.__FIQ_AUTO.parseAutoName ? globalThis.__FIQ_AUTO.parseAutoName(name) : null;
  if (!a) return "";
  return a.tier ? `quick:${a.tier}` : a.winners ? "quick:winners" : a.stack ? "quick:stack" : "";
}
function slipSignature(slip) {           // same key as netlify/lib/slips.mjs slipSignature()
  const legs = slip.legs.map(l => [String(l.line_id), String(l.side), String(l.threshold)]);
  legs.sort((a, b) => (a.join("\u0000") < b.join("\u0000") ? -1 : a.join("\u0000") > b.join("\u0000") ? 1 : 0));
  return JSON.stringify([slip.mode, legs]);
}
async function draftClaim(sl) {          // -> {claim} | {stale:true} | {off:true}
  if (!syncOn()) return { off: true };
  try {
    clearTimeout(B.timers.get(sl.id));
    for (let i = 0; i < 30 && B.pushing.has(sl.id); i++) await new Promise(res => setTimeout(res, 100));   // let an in-flight save land first
    if (sl.dirty || sl.rev === 0) {
      const p = await pushSlip(sl.id, true);
      if (p === "adopted") return { stale: true };
      if (p !== "ok") return { off: true };
    }
    const r = await draftCall("POST", "/claim", { id: sl.id, rev: sl.rev });
    const sv = ((r.body.book && r.body.book.slips) || []).find(x => x.id === sl.id);
    if (r.status === 200 && r.body.claim) { if (sv) { sl.rev = sv.rev; sl.status = sv.status; sl.pending = sv.pending; bookSave(); } return { claim: r.body.claim }; }
    if (r.status === 409 && sv) { Object.assign(sl, fromServer(sv)); bookSave(); renderSlip({ board: true, force: true }); return { stale: true, code: r.body.code }; }
  } catch { /* fall through: old send path, local retry guard still applies */ }
  return { off: true };
}
async function draftSettle(sl, claim, kind, outcome) {
  if (!claim) return;
  save(LS_SETTLE, { id: sl.id, slip_id: claim.slip_id, kind, outcome: outcome || "" });
  await trySettle();
}
function markSentLocally(sl, slip, outcome) {     // offline / no-sync path: the slip still moves to Sent on this device
  sl.status = "sent"; sl.pending = null; sl.sent = { slip_id: slip.slip_id, at: new Date().toISOString(), legs: sl.legs.length, mode: sl.mode, paper: sl.paper, stake_usd: sl.stake_usd, outcome };
  sl.dirty = false; bookSave();
}
async function submit(id, opts) {
  const noConfirm = !!(opts && opts.noConfirm);   // v1.4: Submit all is the OK for every slip it sends
  const sl = slipById(id); if (!sl || B.sending.has(id) || sl.status === "sent") return;
  let slip;
  try { slip = buildSlip(sl); } catch (e) { SENT_FLASH(id, e.message, true); return; }
  if (S.sample) { SENT_FLASH(id, "Sample data: nothing was sent.", true); return; }
  const sig = slipSignature(slip), pendAll = load(LS_PENDING, {}), pending = pendAll[id];
  const retry = !!(pending && pending.sig === sig && pending.paper === slip.paper && pending.stake_usd === slip.stake_usd);
  if (retry) { slip.slip_id = pending.slip_id; slip.created_at = pending.created_at; }
  if (!slip.paper && !retry && !noConfirm && !confirm(slip.mode === "combo"
      ? `Send a LIVE combo "${sl.name}": ${slip.legs.length} legs, $${slip.stake_usd}? The trade bot asks Kalshi for a combo quote and buys if one comes back (limited only by the cash in the account).`
      : `Send LIVE singles "${sl.name}": ${slip.legs.length} leg(s), $${slip.stake_usd} total? The trade bot will place real orders if its own live switch is on.`)) return;
  B.sending.add(id); renderSlip({ force: true });
  let status = "saved-file", keep = false, claim = null;
  try {
    if (!S.config.intake_url) throw new Error("no intake");
    const code = slipPasscode();
    if (!code) { SENT_FLASH(id, "No passcode entered, so nothing was sent.", true); return; }
    // Take the one slip_id the server hands out for THIS slip (a second tap or a second device gets the same id back).
    const c = await draftClaim(sl);
    if (c.stale) { SENT_FLASH(id, c.code === "sent" ? `${sl.name} was already sent from another device.` : `${sl.name} was changed on another device. Review it, then tap Send again. Nothing was sent.`, true); return; }
    if (c.claim) { claim = c.claim; slip.slip_id = claim.slip_id; slip.created_at = claim.created_at; }
    pendAll[id] = { sig, slip_id: slip.slip_id, created_at: slip.created_at, paper: slip.paper, stake_usd: slip.stake_usd }; save(LS_PENDING, pendAll);
    const ac = new AbortController(), timer = setTimeout(() => ac.abort(), SEND_TIMEOUT_MS);
    let r;
    try {
      r = await fetch(S.config.intake_url, { method: "POST", credentials: "same-origin", signal: ac.signal,
        headers: { "Content-Type": "application/json", "X-Slip-Passcode": code }, body: JSON.stringify(slip) });
    } catch (netErr) {
      keep = true;                       // unknown outcome: keep the pending slip_id so the retry is the same slip
      SENT_FLASH(id, "No answer from the trade bot intake. The slip may or may not have arrived; tap Send again to retry safely (same slip, it can't be sent twice).", true);
      return;
    } finally { clearTimeout(timer); }
    const body = await r.json().catch(() => ({}));
    const p2 = load(LS_PENDING, {}); delete p2[id]; save(LS_PENDING, p2);   // got a real answer: this slip_id is settled one way or the other
    if (r.status === 401 && body.code === "passcode") { try { localStorage.removeItem(LS_PASS); } catch { /* private mode */ } }
    if (!r.ok) { await draftSettle(sl, claim, "release"); SENT_FLASH(id, explainRefusal(r.status, body.error || `HTTP ${r.status}`, body.code), true); return; }
    status = body.status || "received";
    await draftSettle(sl, claim, "done", body.duplicate ? "duplicate" : status);
    if (sl.status !== "sent") markSentLocally(sl, slip, body.duplicate ? "duplicate" : status);
    B.open.delete(id); saveOpen();
    B.msgs.set(id, { text: `${body.duplicate ? "Already received earlier" : "Sent"}. Trade bot status: ${status}${body.message ? " — " + body.message : ""}`, err: false });
    refreshBotStatus();
  } catch (e) {
    download(slip);
    SENT_FLASH(id, "Trade bot intake not set up, so the slip was saved as a file instead. Nothing was placed.", true);
  } finally {
    B.sending.delete(id); renderSlip({ board: true, force: true });
  }
  if (keep) return;
}

// Bot status for the Sent section: asks for this book's own sent slips by id (passcode), public fields only (no prices).
// Dec 18 2026: it used to read only the newest 100 slips of the whole store, so an older sent slip (many Quick slips and
// split slips in a day) kept its send-time "received" even after the bot placed it.
const STATUS_IDS_PER_CALL = 100;
function sentSlipIds() { return [...new Set(sentSlips().map(s => s.sent && s.sent.slip_id).filter(x => typeof x === "string" && /^[A-Za-z0-9-]{8,64}$/.test(x)))]; }
async function refreshBotStatus() {
  if (!syncOn() || !sentSlips().length) return;
  const ids = sentSlipIds(); if (!ids.length) return;
  try {
    const next = new Map(B.bot);
    for (let i = 0; i < ids.length; i += STATUS_IDS_PER_CALL) {
      const q = encodeURIComponent(ids.slice(i, i + STATUS_IDS_PER_CALL).join(","));
      const r = await fetch(`/api/slips?ids=${q}`, { headers: { "X-Slip-Passcode": passcode() }, cache: "no-store", credentials: "same-origin", signal: AbortSignal.timeout(10000) });
      if (!r.ok) return;
      const j = await r.json(); for (const s of j.slips || []) next.set(s.slip_id, s);
    }
    B.bot = next; B.botAt = Date.now(); renderSlip({ force: !document.activeElement || document.activeElement.tagName !== "INPUT" });
  } catch { /* offline */ }
}

// ---------- start ----------
function slipsInit() {
  const saved = load(LS_BOOK, null);
  if (saved && Array.isArray(saved.slips)) {
    B.slips = saved.slips.filter(s => s && SLIP_ID_OK.test(s.id) && Array.isArray(s.legs)); B.active = saved.active; B.rev = saved.rev || 0; B.tomb = Array.isArray(saved.tomb) ? saved.tomb : [];
  } else {
    // first run of the multi-slip page: the old single basket on this device becomes "Slip 1"
    const old = load(LS_SLIP, []), legs = [];
    for (const [id, leg] of old) {
      const nid = mapLegId(id, leg), line = nid && S.lines.get(nid);
      if (line && leg.tier) legs.push(snapOf(line, leg.side, leg.threshold, leg.tier));
    }
    if (legs.length) { const sl = makeSlip("", { legs }); B.slips.push(sl); B.active = sl.id; }
    bookSave();
  }
  B.open = new Set(load(LS_OPEN, [])); if (!B.open.size && B.slips.length) { const a = activeSlip(); if (a) B.open.add(a.id); }
  B.state = syncOn() ? "saving" : "off";
  { const sa = $("qsSendAll"); if (sa) sa.addEventListener("click", () => submitAllOpen()); }
  $("qsNew").addEventListener("click", () => { const s = createSlip(""); if (s) toast(`Created ${s.name}. New legs are added there.`); });
  $("addToNew").addEventListener("click", () => { const s = createSlip(""); if (s) toast(`Created ${s.name}. New legs are added there.`); });
  $("addToSel").addEventListener("change", e => setActive(e.target.value));
  $("queueSync").addEventListener("click", () => {
    const c = (prompt("Slip passcode (asked once on this device):") || "").trim();
    if (!c) return;
    try { localStorage.setItem(LS_PASS, c); } catch { /* private mode */ }
    B.ready = false; setQueueState("saving"); pullBook();
  });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { pullBook(); refreshBotStatus(); } });
  setInterval(pullBook, 20000); setInterval(refreshBotStatus, 45000);
  renderSlip({ board: true, force: true });
  const warn = enforceRules(); if (warn.length) toast(warn.join(" · "), true);
  if (syncOn()) { pullBook().then(refreshBotStatus); }
}
