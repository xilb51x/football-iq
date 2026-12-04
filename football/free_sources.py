"""Stage 3: five free, football-only data sources wired into the R21 metric layer.

  1. nflverse Next Gen Stats rushing + receiving (player level)
  2. ESPN trench win rates (team PBWR / RBWR / PRWR / RSWR), the free stand-in for PFF OL/DL line grades
  3. SportsDataVerse release assets (direct asset URLs only): NGS gamecenter pass rushers, ESPN depth charts,
     ESPN advanced defensive / situational / player usage, team tendencies (context only)
  4. Prior-season nflverse pbp_participation priors (11/12/21 personnel, Cover 1/2/3/4, man/zone, pass rushers),
     blended with live 2026 proxies and decayed as the season accumulates. For the active 2026 season only, Sharp
     Football's live team personnel and coverage tables replace that prior on weeks strictly after a snapshot
     (2025 and earlier stay on pbp_participation; a failed Sharp fetch keeps the prior)
  5. Sleeper public API: injury body part + an optional football volume projection (context only)

Rules this module enforces (and tests/test_free_sources.py proves):
  * FOOTBALL ONLY. No betting / odds / line / Kalshi data: URL allowlist, explicit column / key whitelists, the repo BAN regex
    plus the no_market_guard rule applied to every loaded frame and every Sleeper key. Sleeper's players payload carries
    market-ID keys (kalshi_id, oddsjam_id); they are dropped by the whitelist and listed in `rejected_fields`.
  * WALK-FORWARD. A feature for a game only ever reads rows strictly before that game (gkey < game gkey), depth-chart / ESPN
    snapshots strictly before kickoff. League means are earlier-weeks-only. Week 1 or missing history -> 0.0, never a full-sample mean.
  * SHRUNK. Every rate is blended toward its league prior with an explicit k; priors fade as live games accumulate.
  * FAIL-SOFT. Any 404 / timeout / schema drift is recorded in `Status` and that feature stays 0.0 (neutral). Nothing raises into R21.
  * SPARSE GUARD. A feature without enough real data is zeroed everywhere (`coverage_gate`) rather than letting the ridge standardize
    a handful of non-zero rows into a large z-score: it needs `min_rows` rows with data, and coverage is judged inside the feed's own
    active window (from its first data gkey), so a 2026-only feed self-enables as 2026 weeks accumulate. Player features count only
    rows with REAL earlier history, never the neutral zero-fill.
  * OUTAGE FAST-FAIL. The Fetcher has a run-wide deadline (10 min) and a per-host consecutive-failure trip, so a dead upstream cannot
    eat the 120 min refit timeout; everything it skips stays neutral / last-good.
  * No secrets, no auth, no account. Weekly polite fetch (min interval per host), the Sleeper players file at most once per run.
Runs only inside the GitHub Actions refit (backtest/r21/r21_bt.py); never a cron or script on any other machine.
"""
from __future__ import annotations

import datetime as dt
import gzip
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import feed_features as FF
except ImportError:  # pragma: no cover - package-style import
    from football import feed_features as FF

UA = "Mozilla/5.0 (compatible; football-iq-free-sources/1.0; read-only; weekly; fail-soft)"
NFLVERSE_REL = FF.REL
SDV_REL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download"
ESPN_TRENCH_URL = ("https://www.espn.com/nfl/story/_/id/49742016/"
                   "2026-win-rates-team-player-rankings-pass-rush-run-stop-blocking")
# Team personnel and coverage rates only. No other Sharp Football page is allowlisted.
SHARP_PERSONNEL_URL = "https://www.sharpfootballanalysis.com/stats-nfl/nfl-offensive-personnel/"
SHARP_COVERAGE_URL = "https://www.sharpfootballanalysis.com/stats-nfl/nfl-coverage-schemes/"
SLEEPER_PLAYERS_URL = "https://api.sleeper.app/v1/players/nfl"
SLEEPER_PROJ_URL = "https://api.sleeper.com/projections/nfl/{season}/{week}?season_type=regular"

# Exact hosts and path shapes we will ever contact. api.github.com (rate-limited, unauthenticated listing) is deliberately absent.
ALLOWED = {
    "github.com": re.compile(r"^/(nflverse/nflverse-data|sportsdataverse/sportsdataverse-data)/releases/download/[\w.\-]+/[\w.\-]+$"),
    "www.espn.com": re.compile(r"^/nfl/story/_/id/\d+/[\w\-]+$"),
    "www.sharpfootballanalysis.com": re.compile(r"^/stats-nfl/nfl-(?:offensive-personnel|coverage-schemes)/?$"),
    "api.sleeper.app": re.compile(r"^/v1/players/nfl$"),
    "api.sleeper.com": re.compile(r"^/projections/nfl/\d{4}/\d{1,2}$"),
    # Wayback CDX listing, and id_ captures of the two football pages above. Nothing else.
    "web.archive.org": re.compile(
        r"^/cdx/search/cdx$"
        r"|^/web/\d+id_/https://www\.espn\.com/nfl/story/_/id/\d+/[\w\-]+$"
        r"|^/web/\d+id_/https://www\.sharpfootballanalysis\.com/stats-nfl/nfl-(?:offensive-personnel|coverage-schemes)/?$"
    ),
}
# Thursday of week 1. A Sharp archive is through the last week whose Monday is strictly before the page's updated date.
WEEK1_THURSDAY = {2026: (9, 10)}

TEAM_FIX = {"AZ": "ARI", "WSH": "WAS", "LAR": "LA", "JAC": "JAX", "STL": "LA", "SD": "LAC", "OAK": "LV"}
TEAM_NAME_TO_ABBR = {
    "Arizona Cardinals": "ARI", "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR", "Chicago Bears": "CHI", "Cincinnati Bengals": "CIN", "Cleveland Browns": "CLE",
    "Dallas Cowboys": "DAL", "Denver Broncos": "DEN", "Detroit Lions": "DET", "Green Bay Packers": "GB",
    "Houston Texans": "HOU", "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC",
    "Las Vegas Raiders": "LV", "Los Angeles Chargers": "LAC", "Los Angeles Rams": "LA", "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO", "New York Giants": "NYG",
    "New York Jets": "NYJ", "Philadelphia Eagles": "PHI", "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF",
    "Seattle Seahawks": "SEA", "Tampa Bay Buccaneers": "TB", "Tennessee Titans": "TEN", "Washington Commanders": "WAS",
}
NFL_TEAMS = set(TEAM_NAME_TO_ABBR.values())

# Features this module creates (names are the R21 FEATS names; metric_layer.METRICS groups them).
NGS_FEATS = ["ngs_ryoe", "ngs_box8", "ngs_ttlos", "ngs_sep", "ngs_cush", "ngs_yacoe", "ngs_aysh"]
TRENCH_FEATS = ["ol_pbwr", "ol_rbwr", "opp_dl_prwr", "opp_dl_rswr"]
SDV_TEAM_FEATS = ["opp_havoc", "opp_blitz_ngs", "opp_qbsep", "opp_front34", "sit_third", "sit_rz"]
SDV_PLAYER_FEATS = ["pu_3d_oe", "pu_rz_td"]
PRIOR_FEATS = ["pers11", "pers12", "pers21", "opp_man", "opp_cov3", "opp_cov4", "opp_rush5"]
# Sharp-only columns. 11/12/21 and man overwrite PRIOR_FEATS on weeks after a 2026 snapshot; these have no prior-season feature.
SHARP_ONLY_FEATS = ["pers13", "pers22", "pers_2te", "pers_2rb", "pers_3wr", "opp_zone", "opp_mid_closed", "opp_mid_open"]
TEAM_FEATS = TRENCH_FEATS + SDV_TEAM_FEATS + PRIOR_FEATS + SHARP_ONLY_FEATS
PLAYER_FEATS = NGS_FEATS + SDV_PLAYER_FEATS
ALL_FEATS = TEAM_FEATS + PLAYER_FEATS

# ---- no-market guard --------------------------------------------------------------------------------------------------
_EXTRA_BAN = re.compile(r"pickcenter|sportsbook|draftkings|fanduel|linemate|oddsjam|against_?the_?spread|money_?line|prop_?(bet|line)|bets?_pct|handle_pct", re.I)


_GUARD = []


def _repo_guard():
    """football-db/no_market_guard.banned when importable (cached, including a failed import)."""
    if not _GUARD:
        try:
            sys_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "football-db")
            import sys
            if os.path.isdir(sys_path) and sys_path not in sys.path:
                sys.path.append(sys_path)
            import no_market_guard as G
            _GUARD.append(G.banned)
        except Exception:  # noqa: BLE001
            _GUARD.append(None)
    return _GUARD[0]


def is_market_key(key):
    """True when a column / JSON key looks like betting, odds, line, spread or Kalshi data."""
    s = str(key)
    g = _repo_guard()
    return bool(FF.BAN.search(s) or _EXTRA_BAN.search(s) or (g and g(s)))


def assert_no_market(obj, label="frame"):
    cols = list(obj.columns) if hasattr(obj, "columns") else list(obj)
    bad = [c for c in cols if is_market_key(c)]
    if bad:
        raise ValueError(f"betting/market column in {label}: {bad[:5]}")


class FetchError(Exception):
    pass


class SchemaError(ValueError):
    pass


def check_url(url):
    p = urllib.parse.urlsplit(url)
    rx = ALLOWED.get(p.hostname or "")
    if p.scheme != "https" or rx is None or not rx.match(p.path):
        raise FetchError(f"url not on the free-source allowlist: {url}")
    if is_market_key(p.path) or is_market_key(p.query):
        raise FetchError(f"url looks like market data: {url}")
    if p.hostname == "web.archive.org" and p.path == "/cdx/search/cdx":
        target = (urllib.parse.parse_qs(p.query).get("url") or [""])[0]
        inner = target if "://" in target else ("https://" + target if target else "")
        ip = urllib.parse.urlsplit(inner)
        irx = ALLOWED.get(ip.hostname or "")
        if ip.scheme not in ("https", "") or irx is None or not irx.match(ip.path or ""):
            raise FetchError(f"wayback query is not a football page: {url}")
    return url


def decode_body(raw):
    """Wayback id_ bodies are gzip even when the client asked for plain text. curl --compressed unwraps
    Content-Encoding; a body that is still gzip magic is unwrapped here too."""
    data = bytes(raw or b"")
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data


