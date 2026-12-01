"""2026 (and later) coaching-staff table: OC/DC identity and play-caller tenure (IQ F2).

The structured table is football/data/coaches_2026.csv, seeded from Wikipedia's current
head-coach / OC / DC lists plus reported play-caller roles. A missing team or season
falls back to head-coach tenure from games.csv (the previous F2 proxy).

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
COLS = ["team", "season", "hc", "hc_since", "oc", "oc_since", "dc", "dc_since",
        "off_play_caller", "off_play_caller_role", "off_pc_since",
        "def_play_caller", "def_play_caller_role", "def_pc_since", "notes", "sources"]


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


def load_table(path=None):
    """Map (team, season) -> staff dict. Empty dict if the file is missing (fail-soft)."""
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
            for k in ("hc_since", "oc_since", "dc_since", "off_pc_since", "def_pc_since"):
                if rec.get(k):
                    try:
                        rec[k] = int(rec[k])
                    except ValueError:
                        rec[k] = None
            out[(team, int(season))] = rec
    return out


def staff_for(table, team, season):
    team = _norm_team(team)
    if not team or not table:
        return None
    if (team, int(season)) in table:
        return table[(team, int(season))]
    # nearest earlier season for the same team
    prior = [s for (t, s) in table if t == team and s <= int(season)]
    return table[(team, max(prior))] if prior else None


def play_caller_tenure(table, team, season, side, hc_tenure_fallback=None):
    """side: 'off' (this team's offensive play-caller) or 'def' (this team's defensive play-caller).

    Returns dict(name, role, tenure, source) . tenure falls back to hc_tenure_fallback when the
    team/season is not in the table.
    """
    rec = staff_for(table, team, season)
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


def feature_pair(table, team, opp, season, hc_ten=None, opp_hc_ten=None):
    """R21 feature values: offensive PC tenure for `team`, defensive PC tenure for `opp`."""
    import math
    off = play_caller_tenure(table, team, season, "off", hc_tenure_fallback=hc_ten)
    opp_def = play_caller_tenure(table, opp, season, "def", hc_tenure_fallback=opp_hc_ten)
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
