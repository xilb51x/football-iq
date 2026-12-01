"""FTN charting, PFR advstats, NGS passing, and depth-chart helpers for the R21 metric layer.

Pulls the 2026 (and earlier, when present) nflverse releases that already return HTTP 200
and turns them into walk-forward, pre-kickoff team/player features.

Fail-soft: a missing, lagged, or unreadable feed returns an empty frame / neutral 0 and
never raises to the caller — other features are left untouched.
No look-ahead: feature helpers only use rows with gkey strictly before the as-of game.
Football columns only: BAN is asserted on every loaded frame (no betting/line/odds/Kalshi).
"""
from __future__ import annotations

import io
import os
import re
from datetime import datetime, timezone
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
except ImportError:  # pragma: no cover - tests and r21 always have pandas
    np = None
    pd = None

BAN = re.compile(r"spread|total_line|odds|moneyline|vegas|_line$|over_under|implied|kalshi|book", re.I)

REL = "https://github.com/nflverse/nflverse-data/releases/download"
UA = "football-iq-feed-features/1.0 (read-only; fail-soft)"

# n_blitzers of 63 (two 2026 plays) is a charting error; FTN's real blitz counts sit in 0..11.
BLITZ_LO, BLITZ_HI = 0, 11
NGS_K = 4.0
OL_POS = ("LT", "LG", "C", "RG", "RT")

FTN_COLS = [
    "nflverse_game_id", "season", "week", "nflverse_play_id",
    "n_offense_backfield", "n_defense_box",
    "is_play_action", "is_screen_pass", "is_rpo", "is_interception_worthy",
    "n_blitzers", "n_pass_rushers",
]
PFR_PASS_COLS = [
    "game_id", "season", "week", "game_type", "team", "opponent",
    "pfr_player_name", "pfr_player_id",
    "times_sacked", "times_blitzed", "times_hurried", "times_hit",
    "times_pressured", "times_pressured_pct",
    "def_times_blitzed", "def_times_hurried", "def_times_hitqb",
]
PFR_DEF_COLS = [
    "game_id", "season", "week", "game_type", "team", "opponent",
    "pfr_player_name", "pfr_player_id",
    "def_ints", "def_targets", "def_completions_allowed", "def_completion_pct",
    "def_yards_allowed", "def_yards_allowed_per_cmp", "def_yards_allowed_per_tgt",
    "def_times_blitzed", "def_pressures",
]
PFR_RUSH_COLS = [
    "game_id", "season", "week", "game_type", "team", "opponent",
    "pfr_player_name", "pfr_player_id",
]
NGS_COLS = [
    "season", "season_type", "week", "player_display_name", "team_abbr", "player_gsis_id",
    "avg_time_to_throw", "aggressiveness", "completion_percentage_above_expectation",
    "avg_completed_air_yards", "attempts",
]
DEPTH_COLS = ["dt", "team", "player_name", "gsis_id", "pos_grp", "pos_abb", "pos_slot", "pos_rank"]
PBP_JOIN_COLS = ["game_id", "play_id", "posteam", "defteam", "play_type", "season", "week", "shotgun", "no_huddle"]

NORM = {"LAR": "LA", "JAC": "JAX", "STL": "LA", "SD": "LAC", "OAK": "LV", "WSH": "WAS",
        "GNB": "GB", "KAN": "KC", "NWE": "NE", "NOR": "NO", "SFO": "SF", "TAM": "TB", "LVR": "LV"}


def assert_football(df, label="frame"):
    if df is None:
        return df
    cols = list(getattr(df, "columns", []))
    bad = [c for c in cols if BAN.search(str(c))]
    if bad:
        raise ValueError(f"betting column in {label}: {bad}")
    return df


def clip_n_blitzers(values, lo=BLITZ_LO, hi=BLITZ_HI):
    """Clip FTN n_blitzers to the real 0..11 range (outliers like 63 are charting errors)."""
    if pd is not None and hasattr(values, "clip"):
        return values.clip(lo, hi)
    return [None if v is None else max(lo, min(hi, float(v))) for v in values]


