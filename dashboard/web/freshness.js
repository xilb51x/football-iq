// Football IQ dashboard: how fresh the data is (freshness.js v1.0, Dec 20 2026).
// James (Dec 20 2026 3:56 PM ET): "make it available on the dashboard when the last update was run so a user can confirm
// the latest data is present before placing a slip". Pure helpers only (no DOM); app.js and slips.js draw the text.
// Display only: nothing here blocks Send, changes a pick or reads any market data.
(function () {
  const FRESH_VERSION = "1.0";
  const DUE_BEFORE_MIN = 90;    // the after-inactives update normally runs ~90 min before kickoff (lists come out then)
  const STALE_BEFORE_MIN = 75;  // still not updated 75 min before kickoff: flag it as stale
  const PAGE_STALE_MS = 6 * 60e3; // the page checks for new projections every 2 min; no good check for 6 min = stale page

  // Times stored without an offset are Eastern (kickoff_et, frozen_at_et). generated_at carries its own offset (UTC).
  function etMs(s) {
    if (s == null || s === "") return NaN;
    let t = String(s).replace(" ", "T");
    if (!/[zZ]|[+-]\d\d:?\d\d$/.test(t)) { const m = +t.slice(5, 7); t += (m >= 4 && m <= 10) ? "-04:00" : "-05:00"; }
    return Date.parse(t);
  }
  function clock(ms, withDay = true) {
    if (!isFinite(ms)) return "unknown";
    const o = { hour: "numeric", minute: "2-digit", timeZone: "America/New_York" };
    if (withDay) o.weekday = "short";
    return `${new Date(ms).toLocaleString("en-US", o)} ET`;
  }
  const postInactives = g => /post_inactives/.test(String((g && g.model_version) || ""));

  // One game: what its numbers are and when they were last updated.
  function gameFresh(g, slate, now = Date.now()) {
    const ko = etMs(g && g.kickoff_et), gen = etMs(slate && slate.generated_at);
    const frozenAt = etMs(g && g.frozen_at_et);
    const after = !!(g && g.frozen) && postInactives(g);
    const at = g && g.frozen && isFinite(frozenAt) ? frozenAt : gen;
    const minsToKo = isFinite(ko) ? (ko - now) / 60e3 : Infinity;
    const r = { at, after, kicked: minsToKo <= 0, stale: false, text: "", why: "" };
    if (r.kicked) {
      r.text = after ? `Updated ${clock(at)} after inactives` : `Last update ${clock(at)}, no after-inactives update before kickoff`;
      return r;
    }
    if (after) { r.text = `Updated ${clock(at)} after inactives`; return r; }
    const due = isFinite(ko) ? ko - DUE_BEFORE_MIN * 60e3 : NaN;
    if (minsToKo <= STALE_BEFORE_MIN) {
      r.stale = true;
      r.text = `Last update ${clock(at)}. The after-inactives update was due ${clock(due, false)} and hasn't come in`;
      r.why = `${g.away}@${g.home} not updated after inactives`;
      return r;
    }
    r.text = `${g && g.frozen ? "Locked" : "Published"} ${clock(at)}. After-inactives update ~${clock(due, false)}`;
    return r;
  }

  // The whole page: header line + one stale flag. lastCheck = last time the page reached the server (ms).
  function slateFresh(slate, games, lastCheck, now = Date.now()) {
    const gen = etMs(slate && slate.generated_at);
    const why = [];
    for (const g of games || []) { const f = gameFresh(g, slate, now); if (f.stale) why.push(f.why); }
    const pageOld = isFinite(lastCheck) && now - lastCheck > PAGE_STALE_MS;
    if (pageOld) why.unshift(`page last checked ${clock(lastCheck, false)}; reload`);
    const text = `Projections updated ${clock(gen)}${isFinite(lastCheck) ? ` · checked ${clock(lastCheck, false)}` : ""}`;
    return { text, stale: why.length > 0, why, gen };
  }

  // Slip card: the freshness of the games its legs come from.
  function slipFresh(gamesOfLegs, slate, now = Date.now()) {
    const fs = (gamesOfLegs || []).map(g => ({ g, f: gameFresh(g, slate, now) })).filter(x => !x.f.kicked);
    const stale = fs.filter(x => x.f.stale).map(x => `${x.g.away}@${x.g.home}`);
    const oldest = fs.reduce((m, x) => Math.min(m, x.f.at), Infinity);
    return { stale, oldest, text: isFinite(oldest) ? `Leg projections updated ${clock(oldest)}${fs.length > 1 ? " (oldest game)" : ""}` : "" };
  }

  globalThis.__FIQ_FRESH = { FRESH_VERSION, DUE_BEFORE_MIN, STALE_BEFORE_MIN, PAGE_STALE_MS, etMs, clock, gameFresh, slateFresh, slipFresh };
})();
