// node tests/kalshi_strikes_test.mjs   exit 0 = pass
import { eventTails, normName, strikesFromMarkets, strikesForGames, fetchSeries, gamesForStrikes, STAT_SERIES, TEAM_CODES, thresholdOf } from "../netlify/lib/kalshi_strikes.mjs";
import { publicSlip } from "../netlify/lib/slips.mjs";

let n = 0, failed = 0;
function t(cond, msg) { n++; if (!cond) { failed++; console.error("FAIL", msg); } else console.log("ok  ", msg); }

t(normName("John Metchie III") === "john metchie", "normName strips III");
t(normName("Chris Godwin Jr.") === "chris godwin", "normName strips Jr.");
t(normName("Michael Penix Jr.") === "michael penix", "normName strips Jr. on Penix");
t(normName("Joe Milton III") === "joe milton", "normName strips III on Milton");
t(normName("Kenneth Walker III") === "kenneth walker", "normName strips III on Walker");
t(normName("J.J. McCarthy") === "jj mccarthy", "normName collapses J.J.");
t(normName("C.J. Stroud") === "cj stroud", "normName collapses C.J.");
t(normName("Amon-Ra St. Brown") === "amon ra st brown", "normName splits hyphen and St.");
t(normName("Ja'Marr Chase") === "jamarr chase", "normName drops apostrophe");
t(normName("D'Andre Swift") === "dandre swift", "normName drops leading apostrophe");

const tails = eventTails("2026_12_CAR_TB", "2026-11-30T20:15:00-05:00");
t(tails.has("26NOV30CARTB"), "CARTB event tail for kickoff day");
t(tails.has("26NOV30CARTAM"), "TB alias TAM");
t(tails.has("26NOV29CARTB") && tails.has("26DEC01CARTB"), "±1 day tails");

const NFLVERSE = ["ARI","ATL","BAL","BUF","CAR","CHI","CIN","CLE","DAL","DEN","DET","GB","HOU","IND","JAX","KC","LA","LAC","LV","MIA","MIN","NE","NO","NYG","NYJ","PHI","PIT","SEA","SF","TB","TEN","WAS"];
t(NFLVERSE.length === 32, "32 nflverse teams");
for (const team of NFLVERSE) {
  const opp = team === "PIT" ? "DAL" : "PIT";
  const got = eventTails(`2026_13_${team}_${opp}`, "2026-12-06T13:00:00");
  const want = "26DEC06" + TEAM_CODES[team][0] + TEAM_CODES[opp][0];
  t(got.has(want), `${team} tail ${want}`);
}
const tnfTails = eventTails("2026_13_KC_LA", "2026-12-03T20:15:00");
t(tnfTails.has("26DEC03KCLAR"), "TNF tail uses LAR");
t(tnfTails.has("26DEC03KCLA"), "TNF tail also keeps LA");
t(eventTails("2026_13_TB_LA", "2026-09-14T20:15:00").has("26SEP14TBLA"), "historical Rams code LA");
t(eventTails("2026_13_JAX_CHI", "2026-12-06T13:00:00").has("26DEC06JACCHI"), "JAX maps to JAC");
t(eventTails("2026_13_WAS_TEN", "2026-12-06T13:00:00").has("26DEC06WASTEN"), "WAS tail");
t(eventTails("2026_13_WAS_TEN", "2026-12-06T13:00:00").has("26DEC06WSHTEN"), "WSH alias");
t(eventTails("2026_13_LV_NE", "2026-12-06T13:00:00").has("26DEC06LVNE"), "LV and NE primary codes");
t(eventTails("2026_13_LV_NE", "2026-12-06T13:00:00").has("26DEC06LVRNE"), "LV alias LVR");
t(eventTails("2026_13_GB_NO", "2026-12-06T13:00:00").has("26DEC06GBNO"), "GB and NO primary codes");
const lac = eventTails("2026_13_LAC_TB", "2026-12-06T13:00:00");
t(lac.has("26DEC06LACTB"), "Chargers stay LAC");
t(!lac.has("26DEC06LATB") && !lac.has("26DEC06LARTB"), "Chargers are not expanded as Rams");