def _to_dt(value):
    if value is None or (isinstance(value, float) and pd is not None and pd.isna(value)):
        return None
    if hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime()
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    s = str(value).strip()
    if not s:
        return None
    s = s.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        try:
            dt = datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                dt = datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)



def kickoff_asof(gameday, gametime=None, fallback_utc_hour=6):
    """Pre-kickoff cutoff in UTC: actual kickoff when `gametime` is known, else a safe floor.

    nflverse `gametime` is local Eastern Time on `gameday` (e.g. '09:30', '13:00').
    Converted to UTC so an early international kickoff (~08:30 UTC) cannot see a
    later same-day depth-chart snapshot. If gametime is missing, use gameday at
    `fallback_utc_hour`:00 UTC (default 06:00, which is still before 08:30).
    """
    day = _to_dt(gameday)
    if day is None:
        return None
    day = day.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    gt = None if gametime is None or (pd is not None and pd.isna(gametime)) else str(gametime).strip()
    if gt and gt.lower() not in {"", "nan", "none", "nat"}:
        try:
            from zoneinfo import ZoneInfo
            # accept HH:MM, HH:MM:SS, or a already-offset timestamp
            if "T" in gt or " " in gt.strip()[:15] and "+" in gt:
                kick = _to_dt(gt if "T" in gt or "+" in gt or "Z" in gt else f"{day.date()} {gt}")
            else:
                parts = gt.replace(".", ":").split(":")
                hh, mm = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
                eastern = datetime(day.year, day.month, day.day, hh, mm, tzinfo=ZoneInfo("America/New_York"))
                kick = eastern.astimezone(timezone.utc)
            if kick is not None:
                return kick.astimezone(timezone.utc)
        except Exception:  # noqa: BLE001
            pass
    return day.replace(hour=int(fallback_utc_hour), minute=0, second=0, microsecond=0)


def ngs_league_mean_asof(df, asof_gkey, value_col, gkey_col="gkey"):
    """Mean of `value_col` over rows with gkey strictly before asof. 0 if none exist.

    Future weeks in `df` must not affect the result (no look-ahead, including week 1).
    """
    if df is None or len(df) == 0 or value_col not in df.columns:
        return 0.0
    d = df
    if gkey_col not in d.columns and {"season", "week"}.issubset(d.columns):
        d = d.copy()
        d = d.assign(**{gkey_col: d["season"].astype(int) * 100 + d["week"].astype(int)})
    prior = d.loc[d[gkey_col].astype(int) < int(asof_gkey), value_col].dropna()
    if len(prior) == 0:
        return 0.0
    return float(prior.mean())


def _gkey(season, week):
    return int(season) * 100 + int(week)


def _norm_team(s):
    if s is None or (pd is not None and pd.isna(s)):
        return None
    t = str(s).strip().upper()
    return NORM.get(t, t)


def _read_table(path_or_buf, columns=None):
    """Read a parquet or csv from a path, bytes, or file-like object. Empty / missing -> None."""
    if path_or_buf is None:
        return None
    if pd is None:
        return None
    try:
        if isinstance(path_or_buf, (bytes, bytearray, memoryview)):
            bio = io.BytesIO(bytes(path_or_buf))
            try:
                df = pd.read_parquet(bio, columns=columns)
            except Exception:
                bio.seek(0)
                df = pd.read_csv(bio, usecols=lambda c: columns is None or c in columns)
            return df
        p = Path(path_or_buf) if not hasattr(path_or_buf, "read") else None
        if p is not None and not p.exists():
            return None
        if p is not None and p.suffix.lower() == ".csv":
            return pd.read_csv(p, usecols=lambda c: columns is None or c in columns)
        try:
            return pd.read_parquet(path_or_buf if p is None else p, columns=columns)
        except Exception:
            return pd.read_csv(path_or_buf if p is None else p, usecols=lambda c: columns is None or c in columns)
    except Exception:  # noqa: BLE001
        return None