def _urllib_open(url, timeout, max_bytes=150_000_000):
    """One GET. The body is read in chunks and abandoned as soon as it passes `max_bytes` (never buffered unboundedly)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - allowlisted https only
            buf, total = [], 0
            while True:
                chunk = r.read(min(1 << 20, max_bytes + 1 - total))
                if not chunk:
                    break
                buf.append(chunk)
                total += len(chunk)
                if total > max_bytes:
                    raise FetchError(f"body too large {url}")
            return b"".join(buf)
    except urllib.error.HTTPError as e:
        if e.code in (400, 401, 403, 404, 410):
            raise FetchError(f"HTTP {e.code} {url}") from e
        raise OSError(f"HTTP {e.code}") from e


class Fetcher:
    """Allowlisted, polite, retrying GET with an injectable opener (tests pass a fake). One instance per run.

    Outage protection (so a dead upstream fails fast instead of eating the 120 min refit timeout):
      * `deadline_s`: wall-clock budget for ALL fetches in this run, counted from the first request (default 10 minutes). Each attempt's
        timeout is capped to what is left. After it, every get() raises FetchError immediately and the features stay neutral / last-good.
      * `host_fail_limit`: after this many consecutive hard failures on one host (retries exhausted, network / 5xx / empty body), that host
        is tripped and later requests to it fail instantly. A success resets the count. A 404 / 403 is an absent file, not an outage, and
        does not count."""

    def __init__(self, opener=None, sleep=time.sleep, clock=time.monotonic, timeout=90, retries=2, min_interval=1.0, max_bytes=150_000_000,
                 deadline_s=600.0, host_fail_limit=3):
        self.sleep, self.clock = sleep, clock
        self.opener = opener or (lambda url, to: _urllib_open(url, to, max_bytes=max_bytes))
        self.timeout, self.retries, self.min_interval, self.max_bytes = timeout, retries, min_interval, max_bytes
        self.deadline_s, self.host_fail_limit = deadline_s, host_fail_limit
        self._last, self.calls, self.memo = {}, [], {}
        self._t0, self._fails, self.tripped = None, {}, set()

    def _remaining(self):
        if self._t0 is None:
            self._t0 = self.clock()
        return self.deadline_s - (self.clock() - self._t0)

    def get(self, url):
        check_url(url)
        host = urllib.parse.urlsplit(url).hostname
        if self._remaining() <= 0:
            raise FetchError(f"fetch deadline of {self.deadline_s:.0f}s exceeded, skipping {url}")
        if host in self.tripped:
            raise FetchError(f"host {host} tripped after {self.host_fail_limit} consecutive failures, skipping {url}")
        err = None
        for i in range(self.retries + 1):
            left = self._remaining()
            if left <= 0:
                err = err or TimeoutError("deadline")
                break
            wait = self.min_interval - (self.clock() - self._last.get(host, -1e9))
            if wait > 0:
                self.sleep(min(wait, max(left, 0.0)))
            self._last[host] = self.clock()
            try:
                self.calls.append(url)
                data = self.opener(url, max(1.0, min(float(self.timeout), self._remaining())))
            except FetchError:
                raise
            except Exception as e:  # noqa: BLE001
                err = e
                self.sleep(min(2.0 * (i + 1), max(self._remaining(), 0.0)))
                continue
            if not isinstance(data, (bytes, bytearray)) or not data:
                self._hard_fail(host)
                raise FetchError(f"empty body {url}")
            if len(data) > self.max_bytes:
                raise FetchError(f"body too large {url}")
            self._fails[host] = 0
            return bytes(data)
        self._hard_fail(host)
        raise FetchError(f"{type(err).__name__}: {str(err)[:100]} {url}")

    def _hard_fail(self, host):
        self._fails[host] = self._fails.get(host, 0) + 1
        if self._fails[host] >= self.host_fail_limit:
            self.tripped.add(host)


class Status:
    """Per-source health, written to metric_state / the snapshot. A failed source never stops the run."""

    def __init__(self):
        self.items = []

    def ok(self, name, **kw):
        self.items.append(dict(name=name, ok=True, **kw))

    def fail(self, name, reason, **kw):
        self.items.append(dict(name=name, ok=False, reason=str(reason)[:200], **kw))
        print(f"free_sources: {name} unavailable -> neutral 0 ({str(reason)[:120]})", flush=True)

    def as_list(self):
        return list(self.items)

    def get(self, name):
        """Latest record for `name` (a later fallback record supersedes an earlier failure)."""
        return next((i for i in reversed(self.items) if i["name"] == name), None)


# ---- generic table IO --------------------------------------------------------------------------------------------------
def read_table(raw, label="table"):
    if raw[:4] == b"PAR1":
        df = pd.read_parquet(io.BytesIO(raw))
    elif raw[:2] == b"\x1f\x8b":
        df = pd.read_csv(io.BytesIO(raw), compression="gzip", low_memory=False)
    else:
        df = pd.read_csv(io.BytesIO(raw), low_memory=False)
    return df


def require_cols(df, cols, label):
    miss = [c for c in cols if c not in df.columns]
    if miss:
        raise SchemaError(f"{label}: missing columns {miss}")


def norm_team(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = str(x).strip()
    if s in TEAM_NAME_TO_ABBR:
        return TEAM_NAME_TO_ABBR[s]
    s = s.upper()
    return TEAM_FIX.get(s, FF.NORM.get(s, s))


def _is_reg(series):
    s = series.astype(str).str.strip().str.upper()
    return s.isin(["REG", "2", "2.0"])


def _gkey(season, week):
    return (pd.to_numeric(season, errors="coerce") * 100 + pd.to_numeric(week, errors="coerce"))


# ---- 1. nflverse NGS rushing / receiving -------------------------------------------------------------------------------
NGS_RUSH_MAP = {"ngs_ryoe": ("rush_yards_over_expected_per_att", "rush_attempts"),
                "ngs_box8": ("percent_attempts_gte_eight_defenders", "rush_attempts"),
                "ngs_ttlos": ("avg_time_to_los", "rush_attempts")}
NGS_REC_MAP = {"ngs_sep": ("avg_separation", "targets"),
               "ngs_cush": ("avg_cushion", "targets"),
               "ngs_yacoe": ("avg_yac_above_expectation", "receptions"),
               "ngs_aysh": ("percent_share_of_intended_air_yards", "targets")}
NGS_K = {"ngs_ryoe": 40.0, "ngs_box8": 40.0, "ngs_ttlos": 40.0, "ngs_sep": 25.0, "ngs_cush": 25.0, "ngs_yacoe": 15.0, "ngs_aysh": 25.0}
_NGS_PCT = {"percent_attempts_gte_eight_defenders", "percent_share_of_intended_air_yards"}


def ngs_url(kind):
    return f"{NFLVERSE_REL}/nextgen_stats/ngs_{'rushing' if kind == 'rush' else 'receiving'}.csv.gz"


def load_ngs_extra(raw, kind):
    """Strict parse of ngs_rushing / ngs_receiving. Regular season only, week 0 season-aggregate rows removed."""
    mp = NGS_RUSH_MAP if kind == "rush" else NGS_REC_MAP
    need = ["season", "season_type", "week", "player_gsis_id", "team_abbr"] + sorted({c for v in mp.values() for c in v})
    df = read_table(raw, f"ngs_{kind}")
    require_cols(df, need, f"ngs_{kind}")
    df = df[need].copy()
    df = df[_is_reg(df["season_type"])]
    for c in ["season", "week"] + [c for c in need if c not in ("season_type", "player_gsis_id", "team_abbr")]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df["week"] >= 1) & df["season"].notna() & df["player_gsis_id"].notna()].copy()
    for c in _NGS_PCT & set(df.columns):
        df.loc[(df[c] < 0) | (df[c] > 100), c] = np.nan
    for c in ("rush_attempts", "targets", "receptions"):
        if c in df.columns:
            df.loc[df[c] < 0, c] = np.nan
    df["team"] = df["team_abbr"].map(norm_team)
    df["gkey"] = _gkey(df["season"], df["week"]).astype("int64")
    df = df.drop(columns=["team_abbr", "season_type"]).drop_duplicates(["player_gsis_id", "gkey"]).reset_index(drop=True)
    if df.empty:
        raise SchemaError(f"ngs_{kind}: no regular-season rows")
    assert_no_market(df, f"ngs_{kind}")
    return df


# ---- walk-forward helpers ----------------------------------------------------------------------------------------------
def walkforward_dev(events, key, val, wgt, queries, qkey, k=20.0, qgkey="gkey", return_history=False):
    """Shrunk, volume-weighted mean of `val` over the key's events with gkey STRICTLY BEFORE each query row, minus the league
    mean of all strictly earlier events. 0.0 when the key has no earlier event. Never reads an event at/after the query gkey.
    return_history=True also returns a boolean Series: True where the key really had an earlier event (False = the 0.0 is a zero-fill)."""
    out = np.zeros(len(queries))
    hist = np.zeros(len(queries), bool)
    ev = events[[key, "gkey", val, wgt]].dropna()
    ev = ev[ev[wgt] > 0]
    if ev.empty or queries.empty:
        res = pd.Series(out, index=queries.index)
        return (res, pd.Series(hist, index=queries.index)) if return_history else res
    ev = ev.assign(_sv=ev[val] * ev[wgt], _sw=ev[wgt], _ks=ev[key].astype(str), gkey=ev["gkey"].astype("int64"))
    per = ev.groupby(["_ks", "gkey"], sort=False)[["_sv", "_sw"]].sum().reset_index().sort_values(["_ks", "gkey"], kind="stable")
    per[["_sv", "_sw"]] = per.groupby("_ks", sort=False)[["_sv", "_sw"]].cumsum()
    per = per.sort_values("gkey", kind="stable")
    qg = queries[qgkey].astype("int64").values
    q = pd.DataFrame({"pos": np.arange(len(queries)), "_ks": queries[qkey].astype(str).values, "gkey": qg}).sort_values("gkey", kind="stable")
    m = pd.merge_asof(q, per[["_ks", "gkey", "_sv", "_sw"]], on="gkey", by="_ks", allow_exact_matches=False)
    lg = ev.groupby("gkey")[["_sv", "_sw"]].sum().sort_index().cumsum()
    idx = np.searchsorted(lg.index.values, m["gkey"].values, side="left")
    has = idx > 0
    lgm = np.where(has, lg["_sv"].values[idx - 1] / np.maximum(lg["_sw"].values[idx - 1], 1e-12), 0.0)
    s, w = m["_sv"].fillna(0).values, m["_sw"].fillna(0).values
    dev = np.where(w > 0, (s + k * lgm) / (w + k) - lgm, 0.0)
    out[m["pos"].values] = dev
    hist[m["pos"].values] = w > 0
    res = pd.Series(out, index=queries.index)
    return (res, pd.Series(hist, index=queries.index)) if return_history else res


def prior_dev_team(df, col, key="team", win=10, k=3.0):
    """Team deviation from the league: rolling mean of this team's previous `win` games (shrunk by k) minus the league mean of
    strictly earlier gkeys. Same semantics as r21_bt.prior_dev, but NaN (never the full-sample mean) before any earlier value."""
    d = df[[key, "gkey", col]].copy()
    d["_pos"] = np.arange(len(d))
    d = d.sort_values(["gkey", "_pos"], kind="stable")
    g = d.groupby("gkey")[col].agg(["sum", "count"]).sort_index()
    cs = g.cumsum().shift().fillna(0)
    lgm = cs["sum"] / cs["count"].replace(0, np.nan)
    lg = d["gkey"].map(lgm).astype(float).fillna(0.0)
    gb = d.groupby(key, sort=False)[col]
    s = gb.transform(lambda x: x.shift().rolling(win, min_periods=1).sum()).fillna(0.0)
    n = gb.transform(lambda x: x.shift().rolling(win, min_periods=1).count()).fillna(0.0)
    dev = ((s + k * lg) / (n + k) - lg).where(n > 0)  # NaN = this team has no earlier value (feed absent); the coverage gate handles it
    return dev.reindex(df.index)


def attach_team_game(TG, frame, cols, team_col="team"):
    """Left-join per-(season, week, team) values onto the TG rows (NaN where the feed has no row)."""
    f = frame.copy()
    f["team"] = f[team_col].map(norm_team)
    f = f.groupby(["season", "week", "team"], as_index=False)[list(cols)].mean()
    m = TG[["season", "week", "team"]].merge(f, on=["season", "week", "team"], how="left")
    return pd.DataFrame(m[list(cols)].values, index=TG.index, columns=list(cols))


def opp_values(TG, s):
    """The opponent's value of series `s` for each TG row (game_id + opp lookup)."""
    mi = pd.MultiIndex.from_arrays([TG["game_id"].values, TG["team"].values])
    m = pd.Series(np.asarray(s, dtype=float), index=mi)
    m = m[~m.index.duplicated()]
    q = pd.MultiIndex.from_arrays([TG["game_id"].values, TG["opp"].values])
    return pd.Series(m.reindex(q).values, index=TG.index)


