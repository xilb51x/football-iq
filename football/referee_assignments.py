"""Pre-kickoff NFL referee assignments and crew-tendency helpers.

Priority for a game (first non-empty wins):
  1. nflverse games.csv `referee` when populated
  2. nflverse officials.csv (off_pos == 'R')
  3. Football Zebras weekly assignment posts (parsed, cached)
  4. ESPN game-summary officials via input_metrics.espn_officials(), when provided

Fail-closed: if the crew is still unknown, return None and leave ref_pen / ref_plays at 0.
Never looks at the same game's play-by-play to infer the crew (pre-kickoff only).
Football data only: no betting, line, odds, or Kalshi columns are read.
"""
from __future__ import annotations

import csv
import json
import os
import re
import time
import urllib.error
import urllib.request
from html import unescape
from pathlib import Path

BAN = re.compile(r"spread|total_line|odds|moneyline|vegas|_line$|over_under|implied|kalshi|book", re.I)

# NFL nicknames / short names used on Football Zebras assignment pages.
NICK = {
    "cardinals": "ARI", "arizona": "ARI",
    "falcons": "ATL", "atlanta": "ATL",
    "ravens": "BAL", "baltimore": "BAL",
    "bills": "BUF", "buffalo": "BUF",
    "panthers": "CAR", "carolina": "CAR",
    "bears": "CHI", "chicago": "CHI",
    "bengals": "CIN", "cincinnati": "CIN",
    "browns": "CLE", "cleveland": "CLE",
    "cowboys": "DAL", "dallas": "DAL",
    "broncos": "DEN", "denver": "DEN",
    "lions": "DET", "detroit": "DET",
    "packers": "GB", "green bay": "GB",
    "texans": "HOU", "houston": "HOU",
    "colts": "IND", "indianapolis": "IND",
    "jaguars": "JAX", "jags": "JAX", "jacksonville": "JAX",
    "chiefs": "KC", "kansas city": "KC",
    "raiders": "LV", "las vegas": "LV", "oakland": "LV",
    "chargers": "LAC", "los angeles chargers": "LAC", "san diego": "LAC",
    "rams": "LA", "los angeles rams": "LA", "st. louis": "LA",
    "dolphins": "MIA", "miami": "MIA",
    "vikings": "MIN", "minnesota": "MIN",
    "patriots": "NE", "new england": "NE",
    "saints": "NO", "new orleans": "NO",
    "giants": "NYG", "new york giants": "NYG",
    "jets": "NYJ", "new york jets": "NYJ",
    "eagles": "PHI", "philadelphia": "PHI",
    "steelers": "PIT", "pittsburgh": "PIT",
    "49ers": "SF", "forty-niners": "SF", "niners": "SF", "san francisco": "SF",
    "seahawks": "SEA", "seattle": "SEA",
    "buccaneers": "TB", "bucs": "TB", "tampa bay": "TB", "tampa": "TB",
    "titans": "TEN", "tennessee": "TEN",
    "commanders": "WAS", "washington": "WAS",
}

ZEBRAS_WEEK = "https://www.footballzebras.com/{year}/{month:02d}/week-{week}-referee-assignments-{year}/"
ZEBRAS_CAT = "https://www.footballzebras.com/category/assignments/"
UA = "football-iq-referee-assignments/1.0 (read-only; cached)"
WIN, K = 40, 8.0  # same shrink as football/metric_layer.py referee features (r21_bt.py)
LIVE_TIMEOUT, LIVE_TRIES = 5, 1  # short budget for the publish window (not the Actions refit)
_RESOLVE_MEMO = {}
_MONTHS = {1: (9,), 2: (9,), 3: (9, 10), 4: (9, 10), 5: (10,), 6: (10,), 7: (10,),
           8: (10, 11), 9: (10, 11), 10: (11,), 11: (11,), 12: (11, 12),
           13: (11, 12), 14: (12,), 15: (12,), 16: (12,), 17: (12, 1), 18: (1, 12)}

