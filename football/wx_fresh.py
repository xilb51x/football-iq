"""Weather freshness gate (Nov 23 2026).

Every pre- and post-inactives rebuild must pull a fresh game-time forecast (wx.py) before
gate.py / gen.py. This module fails closed, same pattern as injury_fresh.py:

  - Outdoor and retractable-roof games in the current build (order.json) need a successful
    hourly row in wx.json (weather.gov, or Open-Meteo for an overridden venue abroad).
  - Fixed domes / closed roofs are exempt (indoor; wind is not a factor).
  - A failed or missing pull is always a gate failure.
  - "kickoff hour not yet in the forecast window" is a gate failure once we are inside
    6 hours of kickoff; earlier than that it is reported but does not fail the build
    (NWS hourly does not always extend a full week).
  - A pull taken more than 6 hours before kickoff is stale, and is a gate failure once
    we are inside that 6-hour window (so a Wednesday pull cannot be reused at T-90).

Used by gate.py. CLI: python wx_fresh.py  (exit 1 on failure).
Football metrics only: no betting or line data.
"""
import json, os, sys, datetime as dt
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
STALE_H = 6
INDOOR = {'dome', 'closed'}


def _parse_pulled(s, now=None):
    """Parse wx.py timestamps like '2026-11-23 18:35 ET' or an ISO string."""
    now = now or dt.datetime.now(ET)
    if now.tzinfo is None:
        now = now.replace(tzinfo=ET)
    if s is None:
        return None
    if isinstance(s, dt.datetime):
        t = s
        return t if t.tzinfo else t.replace(tzinfo=ET)
    s = str(s).strip().replace(' ET', '')
    for fmt in ('%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M', '%b %d %H:%M'):
        try:
            if fmt == '%b %d %H:%M':
                t = dt.datetime.strptime(f'{now.year} {s}', '%Y %b %d %H:%M').replace(tzinfo=ET)
                # On Jan 1, "Dec 31 23:50" with the current year is in the future — that's last December.
                if t - now > dt.timedelta(days=1):
                    t = t.replace(year=now.year - 1)
                return t
            t = dt.datetime.strptime(s, fmt)
            return t.replace(tzinfo=ET)
        except ValueError:
            continue
    try:
        t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=ET)
    except ValueError:
        return None


def pull_time(wx, key, fallback_mtime=None):
    """Per-game pull time from _pulled_games, else file-level _pulled, else mtime."""
    pg = wx.get('_pulled_games') or {}
    t = _parse_pulled(pg.get(key))
    if t:
        return t
    t = _parse_pulled(wx.get('_pulled'))
    if t:
        return t
    if fallback_mtime is not None:
        t = fallback_mtime
        return t if getattr(t, 'tzinfo', None) else t.replace(tzinfo=ET)
    return None


def is_indoor(venue):
    roof = str((venue or {}).get('roof') or '').lower()
    return roof in INDOOR


def needs_forecast(venue):
    """Outdoor / retractable / unknown roof, including overridden foreign venues.

    Neutral-site games with no venue override are skipped by wx.py (weather.gov is
    US-only and the schedule coordinates may be wrong). Exempt them here too, otherwise
    the gate always fails. An override entry (e.g. wx_source open-meteo) still requires a pull.
    """
    if not venue:
        return True
    if is_indoor(venue):
        return False
    if venue.get('neutral') and not venue.get('override'):
        return False
    return True


def _row_ok(val):
    if not isinstance(val, list) or not val:
        return False
    for row in val:
        if isinstance(row, (list, tuple)) and row and row[0] == 'gusts_mph_that_day':
            continue
        if isinstance(row, (list, tuple)) and len(row) >= 5:
            return True
    return False


def plain_weather_line(rows, windy=False, indoor=False, stadium=None, source='weather.gov', reasons=None):
    """One plain 'Weather:' line for THRESHOLDS.md / MESSAGE.md."""
    if indoor:
        where = f"{stadium}: " if stadium else ''
        return f"Weather: {where}indoor (dome/closed roof); no adjustment, conditions neutral"
    if not _row_ok(rows):
        return "Weather: forecast NOT FOUND; no adjustment applied"
    hours = [r for r in rows if isinstance(r, (list, tuple)) and r and r[0] != 'gusts_mph_that_day']
    w0 = hours[0]
    temp0 = w0[1]
    temp_end = hours[-1][1] if len(hours) > 1 else temp0
    if isinstance(temp0, (int, float)) and isinstance(temp_end, (int, float)) and temp_end != temp0:
        temps = f"{temp0}F at kickoff falling to {temp_end}F" if temp_end < temp0 else f"{temp0}F at kickoff rising to {temp_end}F"
    else:
        temps = f"{temp0}F at kickoff"
    wind = f"wind {w0[2]} {w0[3]}".strip()
    pops = [r[4] for r in hours if len(r) > 4 and isinstance(r[4], (int, float))]
    if len(pops) >= 2 and min(pops) != max(pops):
        pop = f"PoP {min(pops)}-{max(pops)}%"
    else:
        pop = f"PoP {w0[4]}%"
    fc = w0[5] if len(w0) > 5 else ''
    mid = ', '.join(x for x in (temps, wind, pop, fc) if x)
    if windy:
        effect = "WIND FLAG (8.1)" + (f" ({'; '.join(reasons)})" if reasons else "") + ": passing/FG lowered unless career splits hold; team scores -1 each (total -2)"
    else:
        effect = "no adjustment, conditions neutral"
    return f"Weather: {mid}; {effect}"