# ---- 2. ESPN trench win rates ------------------------------------------------------------------------------------------
class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.text = [], []
        self._t = self._r = self._c = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "table":
            self._t = []
        elif tag == "tr" and self._t is not None:
            self._r = []
        elif tag in ("td", "th") and self._r is not None:
            self._c = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._c is not None and self._r is not None:
            self._r.append(" ".join("".join(self._c).split()))
            self._c = None
        elif tag == "tr" and self._r is not None and self._t is not None:
            self._t.append(self._r)
            self._r = None
        elif tag == "table" and self._t is not None:
            self.tables.append(self._t)
            self._t = None

    def handle_data(self, data):
        if self._skip:
            return
        self.text.append(data)
        if self._c is not None:
            self._c.append(data)


_CELL = re.compile(r"^\s*(\d{1,3}(?:\.\d+)?)\s*%\s*\((\d{1,2})\)\s*$")
TRENCH_MAP = {"PBWR": "ol_pbwr", "RBWR": "ol_rbwr", "PRWR": "dl_prwr", "RSWR": "dl_rswr"}
# plausible league-average ranges (fraction); a page that parses but is off these is rejected, not trusted
_TRENCH_RANGE = {"ol_pbwr": (0.30, 0.90), "ol_rbwr": (0.40, 0.95), "dl_prwr": (0.20, 0.80), "dl_rswr": (0.10, 0.60)}


def parse_espn_trench(html, expect_season=None):
    """Strict parse of the ESPN win-rate article's team table. Raises SchemaError on any drift (so the caller keeps last-good)."""
    p = _TableParser()
    p.feed(html)
    p.close()
    text = " ".join(" ".join(p.text).split())
    ms = re.search(r"\b(20\d{2}) NFL pass rush, run stop, blocking win rate", text)
    if not ms:
        raise SchemaError("espn trench: season header not found")
    season = int(ms.group(1))
    if expect_season is not None and season != int(expect_season):
        raise SchemaError(f"espn trench: page is season {season}, expected {expect_season}")
    mw = re.search(r"Last updated:\s*Through Week (\d{1,2}) games", text)
    if not mw:
        raise SchemaError("espn trench: 'Through Week N' stamp not found")
    week = int(mw.group(1))
    if not 1 <= week <= 22:
        raise SchemaError("espn trench: implausible week")
    tbl = None
    for t in p.tables:
        if t and {h.strip().upper() for h in t[0]} >= {"TEAM", "PRWR", "RSWR", "PBWR", "RBWR"}:
            tbl = t
            break
    if tbl is None:
        raise SchemaError("espn trench: team win-rate table not found")
    hdr = [h.strip().upper() for h in tbl[0]]
    teams, ranks = {}, {k: [] for k in TRENCH_MAP}
    for row in tbl[1:]:
        if len(row) != len(hdr):
            raise SchemaError("espn trench: ragged row")
        rec = dict(zip(hdr, row))
        ab = TEAM_NAME_TO_ABBR.get(rec["TEAM"].strip())
        if ab is None:
            raise SchemaError(f"espn trench: unknown team {rec['TEAM'][:30]!r}")
        vals = {}
        for src, dst in TRENCH_MAP.items():
            m = _CELL.match(rec[src])
            if not m:
                raise SchemaError(f"espn trench: bad {src} cell for {ab}")
            vals[dst] = float(m.group(1)) / 100.0
            ranks[src].append(int(m.group(2)))
        if ab in teams:
            raise SchemaError(f"espn trench: duplicate team {ab}")
        teams[ab] = vals
    if len(teams) != 32:
        raise SchemaError(f"espn trench: expected 32 teams, got {len(teams)}")
    for src in TRENCH_MAP:
        if sorted(ranks[src]) != list(range(1, 33)):
            raise SchemaError(f"espn trench: {src} ranks are not 1..32")
    for dst, (lo, hi) in _TRENCH_RANGE.items():
        arr = np.array([t[dst] for t in teams.values()])
        if not (lo <= arr.mean() <= hi) or arr.std() < 0.005:
            raise SchemaError(f"espn trench: {dst} outside plausible range")
    return dict(season=season, asof_week=week, teams=teams, source=ESPN_TRENCH_URL)


def history_add(history, snap, fetched=None):
    """history = {"<season>": {"<asof_week>": {"teams": {...}, "fetched": iso}}}; returns a new dict (never mutates)."""
    h = {s: dict(w) for s, w in (history or {}).items()}
    rec = dict(teams=snap["teams"], fetched=fetched or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    if snap.get("updated"):
        rec["updated"] = str(snap["updated"])[:40]
    if isinstance(snap.get("league"), dict):
        rec["league"] = {str(k): float(v) for k, v in snap["league"].items() if not is_market_key(k)}
    h.setdefault(str(snap["season"]), {})[str(snap["asof_week"])] = rec
    return h


def history_merge(*hs):
    out = {}
    for h in hs:
        for s, weeks in (h or {}).items():
            for w, snap in (weeks or {}).items():
                if isinstance(snap, dict) and isinstance(snap.get("teams"), dict) and len(snap["teams"]) == 32:
                    out.setdefault(str(s), {})[str(w)] = snap
    return out


def trench_should_fetch(history, season, target_week):
    """Polite weekly fetch: only when we lack a snapshot through target_week - 1."""
    have = [int(w) for w in (history or {}).get(str(season), {})]
    return not have or max(have) < int(target_week) - 1


def trench_features(TG, history):
    """ol_pbwr / ol_rbwr (own offensive line) and opp_dl_prwr / opp_dl_rswr (opposing front), each as the deviation from the league
    average in the latest ESPN snapshot THROUGH A STRICTLY EARLIER WEEK of the same season. NaN where no such snapshot exists."""
    cols = TRENCH_FEATS
    out = pd.DataFrame(np.nan, index=TG.index, columns=cols)
    if not history:
        return out
    cache = {}
    for (s, w), idx in TG.groupby(["season", "week"]).groups.items():
        weeks = sorted(int(x) for x in history.get(str(int(s)), {}) if int(x) < int(w))
        if not weeks:
            continue
        teams = history[str(int(s))][str(weeks[-1])]["teams"]
        mean = {k: float(np.mean([t[k] for t in teams.values()])) for k in ("ol_pbwr", "ol_rbwr", "dl_prwr", "dl_rswr")}
        cache[(s, w)] = (teams, mean)
        sub = TG.loc[idx]
        for i, team, opp in zip(sub.index, sub["team"], sub["opp"]):
            t, o = teams.get(team), teams.get(opp)
            if t is not None:
                out.at[i, "ol_pbwr"] = t["ol_pbwr"] - mean["ol_pbwr"]
                out.at[i, "ol_rbwr"] = t["ol_rbwr"] - mean["ol_rbwr"]
            if o is not None:
                out.at[i, "opp_dl_prwr"] = o["dl_prwr"] - mean["dl_prwr"]
                out.at[i, "opp_dl_rswr"] = o["dl_rswr"] - mean["dl_rswr"]
    return out


# ---- 3. SportsDataVerse assets -----------------------------------------------------------------------------------------
SDV_ASSETS = {  # key -> (release tag, file pattern)
    "pass_rushers": ("nfl_ngs_gamecenter_pass_rushers", "ngs_gamecenter_pass_rushers_{y}.parquet"),
    "depthcharts": ("espn_nfl_depthcharts", "depthcharts_{y}.parquet"),
    "adv_defensive": ("espn_nfl_adv_defensive", "adv_defensive_{y}.parquet"),
    "adv_situational": ("espn_nfl_adv_situational", "adv_situational_{y}.parquet"),
    "adv_player_usage": ("espn_nfl_adv_player_usage", "adv_player_usage_{y}.parquet"),
    "team_tendencies": ("espn_nfl_team_tendencies", "team_tendencies_{y}.parquet"),
}


def sdv_url(key, year):
    tag, pat = SDV_ASSETS[key]
    return f"{SDV_REL}/{tag}/{pat.format(y=int(year))}"


def _sdv_frame(raw, need, label, name_col=None):
    df = read_table(raw, label)
    require_cols(df, need, label)
    df = df[need + [c for c in ("season_type",) if c in df.columns and c not in need]].copy()
    if "season_type" in df.columns:
        df = df[_is_reg(df["season_type"])]
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    df["week"] = pd.to_numeric(df["week"], errors="coerce")
    df = df[(df["week"] >= 1) & df["season"].notna()]
    if name_col:
        df["team"] = df[name_col].map(norm_team)
        bad = df["team"][~df["team"].isin(NFL_TEAMS)]
        if len(bad) > 0.05 * max(len(df), 1):
            raise SchemaError(f"{label}: unrecognised team names")
        df = df[df["team"].isin(NFL_TEAMS)]
    assert_no_market(df, label)
    return df.reset_index(drop=True)


def load_sdv_adv_defensive(raw):
    d = _sdv_frame(raw, ["def_pos_team", "season", "week", "havoc_total_rate", "season_type"], "adv_defensive", "def_pos_team")
    d["havoc_total_rate"] = pd.to_numeric(d["havoc_total_rate"], errors="coerce").clip(0, 1)
    return d[["season", "week", "team", "havoc_total_rate"]]


def load_sdv_adv_situational(raw):
    d = _sdv_frame(raw, ["pos_team", "season", "week", "EPA_success_rate_third", "EPA_success_rate_rz", "season_type"], "adv_situational", "pos_team")
    for c in ("EPA_success_rate_third", "EPA_success_rate_rz"):
        d[c] = pd.to_numeric(d[c], errors="coerce").clip(0, 1)
    return d[["season", "week", "team", "EPA_success_rate_third", "EPA_success_rate_rz"]]


def load_sdv_pass_rushers(raw):
    need = ["season", "season_type", "week", "home_team_abbr", "visitor_team_abbr", "side", "blitz_count", "avg_separation_to_qb",
            "league_average_separation_to_qb"]
    df = read_table(raw, "pass_rushers")
    require_cols(df, need, "pass_rushers")
    df = df[need].copy()
    df = df[_is_reg(df["season_type"])]
    for c in ("season", "week", "blitz_count", "avg_separation_to_qb", "league_average_separation_to_qb"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df["week"] >= 1) & df["season"].notna()]
    side = df["side"].astype(str).str.lower()
    df["team"] = np.where(side == "home", df["home_team_abbr"], np.where(side == "visitor", df["visitor_team_abbr"], None))
    df["team"] = df["team"].map(norm_team)
    df = df[df["team"].isin(NFL_TEAMS)]
    df["sep_rel"] = df["avg_separation_to_qb"] - df["league_average_separation_to_qb"]
    g = df.groupby(["season", "week", "team"], as_index=False).agg(blitz_sum=("blitz_count", "sum"), qbsep=("sep_rel", "mean"))
    if g.empty:
        raise SchemaError("pass_rushers: no regular-season rows")
    assert_no_market(g, "pass_rushers")
    return g


def load_sdv_player_usage(raw):
    need = ["player_id", "season", "week", "third_down_opportunities", "third_down_over_expected", "rz_touches", "rz_touchdowns", "season_type"]
    df = read_table(raw, "adv_player_usage")
    require_cols(df, need, "adv_player_usage")
    df = df[need].copy()
    df = df[_is_reg(df["season_type"])]
    for c in need:
        if c != "season_type":
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[(df["week"] >= 1) & df["player_id"].notna() & df["season"].notna()]
    df["player_id"] = df["player_id"].astype("int64").astype(str)
    df["gkey"] = _gkey(df["season"], df["week"]).astype("int64")
    # red-zone touchdowns above a league-ish baseline are noisy; keep touches/TDs so the walk-forward step can weight by touches
    assert_no_market(df, "adv_player_usage")
    return df.drop(columns=["season_type"]).reset_index(drop=True)