_REF_RE = re.compile(
    r'<div class=["\']b_post-game["\']>\s*([^<]+?)\s*</div>\s*'
    r'<div class=["\']b_post-referee["\']>\s*([^<]+?)\s*</div>',
    re.I,
)
_SUB_MARK = re.compile(r"[\u21c5⇅↑↓]+\s*$")
_WS = re.compile(r"\s+")


def normalize_name(name):
    """'clete  blakeman ⇅' -> 'Clete Blakeman'. Empty / unknown -> None."""
    if name is None:
        return None
    s = unescape(str(name)).strip()
    s = re.sub(r"[\u21c5⇅↑↓]+", " ", s)
    s = _WS.sub(" ", s).strip(" -|,;.")
    s = re.sub(r"^(referee|ref|official)\s+", "", s, flags=re.I)
    if not s or s in {"?", "NA", "N/A", "None"} or "<" in s:
        return None
    # Keep two-token "First Last" names (every nflverse games.csv referee is this shape).
    bits = [b for b in s.replace(".", "").split(" ") if b]
    if len(bits) < 2:
        return None
    return " ".join(b[:1].upper() + b[1:] for b in bits[:3])


def _team(token):
    s = _WS.sub(" ", unescape(str(token or "")).strip().lower())
    s = re.sub(r"^(the)\s+", "", s)
    if s.upper() in NICK.values() or s.upper() in {"ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
                                                    "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
                                                    "LV", "LAC", "LA", "MIA", "MIN", "NE", "NO", "NYG",
                                                    "NYJ", "PHI", "PIT", "SF", "SEA", "TB", "TEN", "WAS"}:
        return s.upper() if len(s) <= 3 else NICK.get(s)
    # try last word (Buccaneers) then full string (Green Bay)
    last = s.split()[-1] if s else ""
    return NICK.get(s) or NICK.get(last)


def game_id(season, week, away, home):
    return f"{int(season)}_{int(week):02d}_{away}_{home}"


def parse_zebras_html(html, season=None, week=None, source="football_zebras"):
    """Parse a Football Zebras weekly assignment page. Returns a list of assignment dicts."""
    if not html:
        return []
    text = unescape(html)
    out = []
    for game, ref in _REF_RE.findall(text):
        if " at " not in game:
            continue
        away_s, home_s = [p.strip() for p in game.split(" at ", 1)]
        away, home, name = _team(away_s), _team(home_s), normalize_name(ref)
        if not (away and home and name):
            continue
        rec = {"away": away, "home": home, "referee": name, "source": source,
               "matchup": f"{away_s} at {home_s}"}
        if season is not None:
            rec["season"] = int(season)
        if week is not None:
            rec["week"] = int(week)
            rec["game_id"] = game_id(season, week, away, home)
        out.append(rec)
    return out


def parse_espn_referee(crew_or_summary):
    """Extract a normalized referee name from espn_officials() output or a raw summary dict."""
    if not crew_or_summary:
        return None
    if isinstance(crew_or_summary, dict):
        try:
            import input_metrics as IM
            crew_or_summary = IM.espn_officials(crew_or_summary)
        except Exception:  # noqa: BLE001
            return None
    s = str(crew_or_summary)
    m = re.search(r"Referee:?\s+([A-Za-z][A-Za-z.'-]+(?:\s+[A-Za-z][A-Za-z.'-]+)+)", s)
    if m:
        return normalize_name(m.group(1))
    # Bare "First Last" is ok; sentences / leftover HTML are not a crew.
    if "<" in s or len(s.split()) != 2:
        return None
    return normalize_name(s)


def clear_memo():
    """Reset the in-process resolve memo (tests)."""
    _RESOLVE_MEMO.clear()


def default_cache_path():
    return os.environ.get("REF_ASSIGN_CACHE") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "cache", "referee_assignments.json"
    )


def _load_cache(path):
    try:
        if path and os.path.exists(path):
            data = json.load(open(path))
            if isinstance(data, dict) and not any(BAN.search(k) for k in data):
                return data
    except Exception:  # noqa: BLE001
        pass
    return {"pages": {}, "games": {}}


def _save_cache(path, data):
    if not path:
        return
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except Exception:  # noqa: BLE001
        pass