def _select_cols(df, wanted):
    if df is None:
        return None
    have = [c for c in wanted if c in df.columns]
    if not have:
        return df.iloc[0:0].copy() if len(df.columns) else df
    return df[have].copy()


def load_ftn(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=FTN_COLS), FTN_COLS)
    if df is None:
        return None
    assert_football(df, "ftn_charting")
    if "n_blitzers" in df.columns:
        df = df.copy()
        df["n_blitzers"] = clip_n_blitzers(df["n_blitzers"])
    return df


def load_pfr_pass(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=PFR_PASS_COLS), PFR_PASS_COLS)
    return assert_football(df, "pfr_pass") if df is not None else None


def load_pfr_def(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=PFR_DEF_COLS), PFR_DEF_COLS)
    return assert_football(df, "pfr_def") if df is not None else None


def load_ngs(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=NGS_COLS), NGS_COLS)
    if df is None:
        return None
    assert_football(df, "ngs_passing")
    if "season_type" in df.columns:
        df = df[df.season_type.eq("REG") | df.season_type.isna()].copy()
    if "week" in df.columns:
        df = df[df.week.fillna(0).astype(int) > 0].copy()
    return df


def load_depth_charts(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=DEPTH_COLS), DEPTH_COLS)
    if df is None:
        return None
    assert_football(df, "depth_charts")
    if "team" in df.columns:
        df = df.copy()
        df["team"] = df["team"].map(_norm_team)
    return df


def load_pbp_join(path_or_buf):
    df = _select_cols(_read_table(path_or_buf, columns=PBP_JOIN_COLS), PBP_JOIN_COLS)
    return assert_football(df, "pbp_join") if df is not None else None


def ftn_team_games(ftn_df, pbp_df=None):
    """Per-team, per-game FTN rates. Joins PBP for posteam/defteam when provided.

    If the PBP join is missing, returns an empty frame (fail-soft) rather than guessing sides.
    """
    if pd is None or ftn_df is None or len(ftn_df) == 0:
        return _empty_ftn()
    ftn = ftn_df.copy()
    if "n_blitzers" in ftn.columns:
        ftn["n_blitzers"] = clip_n_blitzers(ftn["n_blitzers"])
    if pbp_df is None or len(pbp_df) == 0:
        return _empty_ftn()
    pbp = pbp_df.copy()
    left_gid, left_pid = "nflverse_game_id", "nflverse_play_id"
    if left_gid not in ftn.columns or "game_id" not in pbp.columns:
        return _empty_ftn()
    j = ftn.merge(pbp, left_on=[left_gid, left_pid], right_on=["game_id", "play_id"], how="inner")
    if j.empty or "posteam" not in j.columns:
        return _empty_ftn()
    j["blitz"] = (j["n_blitzers"].fillna(0) > 0).astype(float)
    for src, dest in (("is_play_action", "pa"), ("is_rpo", "rpo"),
                      ("is_screen_pass", "screen"), ("is_interception_worthy", "intw")):
        j[dest] = j[src].fillna(False).astype(float) if src in j.columns else 0.0
    rows = []
    for side, role in (("posteam", "offense"), ("defteam", "defense")):
        if side not in j.columns:
            continue
        g = j.dropna(subset=[side]).groupby([left_gid, side], dropna=True)
        a = g.agg(
            n=("nflverse_play_id", "size") if "nflverse_play_id" in j.columns else (j.columns[0], "size"),
            ftn_blitz=("blitz", "mean"),
            ftn_blitzers=("n_blitzers", "mean"),
            ftn_box=("n_defense_box", "mean"),
            ftn_back=("n_offense_backfield", "mean"),
            ftn_pa=("pa", "mean"),
            ftn_rpo=("rpo", "mean"),
            ftn_screen=("screen", "mean"),
            ftn_intw=("intw", "mean"),
        ).reset_index().rename(columns={left_gid: "game_id", side: "team"})
        a["role"] = role
        a["team"] = a["team"].map(_norm_team)
        if "season" in j.columns:
            a = a.merge(j.groupby(left_gid).season.first().rename("season"),
                        left_on="game_id", right_index=True, how="left")
        if "week" in j.columns:
            a = a.merge(j.groupby(left_gid).week.first().rename("week"),
                        left_on="game_id", right_index=True, how="left")
        rows.append(a)
    if not rows:
        return _empty_ftn()
    out = pd.concat(rows, ignore_index=True)
    if "week" in out.columns and out["week"].notna().any():
        out["gkey"] = out["season"].fillna(0).astype(int) * 100 + out["week"].fillna(0).astype(int)
    elif out["game_id"].astype(str).str.contains("_").all():
        bits = out["game_id"].astype(str).str.split("_", n=2, expand=True)
        out["season"] = pd.to_numeric(bits[0], errors="coerce")
        out["week"] = pd.to_numeric(bits[1], errors="coerce")
        out["gkey"] = out["season"].fillna(0).astype(int) * 100 + out["week"].fillna(0).astype(int)
    return assert_football(out, "ftn_team_games")