def _venues_from_disk(events):
    import pandas as pd
    from venue_lib import venue
    W = json.load(open('week.json'))
    s = pd.read_csv('sched.csv')
    s = s[(s.season == W['season']) & (s.week == W['week'])]
    out = {}
    for e in events:
        r = s[(s.away_team == e['a']) & (s.home_team == e['h'])]
        if not len(r):
            out[(e['a'], e['h'])] = None
        else:
            out[(e['a'], e['h'])] = venue(r.iloc[0])
    return out


def check(now=None, wx=None, events=None, venues=None, wx_mtime=None):
    """Return (ok, fails, info). Paths are relative to cwd (the football/ tree)."""
    now = now or dt.datetime.now(ET)
    if now.tzinfo is None:
        now = now.replace(tzinfo=ET)
    fails, info = [], []
    if wx is None:
        if not os.path.exists('wx.json'):
            return False, ['wx.json missing - run wx.py'], info
        wx = json.load(open('wx.json'))
        wx_mtime = dt.datetime.fromtimestamp(os.path.getmtime('wx.json'), ET)
    if events is None:
        if not os.path.exists('order.json'):
            return False, ['order.json missing'], info
        events = [e for e in json.load(open('order.json'))['events'] if not e.get('final')]
    if venues is None:
        try:
            venues = _venues_from_disk(events)
        except Exception as exc:
            return False, [f'could not resolve venues for weather gate: {exc}'], info

    n_need = n_ok = 0
    for e in events:
        key = f"{e['a']}_{e['h']}"
        V = venues.get((e['a'], e['h'])) if isinstance(venues, dict) else None
        # venues may also be keyed by the weather key
        if V is None and isinstance(venues, dict):
            V = venues.get(key)
        if not needs_forecast(V):
            why = 'indoor' if is_indoor(V) else ('neutral site, no venue override' if (V or {}).get('neutral') else 'exempt')
            info.append(f"{key}: {why} ({(V or {}).get('roof') or 'roof n/a'}); forecast not required")
            continue
        n_need += 1
        try:
            ko = dt.datetime.fromisoformat(str(e['date']).replace('Z', '+00:00')).astimezone(ET)
        except Exception:
            fails.append(f"{key}: kickoff date unreadable")
            continue
        val = wx.get(key)
        pulled = pull_time(wx, key, wx_mtime)
        inside = now >= (ko - dt.timedelta(hours=STALE_H))
        if val is None:
            fails.append(f"{key}: weather.gov hourly NOT FOUND (run wx.py)")
            continue
        if not _row_ok(val):
            msg = val if isinstance(val, str) else f'unusable wx.json entry ({type(val).__name__})'
            if (not inside) and isinstance(val, str) and 'not yet in' in val.lower():
                info.append(f"{key}: forecast window not open yet ({msg}); allowed until T-{STALE_H}h")
                continue
            fails.append(f"{key}: weather pull failed: {msg}")
            continue
        if pulled is None:
            fails.append(f"{key}: weather pull has no timestamp - run wx.py")
            continue
        if inside and pulled < (ko - dt.timedelta(hours=STALE_H)):
            fails.append(
                f"{key}: weather pull at {pulled.astimezone(ET):%b %d %H:%M} ET is stale "
                f"(> {STALE_H}h before kickoff {ko.astimezone(ET):%a %I:%M %p} ET) - run wx.py"
            )
            continue
        n_ok += 1
        info.append(f"{key}: hourly ok, pulled {pulled.astimezone(ET):%b %d %H:%M} ET, kickoff {ko.astimezone(ET):%a %I:%M %p} ET")
    info.append(f"weather freshness: {n_ok}/{n_need} outdoor/retractable games have a fresh hourly forecast")
    return not fails, fails, info


if __name__ == '__main__':
    ok, f, i = check()
    for x in i:
        print('WEATHER FRESHNESS:', x)
    for x in f:
        print('WEATHER FRESHNESS FAIL:', x)
    print('WEATHER FRESHNESS OK' if ok else 'WEATHER FRESHNESS FAIL')
    sys.exit(0 if ok else 1)