def _get(url, timeout=20, tries=2):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace"), int(getattr(resp, "status", 200) or 200)
        except Exception as e:  # noqa: BLE001
            err = e
            if isinstance(e, urllib.error.HTTPError) and e.code in (404, 403):
                break
            time.sleep(1 + i)
    raise err


def zebras_urls(season, week):
    """Likely Football Zebras URLs for a regular-season week (month can straddle)."""
    year, week = int(season), int(week)
    months = list(_MONTHS.get(week, (9, 10, 11, 12, 1)))
    urls = []
    for m in months:
        y = year + 1 if m == 1 and week >= 17 else year
        urls.append(ZEBRAS_WEEK.format(year=y, month=m, week=week))
        if y != year:
            urls.append(ZEBRAS_WEEK.format(year=year, month=m, week=week))
    # unique, stable order
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); out.append(u)
    return out


def fetch_zebras_week(season, week, cache_path=None, html=None, offline=None,
                      timeout=None, tries=None, live=False):
    """Return parsed assignments for one week. `html` skips the network (tests). Fail-soft: [] on error.

    Failed or empty fetches are cached (negative cache) so a later call in the same
    process — or a later run with the same cache file — does not hammer Football Zebras.
    `live=True` uses a short timeout (5s, 1 try) for the publish window.
    """
    offline = _env_offline() if offline is None else offline
    if live:
        timeout = LIVE_TIMEOUT if timeout is None else timeout
        tries = LIVE_TRIES if tries is None else tries
    else:
        timeout = 20 if timeout is None else timeout
        tries = 2 if tries is None else tries
    if html is not None:
        return parse_zebras_html(html, season, week)
    cache_path = cache_path or default_cache_path()
    cache = _load_cache(cache_path)
    key = f"{int(season)}_{int(week):02d}"
    pages = cache.setdefault("pages", {})
    for url in zebras_urls(season, week):
        cached = pages.get(url)
        if cached is not None and "assignments" in cached:
            recs = cached.get("assignments") or []
            if recs:
                return recs
            continue  # negative cache: do not refetch a known miss / error
        if offline:
            continue
        try:
            body, status = _get(url, timeout=timeout, tries=tries)
        except Exception as e:  # noqa: BLE001
            pages[url] = {"url": url, "status": "error", "error": str(e)[:160],
                          "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                          "assignments": [], "negative": True, "week": key}
            _save_cache(cache_path, cache)
            continue
        recs = parse_zebras_html(body, season, week, source="football_zebras")
        pages[url] = {"url": url, "status": status, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                      "assignments": recs, "week": key, "negative": not bool(recs)}
        if recs:
            for r in recs:
                if r.get("game_id"):
                    cache.setdefault("games", {})[r["game_id"]] = {
                        "referee": r["referee"], "source": r["source"], "url": url,
                        "season": int(season), "week": int(week),
                    }
            _save_cache(cache_path, cache)
            return recs
        _save_cache(cache_path, cache)
    return []


def _env_offline():
    v = (os.environ.get("REF_ASSIGN_OFFLINE") or "").strip().lower()
    return v in {"1", "true", "yes", "on"}


def load_officials_csv(path):
    """Map game_id -> referee from nfldata officials.csv (off_pos == 'R')."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    try:
        with open(path, newline="") as f:
            r = csv.DictReader(f)
            if any(BAN.search(c) for c in (r.fieldnames or [])):
                raise ValueError("betting column in officials.csv")
            for row in r:
                pos = (row.get("off_pos") or row.get("official_position") or "").strip()
                if pos and pos not in {"R", "Referee", "referee", "REF"}:
                    continue
                gid = row.get("game_id")
                name = normalize_name(row.get("name") or row.get("official_name") or row.get("official") or row.get("referee"))
                if gid and name:
                    out[gid] = name
    except Exception:  # noqa: BLE001
        return {}
    return out


def load_games_referees(path):
    """Map game_id -> referee from nflverse games.csv (populated cells only)."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    try:
        with open(path, newline="") as f:
            r = csv.DictReader(f)
            # games.csv has betting columns; only read the two we need.
            if "game_id" not in (r.fieldnames or []) or "referee" not in (r.fieldnames or []):
                return {}
            for row in r:
                name = normalize_name(row.get("referee"))
                gid = row.get("game_id")
                if gid and name:
                    out[gid] = name
    except Exception:  # noqa: BLE001
        return {}
    return out


def resolve(season, week, away, home, games_csv=None, officials_csv=None,
            zebras_html=None, espn=None, cache_path=None, offline=None,
            timeout=None, tries=None, live=False, memo=True):
    """Resolve one game's referee. Returns dict(referee, source, game_id) or None (fail-closed).

    Results are memoized in-process so a publish window can call this once per game
    (not once per player line). Failed Football Zebras fetches are negatively cached.
    """
    gid = game_id(season, week, away, home)
    memo_key = (int(season), int(week), str(away), str(home), bool(offline or _env_offline()),
                bool(live), cache_path or "", bool(zebras_html), bool(espn), games_csv or "", officials_csv or "")
    if memo and zebras_html is None and memo_key in _RESOLVE_MEMO:
        return _RESOLVE_MEMO[memo_key]

    def _memo(val):
        if memo and zebras_html is None:
            _RESOLVE_MEMO[memo_key] = val
        return val

    games = load_games_referees(games_csv) if games_csv else {}
    if gid in games:
        return _memo({"game_id": gid, "referee": games[gid], "source": "games.csv"})
    officials = load_officials_csv(officials_csv) if officials_csv else {}
    if gid in officials:
        return _memo({"game_id": gid, "referee": officials[gid], "source": "officials.csv"})
    # cache from a previous Zebras fetch
    cache = _load_cache(cache_path or default_cache_path())
    if gid in (cache.get("games") or {}):
        rec = cache["games"][gid]
        if rec.get("referee"):
            return _memo({"game_id": gid, "referee": rec["referee"], "source": rec.get("source") or "football_zebras"})
    for rec in fetch_zebras_week(season, week, cache_path=cache_path, html=zebras_html, offline=offline,
                                 timeout=timeout, tries=tries, live=live):
        if rec.get("game_id") == gid or (rec.get("away") == away and rec.get("home") == home):
            out = {"game_id": gid, "referee": rec["referee"], "source": rec.get("source") or "football_zebras"}
            if memo and zebras_html is None:
                _RESOLVE_MEMO[memo_key] = out
            return out
    name = parse_espn_referee(espn)
    if name:
        out = {"game_id": gid, "referee": name, "source": "espn"}
        if memo and zebras_html is None:
            _RESOLVE_MEMO[memo_key] = out
        return out
    if memo and zebras_html is None:
        _RESOLVE_MEMO[memo_key] = None
    return None


def fill_referees(rows, season_col="season", week_col="week", away_col="away", home_col="home",
                  game_id_col="game_id", referee_col="referee", **resolve_kw):
    """Fill missing referee names on a list of dicts or a pandas DataFrame. Unknown stays missing / NaN.

    `rows` may already include a `game_id` like 2026_12_CAR_TB (away/home derived from it when needed).
    """
    try:
        import pandas as pd
        is_df = isinstance(rows, pd.DataFrame)
    except Exception:  # noqa: BLE001
        pd = None
        is_df = False
    recs = rows.to_dict("records") if is_df else list(rows)
    out = []
    sources = {}
    for r in recs:
        r = dict(r)
        gid = r.get(game_id_col)
        away, home, season, week = r.get(away_col), r.get(home_col), r.get(season_col), r.get(week_col)
        if (not away or not home) and gid and str(gid).count("_") >= 3:
            bits = str(gid).split("_")
            season = season or int(bits[0])
            week = week or int(bits[1])
            away, home = bits[2], bits[3]
        current = normalize_name(r.get(referee_col))
        if current:
            r[referee_col] = current
            r.setdefault("referee_source", "prefilled")
            sources[gid or game_id(season, week, away, home)] = "prefilled"
        elif season and week and away and home:
            got = resolve(season, week, away, home, **resolve_kw)
            if got:
                r[referee_col] = got["referee"]
                r["referee_source"] = got["source"]
                sources[got["game_id"]] = got["source"]
        out.append(r)
    if is_df:
        df = pd.DataFrame(out)
        df.attrs["referee_sources"] = sources
        return df
    return out


def load_history(path):
    """Load compact crew history: game_id,season,week,referee,pens,plays_g. No betting columns."""
    if not path or not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        if any(BAN.search(c) for c in (r.fieldnames or [])):
            raise ValueError("betting column in referee history")
        need = {"game_id", "season", "week", "referee", "pens", "plays_g"}
        if not need <= set(r.fieldnames or []):
            raise ValueError("referee history missing required columns")
        rows = []
        for row in r:
            name = normalize_name(row["referee"])
            if not name:
                continue
            rows.append({
                "game_id": row["game_id"],
                "season": int(row["season"]),
                "week": int(row["week"]),
                "gkey": int(row["season"]) * 100 + int(row["week"]),
                "referee": name,
                "pens": float(row["pens"]),
                "plays_g": float(row["plays_g"]),
            })
    rows.sort(key=lambda x: (x["gkey"], x["game_id"]))
    return rows


def tendencies_asof(history, referee, asof_gkey, win=WIN, k=K):
    """Referee tendency features at asof_gkey (strictly earlier games only).

    Matches the upcoming-week case of r21_bt.py prior_dev(..., win=40, k=8): shrunk mean of the
    crew's last `win` earlier games minus the league mean of all earlier weeks. Returns
    dict(ref_pen, ref_plays, n, referee) or None if the crew (or history) is missing.
    """
    name = normalize_name(referee)
    if not name or not history:
        return None
    prior = [r for r in history if r["gkey"] < int(asof_gkey)]
    if not prior:
        return None
    lg_pen = sum(r["pens"] for r in prior) / len(prior)
    lg_plays = sum(r["plays_g"] for r in prior) / len(prior)
    mine = [r for r in prior if r["referee"] == name]
    if not mine:
        return None

    def shrunk(vals, lg):
        tail = vals[-win:]
        n = len(tail)
        return (sum(tail) + k * lg) / (n + k) - lg, n

    ref_pen, n = shrunk([r["pens"] for r in mine], lg_pen)
    ref_plays, _ = shrunk([r["plays_g"] for r in mine], lg_plays)
    return {"referee": name, "ref_pen": float(ref_pen), "ref_plays": float(ref_plays), "n": int(n),
            "asof_gkey": int(asof_gkey), "source": "historical PBP + assigned referee (earlier games only)"}


def default_history_path():
    return os.environ.get("REF_CREW_HISTORY") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data", "referee_history.csv"
    )