def load_sdv_depthcharts(raw):
    need = ["as_of_date", "season", "team_abbreviation", "group_name"]
    df = read_table(raw, "depthcharts")
    require_cols(df, need, "depthcharts")
    keep = need + [c for c in ("espn_timestamp",) if c in df.columns]
    df = df[keep].drop_duplicates()
    df["team"] = df["team_abbreviation"].map(norm_team)
    df = df[df["team"].isin(NFL_TEAMS)]
    ts = pd.to_datetime(df["espn_timestamp"] if "espn_timestamp" in df.columns else pd.Series([None] * len(df), index=df.index), utc=True, errors="coerce")
    day_end = pd.to_datetime(df["as_of_date"], utc=True, errors="coerce") + pd.Timedelta(days=1)  # conservative when no timestamp
    df["snap_ts"] = ts.fillna(day_end)
    df = df[df["snap_ts"].notna()]
    assert_no_market(df, "depthcharts")
    if df.empty:
        raise SchemaError("depthcharts: no usable rows")
    return df[["team", "group_name", "snap_ts"]].reset_index(drop=True)


def load_sdv_team_tendencies(raw):
    df = read_table(raw, "team_tendencies")
    if len(df) < 16 or len(df.columns) < 5:
        raise SchemaError("team_tendencies: unexpectedly small")
    assert_no_market(df, "team_tendencies")
    return df


def front_series(dc, TG):
    """Base front of each TG row's team from the latest ESPN depth-chart snapshot STRICTLY BEFORE kickoff:
    1.0 = 'Base 3-4 D', 0.0 = 'Base 4-3 D', NaN = no snapshot or no base group."""
    out = pd.Series(np.nan, index=TG.index)
    if dc is None or dc.empty or "gameday" not in TG.columns:
        return out
    base = dc[dc["group_name"].isin(["Base 3-4 D", "Base 4-3 D"])]
    snaps = {}
    for team, g in base.groupby("team"):
        ts = g.groupby("snap_ts")["group_name"].agg(lambda s: 1.0 if (s == "Base 3-4 D").any() and not (s == "Base 4-3 D").any()
                                                    else (0.0 if (s == "Base 4-3 D").any() and not (s == "Base 3-4 D").any() else np.nan))
        ts = ts.sort_index()
        snaps[team] = (np.array([t.value for t in ts.index]), ts.values.astype(float))
    gt = TG["gametime"] if "gametime" in TG.columns else pd.Series([None] * len(TG), index=TG.index)
    for i, team, gd, t in zip(TG.index, TG["team"], TG["gameday"], gt):
        sn = snaps.get(team)
        cut = FF.kickoff_asof(gd, t)
        if sn is None or cut is None:
            continue
        j = np.searchsorted(sn[0], pd.Timestamp(cut).tz_convert("UTC").value, side="left")  # snapshots strictly before kickoff
        if j > 0:
            out.at[i] = sn[1][j - 1]
    return out


def sdv_team_features(TG, data):
    """Team-level SportsDataVerse features: opp_havoc, opp_blitz_ngs, opp_qbsep (opponent defense), sit_third, sit_rz (own offense),
    opp_front34 (opponent base front). All walk-forward; NaN where the feed is absent."""
    out = pd.DataFrame(np.nan, index=TG.index, columns=SDV_TEAM_FEATS)
    d = data.get("adv_defensive")
    if d is not None and len(d):
        a = attach_team_game(TG, d, ["havoc_total_rate"])
        out["opp_havoc"] = opp_values(TG, prior_dev_team(TG.assign(_v=a["havoc_total_rate"].values), "_v", k=3.0))
    pr = data.get("pass_rushers")
    if pr is not None and len(pr):
        a = attach_team_game(TG, pr, ["blitz_sum", "qbsep"])
        out["opp_blitz_ngs"] = opp_values(TG, prior_dev_team(TG.assign(_v=a["blitz_sum"].values), "_v", k=4.0))
        out["opp_qbsep"] = opp_values(TG, prior_dev_team(TG.assign(_v=a["qbsep"].values), "_v", k=4.0))
    sit = data.get("adv_situational")
    if sit is not None and len(sit):
        a = attach_team_game(TG, sit, ["EPA_success_rate_third", "EPA_success_rate_rz"])
        out["sit_third"] = prior_dev_team(TG.assign(_v=a["EPA_success_rate_third"].values), "_v", k=3.0)
        out["sit_rz"] = prior_dev_team(TG.assign(_v=a["EPA_success_rate_rz"].values), "_v", k=6.0)
    dc = data.get("depthcharts")
    if dc is not None:
        fr = front_series(dc, TG)
        lg = fr.groupby(TG["gkey"]).transform("mean")  # league base-front share that week (pre-kickoff information only)
        out["opp_front34"] = opp_values(TG, (fr - lg).values)
    return out


# ---- 4. participation priors -------------------------------------------------------------------------------------------
PRIOR_K0 = 6.0
PRIOR_SHRINK_PLAYS = 150.0
PERS_LABELS = ("11", "12", "21", "13", "22", "other")


def parse_personnel(s):
    """'1 C, 2 G, 1 QB, 1 RB, 2 T, 1 TE, 3 WR' -> (rb incl. FB, te, wr) or None."""
    if not isinstance(s, str) or not s:
        return None
    c = {}
    for n, pos in re.findall(r"(\d+)\s+([A-Z]+)", s):
        c[pos] = c.get(pos, 0) + int(n)
    if c.get("QB", 0) < 1 or sum(c.values()) != 11:
        return None
    return c.get("RB", 0) + c.get("FB", 0), c.get("TE", 0), c.get("WR", 0)


def personnel_label(rb, te, wr):
    lab = f"{rb}{te}"
    return lab if lab in PERS_LABELS[:-1] and rb + te + wr == 5 else "other"


def participation_url(season):
    return f"{NFLVERSE_REL}/pbp_participation/pbp_participation_{int(season)}.parquet"


def load_participation(raw):
    need = ["nflverse_game_id", "possession_team", "offense_personnel", "number_of_pass_rushers", "defense_coverage_type", "defense_man_zone_type"]
    df = read_table(raw, "pbp_participation")
    require_cols(df, need, "pbp_participation")
    df = df[need].copy()
    assert_no_market(df, "pbp_participation")
    return df


def build_participation_priors(df, season, shrink=PRIOR_SHRINK_PLAYS):
    """One prior-season table per team: personnel mix (11/12/21/13/22), average WR/TE/RB on field, coverage mix, man share and
    5+ rusher share, each shrunk toward the league with `shrink` plays. Raises SchemaError if the file is empty."""
    d = df[df["possession_team"].notna() & (df["possession_team"].astype(str) != "")].copy()
    gid = d["nflverse_game_id"].astype(str).str.split("_", expand=True)
    if gid.shape[1] < 4:
        raise SchemaError("participation: unexpected game id format")
    d["off"] = d["possession_team"].map(norm_team)
    away, home = gid[2].map(norm_team), gid[3].map(norm_team)
    d["deff"] = np.where(d["off"] == home, away, np.where(d["off"] == away, home, None))
    d = d[d["off"].isin(NFL_TEAMS)]
    if len(d) < 1000:
        raise SchemaError("participation: too few plays")
    parsed = d["offense_personnel"].map(parse_personnel)
    ok = parsed.notna()
    pers = d.loc[ok].copy()
    tup = parsed[ok]
    pers["rb"], pers["te"], pers["wr"] = [t[0] for t in tup], [t[1] for t in tup], [t[2] for t in tup]
    pers["lab"] = [personnel_label(a, b, c) for a, b, c in zip(pers["rb"], pers["te"], pers["wr"])]
    teams, league = {}, {}
    lg_pers = pers["lab"].value_counts(normalize=True)
    for lab in PERS_LABELS:
        league[f"p{lab}"] = float(lg_pers.get(lab, 0.0))
    for k in ("wr", "te", "rb"):
        league[f"{k}_avg"] = float(pers[k].mean())
    cov = d[d["defense_coverage_type"].notna() & d["deff"].notna()]
    cov_vc = cov["defense_coverage_type"].value_counts(normalize=True)
    for c in (0, 1, 2, 3, 4, 6):
        league[f"cov{c}"] = float(cov_vc.get(f"COVER_{c}", 0.0))
    mz = cov[cov["defense_man_zone_type"].isin(["MAN_COVERAGE", "ZONE_COVERAGE"])]
    league["man"] = float((mz["defense_man_zone_type"] == "MAN_COVERAGE").mean()) if len(mz) else 0.0
    rush = pd.to_numeric(cov["number_of_pass_rushers"], errors="coerce")
    league["rush5"] = float((rush[rush.notna()] >= 5).mean()) if rush.notna().any() else 0.0

    def sh(x, n, lg):
        return float((x * n + lg * shrink) / (n + shrink)) if n > 0 else float(lg)

    for team in sorted(NFL_TEAMS):
        o = pers[pers["off"] == team]
        c = cov[cov["deff"] == team]
        m = mz[mz["deff"] == team]
        r = rush.loc[c.index]
        t = dict(n_off=int(len(o)), n_def=int(len(c)))
        for lab in PERS_LABELS:
            t[f"p{lab}"] = sh(float((o["lab"] == lab).mean()) if len(o) else 0.0, len(o), league[f"p{lab}"])
        for k in ("wr", "te", "rb"):
            t[f"{k}_avg"] = sh(float(o[k].mean()) if len(o) else 0.0, len(o), league[f"{k}_avg"])
        for cv in (0, 1, 2, 3, 4, 6):
            t[f"cov{cv}"] = sh(float((c["defense_coverage_type"] == f"COVER_{cv}").mean()) if len(c) else 0.0, len(c), league[f"cov{cv}"])
        t["man"] = sh(float((m["defense_man_zone_type"] == "MAN_COVERAGE").mean()) if len(m) else 0.0, len(m), league["man"])
        t["rush5"] = sh(float((r[r.notna()] >= 5).mean()) if r.notna().any() else 0.0, int(r.notna().sum()), league["rush5"])
        teams[team] = t
    return dict(season=int(season), league=league, teams=teams)


def fit_proxy(priors, count_key, rate_key):
    """Least-squares line rate ~ a + b * count across the 32 prior-season teams. None when degenerate."""
    xs = np.array([t[count_key] for t in priors["teams"].values()], float)
    ys = np.array([t[rate_key] for t in priors["teams"].values()], float)
    if len(xs) < 8 or xs.std() < 1e-6:
        return None
    b = float(np.cov(xs, ys, bias=True)[0, 1] / xs.var())
    return float(ys.mean() - b * xs.mean()), b


def team_snap_counts(snap):
    """Per team-game average WR / TE / RB on the field from snap-count offense_pct (pct may be 0-1 or 0-100)."""
    if snap is None or snap.empty:
        return pd.DataFrame(columns=["team", "season", "week", "wr", "te", "rb"])
    s = snap[snap["position"].isin(["WR", "TE", "RB", "FB"])].copy()
    s["pg"] = s["position"].map({"WR": "wr", "TE": "te", "RB": "rb", "FB": "rb"})
    g = s.groupby(["team", "season", "week", "pg"])["offense_pct"].sum().unstack("pg").reset_index()
    for c in ("wr", "te", "rb"):
        if c not in g:
            g[c] = np.nan
        g[c] = g[c].where(g[c] <= 6, g[c] / 100.0)
    return g[["team", "season", "week", "wr", "te", "rb"]]


