"""Listed Kalshi strike VALUES for game totals and spreads (FIB-33, Dec 10 2026).

HARD RULE: this returns only strike numbers (thresholds such as 44.5 or 7.5) so the slate prices every listed strike
with OUR model. It never reads, returns or stores prices, volumes, bids, asks or any market probability, and nothing
here feeds projections, means, SDs, grading or backtests. Fail-soft: any error returns {} and the model grid is used.
Same public read-only endpoint and team codes as dashboard/netlify/lib/kalshi_strikes.mjs.
"""
from __future__ import annotations
import datetime as dt, json, re, urllib.parse, urllib.request

KALSHI_BASE = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = {"total": "KXNFLTOTAL", "spread": "KXNFLSPREAD"}
CODES = {
    "ARI": ["ARI", "AZ"], "ATL": ["ATL"], "BAL": ["BAL"], "BUF": ["BUF"], "CAR": ["CAR"], "CHI": ["CHI"], "CIN": ["CIN"],
    "CLE": ["CLE"], "DAL": ["DAL"], "DEN": ["DEN"], "DET": ["DET"], "GB": ["GB", "GNB"], "HOU": ["HOU"], "IND": ["IND"],
    "JAX": ["JAC", "JAX"], "KC": ["KC", "KAN"], "LA": ["LAR", "LA"], "LAC": ["LAC"], "LV": ["LV", "LVR"], "MIA": ["MIA"],
    "MIN": ["MIN"], "NE": ["NE", "NWE"], "NO": ["NO", "NOR"], "NYG": ["NYG"], "NYJ": ["NYJ"], "PHI": ["PHI"], "PIT": ["PIT"],
    "SEA": ["SEA"], "SF": ["SF", "SFO"], "TB": ["TB", "TAM"], "TEN": ["TEN"], "WAS": ["WAS", "WSH"],
}
MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def aliases(t):
    return CODES.get(t, [t])


def event_tails(game_id, kickoff_et):
    p = str(game_id or "").split("_")
    if len(p) < 4:
        return set()
    try:
        d0 = dt.date.fromisoformat(str(kickoff_et or "")[:10])
    except ValueError:
        return set()
    out = set()
    for k in (-1, 0, 1):
        d = d0 + dt.timedelta(days=k)
        tag = f"{d.year % 100:02d}{MON[d.month - 1]}{d.day:02d}"
        for a in aliases(p[2]):
            for h in aliases(p[3]):
                out.add(tag + a + h)
    return out


def ticker_team(ticker, away, home):
    """'KXNFLSPREAD-26DEC13HOUWAS-WAS8' -> 'WAS' (suffix letters matched against both teams' codes)."""
    suf = str(ticker or "").rsplit("-", 1)[-1]
    m = re.match(r"^([A-Z]+)\d", suf)
    if not m:
        return None
    code = m.group(1)
    for t in (away, home):
        if code in aliases(t):
            return t
    return None


def fetch_series(series, timeout=8, max_pages=10, opener=None):
    opener = opener or urllib.request.urlopen
    out, cursor, seen = [], "", set()
    for _ in range(max_pages):
        q = {"series_ticker": series, "status": "open", "limit": "1000"}
        if cursor:
            if cursor in seen:
                break
            seen.add(cursor)
            q["cursor"] = cursor
        req = urllib.request.Request(KALSHI_BASE + "/markets?" + urllib.parse.urlencode(q), headers={"User-Agent": "football-iq-export/1.0"})
        with opener(req, timeout=timeout) as r:
            j = json.loads(r.read().decode())
        out.extend(j.get("markets") or [])
        cursor = j.get("cursor") or ""
        if not cursor:
            break
    return out


def strikes_from_markets(games, total_mk, spread_mk):
    """games: slate game dicts (game_id, kickoff_et, away, home, winner). Returns {gid: {"total": [...], "fav": [...], "dog": [...]}}
    with ONLY floor_strike values. Favorite = our projected winner."""
    out = {}
    for g in games:
        gid = g.get("game_id")
        tails = event_tails(gid, g.get("kickoff_et"))
        if not tails:
            continue
        away, home, win = g.get("away"), g.get("home"), g.get("winner")
        rec = {"total": set(), "fav": set(), "dog": set()}
        for m in total_mk or []:
            ev = str(m.get("event_ticker") or "")
            if ev.split("-", 1)[-1] not in tails or m.get("strike_type") != "greater" or m.get("floor_strike") is None:
                continue
            rec["total"].add(float(m["floor_strike"]))
        for m in spread_mk or []:
            ev = str(m.get("event_ticker") or "")
            if ev.split("-", 1)[-1] not in tails or m.get("strike_type") != "greater" or m.get("floor_strike") is None:
                continue
            t = ticker_team(m.get("ticker"), away, home)
            if t is None or win in (None, "TIE"):
                continue
            rec["fav" if t == win else "dog"].add(float(m["floor_strike"]))
        if any(rec.values()):
            out[gid] = {k: sorted(v) for k, v in rec.items()}
    return out


def listed_strikes(games, fetch=fetch_series):
    """Fail-soft wrapper used by export_slate.py. Returns ({gid: strikes}, note)."""
    try:
        tm = fetch(SERIES["total"])
        sm = fetch(SERIES["spread"])
    except Exception as e:  # network / API change -> model grid only
        return {}, f"kalshi strike list unavailable ({type(e).__name__}); model grid only"
    out = strikes_from_markets(games, tm, sm)
    return out, f"kalshi strike values for {len(out)} games (thresholds only, no prices)"
