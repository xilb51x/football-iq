#!/usr/bin/env python3
"""feed_check v1.0 (Dec 18 2026, P2 item 7): are this season's free football feeds published, and how current are they?

For each nflverse feed the metric layer reads (NGS passing / rushing / receiving, FTN charting, PFR advstats pass / rush /
def, depth charts, snap counts, play-by-play, injuries, play-by-play participation) it downloads the file the code uses,
reads the season and week columns, and reports:
  available   the file is there and has rows for the season up to the last completed week (or one week behind)
  stale       the file is there but its newest week is 2+ weeks behind the last completed week
  missing     HTTP 404 / no rows for the season
It also maps each registered metric (football/metric_layer.py METRICS) to the feeds it needs, so a metric whose feed is
missing is labeled "unavailable" instead of looking applied.

Football data only: the files are read for season / week columns and row counts; nothing else is kept. Never prints secrets.
Usage: python3 tools/feed_check.py --season 2026 [--week 15] [--json FEEDS.json] [--no-parse]
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import urllib.request

VERSION = "1.1"   # 1.1 (Dec 18 2026): --week is optional; without it the newest play-by-play week sets the reference
REL = "https://github.com/nflverse/nflverse-data/releases/download"

# feed key -> (url pattern, how to read the season, needs the season filter)
FEEDS = {
    "ngs_passing": ("nextgen_stats/ngs_passing.parquet", True),
    "ngs_rushing": ("nextgen_stats/ngs_rushing.parquet", True),
    "ngs_receiving": ("nextgen_stats/ngs_receiving.parquet", True),
    "ftn_charting": ("ftn_charting/ftn_charting_{y}.parquet", False),
    "pfr_pass": ("pfr_advstats/advstats_week_pass_{y}.parquet", False),
    "pfr_rush": ("pfr_advstats/advstats_week_rush_{y}.parquet", False),
    "pfr_def": ("pfr_advstats/advstats_week_def_{y}.parquet", False),
    "depth_charts": ("depth_charts/depth_charts_{y}.parquet", False),
    "snap_counts": ("snap_counts/snap_counts_{y}.parquet", False),
    "pbp": ("pbp/play_by_play_{y}.parquet", False),
    "injuries": ("injuries/injuries_{y}.parquet", False),
    "participation": ("pbp_participation/pbp_participation_{y}.parquet", False),
}

# metric id -> feeds it reads for the current season (pbp-only metrics need "pbp"). participation is documented as
# published only after the season, so participation_priors lists it as "expected_missing" and is labeled "prior only".
METRIC_FEEDS = {
    "depth_chart_ol_out": ["depth_charts", "injuries"], "ol_continuity": ["depth_charts", "snap_counts"],
    "personnel": ["snap_counts", "ftn_charting", "depth_charts"],
    "ngs_pressure_coverage": ["pfr_pass", "pfr_def", "ngs_passing"],
    "ftn_charting": ["ftn_charting"], "blitz_38": ["ftn_charting", "pfr_def"],
    "ngs_rush_rec": ["ngs_rushing", "ngs_receiving"],
    "participation_priors": ["ftn_charting"],
}
EXPECTED_MISSING = {"participation_priors": ["participation"]}
PBP_ONLY = ["line_health", "career_weather_split", "explosive", "game_state_split", "unit_matchup", "redzone_share",
            "referee_crew", "seconds_per_play", "st_penalties", "proe", "opp_defense", "h2h", "stadium_kicker",
            "qb_chemistry", "rush_epa_39"]
for _m in PBP_ONLY:
    METRIC_FEEDS.setdefault(_m, ["pbp"])


def fetch(url, tries=3):
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "football-iq-feed-check"})
            return urllib.request.urlopen(req, timeout=120).read(), 200
        except Exception as e:  # noqa: BLE001
            err = e
            code = getattr(e, "code", None)
            if code == 404:
                return None, 404
            time.sleep(3 * (i + 1))
    return None, f"error: {str(err)[:80]}"


def newest_week(blob, season, all_seasons):
    import pandas as pd
    df = pd.read_parquet(io.BytesIO(blob))
    if "season" in df.columns and all_seasons:
        df = df[df["season"] == season]
    if "season_type" in df.columns:
        df = df[df["season_type"].astype(str).str.upper().isin(["REG", "POST"])]
    if "game_type" in df.columns:
        df = df[df["game_type"].astype(str).str.upper().isin(["REG"])]
    wk = None
    if "week" in df.columns and len(df):
        w = pd.to_numeric(df["week"], errors="coerce")
        w = w[w > 0]
        wk = int(w.max()) if len(w) else None
    elif "dt" in df.columns and len(df):
        wk = str(pd.to_datetime(df["dt"], errors="coerce", utc=True).max())[:10]
    return int(len(df)), wk


def classify(rows, wk, last_done):
    if not rows:
        return "missing"
    if isinstance(wk, int) and last_done and wk < last_done - 1:
        return "stale"
    return "available"


def metric_status(feeds):
    out = {}
    for mid, need in METRIC_FEEDS.items():
        st = [feeds.get(k, {}).get("status") for k in need]
        bad = [k for k, s in zip(need, st) if s == "missing"]
        old = [k for k, s in zip(need, st) if s == "stale"]
        if bad:
            out[mid] = {"status": "unavailable", "missing": bad}
        elif old:
            out[mid] = {"status": "stale", "stale": old}
        elif mid in EXPECTED_MISSING:
            out[mid] = {"status": "prior only", "note": "this season's play-by-play participation is published after the season"}
        else:
            out[mid] = {"status": "available"}
    return out


def check(season, week=None, parse=True):
    """Download and read every feed; returns {tool, season, week, last_completed_week, checked_at, feeds, metrics}.
    week None: the newest week in this season's play-by-play is the last completed week (a stale week.json can not mislabel feeds)."""
    last_done = int(week) - 1 if week else None
    feeds = {}
    for k, (pat, all_seasons) in FEEDS.items():
        url = f"{REL}/{pat.format(y=int(season))}"
        blob, code = fetch(url)
        rec = {"url": url, "http": code, "bytes": len(blob) if blob else 0}
        if blob is None:
            rec["status"] = "missing" if code == 404 else "error"
        elif not parse:
            rec["status"] = "available"
        else:
            try:
                rows, wk = newest_week(blob, int(season), all_seasons)
                rec.update(rows=rows, newest_week=wk, status=classify(rows, wk, last_done))
            except Exception as e:  # noqa: BLE001
                rec.update(status="unreadable", error=str(e)[:80])
        feeds[k] = rec
    if last_done is None:
        ref = feeds.get("pbp", {}).get("newest_week")
        if not isinstance(ref, int):
            ref = max([r["newest_week"] for r in feeds.values() if isinstance(r.get("newest_week"), int)] or [0]) or None
        last_done = ref
        week = (ref + 1) if ref else 0
        for r in feeds.values():
            if r.get("status") in ("available", "stale") and "rows" in r:
                r["status"] = classify(r["rows"], r.get("newest_week"), last_done)
    return {"tool": f"feed_check v{VERSION}", "season": int(season), "week": int(week or 0), "last_completed_week": last_done,
            "checked_at": time.strftime("%Y-%m-%d %H:%M %Z"), "feeds": feeds, "metrics": metric_status(feeds)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--week", type=int, default=None,
                    help="the upcoming week (last completed = week - 1); default: the newest week in this season's play-by-play")
    ap.add_argument("--json")
    ap.add_argument("--no-parse", action="store_true", help="HTTP status only (no pandas)")
    a = ap.parse_args(argv)
    out = check(a.season, a.week, parse=not a.no_parse)
    feeds, ms, last_done = out["feeds"], out["metrics"], out["last_completed_week"]
    print(f"FEED CHECK v{VERSION}: {a.season} season, last completed week {last_done}")
    for k, r in feeds.items():
        print(f"  {k:14s} {r['status']:10s} http={r['http']} rows={r.get('rows', '-')} newest_week={r.get('newest_week', '-')}")
    bad = {m: v for m, v in ms.items() if v["status"] not in ("available",)}
    print(f"METRICS: {sum(v['status'] == 'available' for v in ms.values())} of {len(ms)} have this season's feed; "
          + ("; ".join(f"{m} {v['status']}" for m, v in sorted(bad.items())) or "none missing"))
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(out, open(a.json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