def prior_features(TG, priors_by_season, snap=None, k0=PRIOR_K0):
    """Personnel (own offense) and coverage / rush (opposing defense) priors from the PREVIOUS season's participation, blended with
    live proxies and decayed as this season's games accumulate (n = earlier games of that team this season, strictly before this gkey):

        offense  x = (k0 * prior + sum of live proxies over earlier games) / (k0 + n_live)   live proxy: snap-count WR / TE / RB on field
        defense  x = (k0 * prior + n * league) / (k0 + n)                                     no live proxy, so it decays to the league

    Returns deviations from the league prior; NaN where there is no prior season. Reads only priors_by_season[season - 1]
    and TG rows / snap counts of earlier games. TG must be ordered by gkey (R21 guarantees it)."""
    out = pd.DataFrame(np.nan, index=TG.index, columns=PRIOR_FEATS)
    if not priors_by_season:
        return out
    base = TG[["season", "week", "team", "opp", "game_id", "gkey"]].copy()
    base["_i"] = base.index
    base = base.merge(team_snap_counts(snap), on=["team", "season", "week"], how="left").set_index("_i").reindex(TG.index)
    order = np.argsort(base["gkey"].values, kind="stable")
    base = base.iloc[order]
    n_games = base.groupby(["team", "season"], sort=False).cumcount().astype(float)  # earlier games of this team-season
    n_opp = opp_values(base, n_games.values)
    n_opp.index = base.index
    offense = {"pers11": ("wr", "p11"), "pers12": ("te", "p12"), "pers21": ("rb", "p21")}
    defense = {"opp_man": "man", "opp_cov3": "cov3", "opp_cov4": "cov4", "opp_rush5": "rush5"}
    for s in base["season"].dropna().unique():
        pri = priors_by_season.get(int(s) - 1)
        if pri is None:
            continue
        m = (base["season"] == s).values
        sub = base.loc[m]
        for feat, (cnt, rk) in offense.items():
            fit = fit_proxy(pri, f"{cnt}_avg", rk)
            tp = sub["team"].map(lambda t: pri["teams"].get(t, {}).get(rk, np.nan)).astype(float)
            if fit is None:
                live_sum = pd.Series(0.0, index=sub.index)
                live_n = pd.Series(0.0, index=sub.index)
            else:
                pr = np.clip(fit[0] + fit[1] * sub[cnt].astype(float), 0.0, 1.0)
                live_sum = pr.groupby(sub["team"], sort=False).transform(lambda x: x.shift().fillna(0.0).cumsum())
                live_n = pr.notna().astype(float).groupby(sub["team"], sort=False).transform(lambda x: x.shift().fillna(0.0).cumsum())
            out.loc[sub.index, feat] = ((k0 * tp + live_sum) / (k0 + live_n) - pri["league"][rk]).values
        for feat, rk in defense.items():
            tp = sub["opp"].map(lambda t: pri["teams"].get(t, {}).get(rk, np.nan)).astype(float)
            n = n_opp.loc[sub.index].astype(float)
            out.loc[sub.index, feat] = ((k0 * tp + n * pri["league"][rk]) / (k0 + n) - pri["league"][rk]).values
    return out


# ---- 4b. Sharp Football live 2026 team personnel and coverage -----------------------------------------------------------
# The pages publish one season-to-date table (no per-week archive). A snapshot is stamped asof_week = upcoming_week - 1
# at fetch time and is readable only by later weeks of THAT season. 2025 and earlier never see it. Completed weeks from
# before the first snapshot keep the pbp_participation prior, so a December table cannot leak into September rows.
SHARP_COVERAGE_BLEND_PLAYS = 600.0  # coverage page has rates and no play count; personnel plays override this when present
_SHARP_MARKET_HEADER = re.compile(r"\b(?:betting|odds|lines?)\b", re.I)
_SHARP_ISO = re.compile(r"(20\d{2})-(\d{2})-(\d{2})T(\d{2}:\d{2}:\d{2})")
SHARP_PERS_FIELDS = ("p11", "p12", "p13", "p21", "p22", "p2te", "p2rb", "p3wr", "plays")
SHARP_COV_FIELDS = ("man", "zone", "middle_closed", "middle_open")
_SHARP_PERS_HEADER = {
    "11": "p11", "12": "p12", "13": "p13", "21": "p21", "22": "p22",
    "2+ te": "p2te", "2+ rb": "p2rb", "3+ wr": "p3wr", "plays": "plays",
}
_SHARP_COV_HEADER = {
    "man rate": "man", "zone rate": "zone", "middle closed rate": "middle_closed", "middle open rate": "middle_open",
}
_SHARP_OFF_MAP = {
    "p11": "pers11", "p12": "pers12", "p13": "pers13", "p21": "pers21", "p22": "pers22",
    "p2te": "pers_2te", "p2rb": "pers_2rb", "p3wr": "pers_3wr",
}
_SHARP_DEF_MAP = {"man": "opp_man", "zone": "opp_zone", "middle_closed": "opp_mid_closed", "middle_open": "opp_mid_open"}
_SHARP_PRIOR_KEYS = {"p11": "p11", "p12": "p12", "p13": "p13", "p21": "p21", "p22": "p22", "man": "man"}


def _header_key(cell):
    return " ".join(str(cell).split()).lower()


def _market_header(cell):
    text = " ".join(str(cell).split())
    return bool(_SHARP_MARKET_HEADER.search(text) or is_market_key(text))


def _drop_market_columns(table):
    """Drop whole-word betting / line / odds columns before any football value is kept."""
    if not table or not table[0]:
        return table
    keep = [i for i, h in enumerate(table[0]) if not _market_header(h)]
    if len(keep) == len(table[0]):
        return table
    return [[row[i] for i in keep if i < len(row)] for row in table]


def _sharp_tables(html):
    p = _TableParser()
    p.feed(html)
    p.close()
    text = " ".join(" ".join(p.text).split())
    return [_drop_market_columns(t) for t in p.tables], text


def _sharp_stamp(html):
    """Season from the newest ISO timestamp on the page. January/February still belong to the prior NFL season."""
    stamps = _SHARP_ISO.findall(html or "")
    if not stamps:
        raise SchemaError("sharp: update timestamp not found")
    y, mo, d, tm = max(stamps)
    year, month = int(y), int(mo)
    if not 1 <= month <= 12:
        raise SchemaError("sharp: bad update month")
    season = year if month >= 3 else year - 1
    return season, f"{y}-{mo}-{d}T{tm}"


def sharp_team(cell):
    """'PHI Philadelphia Eagles', 'Philadelphia Eagles', or 'PHI' -> abbr. Mismatched abbr and name is rejected."""
    s = " ".join(str(cell).split())
    if s in TEAM_NAME_TO_ABBR:
        return TEAM_NAME_TO_ABBR[s]
    parts = s.split(" ", 1)
    ab = norm_team(parts[0]) if parts else None
    if ab in NFL_TEAMS:
        if len(parts) == 1:
            return ab
        if TEAM_NAME_TO_ABBR.get(parts[1]) == ab:
            return ab
    return None


def _sharp_rate_column(cells, label):
    """Percent cells ('56%') and bare percent-points ('42.7') both become fractions. A column is scaled as a whole."""
    parsed, saw_pct = [], False
    for c in cells:
        raw = str(c).strip().replace(",", "")
        m = re.fullmatch(r"(\d{1,3}(?:\.\d+)?)\s*%?", raw)
        if not m:
            raise SchemaError(f"sharp: bad rate cell {raw[:20]!r} in {label}")
        parsed.append(float(m.group(1)))
        saw_pct = saw_pct or raw.endswith("%")
    if saw_pct and any(not str(c).strip().endswith("%") for c in cells):
        raise SchemaError(f"sharp: mixed percent markup in {label}")
    if saw_pct or (parsed and float(np.median(parsed)) > 1.5):
        parsed = [v / 100.0 for v in parsed]
    if any(v < 0.0 or v > 1.0 for v in parsed):
        raise SchemaError(f"sharp: rate outside 0-1 in {label}")
    return parsed


def _sharp_find_table(tables, required, name_headers):
    for t in tables:
        if not t or not t[0]:
            continue
        hdr = [_header_key(h) for h in t[0]]
        if any(h in name_headers for h in hdr) and required <= set(hdr):
            return t
    return None


def _parse_sharp_team_table(html, kind, expect_season):
    season, updated = _sharp_stamp(html)
    if expect_season is not None and int(season) != int(expect_season):
        raise SchemaError(f"sharp {kind}: page is season {season}, expected {expect_season}")
    tables, text = _sharp_tables(html)
    if str(season) not in text:
        raise SchemaError(f"sharp {kind}: season year not in page text")
    if kind == "personnel":
        header_map, fields, name_ok = _SHARP_PERS_HEADER, SHARP_PERS_FIELDS, {"offense", "team"}
        if "personnel" not in text.lower():
            raise SchemaError("sharp personnel: page is not the personnel table")
    else:
        header_map, fields, name_ok = _SHARP_COV_HEADER, SHARP_COV_FIELDS, {"team", "offense", "defense"}
        if "coverage" not in text.lower():
            raise SchemaError("sharp coverage: page is not the coverage table")
    tbl = _sharp_find_table(tables, set(header_map), name_ok)
    if tbl is None:
        raise SchemaError(f"sharp {kind}: team table not found")
    hdr = [_header_key(h) for h in tbl[0]]
    name_i = next(i for i, h in enumerate(hdr) if h in name_ok)
    col_i = {header_map[h]: i for i, h in enumerate(hdr) if h in header_map}
    if set(col_i) != set(fields):
        raise SchemaError(f"sharp {kind}: missing columns")
    teams = {}
    columns = {k: [] for k in fields if k != "plays"}
    play_cells = []
    names = []
    for row in tbl[1:]:
        if len(row) != len(hdr):
            raise SchemaError(f"sharp {kind}: ragged row")
        ab = sharp_team(row[name_i])
        if ab is None:
            raise SchemaError(f"sharp {kind}: unknown team {row[name_i][:40]!r}")
        if ab in teams:
            raise SchemaError(f"sharp {kind}: duplicate team {ab}")
        names.append(ab)
        for k, i in col_i.items():
            if k == "plays":
                play_cells.append(row[i])
            else:
                columns[k].append(row[i])
    if len(names) != 32:
        raise SchemaError(f"sharp {kind}: expected 32 teams, got {len(names)}")
    rates = {k: _sharp_rate_column(v, k) for k, v in columns.items()}
    plays = None
    if kind == "personnel":
        plays = []
        for c in play_cells:
            m = re.fullmatch(r"\d{2,4}", str(c).strip().replace(",", ""))
            if not m:
                raise SchemaError("sharp personnel: bad play count")
            n = int(m.group(0))
            if not 30 <= n <= 2500:
                raise SchemaError("sharp personnel: implausible play count")
            plays.append(n)
        bundle = [rates["p11"][i] + rates["p12"][i] + rates["p13"][i] + rates["p21"][i] + rates["p22"][i] for i in range(32)]
        if min(bundle) < 0.85 or max(bundle) > 1.05:
            raise SchemaError("sharp personnel: 11/12/13/21/22 do not cover the play")
        if not 0.35 <= float(np.mean(rates["p11"])) <= 0.80:
            raise SchemaError("sharp personnel: 11 personnel mean outside range")
    else:
        man, zone = np.array(rates["man"]), np.array(rates["zone"])
        closed, open_ = np.array(rates["middle_closed"]), np.array(rates["middle_open"])
        if not 0.75 <= float((man + zone).mean()) <= 1.05 or not 0.75 <= float((closed + open_).mean()) <= 1.05:
            raise SchemaError("sharp coverage: man/zone or middle rates do not look like shares")
        if float(man.std()) < 0.01 or float(zone.std()) < 0.01:
            raise SchemaError("sharp coverage: rates have no team spread")
    for i, ab in enumerate(names):
        rec = {k: float(rates[k][i]) for k in rates}
        if plays is not None:
            rec["plays"] = int(plays[i])
        if any(is_market_key(k) for k in rec):
            raise SchemaError(f"sharp {kind}: market key in team row")
        teams[ab] = rec
    league = {}
    if plays is not None:
        w = np.array(plays, float)
        for k in rates:
            league[k] = float(np.average(rates[k], weights=w))
    else:
        for k in rates:
            league[k] = float(np.mean(rates[k]))
    assert_no_market(list(league), f"sharp {kind}")
    return dict(season=int(season), updated=updated, teams=teams, league=league)


