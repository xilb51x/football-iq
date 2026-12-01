"""2026 (and later) coaching-staff table: OC/DC identity and play-caller tenure (IQ F2).

The structured table is football/data/coaches_2026.csv, seeded from Wikipedia's current
head-coach / OC / DC lists plus reported play-caller roles. Rows are week-ranged
(`week_from` / `week_to`, inclusive) so a mid-season hire (e.g. CAR interim DC Todd
Wash, named 2026-10-30 after Week 8) is only in force from the listed week onward.
A missing team or season falls back to head-coach tenure from games.csv (the previous
F2 proxy).

Tenure for season S is (S - first_season + 1), matching r21's HC count (current season
counts as 1). Features used in R21:

  hc_ten     = log1p(offensive play-caller tenure)  — fallback: this team's HC tenure
  opp_hc_ten = log1p(opponent defensive play-caller tenure) — fallback: opponent HC tenure

Football only: no betting columns. Fail-soft if the CSV is missing.
"""
from __future__ import annotations

import csv
import os
import re
from pathlib import Path

BAN = re.compile(r"spread|total_line|odds|moneyline|vegas|_line$|over_under|implied|kalshi|book", re.I)

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "coaches_2026.csv")
COLS = ["team", "season", "week_from", "week_to",
        "hc", "hc_since", "oc", "oc_since", "dc", "dc_since",
        "off_play_caller", "off_play_caller_role", "off_pc_since",
        "def_play_caller", "def_play_caller_role", "def_pc_since", "notes", "sources"]

# Inclusive week span defaults: 1 through the Super Bowl week so a blank week_to never
# leaks a later hire backward, and a missing week_from starts at the opening week.
WEEK_FROM_DEFAULT = 1
WEEK_TO_DEFAULT = 22


def _norm_team(s):
    if not s:
        return None
    t = str(s).strip().upper()
    return {"LAR": "LA", "JAC": "JAX", "WSH": "WAS", "GNB": "GB", "KAN": "KC",
            "NWE": "NE", "NOR": "NO", "SFO": "SF", "TAM": "TB", "LVR": "LV"}.get(t, t)


def tenure(since, season):
    """Seasons with this team through `season` (current season counts as 1). None if unknown."""
    if since in (None, "", 0):
        return None
    try:
        n = int(season) - int(since) + 1
    except (TypeError, ValueError):
        return None
    return n if n >= 1 else None


def _int_or(value, default):
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _covers(rec, week):
    wf = _int_or(rec.get("week_from"), WEEK_FROM_DEFAULT)
    wt = _int_or(rec.get("week_to"), WEEK_TO_DEFAULT)
    return wf <= int(week) <= wt


def _latest_span(recs):
    return max(recs, key=lambda r: (_int_or(r.get("week_from"), WEEK_FROM_DEFAULT),
                                    _int_or(r.get("week_to"), WEEK_TO_DEFAULT)))


def load_table(path=None):
    """Map (team, season) -> list of week-ranged staff dicts. Empty dict if missing (fail-soft)."""
    path = path or os.environ.get("COACHES_TABLE") or DEFAULT_PATH
    out = {}
    if not path or not os.path.exists(path):
        return out
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        if any(BAN.search(c or "") for c in (r.fieldnames or [])):
            raise ValueError("betting column in coaches table")
        for row in r:
            team, season = _norm_team(row.get("team")), row.get("season")
            if not team or not season:
                continue
            rec = {k: (row.get(k) or "").strip() for k in COLS if k in (r.fieldnames or [])}
            rec["team"] = team
            rec["season"] = int(season)
            for k in ("week_from", "week_to", "hc_since", "oc_since", "dc_since", "off_pc_since", "def_pc_since"):
                if rec.get(k) not in (None, ""):
                    try:
                        rec[k] = int(rec[k])
                    except ValueError:
                        rec[k] = None
            rec.setdefault("week_from", WEEK_FROM_DEFAULT)
            rec.setdefault("week_to", WEEK_TO_DEFAULT)
            if rec.get("week_from") in (None, ""):
                rec["week_from"] = WEEK_FROM_DEFAULT
            if rec.get("week_to") in (None, ""):
                rec["week_to"] = WEEK_TO_DEFAULT
            out.setdefault((team, int(season)), []).append(rec)
    return out


