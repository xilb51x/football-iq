// I/O for the slip grader (lib/slip_grades.mjs): read trade-slips rows + public football-results CSVs, write the report blob.
// Used by functions/slip_grades_job.mts (schedule) and functions/slip_grades.mts (GET, passcode, ?refresh=1).
import { getStore } from "@netlify/blobs";
import { SLATE_KEY } from "./slips.mjs";
import { gradeSlips, parseCsv } from "./slip_grades.mjs";
import { storeName } from "./env_guard.mjs";

export const REPORT_STORE = "slip-grades";   // private: P&L lives here, never in the public "football" store or the repo
const RESULTS_RAW = "https://raw.githubusercontent.com/xilb51x/football-iq/football-results/football/results";

async function rowsOf(store) {
  const rows = [];
  let cursor;
  do {
    const page = await store.list(cursor ? { cursor } : {});
    const got = await Promise.all((page.blobs || []).map((b) => store.get(b.key, { type: "json" }).catch(() => null)));
    for (const r of got) if (r && typeof r === "object" && r.slip_id) rows.push(r);
    cursor = page.cursor || undefined;
  } while (cursor);
  return rows;
}

async function csvOf(week, name) {
  try {
    const r = await fetch(`${RESULTS_RAW}/week${String(week).padStart(2, "0")}/${name}`, { signal: AbortSignal.timeout(8000) });
    return r.ok ? parseCsv(await r.text()) : [];
  } catch { return []; }
}

// Grade the slate's week and the week before it; store week-NN.json and latest.json. Returns the slate week's report.
export async function runSlipGrades(context, weeks) {
  const football = getStore({ name: "football", consistency: "strong" });
  const slate = await football.get(SLATE_KEY, { type: "json" }).catch(() => null);
  const season = slate?.season, cur = slate?.week;
  const list = weeks && weeks.length ? weeks : (cur ? [cur, cur - 1].filter(w => w > 0) : []);
  if (!list.length) return null;
  const rows = await rowsOf(getStore({ name: storeName("trade-slips", context), consistency: "strong" }));
  const out = getStore({ name: storeName(REPORT_STORE, context), consistency: "strong" });
  let first = null;
  for (const week of list) {
    const [lines, games] = await Promise.all([csvOf(week, "grades_lines.csv"), csvOf(week, "grades_games.csv")]);
    const rep = gradeSlips(rows, { season, week, lines, games });
    rep.actuals = { lines: lines.length, games: games.length };
    if (rep.totals.slips || week === cur) await out.setJSON(`week-${week}.json`, rep);
    if (!first) { first = rep; await out.setJSON("latest.json", rep); }
  }
  return first;
}