def parse_sharp_personnel(html, expect_season=None):
    """Strict parse of the Sharp Football offensive-personnel team table. Raises SchemaError on markup drift."""
    return _parse_sharp_team_table(html, "personnel", expect_season)


def parse_sharp_coverage(html, expect_season=None):
    """Strict parse of the Sharp Football coverage-scheme team table. Raises SchemaError on markup drift."""
    return _parse_sharp_team_table(html, "coverage", expect_season)


def stamp_sharp_week(snap, asof_week):
    """The live table is information through the last completed week, never through the week about to be played."""
    w = int(asof_week)
    if not 0 <= w <= 22:
        raise SchemaError(f"sharp: implausible asof week {w}")
    return dict(snap, asof_week=w)


def asof_week_from_updated(updated, season):
    """Last completed NFL week as of the page's own updated date. The archive capture date is not an input.

    Week N ends on the Monday after its Thursday. That week counts only when the Monday is strictly before
    the calendar date in `updated`, so a page saved on Monday does not claim the week still in progress.
    """
    m = re.match(r"(20\d{2})-(\d{2})-(\d{2})", str(updated or ""))
    if not m:
        raise SchemaError("sharp: updated stamp has no date")
    day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    start = WEEK1_THURSDAY.get(int(season))
    if not start:
        raise SchemaError(f"sharp: no week calendar for season {season}")
    thursday0 = dt.date(int(season), start[0], start[1])
    asof = 0
    for n in range(1, 23):
        monday = thursday0 + dt.timedelta(days=7 * (n - 1) + 4)
        if monday < day:
            asof = n
        else:
            break
    if not 1 <= asof <= 22:
        raise SchemaError(f"sharp: updated {updated} is outside a completed week")
    return asof


def snapshot_rows_after(asof_weeks, completed_through):
    """Completed team-rows that can see a strictly earlier snapshot. 32 teams per league week.

    A snapshot through week W is readable starting week W+1. One early snapshot covers every later
    completed week; the gate needs 160 of those rows, not five separate files by itself.
    """
    weeks = [int(w) for w in (asof_weeks or [])]
    if not weeks:
        return 0
    return 32 * max(0, int(completed_through) - min(weeks))


def history_put_newer(history, snap):
    """Same store as history_add. A second copy of the same asof_week replaces the stored one only when it is newer."""
    season, week = str(snap["season"]), str(int(snap["asof_week"]))
    prev = ((history or {}).get(season) or {}).get(week)
    if isinstance(prev, dict):
        old = str(prev.get("updated") or prev.get("fetched") or "")
        new = str(snap.get("updated") or "")
        if old and new and old > new:
            return history
    return history_add(history, snap)


def _filter_sharp_history(history, kind):
    """Keep last-good weeks that are still 32-team football tables. Anything else is ignored, not trusted."""
    need = SHARP_PERS_FIELDS if kind == "personnel" else SHARP_COV_FIELDS
    out = {}
    for s, weeks in (history or {}).items():
        if not isinstance(weeks, dict):
            continue
        for w, snap in weeks.items():
            teams = snap.get("teams") if isinstance(snap, dict) else None
            try:
                w_i = int(w)
            except (TypeError, ValueError):
                continue
            if not isinstance(teams, dict) or set(teams) != NFL_TEAMS or not 0 <= w_i <= 22:
                continue
            ok = True
            for rec in teams.values():
                if not isinstance(rec, dict) or any(k not in rec for k in need) or any(is_market_key(k) for k in rec):
                    ok = False
                    break
                for k in need:
                    try:
                        v = float(rec[k])
                    except (TypeError, ValueError):
                        ok = False
                        break
                    if k == "plays":
                        ok = 30 <= v <= 2500
                    elif not 0.0 <= v <= 1.0:
                        ok = False
                    if not ok:
                        break
                if not ok:
                    break
            if ok:
                out.setdefault(str(int(s)) if str(s).isdigit() else str(s), {})[str(w_i)] = snap
    return out


def _sharp_snap(history, season, week):
    """Latest snapshot of this season with asof_week strictly before `week`. Other seasons are invisible."""
    block = (history or {}).get(str(int(season))) or {}
    earlier = []
    for w in block:
        try:
            wi = int(w)
        except (TypeError, ValueError):
            continue
        if wi < int(week):
            earlier.append(wi)
    if not earlier:
        return None
    return block.get(str(max(earlier)))


def sharp_deviation(rate, n, league, prior=None, prior_league=None, k0=PRIOR_K0):
    """Sharp team rate minus the Sharp league rate, blended ahead of a participation prior when one exists.

    (n * sharp_dev + k0 * prior_dev) / (n + k0). A season-to-date play count (hundreds) dominates k0=6, so the live
    rate leads and the prior only stabilizes a short sample. No prior -> the Sharp deviation itself."""
    try:
        rate, n, league = float(rate), float(n), float(league)
    except (TypeError, ValueError):
        return np.nan
    if n <= 0 or not all(np.isfinite(x) for x in (rate, n, league)):
        return np.nan
    if prior is None or prior_league is None:
        return rate - league
    try:
        prior, prior_league = float(prior), float(prior_league)
    except (TypeError, ValueError):
        return rate - league
    if not np.isfinite(prior) or not np.isfinite(prior_league):
        return rate - league
    return (n * (rate - league) + k0 * (prior - prior_league)) / (n + k0)


def _prior_pair(pri, team, key):
    src = _SHARP_PRIOR_KEYS.get(key)
    if not pri or src is None:
        return None, None
    try:
        return float(pri["teams"][team][src]), float(pri["league"][src])
    except (KeyError, TypeError, ValueError):
        return None, None


def _sharp_league_from_teams(snap, keys, weighted):
    teams = snap["teams"]
    order = list(teams)
    league = {}
    weights = np.array([float(teams[t]["plays"]) for t in order], float) if weighted else None
    for k in keys:
        vals = np.array([float(teams[t][k]) for t in order], float)
        league[k] = float(np.average(vals, weights=weights)) if weighted else float(vals.mean())
    return league


def apply_sharp_rates(prior_out, TG, priors_by_season, sharp):
    """Overwrite 2026 personnel/coverage features from a strictly earlier Sharp snapshot. Other seasons are unchanged.

    pers11 / pers12 / pers21 / opp_man (and pers13 / pers22 when the prior has them) blend the Sharp rate ahead of the
    season-1 participation prior. The extra Sharp columns have no participation feature and stay missing until a
    snapshot applies. opp_cov3 / opp_cov4 / opp_rush5 are never touched (Sharp does not publish those splits)."""
    out = prior_out.reindex(TG.index).copy() if isinstance(prior_out, pd.DataFrame) else pd.DataFrame(index=TG.index)
    for c in SHARP_ONLY_FEATS:
        if c not in out.columns:
            out[c] = np.nan
    sharp = sharp or {}
    ph, ch = sharp.get("personnel") or {}, sharp.get("coverage") or {}
    if not ph and not ch:
        return out
    priors_by_season = priors_by_season or {}
    for (s, w), idx in TG.groupby(["season", "week"]).groups.items():
        ps, cs = _sharp_snap(ph, s, w), _sharp_snap(ch, s, w)
        if ps is None and cs is None:
            continue
        pri = priors_by_season.get(int(s) - 1)
        sub = TG.loc[idx]
        if ps is not None:
            lg = _sharp_league_from_teams(ps, [k for k in SHARP_PERS_FIELDS if k != "plays"], weighted=True)
            for i, team in zip(sub.index, sub["team"]):
                rec = ps["teams"].get(team)
                if not rec:
                    continue
                n = float(rec["plays"])
                for key, feat in _SHARP_OFF_MAP.items():
                    prior, prior_lg = _prior_pair(pri, team, key)
                    out.at[i, feat] = sharp_deviation(rec[key], n, lg[key], prior, prior_lg)
        if cs is not None:
            lg = _sharp_league_from_teams(cs, SHARP_COV_FIELDS, weighted=False)
            for i, opp in zip(sub.index, sub["opp"]):
                rec = cs["teams"].get(opp)
                if not rec:
                    continue
                n = float(ps["teams"][opp]["plays"]) if ps is not None and opp in ps["teams"] else SHARP_COVERAGE_BLEND_PLAYS
                for key, feat in _SHARP_DEF_MAP.items():
                    prior, prior_lg = _prior_pair(pri, opp, key)
                    out.at[i, feat] = sharp_deviation(rec[key], n, lg[key], prior, prior_lg)
    return out


# Cover 3 / Cover 4 stay on the participation prior. Sharp's middle-closed rate is 1-high (Cover 1 and Cover 3)
# and middle-open is 2-high (Cover 2 and Cover 4). That is a labeled proxy, not the shell. The committed
# walk-forward results (backtest/r21/R21_RESULTS.md) have no out-of-sample drop in absolute error for using it,
# so it is not applied. The flag is the switch a later refit would have to turn on after that evidence exists.
COVER34_PROXY_ENABLED = False


def cover34_proxy(closed, open_rate, league_closed, league_open):
    """1-high and 2-high deviations from the Sharp league rates. Not Cover 3 and not Cover 4."""
    return float(closed) - float(league_closed), float(open_rate) - float(league_open)


def rush5_counts(ftn, pbp):
    """Defense team-game counts of charted plays with n_pass_rushers >= 5. Empty frame when the join is missing."""
    cols = ["season", "week", "team", "n", "k", "gkey"]
    empty = pd.DataFrame(columns=cols)
    if ftn is None or pbp is None or len(getattr(ftn, "index", [])) == 0 or len(getattr(pbp, "index", [])) == 0:
        return empty
    if "n_pass_rushers" not in ftn.columns or "defteam" not in pbp.columns:
        return empty
    need_l = ["nflverse_game_id", "nflverse_play_id", "n_pass_rushers"]
    if any(c not in ftn.columns for c in need_l) or "game_id" not in pbp.columns or "play_id" not in pbp.columns:
        return empty
    right = pbp[["game_id", "play_id", "defteam"]].drop_duplicates(["game_id", "play_id"])
    if "season" in pbp.columns and "week" in pbp.columns:
        meta = pbp.groupby("game_id", as_index=False)[["season", "week"]].first()
        right = right.merge(meta, on="game_id", how="left")
    left = ftn[need_l].copy()
    joined = left.merge(right, left_on=["nflverse_game_id", "nflverse_play_id"], right_on=["game_id", "play_id"], how="inner")
    rushers = pd.to_numeric(joined["n_pass_rushers"], errors="coerce")
    joined = joined[rushers.notna()].copy()
    if joined.empty or "season" not in joined.columns:
        return empty
    joined["k"] = (pd.to_numeric(joined["n_pass_rushers"], errors="coerce") >= 5).astype(float)
    joined["team"] = joined["defteam"].map(norm_team)
    joined = joined[joined["team"].isin(NFL_TEAMS)]
    joined["season"] = pd.to_numeric(joined["season"], errors="coerce")
    joined["week"] = pd.to_numeric(joined["week"], errors="coerce")
    joined = joined[joined["season"].notna() & joined["week"].notna() & (joined["week"] >= 1)]
    if joined.empty:
        return empty
    g = joined.groupby(["season", "week", "team"], as_index=False).agg(n=("k", "size"), k=("k", "sum"))
    g["season"] = g["season"].astype(int)
    g["week"] = g["week"].astype(int)
    g["gkey"] = g["season"] * 100 + g["week"]
    assert_no_market(g, "rush5")
    return g[cols]


