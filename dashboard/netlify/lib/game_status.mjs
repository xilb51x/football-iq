// Game status for the board (display only): which games are live and which are over, from ESPN's public NFL
// scoreboard, the same source the publish jobs use (code/notte/*/main.py events(): status.type.completed = final).
// Only status fields leave this module: no scores, odds or any other ESPN data. Sending rules do not use this
// (pregame-only is still kickoff time, in slips.mjs and the trade bot).
export const ESPN_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard";
const E2N = { LAR: "LA", WSH: "WAS" };   // ESPN -> nflverse team codes (same map as the publish jobs)

// ESPN scoreboard JSON -> { "<season>_<WW>_<AWAY>_<HOME>": { state: "pre"|"in"|"post", final, detail } }
export function statusFromScoreboard(sb, season, week) {
  const out = {};
  for (const e of (sb && sb.events) || []) {
    const comp = (e.competitions || [])[0] || {};
    const side = {};
    for (const c of comp.competitors || []) { const a = c?.team?.abbreviation; if (a) side[c.homeAway] = E2N[a] || a; }
    if (!side.home || !side.away) continue;
    const t = (comp.status || e.status || {}).type || {};
    const state = ["pre", "in", "post"].includes(t.state) ? t.state : null;
    out[`${season}_${String(week).padStart(2, "0")}_${side.away}_${side.home}`] =
      { state, final: t.completed === true, detail: typeof t.shortDetail === "string" ? t.shortDetail.slice(0, 40) : null };
  }
  return out;
}