const SERIES = {
  "pass att": "KXNFLPASSATT", "completions": "KXNFLPASSCOMP", "pass yds": "KXNFLPASSYDS", "pass TD": "KXNFLPASSTDS",
  "INT": "KXNFLPASSINT", "rush att": "KXNFLRSHATT", "rush yds": "KXNFLRSHYDS", "receptions": "KXNFLREC",
  "rec yds": "KXNFLRECYDS", "rush+rec yds": "KXNFLRRYDS", "anytime TD": "KXNFLTD",
};
for (const [stat, series] of Object.entries(SERIES)) t(STAT_SERIES[stat] === series, `series ${stat} -> ${series}`);
t(!Object.values(STAT_SERIES).includes("KXNFLPASSTD"), "pass TD is not the short ticker");
t(!Object.values(STAT_SERIES).includes("KXNFLINT"), "INT is not the short ticker");
t(STAT_SERIES["anytime TD"] === "KXNFLTD", "series anytime TD -> KXNFLTD");
// Live KXNFLTD rows: 1+, 2+, 3+ touchdowns
{
  const tdRows = [
    { ticker: "KXNFLTD-26DEC20DETMIN-DETJGIBBS0-1", event_ticker: "KXNFLTD-26DEC20DETMIN", yes_sub_title: "Jahmyr Gibbs: 1+", strike_type: "greater", floor_strike: 0.5 },
    { ticker: "KXNFLTD-26DEC20DETMIN-DETJGIBBS0-2", event_ticker: "KXNFLTD-26DEC20DETMIN", yes_sub_title: "Jahmyr Gibbs: 2+", strike_type: "greater", floor_strike: 1.5 },
    { ticker: "KXNFLTD-26DEC20DETMIN-DETJGIBBS0-3", event_ticker: "KXNFLTD-26DEC20DETMIN", yes_sub_title: "Jahmyr Gibbs: 3+", strike_type: "greater", floor_strike: 2.5 },
  ];
  const mTd = strikesFromMarkets(tdRows, eventTails("2026_15_DET_MIN", "2026-12-20T13:00:00"));
  t(JSON.stringify(mTd.get("jahmyr gibbs")) === "[1,2,3]", "KXNFLTD parses 1+, 2+, 3+ strikes");
}

const mk = [
  { event_ticker: "KXNFLPASSYDS-26NOV30CARTB", yes_sub_title: "Bryce Young: 350+", strike_type: "greater", floor_strike: 349.5, yes_ask_dollars: "0.05" },
  { event_ticker: "KXNFLPASSYDS-26NOV30CARTB", yes_sub_title: "Bryce Young: 325+", strike_type: "greater", floor_strike: 324.5 },
  { event_ticker: "KXNFLPASSYDS-26NOV26OTHER", yes_sub_title: "Bryce Young: 400+", strike_type: "greater", floor_strike: 399.5 },
];
const by = strikesFromMarkets(mk, tails);
t(JSON.stringify(by.get("bryce young")) === JSON.stringify([325, 350]), "thresholds from the N+ label, other game ignored");
t(!JSON.stringify(by.get("bryce young") || []).includes("0.05"), "strikes list has no prices");
const floorOnly = strikesFromMarkets([
  { event_ticker: "KXNFLPASSYDS-26NOV30CARTB", yes_sub_title: "Bryce Young", strike_type: "greater", floor_strike: 349.5 },
], tails);
t(floorOnly.get("bryce young").join() === "350", "floor+0.5 when the row has no N+ label");
t(thresholdOf({ yes_sub_title: "Patrick Mahomes: 1+", strike_type: "greater", floor_strike: 1 }) === 1, "labeled 1+ stays 1 when floor is an integer");