def _empty_ftn():
    if pd is None:
        return None
    return pd.DataFrame(columns=["game_id", "team", "role", "n", "ftn_blitz", "ftn_blitzers",
                                 "ftn_box", "ftn_back", "ftn_pa", "ftn_rpo", "ftn_screen",
                                 "ftn_intw", "season", "week", "gkey"])


def pbp_scheme_rates(pbp_df):
    """Team-game shotgun / no-huddle rates from PBP (pass+run plays)."""
    if pd is None or pbp_df is None or len(pbp_df) == 0:
        return pd.DataFrame(columns=["game_id", "team", "shotgun", "no_huddle", "season", "week", "gkey"])
    d = pbp_df.copy()
    if "play_type" in d.columns:
        d = d[d.play_type.isin(["pass", "run"])]
    if "posteam" not in d.columns or "game_id" not in d.columns:
        return pd.DataFrame(columns=["game_id", "team", "shotgun", "no_huddle", "season", "week", "gkey"])
    if "shotgun" not in d.columns:
        d["shotgun"] = np.nan
    if "no_huddle" not in d.columns:
        d["no_huddle"] = np.nan
    g = d.groupby(["game_id", "posteam"], dropna=True).agg(
        shotgun=("shotgun", "mean"), no_huddle=("no_huddle", "mean"), n=("game_id", "size")
    ).reset_index().rename(columns={"posteam": "team"})
    g["team"] = g["team"].map(_norm_team)
    if "season" in d.columns:
        g = g.merge(d.groupby("game_id").season.first(), on="game_id", how="left")
    if "week" in d.columns:
        g = g.merge(d.groupby("game_id").week.first(), on="game_id", how="left")
    if "season" in g.columns and "week" in g.columns:
        g["gkey"] = g["season"].fillna(0).astype(int) * 100 + g["week"].fillna(0).astype(int)
    return assert_football(g, "pbp_scheme")