def apply_ftn_rush5(prior_series, TG, counts, priors_by_season, k_plays=PRIOR_SHRINK_PLAYS, k0=PRIOR_K0):
    """2026 (or whichever season is charted) 5+ rusher rate, walk-forward, shrunk, blended with the season-1 prior.

    A row reads only charted plays from its own season with gkey strictly earlier. The team rate is shrunk
    toward the earlier-weeks league with `k_plays` (150), then blended with the participation prior:
    (n * shrunk + k0 * prior) / (n + k0). No earlier charted game leaves the prior value already in `prior_series`.
    """
    out = pd.Series(np.nan, index=TG.index, dtype=float) if prior_series is None else pd.Series(prior_series, index=TG.index, dtype=float).copy()
    if counts is None or len(counts) == 0:
        return out
    c = counts.copy()
    for gk, idx in TG.groupby("gkey").groups.items():
        season = int(gk) // 100
        earlier = c[(c["season"] == season) & (c["gkey"] < int(gk))]
        if earlier.empty:
            continue
        league_n = float(earlier["n"].sum())
        if league_n <= 0:
            continue
        league = float(earlier["k"].sum()) / league_n
        sub = TG.loc[idx]
        pri = (priors_by_season or {}).get(season - 1)
        for i, opp in zip(sub.index, sub["opp"]):
            mine = earlier[earlier["team"] == opp]
            n = float(mine["n"].sum()) if len(mine) else 0.0
            if n <= 0:
                continue
            raw = float(mine["k"].sum()) / n
            shrunk = (n * raw + k_plays * league) / (n + k_plays)
            prior = prior_lg = None
            if pri:
                try:
                    prior = float(pri["teams"][opp]["rush5"])
                    prior_lg = float(pri["league"]["rush5"])
                except (KeyError, TypeError, ValueError):
                    prior = prior_lg = None
            if prior is None or prior_lg is None:
                out.at[i] = shrunk - league
                continue
            blended = (n * shrunk + k0 * prior) / (n + k0)
            blended_lg = (league_n * league + k0 * prior_lg) / (league_n + k0)
            out.at[i] = blended - blended_lg
    return out


# ---- player-level features ---------------------------------------------------------------------------------------------
def player_features(A, data, id_map=None, with_history=False):
    """NGS rushing / receiving and ESPN usage features for player rows A (needs gsis, gkey, position). Walk-forward and shrunk.
    Returns (frame, eligible) where eligible[feat] is the boolean mask of rows the feature can apply to (others hold 0.0).
    with_history=True returns (frame, eligible, history): history[feat] is a boolean array over A, True only where the player had a REAL
    earlier row in the feed (a rookie / unqualified player's neutral 0.0 is a zero-fill and is False), so coverage is not reported as 100%."""
    out = pd.DataFrame(np.nan, index=A.index, columns=PLAYER_FEATS)
    elig = {}
    hist = {f: np.zeros(len(A), bool) for f in PLAYER_FEATS}
    rb = A["position"].isin(["RB", "FB"]).values
    rec = A["position"].isin(["WR", "TE", "RB", "FB"]).values
    for kind, mp, mask in (("rush", NGS_RUSH_MAP, rb), ("rec", NGS_REC_MAP, rec)):
        df = data.get(f"ngs_{kind}")
        for feat, (val, wgt) in mp.items():
            elig[feat] = mask
            if df is None or df.empty:
                continue
            res, h = walkforward_dev(df, "player_gsis_id", val, wgt, A.loc[mask], "gsis", k=NGS_K[feat], return_history=True)
            out.loc[mask, feat] = res.values
            hist[feat][mask] = h.values
    pu = data.get("adv_player_usage")
    skill = rec
    for feat in SDV_PLAYER_FEATS:
        elig[feat] = skill
    if pu is not None and not pu.empty and id_map:
        pu = pu.assign(gsis=pu["player_id"].map(id_map)).dropna(subset=["gsis"])
        pu["rz_td_rate"] = np.where(pu["rz_touches"] > 0, pu["rz_touchdowns"] / pu["rz_touches"].where(pu["rz_touches"] > 0), np.nan)
        q = A.loc[skill]
        if pu["third_down_over_expected"].notna().any():
            res, h = walkforward_dev(pu, "gsis", "third_down_over_expected", "third_down_opportunities", q, "gsis", k=20.0, return_history=True)
            out.loc[skill, "pu_3d_oe"] = res.values
            hist["pu_3d_oe"][skill] = h.values
        res, h = walkforward_dev(pu, "gsis", "rz_td_rate", "rz_touches", q, "gsis", k=10.0, return_history=True)
        out.loc[skill, "pu_rz_td"] = res.values
        hist["pu_rz_td"][skill] = h.values
    return (out, elig, hist) if with_history else (out, elig)


# Minimum non-null completed rows before a feature may enter the fit. Players: plenty of rows per week. Teams: 32 rows per league week,
# so 160 = five full league weeks (a 2026-only feed, e.g. the ESPN snapshots, self-enables after about five weeks of data).
MIN_ROWS = 200
TEAM_MIN_ROWS = 160


def coverage_gate(df, cols, completed, min_cov=0.5, eligible=None, gkeys=None, min_rows=MIN_ROWS, history=None):
    """Sparse-feature guard. Mutates df; returns {col: {coverage, active, rows, with_data, window_start, min_rows}}.

    A feature is ACTIVE (NaN -> 0.0 neutral, kept) only when, over the completed (fit) rows it applies to,
      * it has at least `min_rows` rows with real data, and
      * with `gkeys` (per-row season*100+week) the share of rows with data is >= `min_cov` measured inside the ACTIVE WINDOW: from the
        first gkey where the feed has data onward. A feed that only exists for 2026 is therefore judged on 2026 rows, not diluted by
        the 2021-2025 rows it never covered, and self-enables as weeks accumulate. Without gkeys the whole fit set is the window.
    Otherwise the feature is set to 0.0 on EVERY row (sd = 0, inert in the ridge).
    history={col: bool array}: rows with REAL history (player features, where the walk-forward value is a neutral 0.0 for a player with no
    earlier row). It replaces `notna` as the 'has data' test so coverage is reported honestly; pass min_cov=0.0 there, since unqualified /
    rookie rows are legitimately neutral and only the row count should gate."""
    rep = {}
    completed = np.asarray(completed, bool)
    gk = None if gkeys is None else np.asarray(gkeys)
    for c in cols:
        if c not in df.columns:
            df[c] = np.nan  # absent feature: no data, so it is created inert (0.0) below
        el = None if eligible is None or c not in eligible else np.asarray(eligible[c], bool)
        base = completed if el is None else (completed & el)
        has = np.asarray(history[c], bool) if history is not None and c in history else df[c].notna().values
        start = None
        win = base
        if gk is not None:
            seen = base & has
            if seen.any():
                start = int(gk[seen].min())
                win = base & (gk >= start)
            else:
                win = np.zeros(len(df), bool)
        n_win = int(win.sum())
        n_with = int((win & has).sum())
        cov = n_with / n_win if n_win else 0.0
        active = n_with >= max(int(min_rows), 1) and cov >= min_cov
        if active:
            df[c] = df[c].fillna(0.0)
            if el is not None:
                df.loc[~el, c] = 0.0
        else:
            df[c] = 0.0
        rep[c] = dict(coverage=round(cov, 3), active=bool(active), rows=n_win, with_data=n_with, window_start=start, min_rows=int(min_rows))
    return rep


def team_features(TG, data, snap=None):
    """All team-level free-source features for TG (NaN = no data). data: dict from collect()."""
    parts = []
    try:
        parts.append(trench_features(TG, data.get("trench_history")))
    except Exception as e:  # noqa: BLE001
        print("free_sources: trench features failed ->", str(e)[:100])
    try:
        parts.append(sdv_team_features(TG, data))
    except Exception as e:  # noqa: BLE001
        print("free_sources: sdv features failed ->", str(e)[:100])
    try:
        pri = prior_features(TG, data.get("priors"), snap)
    except Exception as e:  # noqa: BLE001
        print("free_sources: participation priors failed ->", str(e)[:100])
        pri = pd.DataFrame(index=TG.index, columns=PRIOR_FEATS)
    try:
        pri = apply_sharp_rates(pri, TG, data.get("priors"), data.get("sharp"))
    except Exception as e:  # noqa: BLE001
        print("free_sources: sharp football rates failed ->", str(e)[:100])
    parts.append(pri)
    out = pd.concat(parts, axis=1) if parts else pd.DataFrame(index=TG.index)
    for c in TEAM_FEATS:
        if c not in out:
            out[c] = np.nan
    return out[TEAM_FEATS]


# ---- 5. Sleeper (context only) -----------------------------------------------------------------------------------------
SLEEPER_PLAYER_KEEP = ("gsis_id", "espn_id", "full_name", "team", "position", "status", "injury_status", "injury_body_part",
                       "depth_chart_position", "depth_chart_order")
SLEEPER_PROJ_KEEP = ("gp", "pass_att", "pass_cmp", "pass_yd", "pass_td", "pass_int", "rush_att", "rush_yd", "rush_td",
                     "rec", "rec_tgt", "rec_yd", "rec_td")
_BODY = re.compile(r"^[A-Za-z][A-Za-z /\-]{0,39}$")


def parse_sleeper_players(raw, min_players=500):
    """Whitelist parse. Returns (players_by_sleeper_id, rejected_market_fields). Nothing outside the whitelist survives, so market-ID
    keys such as kalshi_id / oddsjam_id never enter our data; they are reported in `rejected_fields`."""
    obj = json.loads(raw)
    if not isinstance(obj, dict) or len(obj) < min_players:
        raise SchemaError("sleeper players: unexpected payload")
    rejected, out = {k for k in {k for p in obj.values() if isinstance(p, dict) for k in p} if is_market_key(k)}, {}
    for sid, p in obj.items():
        if not isinstance(p, dict):
            continue
        if p.get("sport") not in (None, "nfl") or not p.get("team"):
            continue
        rec = {k: p.get(k) for k in SLEEPER_PLAYER_KEEP if k in p and not is_market_key(k)}
        rec["team"] = norm_team(rec.get("team"))
        g = rec.get("gsis_id")
        rec["gsis_id"] = g.strip() if isinstance(g, str) and re.match(r"^\s*00-\d{7}\s*$", g) else None
        bp = rec.get("injury_body_part")
        rec["injury_body_part"] = bp.strip() if isinstance(bp, str) and _BODY.match(bp.strip()) else None
        rec["injury_status"] = rec.get("injury_status") if rec.get("injury_status") in ("Questionable", "Doubtful", "Out", "IR", "PUP", "Sus", "COV") else None
        out[str(sid)] = rec
    if not out:
        raise SchemaError("sleeper players: no rostered players")
    return out, sorted(rejected)


def sleeper_key(rec, sid):
    """Stable key: gsis id when Sleeper has it, else the ESPN id (mapped to gsis later via players.csv), else the Sleeper id."""
    if rec.get("gsis_id"):
        return rec["gsis_id"]
    e = rec.get("espn_id")
    if isinstance(e, (int, float)) and e == e:
        return f"espn:{int(e)}"
    if isinstance(e, str) and e.strip().isdigit():
        return f"espn:{int(e)}"
    return f"sleeper:{sid}"


def parse_sleeper_projections(raw, players):
    """Football volume only (SLEEPER_PROJ_KEEP). Fantasy points, ADP and every other stat key are dropped; market keys are rejected."""
    arr = json.loads(raw)
    if not isinstance(arr, list):
        raise SchemaError("sleeper projections: expected a list")
    out, rejected = {}, set()
    for r in arr:
        if not isinstance(r, dict) or not isinstance(r.get("stats"), dict):
            continue
        rejected.update(k for k in r["stats"] if is_market_key(k))
        stats = {k: float(v) for k, v in r["stats"].items() if k in SLEEPER_PROJ_KEEP and isinstance(v, (int, float)) and not is_market_key(k)}
        if not set(stats) - {"gp"}:
            continue
        pl = players.get(str(r.get("player_id")), {})
        key = sleeper_key(pl, r.get("player_id"))
        out[key] = dict(team=norm_team(r.get("team")), stats=stats)
    return out, sorted(rejected)