// Live TNF rows: event KXNFLPASSTDS-26DEC03KCLAR, eight open markets, floors 0.5/1.5/2.5/3.5.
const tnf = [
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-LARMSTAFFORD9-4", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Matthew Stafford: 4+", strike_type: "greater", floor_strike: 3.5, yes_ask_dollars: "0.0300" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-LARMSTAFFORD9-3", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Matthew Stafford: 3+", strike_type: "greater", floor_strike: 2.5, yes_ask_dollars: "0.1200" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-LARMSTAFFORD9-2", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Matthew Stafford: 2+", strike_type: "greater", floor_strike: 1.5, yes_ask_dollars: "0.3700" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-LARMSTAFFORD9-1", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Matthew Stafford: 1+", strike_type: "greater", floor_strike: 0.5, yes_ask_dollars: "0.7400" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-KCPMAHOMES15-4", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Patrick Mahomes: 4+", strike_type: "greater", floor_strike: 3.5, yes_ask_dollars: "0.0500" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-KCPMAHOMES15-3", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Patrick Mahomes: 3+", strike_type: "greater", floor_strike: 2.5, yes_ask_dollars: "0.1800" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-KCPMAHOMES15-2", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Patrick Mahomes: 2+", strike_type: "greater", floor_strike: 1.5, yes_ask_dollars: "0.4600" },
  { ticker: "KXNFLPASSTDS-26DEC03KCLAR-KCPMAHOMES15-1", event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Patrick Mahomes: 1+", strike_type: "greater", floor_strike: 0.5, yes_ask_dollars: "0.8000" },
];
const tnfBy = strikesFromMarkets(tnf, tnfTails);
t(tnfBy.get("patrick mahomes").join() === "1,2,3,4", "Mahomes pass TD strikes are 1 through 4");
t(tnfBy.get("matthew stafford").join() === "1,2,3,4", "Stafford pass TD strikes are 1 through 4");
t(!JSON.stringify([...tnfBy.values()]).includes("0.80") && !JSON.stringify([...tnfBy.values()]).includes("0.5"), "TNF strikes are whole numbers with no asks");

const labeledOnly = strikesFromMarkets([
  { event_ticker: "KXNFLPASSTDS-26DEC03KCLAR", yes_sub_title: "Patrick Mahomes: 2+", strike_type: "custom", floor_strike: null },
], tnfTails);
t(labeledOnly.get("patrick mahomes").join() === "2", "N+ label counts when strike_type is not greater");

