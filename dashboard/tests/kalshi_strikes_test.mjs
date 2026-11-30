// node tests/kalshi_strikes_test.mjs   exit 0 = pass
import { eventTails, normName, strikesFromMarkets, strikesForGames } from "../netlify/lib/kalshi_strikes.mjs";
import { publicSlip } from "../netlify/lib/slips.mjs";

let n = 0, failed = 0;
function t(cond, msg) { n++; if (!cond) { failed++; console.error("FAIL", msg); } else console.log("ok  ", msg); }

t(normName("John Metchie III") === "john metchie", "normName strips III");
t(normName("Chris Godwin Jr.") === "chris godwin", "normName strips Jr.");

const tails = eventTails("2026_12_CAR_TB", "2026-11-30T20:15:00-05:00");
t(tails.has("26NOV30CARTB"), "CARTB event tail for kickoff day");
t(tails.has("26NOV30CARTAM"), "TB alias TAM");
t(tails.has("26NOV29CARTB") && tails.has("26DEC01CARTB"), "±1 day tails");

const mk = [
  { event_ticker: "KXNFLPASSYDS-26NOV30CARTB", yes_sub_title: "Bryce Young: 350+", strike_type: "greater", floor_strike: 349.5, yes_ask_dollars: "0.05" },
  { event_ticker: "KXNFLPASSYDS-26NOV30CARTB", yes_sub_title: "Bryce Young: 325+", strike_type: "greater", floor_strike: 324.5 },
  { event_ticker: "KXNFLPASSYDS-26NOV26OTHER", yes_sub_title: "Bryce Young: 400+", strike_type: "greater", floor_strike: 399.5 },
];
const by = strikesFromMarkets(mk, tails);
t(JSON.stringify(by.get("bryce young")) === JSON.stringify([325, 350]), "thresholds from floor+0.5, other game ignored");
t(!JSON.stringify(by.get("bryce young") || []).includes("0.05"), "strikes list has no prices");

const fetchImpl = async (url) => {
  const u = String(url);
  const series = new URL(u).searchParams.get("series_ticker");
  const markets = series === "KXNFLPASSYDS" ? mk : [];
  return { ok: true, json: async () => ({ markets }) };
};
const data = await strikesForGames([{ game_id: "2026_12_CAR_TB", kickoff_et: "2026-11-30T20:15:00-05:00" }], fetchImpl);
t(data.games["2026_12_CAR_TB"]["pass yds"]["bryce young"].join() === "325,350", "strikesForGames maps game+stat+player");
t(!JSON.stringify(data).includes("yes_ask_dollars"), "payload has no ask fields");

const pub = publicSlip({
  slip_id: "s1", status: "paper_filled", mode: "combo", paper: true, stake_usd: 5,
  created_at: "2026-11-30T18:30:00Z",
  slip_json: { legs: [{ line_id: "L1", player: "Bryce Young", stat: "pass yds", side: "under", threshold: 345 }] },
  result_json: { message: "paper fill", legs: [{ line_id: "L1", status: "paper_filled", requested_threshold: 345, matched_threshold: 350, snap_dist: 5, snap: "Under 345 -> Under 350", ticker: "SECRET", ask: 0.96 }] },
});
t(pub.legs[0].snap === "Under 345 -> Under 350", "publicSlip keeps snap text");
t(pub.legs[0].matched_threshold === 350, "publicSlip keeps matched strike");
t(pub.legs[0].ticker == null && pub.legs[0].ask == null, "publicSlip still strips ticker and ask");

if (failed) { console.error(failed + " failed of " + n); process.exit(1); }
console.log("all " + n + " ok");
