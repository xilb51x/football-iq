"""Rulebook 8.1 weather trigger (QA Nov 26 2026, Week 12 projection-input audit).

Why this exists: gen.py used to set the 8.1 flag from the KICKOFF HOUR's sustained wind only, and its gust path needed an ESPN/AccuWeather
gust AND the weather.gov max gust for the whole UTC calendar day. For a night game (8:20 PM ET = 01:20 UTC next day) that UTC day ends before
kickoff, so the gust list described the wrong hours; when ESPN had no gust the gust path could never fire; heavy rain or snow (part of 8.1)
was never read at all.

trigger() keeps the old path and adds the rulebook wording over the whole kickoff window (kickoff hour + the next 3 hours):
  - sustained wind >= sustained_mph in ANY window hour (range text '15 to 20 mph' counts its top value),
  - window gust >= gust_mph from the weather.gov grid / Open-Meteo window (wx_kick.json gust_kick_window), no ESPN needed,
  - heavy rain or snow in the window (ON since James's OK Nov 26 2026 1:36 PM ET, t222u). The 8.1 effect size for precipitation is UNTESTED:
    it reuses the wind adjustments (pass rate -0.02, pass/rec yds -5%, team score -1). Off switch: model_flags weather_81.precip_trigger=false.
model_flags.json weather_81 (all optional): {"window": true, "sustained_mph": 15, "gust_mph": 25, "precip_trigger": true}.
Pure functions, no network, no file writes."""
import datetime as dt
import re

DEFAULTS = {'window': True, 'sustained_mph': 15, 'gust_mph': 25, 'precip_trigger': True}  # precip ON: James approved Nov 26 2026 1:36 PM ET (t222u), effect size untested
_HEAVY = re.compile(r'heavy (rain|snow|showers)|blizzard|\bsnow\b|sleet|freezing rain|ice pellets', re.I)
_SOFT = re.compile(r'\b(slight chance|chance|isolated|patchy|light snow|flurries)\b', re.I)


def cfg(flags=None):
    c = dict(DEFAULTS)
    c.update({k: v for k, v in ((flags or {}).get('weather_81') or {}).items() if not str(k).startswith('_')})
    return c


def parse_mph(s):
    """'13 mph' -> 13, '15 to 20 mph' -> 20, 13 -> 13, junk -> None"""
    if isinstance(s, (int, float)):
        return int(s)
    n = [int(x) for x in re.findall(r'\d+', str(s or ''))]
    return max(n) if n else None


def hour_rows(rows):
    """forecast hour rows of a wx.json entry (drops the trailing ('gusts_mph_that_day', [...]) element)"""
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, (list, tuple)) and len(r) >= 6 and r[0] != 'gusts_mph_that_day']


def heavy_precip(rows, min_pop=60):
    """first window hour whose short forecast is heavy rain / snow / sleet / freezing rain with PoP >= min_pop, else None (plain 'Rain' is not heavy)"""
    for r in hour_rows(rows):
        txt = str(r[5] or '')
        pop = r[4] if isinstance(r[4], (int, float)) else 0
        if _HEAVY.search(txt) and not _SOFT.search(txt) and pop >= min_pop:
            return f"{r[0]} {txt} (PoP {pop}%)"
    return None


def window_gust(values, kickoff_utc, hours=4):
    """max gust (mph) from weather.gov grid windGust values [(validTime 'YYYY-MM-DDTHH:MM', mph) or raw ISO 'start/PTnH'] overlapping
    [kickoff_utc, kickoff_utc + hours). kickoff_utc: aware or naive-UTC datetime. None when no value overlaps."""
    if kickoff_utc.tzinfo is not None:
        kickoff_utc = kickoff_utc.astimezone(dt.timezone.utc).replace(tzinfo=None)
    end = kickoff_utc + dt.timedelta(hours=hours)
    best = None
    for vt, mph in values or []:
        start_s, _, dur = str(vt).partition('/')
        try:
            start = dt.datetime.fromisoformat(start_s[:16])
        except ValueError:
            continue
        m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?', dur or '')
        span = dt.timedelta(days=int(m.group(1) or 0), hours=int(m.group(2) or 0)) if (m and (m.group(1) or m.group(2))) else dt.timedelta(hours=1)
        if start < end and start + span > kickoff_utc and mph is not None:
            best = mph if best is None else max(best, mph)
    return best


def trigger(rows, kick=None, espn=None, flags=None):
    """(flag, reasons). rows = wx.json entry; kick = wx_kick.json games[key] ({gust_kick_window, sustained_max}); espn = ESPN gameInfo.weather."""
    c = cfg(flags)
    hrs = hour_rows(rows)
    if not hrs:
        return False, []
    why = []
    sus0 = parse_mph(hrs[0][2]) or 0
    day = rows[-1][1] if (isinstance(rows[-1], (list, tuple)) and rows[-1] and rows[-1][0] == 'gusts_mph_that_day') else []
    day_gust = max([g[1] for g in day if g and g[1] is not None] or [0])
    eg = (espn or {}).get('gust') or 0
    # legacy path (unchanged): kickoff-hour sustained, or ESPN gust >= 25 with the weather.gov day gust >= 24
    if sus0 >= c['sustained_mph']:
        why.append(f"kickoff-hour sustained wind {sus0} mph >= {c['sustained_mph']}")
    if eg >= 25 and day_gust >= 24:
        why.append(f"ESPN/AccuWeather gust {eg} mph and weather.gov gust {day_gust} mph")
    if c.get('window'):
        sus_max = max([parse_mph(r[2]) or 0 for r in hrs])
        if sus_max >= c['sustained_mph'] and sus0 < c['sustained_mph']:
            why.append(f"sustained wind {sus_max} mph inside the kickoff window (kickoff hour + 3 h) >= {c['sustained_mph']}")
        kg = (kick or {}).get('gust_kick_window')
        if isinstance(kg, (int, float)) and kg >= c['gust_mph']:
            why.append(f"kickoff-window gust {kg} mph >= {c['gust_mph']}")
    hp = heavy_precip(hrs)
    if hp and c.get('precip_trigger'):
        why.append(f"heavy precipitation in the kickoff window: {hp}")
    return bool(why), why