const now = Date.parse("2026-12-04T01:08:00Z"); // 8:08 PM ET, before the 8:15 PM ET kickoff
const naive = Date.parse("2026-12-03T20:15:00");
t(now >= naive + 4.5 * 3600e3, "a UTC parse of the wall clock is already past kickoff + 4.5h");
const open = gamesForStrikes([
  { game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00", away: "KC", home: "LA" },
  { game_id: "2026_13_DAL_SEA", kickoff_et: "2026-12-07T20:15:00" },
  { game_id: "2026_10_OLD", kickoff_et: "2026-11-10T20:15:00" },
], now);
t(open.map(g => g.game_id).join() === "2026_13_KC_LA,2026_13_DAL_SEA", "ET clock keeps TNF at 8:08 PM ET and drops last month");
t(open[0].away == null && open[0].kickoff_et === "2026-12-03T20:15:00", "picker games keep only id and kickoff");
t(gamesForStrikes([{ game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03 20:15:00" }], now).length === 1, "space-separated ET kickoff still counts");
const late = Date.parse("2026-12-04T05:46:00Z"); // 12:46 AM ET, past 8:15 PM ET + 4.5h
t(gamesForStrikes([{ game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00" }], late).length === 0, "drops after real kickoff + 4.5h");
const julyNow = Date.parse("2026-07-05T01:00:00Z");
t(gamesForStrikes([{ game_id: "2026_01_KC_LA", kickoff_et: "2026-07-04T20:00:00" }], julyNow).length === 1, "July wall clock uses EDT");

let pages = [];
const fetchImpl = async (url) => {
  const u = new URL(String(url));
  const series = u.searchParams.get("series_ticker");
  const cursor = u.searchParams.get("cursor") || "";
  pages.push({ series, cursor, limit: u.searchParams.get("limit") });
  if (series !== "KXNFLPASSTDS") return { ok: true, json: async () => ({ markets: [], cursor: "" }) };
  if (!cursor) {
    return { ok: true, json: async () => ({
      markets: [{ event_ticker: "KXNFLPASSTDS-26DEC06JACCHI", yes_sub_title: "Trevor Lawrence: 1+", strike_type: "greater", floor_strike: 0.5, yes_ask_dollars: "0.4100" }],
      cursor: "page-2",
    }) };
  }
  if (cursor === "page-2") return { ok: true, json: async () => ({ markets: tnf, cursor: "" }) };
  throw new Error("unexpected cursor " + cursor);
};
const data = await strikesForGames([
  { game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00" },
  { game_id: "2026_13_JAX_CHI", kickoff_et: "2026-12-06T13:00:00" },
], fetchImpl);
t(data.games["2026_13_KC_LA"]["pass TD"]["patrick mahomes"].join() === "1,2,3,4", "page 2 still fills Mahomes");
t(data.games["2026_13_KC_LA"]["pass TD"]["matthew stafford"].join() === "1,2,3,4", "page 2 still fills Stafford");
t(data.games["2026_13_JAX_CHI"]["pass TD"]["trevor lawrence"].join() === "1", "page 1 game is kept");
t(pages.filter(p => p.series === "KXNFLPASSTDS").map(p => p.cursor).join("|") === "|page-2", "pass TD fetch follows the cursor");
t(pages.every(p => p.limit === "1000"), "each page asks for limit 1000");
t(!JSON.stringify(data).includes("yes_ask_dollars") && !JSON.stringify(data).includes("0.8000"), "payload has no ask fields");
t(data.stats_checked.join() === Object.keys(SERIES).join(), "every prop stat is checked");

let loops = 0;
const looping = async () => {
  loops++;
  return { ok: true, json: async () => ({ markets: tnf.slice(0, 1), cursor: "same" }) };
};
const looped = await fetchSeries("KXNFLPASSTDS", looping);
t(loops === 2 && looped.length === 2, "a repeated cursor stops the page loop");

const pub = publicSlip({
  slip_id: "s1", status: "paper_filled", mode: "combo", paper: true, stake_usd: 5,
  created_at: "2026-11-30T18:30:00Z",
  slip_json: { legs: [{ line_id: "L1", player: "Bryce Young", stat: "pass yds", side: "under", threshold: 345 }] },
  result_json: { message: "paper fill", legs: [{ line_id: "L1", status: "paper_filled", requested_threshold: 345, matched_threshold: 350, snap_dist: 5, snap: "Under 345 -> Under 350", ticker: "SECRET", ask: 0.96 }] },
});
t(pub.legs[0].snap === "Under 345 -> Under 350", "publicSlip keeps snap text");
t(pub.legs[0].matched_threshold === 350, "publicSlip keeps matched strike");
t(pub.legs[0].ticker == null && pub.legs[0].ask == null, "publicSlip still strips ticker and ask");

// FIB-8 nit 5: series are fetched in parallel, but pagination inside one series stays serial.
{
  let inFlight = 0, maxInFlight = 0;
  const order = [];
  const slow = async (url) => {
    const u = new URL(url);
    const series = u.searchParams.get("series_ticker");
    inFlight++; maxInFlight = Math.max(maxInFlight, inFlight);
    await new Promise(r => setTimeout(r, 15));
    inFlight--;
    order.push(series + ":" + (u.searchParams.get("cursor") || "p1"));
    if (series === "KXNFLPASSTDS" && !(u.searchParams.get("cursor"))) return { ok: true, json: async () => ({ markets: [], cursor: "next" }) };
    return { ok: true, json: async () => ({ markets: [], cursor: "" }) };
  };
  await strikesForGames([{ game_id: "2026_13_KC_LA", kickoff_et: "2026-12-03T20:15:00" }], slow);
  const nSeries = Object.keys(STAT_SERIES).length;
  t(maxInFlight === nSeries, "picker fetches all " + nSeries + " stat series in parallel (max in flight " + maxInFlight + ")");
  t(order.indexOf("KXNFLPASSTDS:p1") < order.indexOf("KXNFLPASSTDS:next"), "pages of one series stay in order");
}

if (failed) { console.error(failed + " failed of " + n); process.exit(1); }
console.log("all " + n + " ok");