def fetch_sleeper_players(fetcher, status=None):
    """The 14 MB players file is fetched at most once per Fetcher (per run)."""
    if "sleeper_players" in fetcher.memo:
        return fetcher.memo["sleeper_players"]
    try:
        res = parse_sleeper_players(fetcher.get(SLEEPER_PLAYERS_URL))
    except Exception as e:  # noqa: BLE001
        res = None
        if status:
            status.fail("sleeper_players", e)
    fetcher.memo["sleeper_players"] = res
    return res


def sleeper_context(fetcher, season, week, status):
    pl = fetch_sleeper_players(fetcher, status)
    if pl is None:
        return None
    players, rej = pl
    inj = {sleeper_key(p, sid): dict(team=p["team"], position=p.get("position"), status=p["injury_status"], body_part=p["injury_body_part"])
           for sid, p in players.items() if p.get("injury_status") and p.get("position") in ("QB", "RB", "WR", "TE", "FB")}
    ctx = dict(season=season, week=week, injuries=inj, projections={}, rejected_fields=rej)
    status.ok("sleeper_players", players=len(players), injured=len(inj), rejected_fields=rej)
    try:
        proj, rej2 = parse_sleeper_projections(fetcher.get(SLEEPER_PROJ_URL.format(season=int(season), week=int(week))), players)
        ctx["projections"] = proj
        ctx["rejected_fields"] = sorted(set(rej) | set(rej2))
        status.ok("sleeper_projections", players=len(proj), week=int(week))
    except Exception as e:  # noqa: BLE001
        status.fail("sleeper_projections", e)
    return ctx


# ---- orchestration -----------------------------------------------------------------------------------------------------
def _load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def load_last_good(last_good_dir):
    """Previous publish: <dir>/free_sources_snapshot.json from a checkout of the football-metrics data branch (private repo, so no raw URL)."""
    if not last_good_dir:
        return {}
    snap = _load_json(os.path.join(last_good_dir, "free_sources_snapshot.json"))
    return snap if isinstance(snap, dict) else {}


def _valid_priors(p):
    try:
        return (isinstance(p, dict) and len(p["teams"]) == 32 and all(k in p["league"] for k in ("p11", "p12", "p21", "man", "cov3", "cov4", "rush5", "wr_avg"))
                and all(k in t for t in p["teams"].values() for k in ("p11", "man", "cov3", "wr_avg")))
    except Exception:  # noqa: BLE001
        return False


def load_wayback(path):
    """Parsed archive history from football/wayback_backfill.py. Missing or corrupt -> {}."""
    if not path:
        return {}
    snap = _load_json(path)
    return snap if isinstance(snap, dict) else {}


def collect(years, next_week, fetcher=None, last_good_dir=None, seed_path=None, status=None, wayback_path=None):
    """Fetch + validate every source. Never raises. Returns dict with DataFrames / dicts (missing keys = unavailable)."""
    f = fetcher or Fetcher()
    st = status or Status()
    data = dict(status=st)
    years = sorted(int(y) for y in years)
    y1 = years[-1]

    def grab(name, url, loader):
        try:
            res = loader(f.get(url))
            st.ok(name, url=url)
            return res
        except Exception as e:  # noqa: BLE001
            st.fail(name, e, url=url)
            return None

    for kind in ("rush", "rec"):
        data[f"ngs_{kind}"] = grab(f"nflverse_ngs_{kind}", ngs_url(kind), lambda b, k=kind: load_ngs_extra(b, k))
    for key, loader in (("adv_defensive", load_sdv_adv_defensive), ("adv_situational", load_sdv_adv_situational),
                        ("pass_rushers", load_sdv_pass_rushers), ("adv_player_usage", load_sdv_player_usage)):
        parts = [grab(f"sdv_{key}_{y}", sdv_url(key, y), loader) for y in years]
        parts = [p for p in parts if p is not None and len(p)]
        data[key] = pd.concat(parts, ignore_index=True) if parts else None
    data["depthcharts"] = grab(f"sdv_depthcharts_{y1}", sdv_url("depthcharts", y1), load_sdv_depthcharts)
    tt = grab(f"sdv_team_tendencies_{y1}", sdv_url("team_tendencies", y1), load_sdv_team_tendencies)
    data["team_tendencies_rows"] = None if tt is None else int(len(tt))  # context only: season-to-date, not walk-forwardable

    # participation priors for every season that some R21 row will ask for (season - 1)
    priors = {}
    for y in sorted(set([years[0] - 1] + years[:-1])):
        r = grab(f"nflverse_participation_{y}", participation_url(y), lambda b, yy=y: build_participation_priors(load_participation(b), yy))
        if r:
            priors[y] = r
    lg = load_last_good(last_good_dir)
    for y, pri in ((lg.get("participation_priors") or {}) if isinstance(lg.get("participation_priors"), dict) else {}).items():
        try:
            yi = int(y)
            if yi not in priors and _valid_priors(pri):
                priors[yi] = pri
                st.ok(f"nflverse_participation_{yi}", fallback="last-good snapshot")
        except (TypeError, ValueError):
            continue
    data["priors"] = priors

    # ESPN trench: seed + last good + Wayback archives + (polite, only when stale) live fetch.
    # The live page is still stamped by its own "Through Week N" text. Archives are parsed the same way.
    seed = _load_json(seed_path) if seed_path else None
    wb = load_wayback(wayback_path)
    hist = history_merge(seed, lg.get("espn_trench"), wb.get("espn_trench"))
    if wb.get("espn_trench"):
        weeks = sorted(int(w) for w in (hist.get(str(y1)) or {}))
        st.ok("wayback_espn_trench", asof_weeks=weeks, rows_if_through_12=snapshot_rows_after(weeks, 12),
              gate_160=snapshot_rows_after(weeks, 12) >= TEAM_MIN_ROWS)
    if next_week is not None and trench_should_fetch(hist, y1, next_week[1] if isinstance(next_week, tuple) else next_week):
        snap = grab("espn_trench_live", ESPN_TRENCH_URL, lambda b: parse_espn_trench(b.decode("utf-8", "ignore"), expect_season=y1))
        if snap:
            hist = history_add(hist, snap)
    else:
        st.ok("espn_trench_live", skipped="have a snapshot through the previous week")
    data["trench_history"] = hist
    if hist:
        st.ok("espn_trench_history", seasons={s: sorted(int(w) for w in ws) for s, ws in hist.items()})
    else:
        st.fail("espn_trench_history", "no seed, last-good or live snapshot")

    # Sharp Football team tables (active season only). asof_week = upcoming week - 1, so this fetch cannot describe
    # a week that has not finished, and it is never applied to 2025 or earlier. Failure keeps the participation prior.
    y_week = None if next_week is None else int(next_week[1] if isinstance(next_week, tuple) else next_week)
    # Live weekly fetch still stamps asof_week = upcoming week - 1. Archived pages are already stamped from
    # the page's updated date (wayback_backfill) and are merged first so a later live fetch can replace that week.
    pers_hist = _filter_sharp_history(history_merge(
        lg.get("sharp_personnel") if isinstance(lg.get("sharp_personnel"), dict) else {},
        wb.get("sharp_personnel") if isinstance(wb.get("sharp_personnel"), dict) else {}), "personnel")
    cov_hist = _filter_sharp_history(history_merge(
        lg.get("sharp_coverage") if isinstance(lg.get("sharp_coverage"), dict) else {},
        wb.get("sharp_coverage") if isinstance(wb.get("sharp_coverage"), dict) else {}), "coverage")
    if wb.get("sharp_personnel") or wb.get("sharp_coverage"):
        pw = sorted(int(w) for w in (pers_hist.get(str(y1)) or {}))
        cw = sorted(int(w) for w in (cov_hist.get(str(y1)) or {}))
        st.ok("wayback_sharp", personnel_asof_weeks=pw, coverage_asof_weeks=cw,
              personnel_rows_if_through_12=snapshot_rows_after(pw, 12),
              coverage_rows_if_through_12=snapshot_rows_after(cw, 12),
              personnel_gate_160=snapshot_rows_after(pw, 12) >= TEAM_MIN_ROWS,
              coverage_gate_160=snapshot_rows_after(cw, 12) >= TEAM_MIN_ROWS)

    def _take_sharp(name, url, parser, hist):
        if y_week is None:
            st.ok(name, skipped="no upcoming week")
            return hist
        if not trench_should_fetch(hist, y1, y_week):
            st.ok(name, skipped="have a snapshot through the previous week")
            return hist
        snap = grab(name, url, parser)
        if not snap:
            if hist:
                st.ok(name, fallback="last-good snapshot")
            return hist
        try:
            hist = history_add(hist, stamp_sharp_week(snap, y_week - 1))
            st.ok(name + "_saved", asof_week=y_week - 1, updated=snap.get("updated"), teams=len(snap["teams"]))
        except Exception as e:  # noqa: BLE001
            st.fail(name, e, url=url)
        return hist

    pers_hist = _take_sharp("sharp_personnel_live", SHARP_PERSONNEL_URL,
                            lambda b: parse_sharp_personnel(b.decode("utf-8", "ignore"), expect_season=y1), pers_hist)
    cov_hist = _take_sharp("sharp_coverage_live", SHARP_COVERAGE_URL,
                           lambda b: parse_sharp_coverage(b.decode("utf-8", "ignore"), expect_season=y1), cov_hist)
    if y_week is not None and not pers_hist:
        st.fail("sharp_personnel_history", "no last-good or live snapshot; 2025 participation priors remain")
    if y_week is not None and not cov_hist:
        st.fail("sharp_coverage_history", "no last-good or live snapshot; 2025 participation priors remain")
    data["sharp"] = {"personnel": pers_hist, "coverage": cov_hist}

    # Sleeper (context only)
    if next_week is not None:
        s, w = (next_week if isinstance(next_week, tuple) else (y1, next_week))
        data["sleeper"] = sleeper_context(f, s, w, st)
        old = lg.get("sleeper") or {}
        if data["sleeper"] is None and old.get("season") == s and old.get("week") == w and isinstance(old.get("injuries"), dict):
            data["sleeper"] = dict(old, stale=True)  # same week only; context, never fitted
            st.ok("sleeper_players", fallback="last-good snapshot (same week)")
    return data


def build_snapshot(data, built=None, coverage=None):
    """JSON for the data branch / NCB source_snapshots backup. Football data only (asserted)."""
    snap = dict(version=1, built=built or time.strftime("%Y-%m-%d %H:%M %Z"),
                rule="Football data only. No betting, line, odds or Kalshi data.",
                espn_trench=data.get("trench_history") or {},
                participation_priors={str(k): v for k, v in (data.get("priors") or {}).items()},
                sharp_personnel=(data.get("sharp") or {}).get("personnel") or {},
                sharp_coverage=(data.get("sharp") or {}).get("coverage") or {},
                sleeper=data.get("sleeper") or {},
                coverage=coverage or {},
                status=data["status"].as_list() if data.get("status") else [])
    _scan_keys(snap)
    return snap


def _scan_keys(obj, path="snapshot"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            # the 'rejected_fields' list intentionally NAMES dropped market keys; it is values, not keys
            if is_market_key(k) and str(k) not in ("rejected_fields",):
                raise ValueError(f"market key in output: {path}/{k}")
            _scan_keys(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for v in obj[:5000]:
            _scan_keys(v, path)


def split_snapshot(snap):
    """Named parts for the NCB backup (each small enough to chunk)."""
    return {"espn_trench": snap.get("espn_trench") or {},
            "participation_priors": snap.get("participation_priors") or {},
            "sharp_personnel": snap.get("sharp_personnel") or {},
            "sharp_coverage": snap.get("sharp_coverage") or {},
            "sleeper": snap.get("sleeper") or {}}