def pfr_team_games(pass_df, def_df=None):
    """Team-game PFR rates.

    * Offense (pass table, summed over passers): times_blitzed / implied dropbacks,
      times_pressured_pct, times_hurried.
    * Defense: those same rates from the opponent's passers, plus coverage-allowed
      (comp % and yards/target) from the defense table when present.
    """
    if pd is None or pass_df is None or len(pass_df) == 0:
        return pd.DataFrame()
    p = pass_df.copy()
    for c in ("times_blitzed", "times_pressured", "times_hurried", "times_hit", "times_sacked", "times_pressured_pct"):
        if c not in p.columns:
            p[c] = np.nan
    # implied dropbacks from pressured / pressured_pct (pct is already 0-1 in nflverse)
    pct = p["times_pressured_pct"].astype(float)
    press = p["times_pressured"].astype(float)
    p["dropbacks"] = np.where(pct > 0, press / pct, np.nan)
    off = p.groupby(["game_id", "team", "opponent"], dropna=True).agg(
        dropbacks=("dropbacks", "sum"),
        times_blitzed=("times_blitzed", "sum"),
        times_pressured=("times_pressured", "sum"),
        times_hurried=("times_hurried", "sum"),
        times_hit=("times_hit", "sum"),
        times_sacked=("times_sacked", "sum"),
    ).reset_index()
    off["pfr_blitz_faced"] = off["times_blitzed"] / off["dropbacks"].replace(0, np.nan)
    off["pfr_press_faced"] = off["times_pressured"] / off["dropbacks"].replace(0, np.nan)
    off["pfr_hurry_faced"] = off["times_hurried"] / off["dropbacks"].replace(0, np.nan)
    off["team"] = off["team"].map(_norm_team)
    off["opponent"] = off["opponent"].map(_norm_team)
    # Defense rates = what this team *did* to the opposing passers in the same game.
    de = off.rename(columns={
        "team": "offense", "opponent": "team",
        "pfr_blitz_faced": "pfr_blitz",
        "pfr_press_faced": "pfr_press",
        "pfr_hurry_faced": "pfr_hurry",
        "times_blitzed": "def_times_blitzed",
        "times_pressured": "def_pressures_pass",
    })[["game_id", "team", "pfr_blitz", "pfr_press", "pfr_hurry", "def_times_blitzed", "def_pressures_pass", "dropbacks"]]
    if def_df is not None and len(def_df):
        d = def_df.copy()
        for c in ("def_targets", "def_completions_allowed", "def_yards_allowed", "def_pressures", "def_times_blitzed"):
            if c not in d.columns:
                d[c] = np.nan
        cov = d.groupby(["game_id", "team"], dropna=True).agg(
            def_targets=("def_targets", "sum"),
            def_completions_allowed=("def_completions_allowed", "sum"),
            def_yards_allowed=("def_yards_allowed", "sum"),
            def_pressures=("def_pressures", "sum"),
            def_times_blitzed_d=("def_times_blitzed", "sum"),
        ).reset_index()
        cov["team"] = cov["team"].map(_norm_team)
        cov["pfr_cov_comp"] = cov["def_completions_allowed"] / cov["def_targets"].replace(0, np.nan)
        cov["pfr_cov_ypc"] = cov["def_yards_allowed"] / cov["def_targets"].replace(0, np.nan)
        de = de.merge(cov[["game_id", "team", "pfr_cov_comp", "pfr_cov_ypc", "def_pressures", "def_targets"]],
                      on=["game_id", "team"], how="left")
    bits = de["game_id"].astype(str).str.split("_", n=2, expand=True)
    de["season"] = pd.to_numeric(bits[0], errors="coerce")
    de["week"] = pd.to_numeric(bits[1], errors="coerce")
    de["gkey"] = de["season"].fillna(0).astype(int) * 100 + de["week"].fillna(0).astype(int)
    return assert_football(de, "pfr_team_games")


def ngs_features_asof(ngs_df, qb_id, asof_gkey, k=NGS_K, league_mean=None):
    """Walk-forward shrunk NGS deviations for one QB. Earlier games only. Missing -> None."""
    if not qb_id or ngs_df is None or (pd is not None and getattr(ngs_df, "empty", True)):
        return None
    df = ngs_df.copy()
    if "gkey" not in df.columns:
        df["gkey"] = df["season"].astype(int) * 100 + df["week"].astype(int)
    prior = df[df["gkey"] < int(asof_gkey)]
    if prior.empty:
        return None
    cols = {
        "avg_time_to_throw": "qb_ttt",
        "aggressiveness": "qb_agg",
        "completion_percentage_above_expectation": "qb_cpoe",
        "avg_completed_air_yards": "qb_acay",
    }
    mine = prior[prior["player_gsis_id"].astype(str) == str(qb_id)]
    out = {"qb_id": str(qb_id), "n": int(len(mine)), "asof_gkey": int(asof_gkey)}
    for src, dest in cols.items():
        if src not in prior.columns:
            out[dest] = 0.0
            continue
        lg = None if league_mean is None else league_mean.get(dest) or league_mean.get(src)
        if lg is None:
            lg = float(prior[src].mean())
        if mine.empty or mine[src].isna().all():
            out[dest] = 0.0
            continue
        vals = mine[src].dropna()
        n = int(len(vals))
        out[dest] = float((vals.sum() + k * lg) / (n + k) - lg)
    return out