def _spans(table, team, season):
    if not table:
        return []
    v = table.get((_norm_team(team), int(season)))
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def staff_for(table, team, season, week=None, gkey=None):
    """Staff in force for `team` as of (`season`, `week`) or `gkey` (= season*100+week).

    If `week` and `gkey` are both omitted, the latest (highest week_from) span for that
    season is returned — i.e. end-of-season / current staff, not a mid-season predecessor.
    Mid-season hires never leak backward into earlier weeks.
    """
    team = _norm_team(team)
    if not team or not table:
        return None
    if gkey is not None and (season is None or week is None):
        gkey = int(gkey)
        season = gkey // 100
        week = gkey % 100
    recs = _spans(table, team, season) if season is not None else []
    if not recs:
        # nearest earlier season for the same team (latest span of that season)
        prior = [s for (t, s) in table if t == team and s <= int(season or 0)]
        if not prior:
            return None
        recs = _spans(table, team, max(prior))
        if not recs:
            return None
    if week is None:
        return _latest_span(recs)
    for rec in recs:
        if _covers(rec, week):
            return rec
    return None


def play_caller_tenure(table, team, season, side, hc_tenure_fallback=None, week=None, gkey=None):
    """side: 'off' (this team's offensive play-caller) or 'def' (this team's defensive play-caller).

    Returns dict(name, role, tenure, source) . tenure falls back to hc_tenure_fallback when the
    team/season is not in the table. `week` / `gkey` select the staff in force that week.
    """
    rec = staff_for(table, team, season, week=week, gkey=gkey)
    if not rec:
        if hc_tenure_fallback is None:
            return None
        return dict(name=None, role="HC", tenure=int(hc_tenure_fallback), source="hc_fallback")
    if side == "off":
        name, since, role = rec.get("off_play_caller"), rec.get("off_pc_since"), rec.get("off_play_caller_role") or "OC"
    else:
        name, since, role = rec.get("def_play_caller"), rec.get("def_pc_since"), rec.get("def_play_caller_role") or "DC"
    n = tenure(since, season)
    if n is None:
        if hc_tenure_fallback is None:
            return None
        return dict(name=name, role="HC", tenure=int(hc_tenure_fallback), source="hc_fallback")
    return dict(name=name, role=role, tenure=int(n), source="coaches_table")


def feature_pair(table, team, opp, season, hc_ten=None, opp_hc_ten=None, week=None, gkey=None):
    """R21 feature values: offensive PC tenure for `team`, defensive PC tenure for `opp`.

    Both sides use the staff in force as of (`season`, `week`) / `gkey`.
    """
    import math
    off = play_caller_tenure(table, team, season, "off", hc_tenure_fallback=hc_ten, week=week, gkey=gkey)
    opp_def = play_caller_tenure(table, opp, season, "def", hc_tenure_fallback=opp_hc_ten, week=week, gkey=gkey)
    def log1p(n):
        return math.log1p(n) if n is not None else None
    return {
        "hc_ten": log1p(off["tenure"] if off else hc_ten),
        "opp_hc_ten": log1p(opp_def["tenure"] if opp_def else opp_hc_ten),
        "off_play_caller": None if not off else off["name"],
        "off_pc_ten_raw": None if not off else off["tenure"],
        "def_play_caller_opp": None if not opp_def else opp_def["name"],
        "opp_dc_ten_raw": None if not opp_def else opp_def["tenure"],
        "off_source": None if not off else off["source"],
        "opp_source": None if not opp_def else opp_def["source"],
    }
