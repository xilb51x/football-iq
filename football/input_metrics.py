"""Cheap, deterministic fillers for game-file fields that used to say NOT FOUND.

All of these use already-pulled football sources (nflverse pbp, snap counts, ESPN
summaries with betting keys stripped). They are display / audit lines unless a
caller applies an existing rulebook adjustment. No betting or line data.
"""
import json, os, datetime as dt
from zoneinfo import ZoneInfo
import pandas as pd

ET = ZoneInfo('America/New_York')
OL_POS = {'T', 'G', 'C', 'OT', 'OG', 'LT', 'LG', 'RG', 'RT', 'C/G', 'G/C', 'G/T', 'T/G'}
ST_PLAY = {'kickoff', 'punt', 'extra_point', 'field_goal', 'kickoff_return', 'punt_return'}


def sec_per_play(pbp, team):
    """Mean snap-to-snap interval (seconds) on offense, from time_of_day.

    Keeps 8-80s gaps inside a drive (play-clock range plus a short huddle). Returns
    None when the sample is too thin.
    """
    if pbp is None or 'time_of_day' not in pbp.columns:
        return None
    df = pbp[pbp.posteam == team].copy()
    if 'play_type' in df.columns:
        df = df[df.play_type.isin(['pass', 'run'])]
    if 'time_of_day' not in df.columns or not len(df):
        return None
    df['_t'] = pd.to_datetime(df['time_of_day'], utc=True, errors='coerce')
    df = df.dropna(subset=['_t']).sort_values(['game_id', 'play_id'] if 'play_id' in df.columns else ['game_id', '_t'])
    df['_dt'] = df.groupby('game_id')['_t'].diff().dt.total_seconds()
    d = df['_dt']
    d = d[(d >= 8) & (d <= 80)]
    if len(d) < 30:
        return None
    return float(d.mean())


def ol_continuity(snaps, team, starters):
    """How many of the current depth-chart OL starters have been in the recent starting group.

    A 'start' is a top-5 offense-snap OL game for that team. Returns a short clause or None.
    """
    if snaps is None or not len(snaps) or not starters:
        return None
    names = [n for n in starters if n and n != 'NOT FOUND']
    if not names:
        return None
    df = snaps.copy()
    if 'team' in df.columns:
        df = df[df.team == team]
    if 'position' in df.columns:
        df = df[df.position.isin(OL_POS)]
    if not len(df) or 'offense_snaps' not in df.columns:
        return None
    # last up to 4 regular-season games
    if 'week' in df.columns:
        weeks = sorted(df.week.unique())[-4:]
        df = df[df.week.isin(weeks)]
    started = set()
    games = 0
    gid_col = 'game_id' if 'game_id' in df.columns else None
    groups = df.groupby(gid_col) if gid_col else [(None, df)]
    for _, g in groups:
        g = g.sort_values('offense_snaps', ascending=False)
        top = set(g.head(5)['player'].astype(str)) if 'player' in g.columns else set()
        started |= {n for n in names if n in top}
        games += 1
    if games == 0:
        return None
    return f"{len(started)}/{len(names)} current OL starters in the top-5 snap group over the last {games} games [nflverse snap counts]"


def st_penalties(pbp, team):
    """Special-teams penalties for and against, from nflverse pbp. Returns a clause or None."""
    if pbp is None or 'penalty' not in pbp.columns:
        return None
    df = pbp[pbp.penalty == 1].copy()
    if 'play_type' in df.columns:
        st = df[df.play_type.isin(ST_PLAY)]
    else:
        st = df
    if not len(st):
        # some ST penalties are tagged on no_play; also count penalty_type keywords
        if 'penalty_type' in df.columns:
            keys = ('kick','punt','fair catch','kickoff','extra point','field goal')
            mask = df.penalty_type.fillna('').str.lower().apply(lambda s: any(k in s for k in keys))
            st = df[mask]
    if 'penalty_team' not in st.columns:
        return None
    for_ = int((st.penalty_team == team).sum())
    against = int((st.penalty_team.notna() & (st.penalty_team != team) & ((st.posteam == team) | (st.defteam == team) if 'defteam' in st.columns else False)).sum())
    # simpler against: penalties on this team's ST plays where penalty_team is the other team, plus this team penalized
    # Report this team's own ST penalties (penalty_team == team) and count.
    return f"ST penalties {for_} (this team flagged) [nflverse pbp]"


def espn_officials(summary):
    """Referee + crew from a market-stripped ESPN game summary. Single source."""
    if not summary:
        return None
    off = (summary.get('gameInfo') or {}).get('officials') or []
    if not off:
        return None
    parts = []
    ref = None
    for o in off:
        if not isinstance(o, dict):
            continue
        name = o.get('displayName') or o.get('fullName')
        pos = ((o.get('position') or {}).get('displayName') or (o.get('position') or {}).get('name') or '').strip()
        if not name:
            continue
        if pos.lower() == 'referee':
            ref = name
        parts.append(f"{pos} {name}" if pos else name)
    if not parts:
        return None
    head = f"Referee {ref}" if ref else parts[0]
    rest = [p for p in parts if not (ref and p == f"Referee {ref}")]
    crew = head + ('; ' + '; '.join(rest) if rest else '')
    return crew


def format_officials_line(crew, pulled=None, tendencies=None):
    if not crew:
        return ("Referee crew: NOT FOUND (assignment not on the ESPN game summary; "
                "Football Zebras / officials.csv also tried when available) -> no adjustment (fail-closed)")
    src = "ESPN game summary, single source [UNVERIFIED]"
    if pulled:
        src += f", pulled {pulled}"
    if tendencies and tendencies.get("applied"):
        return (f"Referee crew: {crew} [{src}] -> R21 tendencies applied "
                f"(ref_pen {float(tendencies['ref_pen']):+.3f}, ref_plays {float(tendencies['ref_plays']):+.3f}, "
                f"n={tendencies.get('n')})")
    return (f"Referee crew: {crew} [{src}] -> crew tendencies are wired in the R21 metric layer "
            "(applied on player cards when the layer ran; fail-closed to 0 if the crew cannot be matched)")