def depth_asof(dc_df, team, asof_ts):
    """Latest depth-chart snapshot for `team` strictly before `asof_ts` (pre-kickoff)."""
    if dc_df is None or len(dc_df) == 0 or not team:
        return None
    cutoff = _to_dt(asof_ts)
    if cutoff is None:
        return None
    d = dc_df[dc_df["team"].map(_norm_team) == _norm_team(team)].copy()
    if d.empty:
        return None
    d["_dt"] = d["dt"].map(_to_dt)
    d = d[d["_dt"].notna() & (d["_dt"] < cutoff)]
    if d.empty:
        return None
    latest = max(d["_dt"])
    return d[d["_dt"] == latest].drop(columns=["_dt"])


def ol_starters(dc_slice):
    """Named LT/LG/C/RG/RT starters (pos_rank == 1) from a depth-chart snapshot."""
    if dc_slice is None or len(dc_slice) == 0:
        return []
    d = dc_slice[dc_slice["pos_abb"].isin(OL_POS)].copy()
    if "pos_rank" in d.columns:
        d = d[d["pos_rank"].fillna(99).astype(float) == 1]
    # one starter per slot, prefer listed rank 1
    out = []
    seen = set()
    for rec in d.sort_values(["pos_abb", "pos_rank"] if "pos_rank" in d.columns else ["pos_abb"]).itertuples():
        abb = rec.pos_abb
        if abb in seen:
            continue
        seen.add(abb)
        out.append({"pos": abb, "name": rec.player_name, "gsis_id": getattr(rec, "gsis_id", None)})
    # stable order
    order = {p: i for i, p in enumerate(OL_POS)}
    out.sort(key=lambda r: order.get(r["pos"], 9))
    return out


def pos_grp_offense(dc_slice):
    """Offense package label, e.g. '3WR 1TE', from a snapshot."""
    if dc_slice is None or len(dc_slice) == 0 or "pos_grp" not in dc_slice.columns:
        return None
    vals = [v for v in dc_slice["pos_grp"].dropna().astype(str) if re.search(r"\dWR|\dTE", v)]
    if not vals:
        return None
    # most common offensive package
    return max(set(vals), key=vals.count)


def parse_pos_grp(label):
    """'3WR 1TE' -> {'WR': 3, 'TE': 1}."""
    if not label:
        return {}
    out = {}
    for n, pos in re.findall(r"(\d+)\s*(WR|TE|RB|FB)", str(label), flags=re.I):
        key = "RB" if pos.upper() == "FB" else pos.upper()
        out[key] = out.get(key, 0) + int(n)
    return out


def ol_overlap(a, b):
    """Share of the five OL starter identities that match (0..1). Empty -> None."""
    def ids(rows):
        s = set()
        for r in rows or []:
            k = r.get("gsis_id") or r.get("name")
            if k:
                s.add(str(k))
        return s
    sa, sb = ids(a), ids(b)
    if not sa or not sb:
        return None
    return len(sa & sb) / 5.0


def ol_out_count(starters, injured_ids):
    """How many named OL starters are Out/Doubtful. Missing report -> 0 (neutral)."""
    if not starters:
        return 0.0
    inj = {str(x) for x in (injured_ids or set()) if x}
    return float(sum(1 for r in starters if r.get("gsis_id") and str(r["gsis_id"]) in inj))