def features_for_game(season, week, away, home, history=None, history_path=None, **resolve_kw):
    """Resolve the crew and return ref_pen / ref_plays for that game (fail-closed None)."""
    got = resolve(season, week, away, home, **resolve_kw)
    if not got:
        return None
    hist = history if history is not None else load_history(history_path or default_history_path())
    feat = tendencies_asof(hist, got["referee"], int(season) * 100 + int(week))
    out = dict(got)
    out["assignment_source"] = got["source"]
    if not feat:
        out.update(ref_pen=0.0, ref_plays=0.0, n=0, applied=False)
        return out
    out.update(ref_pen=feat["ref_pen"], ref_plays=feat["ref_plays"], n=feat["n"],
               asof_gkey=feat["asof_gkey"], applied=True)
    return out


def live_ctx(season, week, away, home, **kw):
    """One-shot resolve + tendencies for the publish window. Safe to call per game (memoized).

    Always uses the short live timeout unless the caller overrides it. Returns a dict
    suitable for spreading into thresholds._MLCTX (referee, ref_pen, ref_plays), or {}.
    """
    kw.setdefault("live", True)
    kw.setdefault("timeout", LIVE_TIMEOUT)
    kw.setdefault("tries", LIVE_TRIES)
    feat = features_for_game(season, week, away, home, **kw)
    if not feat or not feat.get("referee"):
        return {}
    return dict(
        referee=feat["referee"],
        ref_pen=float(feat.get("ref_pen") or 0.0),
        ref_plays=float(feat.get("ref_plays") or 0.0),
        assignment_source=feat.get("assignment_source") or feat.get("source"),
        applied=bool(feat.get("applied")),
    )