def blitz_source_value(ftn_blitz=None, pfr_blitz=None, pbp_proxy=None):
    """Prefer FTN, then PFR, then the PBP DB-sacks-share proxy. None if all missing."""
    for v in (ftn_blitz, pfr_blitz, pbp_proxy):
        if v is None or (isinstance(v, float) and pd is not None and pd.isna(v)):
            continue
        return float(v)
    return None


def prior_mean(df, team, col, asof_gkey, win=10):
    """Unweighted mean of `col` for `team` over the last `win` games with gkey < asof. None if empty."""
    if df is None or len(df) == 0 or col not in df.columns:
        return None
    d = df[(df["team"].map(_norm_team) == _norm_team(team)) & (df["gkey"] < int(asof_gkey))]
    if "role" in d.columns and (d["role"] == "defense").any() and col.startswith(("ftn_blitz", "ftn_box", "pfr_")):
        # caller should already have filtered role; don't guess here
        pass
    d = d.sort_values("gkey")
    vals = d[col].dropna().tail(win)
    if vals.empty:
        return None
    return float(vals.mean())


def feed_urls(season, kind):
    """nflverse release URL for a feed kind + season. kind in ftn, pfr_pass, pfr_def, pfr_rush, depth, ngs."""
    if kind == "ngs":
        return f"{REL}/nextgen_stats/ngs_passing.parquet"
    if kind == "ftn":
        return f"{REL}/ftn_charting/ftn_charting_{int(season)}.parquet"
    if kind == "pfr_pass":
        return f"{REL}/pfr_advstats/advstats_week_pass_{int(season)}.parquet"
    if kind == "pfr_def":
        return f"{REL}/pfr_advstats/advstats_week_def_{int(season)}.parquet"
    if kind == "pfr_rush":
        return f"{REL}/pfr_advstats/advstats_week_rush_{int(season)}.parquet"
    if kind == "depth":
        return f"{REL}/depth_charts/depth_charts_{int(season)}.parquet"
    raise ValueError(kind)


def depth_starters_by_game(dc_df, games, asof_col="asof"):
    """Map (game_id, team) -> starter list using the latest snapshot strictly before each game's asof.

    `games` is a DataFrame with columns game_id, team, and asof (datetime or ISO string).
    """
    out = {}
    if pd is None or dc_df is None or games is None or len(dc_df) == 0 or len(games) == 0:
        return out
    d = dc_df.copy()
    d["_dt"] = d["dt"].map(_to_dt)
    d = d[d["_dt"].notna()]
    if d.empty:
        return out
    g = games.copy()
    g["asof_dt"] = g[asof_col].map(_to_dt)
    g["team"] = g["team"].map(_norm_team)
    for team, tg in g.dropna(subset=["asof_dt"]).groupby("team", sort=False):
        td = d[d["team"] == team]
        if td.empty:
            continue
        snaps = sorted(td["_dt"].unique())
        for rec in tg.itertuples(index=False):
            cutoff = rec.asof_dt
            prev = [s for s in snaps if s < cutoff]
            if not prev:
                continue
            sl = td[td["_dt"] == prev[-1]]
            out[(rec.game_id, team)] = ol_starters(sl)
            out[(rec.game_id, team, "pos_grp")] = pos_grp_offense(sl)
            out[(rec.game_id, team, "dt")] = prev[-1]
    return out


def ol_cont_from_maps(starters_by_game, team, game_ids_in_order, this_game_id):
    """Overlap of the two previous games' named OL starters. None if fewer than two prior charts."""
    prev = []
    for gid in game_ids_in_order:
        if gid == this_game_id:
            break
        rows = starters_by_game.get((gid, team))
        if rows:
            prev.append(rows)
    if len(prev) < 2:
        return None
    return ol_overlap(prev[-1], prev[-2])
