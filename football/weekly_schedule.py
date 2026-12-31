#!/usr/bin/env python3
"""Decide which Football IQ publish to run. Pure: the workflow passes the clock and the slate.

GitHub cron is UTC. Each fixed ET slot has two crons (EST and EDT). A cron is accepted only when
that UTC clock time is the slot's America/New_York time under today's offset. The other cron
no-ops. Game days are not fixed kickoff times: a 15-minute cron watches from the first
inactives release (about 90 minutes out, lead_hi 100) until kickoff. A window whose soonest
kickoff is still ahead and inside that span is rebuilt only for games whose inactives or
material weather changed. Kickoff windows match football/postinactives.py.

The schedule starts Week 13 of the 2026 season. Earlier weeks are skipped, not failed.
Football only: the ESPN reader drops betting keys and does not keep the raw payload.
"""
import argparse, json, os, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo('America/New_York')
START_SEASON = 2026
START_WEEK = 13
# 0 = keep watching after the first inactives release until kickoff (kickoff_et > now still required).
# 100 = the first check is about 90 minutes out, with room for a late runner.
LEAD_LO = 0
LEAD_HI = 100
# A queued runner may start late. Farther than this from the ET slot, the fixed cron no-ops
# (the other offset's cron is already rejected by utc_cron_hits_et, an hour away).
SLOT_PROXIMITY_MIN = 90
# Dec 30 2026 (v1.1): GitHub started the Tue 8 AM ET full-build cron 6.5 hours late on Dec 29 and the
# 90-minute guard skipped it, so Week 17 was never published. The Tuesday full may run late the same
# ET Tuesday (until 10 PM ET); never before 8 AM. Other slots keep SLOT_PROXIMITY_MIN.
SLOT_LATE_MAX_MIN = {'tuesday_full': 14 * 60}
LAST_REGULAR_WEEK = 18
VERSION = 'weekly_schedule v1.3 2026-12-31'
# v1.2 (James Dec 30 2026 "this shouldnt ever happen again it should be automatic"): every tick also compares the
# LIVE slate's week with the week that should be up. From Tue 8 AM ET of a new week, a live slate still on an older
# week means the full build was missed or failed, so this tick runs the full build (at most once an hour).
LIVE_SLATE_META = os.environ.get('LIVE_SLATE_META', 'https://football-iq-dash.netlify.app/data/slate.json?meta=1')
ESPN_SCOREBOARD = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard'
E2N = {'LAR': 'LA', 'WSH': 'WAS'}
ESPN_DROP = {'odds', 'pickcenter', 'againstTheSpread', 'predictor', 'winprobability'}

# (cron, slot, et weekday Mon=0, et hour, et minute, action, refresh_kind)
# Weekday numbers are America/New_York, not the cron's UTC day.
FIXED = [
    ('0 13 * * 2', 'tuesday_full', 1, 8, 0, 'full', ''),
    ('0 12 * * 2', 'tuesday_full', 1, 8, 0, 'full', ''),
    ('30 22 * * 3,4,5', 'injury_refresh', None, 17, 30, 'refresh', 'injury'),
    ('30 21 * * 3,4,5', 'injury_refresh', None, 17, 30, 'refresh', 'injury'),
    ('0 15 * * 6', 'saturday_injury_am', 5, 10, 0, 'refresh', 'injury'),
    ('0 14 * * 6', 'saturday_injury_am', 5, 10, 0, 'refresh', 'injury'),
    ('0 19 * * 6', 'saturday_final', 5, 14, 0, 'refresh', 'final'),
    ('0 18 * * 6', 'saturday_final', 5, 14, 0, 'refresh', 'final'),
    ('0 23 * * 6', 'saturday_injury_pm', 5, 18, 0, 'refresh', 'injury'),
    ('0 22 * * 6', 'saturday_injury_pm', 5, 18, 0, 'refresh', 'injury'),
]
# 15-minute game-day coverage from 8:00 AM ET through about 8:45 PM ET, both offsets,
# so a Sunday/Monday/Thursday night kickoff is still checked after 8:00 PM EST.
# Hour 12-23 UTC covers the afternoon. Hours 0-1 UTC cover the EST evening past midnight
# (8:00-8:45 PM EST is 01:00-01:45 UTC). Extra EDT fires after kickoff no-op in due_window.
INTERVAL_CRONS = {
    '*/15 12-23 * * 0,1,4,5,6',
    '0,15,30,45 0-1 * * 0,1,2,5,6',
}
# Injury refresh is Wed/Thu/Fri. The cron lists those UTC days; the ET weekday is checked too
# because a 21:30/22:30 UTC fire is still the same ET calendar day.
INJURY_WEEKDAYS = {2, 3, 4}  # Wed Thu Fri
# v1.3 (Dec 31 2026): the Tue/Wed catch-up cron only runs the live-slate check (catchup_full). v1.2 sent it to
# fixed_slot, which crashed on '*/2' (run 2026-12-31 01:05 UTC).
CATCHUP_CRONS = {'20 */2 * * 2,3'}


def strip_market(obj):
    if isinstance(obj, dict):
        return {k: strip_market(v) for k, v in obj.items() if k not in ESPN_DROP}
    if isinstance(obj, list):
        return [strip_market(v) for v in obj]
    return obj


def window_of(kickoff_et):
    """Same ET windows as football/postinactives.py and football/inactives_fetch.py."""
    d, h = kickoff_et.strftime('%a'), kickoff_et.hour
    if d == 'Thu':
        return 'thu_early' if h < 16 else 'thu_late' if h < 19 else 'tnf'
    if d == 'Fri':
        return 'fri'
    if d == 'Sat':
        return 'sat'
    if d == 'Mon':
        return 'mnf'
    if d == 'Sun':
        return 'early' if h < 12 else '1pm' if h < 16 else 'late' if h < 19 else 'snf'
    return 'other'


def week_allowed(season, week, start_season=START_SEASON, start_week=START_WEEK):
    season, week = int(season), int(week)
    if season > start_season:
        return True
    if season < start_season:
        return False
    return week >= start_week


def utc_cron_hits_et(now_et, utc_hour, utc_minute, et_hour, et_minute):
    """True when utc_hour:utc_minute is et_hour:et_minute in America/New_York on this date's offset."""
    if now_et.tzinfo is None:
        now_et = now_et.replace(tzinfo=ET)
    fired_utc = now_et.astimezone(timezone.utc).replace(hour=int(utc_hour), minute=int(utc_minute), second=0, microsecond=0)
    fired_et = fired_utc.astimezone(ET)
    return (fired_et.hour, fired_et.minute, fired_et.weekday())[0:2] == (int(et_hour), int(et_minute))


def _parse_cron_hm(cron):
    minute, hour = cron.split()[:2]
    if not (minute.isdigit() and hour.isdigit()):
        return None
    return int(hour), int(minute)


def minutes_from_slot(now_et, et_hour, et_minute):
    slot = now_et.replace(hour=int(et_hour), minute=int(et_minute), second=0, microsecond=0)
    return abs((now_et - slot).total_seconds()) / 60


def fixed_slot(now_et, cron):
    """Return the FIXED row this cron is allowed to run now, or None (the other offset's cron)."""
    if now_et.tzinfo is None:
        now_et = now_et.replace(tzinfo=ET)
    hm = _parse_cron_hm(cron)
    if hm is None:
        return None
    hour, minute = hm
    for row in FIXED:
        row_cron, _slot, weekday, et_h, et_m, _action, _kind = row
        if row_cron != cron:
            continue
        if not utc_cron_hits_et(now_et, hour, minute, et_h, et_m):
            return None
        late_max = SLOT_LATE_MAX_MIN.get(_slot)
        if late_max is not None:
            slot_at = now_et.replace(hour=int(et_h), minute=int(et_m), second=0, microsecond=0)
            late = (now_et - slot_at).total_seconds() / 60
            if late < -SLOT_PROXIMITY_MIN or late > late_max:
                return None
        elif minutes_from_slot(now_et, et_h, et_m) > SLOT_PROXIMITY_MIN:
            return None
        if weekday is not None and now_et.weekday() != weekday:
            return None
        if weekday is None and now_et.weekday() not in INJURY_WEEKDAYS:
            return None
        return row
    return None


def due_window(now_et, events, lead_lo=LEAD_LO, lead_hi=LEAD_HI):
    """First not-final window whose soonest kickoff is lead_lo..lead_hi minutes out.

    events: dicts with away, home, kickoff_et (aware), final.
    Returns {publish_window, games} or None. Same walk as the Notte publish dispatcher,
    with a wider early edge so a runner that starts a little late still catches the list.
    """
    if now_et.tzinfo is None:
        now_et = now_et.replace(tzinfo=ET)
    upcoming = sorted(
        [e for e in events if not e.get('final') and e['kickoff_et'] > now_et],
        key=lambda e: e['kickoff_et'],
    )
    for e in upcoming:
        mins = (e['kickoff_et'] - now_et).total_seconds() / 60
        if lead_lo <= mins <= lead_hi:
            w = window_of(e['kickoff_et'])
            same = [g for g in upcoming if window_of(g['kickoff_et']) == w and g['kickoff_et'].date() == e['kickoff_et'].date()]
            return {'publish_window': w, 'games': [(g['away'], g['home']) for g in same], 'first_kickoff_min': round(mins)}
        if mins < lead_lo:
            continue
        break
    return None


def _result(action='', publish_window='', refresh_kind='', games=None, reason='', skip=False, week=None, season=None):
    games = games or []
    key = ''
    if action and season and week:
        key = f'{int(season)}w{int(week)}:{action}'
        if publish_window:
            key += f':{publish_window}'
        if refresh_kind:
            key += f':{refresh_kind}'
    return {
        'skip': bool(skip) or action == '',
        'reason': reason,
        'action': action,
        'publish_window': publish_window,
        'refresh_kind': refresh_kind,
        'changed_only': '1' if action == 'window' else '',
        'games': [f'{a}@{h}' for a, h in games],
        'request_key': key,
        'season': '' if season is None else str(int(season)),
        'week': '' if week is None else str(int(week)),
    }


def decide(now_et, events, season, week, schedule='', slot='auto', publish_window='', lead_lo=LEAD_LO, lead_hi=LEAD_HI):
    """One decision for this cron fire or a manual slot. Never raises on a skip."""
    if now_et.tzinfo is None:
        now_et = now_et.replace(tzinfo=ET)
    if not week_allowed(season, week):
        return _result(skip=True, reason=f'before {START_SEASON} week {START_WEEK}', season=season, week=week)
    slot = (slot or 'auto').strip().lower()
    schedule = (schedule or '').strip()
    if slot == 'full':
        return _result('full', games=[(e['away'], e['home']) for e in events if not e.get('final')], season=season, week=week)
    if slot == 'injury':
        return _result('refresh', refresh_kind='injury', season=season, week=week)
    if slot == 'final':
        return _result('refresh', refresh_kind='final', season=season, week=week)
    if slot == 'window':
        w = publish_window or (due_window(now_et, events, lead_lo, lead_hi) or {}).get('publish_window', '')
        if not w:
            return _result(skip=True, reason='no window due', season=season, week=week)
        found = due_window(now_et, events, lead_lo, lead_hi)
        games = found['games'] if found and found['publish_window'] == w else [(e['away'], e['home']) for e in events if not e.get('final') and window_of(e['kickoff_et']) == w]
        return _result('window', w, games=games, season=season, week=week)
    if schedule in INTERVAL_CRONS or (slot == 'auto' and schedule in INTERVAL_CRONS):
        found = due_window(now_et, events, lead_lo, lead_hi)
        if not found:
            return _result(skip=True, reason='no kickoff window in the inactives watch', season=season, week=week)
        return _result('window', found['publish_window'], games=found['games'], season=season, week=week)
    if schedule in CATCHUP_CRONS:
        return _result(skip=True, reason='catch-up check only', season=season, week=week)
    if schedule:
        row = fixed_slot(now_et, schedule)
        if row is None:
            if any(r[0] == schedule for r in FIXED):
                return _result(skip=True, reason='time guard: this UTC cron is not the ET slot', season=season, week=week)
            return _result(skip=True, reason=f'unknown schedule {schedule}', season=season, week=week)
        _cron, _name, _wd, _h, _m, action, kind = row
        found = None
        return _result(action, refresh_kind=kind, games=[(e['away'], e['home']) for e in events if not e.get('final')] if action == 'full' else [], season=season, week=week)
    # Manual auto: a fixed slot whose ET time is this minute, else a kickoff window.
    for row in FIXED:
        cron, _name, weekday, et_h, et_m, action, kind = row
        hour, minute = _parse_cron_hm(cron)
        if not utc_cron_hits_et(now_et, hour, minute, et_h, et_m):
            continue
        if (now_et.hour, now_et.minute) != (et_h, et_m):
            continue
        if weekday is not None and now_et.weekday() != weekday:
            continue
        if weekday is None and now_et.weekday() not in INJURY_WEEKDAYS:
            continue
        return _result(action, refresh_kind=kind, season=season, week=week)
    found = due_window(now_et, events, lead_lo, lead_hi)
    if found:
        return _result('window', found['publish_window'], games=found['games'], season=season, week=week)
    return _result(skip=True, reason='nothing due', season=season, week=week)


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def events_from_scoreboard(sb):
    """Football fields only, after betting keys are removed."""
    sb = strip_market(sb or {})
    out = []
    for e in sb.get('events') or []:
        comp = (e.get('competitions') or [{}])[0]
        side = {}
        for c in comp.get('competitors') or []:
            t = c.get('team') or {}
            side[c.get('homeAway')] = E2N.get(t.get('abbreviation'), t.get('abbreviation'))
        if not side.get('home') or not side.get('away'):
            continue
        st = (comp.get('status') or e.get('status') or {}).get('type') or {}
        ko = datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone(ET)
        out.append({'away': side['away'], 'home': side['home'], 'kickoff_et': ko, 'final': bool(st.get('completed'))})
    return out


def fetch_scoreboard(season, week=0):
    url = ESPN_SCOREBOARD if not week else f'{ESPN_SCOREBOARD}?seasontype=2&dates={int(season)}&week={int(week)}'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    payload = strip_market(payload)
    if not week:
        if int((payload.get('season') or {}).get('year') or season) != int(season):
            raise RuntimeError('ESPN season does not match the requested season')
        week = int((payload.get('week') or {}).get('number') or 0)
        if not week:
            raise RuntimeError('ESPN scoreboard has no week number')
        return week, events_from_scoreboard(payload)
    return int(week), events_from_scoreboard(payload)


def roll_week(season, week, events, fetch=None):
    """ESPN keeps showing the finished week until about Wednesday. When every game of `week` is final,
    move to week+1 (regular season only) so a Tuesday full build publishes the NEW week, not the old one.
    fetch(season, week) -> (week, events); defaults to fetch_scoreboard."""
    if not events or not all(e.get('final') for e in events) or int(week) >= LAST_REGULAR_WEEK:
        return int(week), events
    nxt_week, nxt = (fetch or fetch_scoreboard)(season, int(week) + 1)
    if not nxt:
        return int(week), events
    return int(nxt_week), nxt


def catchup_full(now_et, decision, events, season, week, live_week, schedule=''):
    """Turn a no-full decision into the full build when the live slate is behind the target week.
    live_week None = unknown (fetch failed): never guess. Only regular-season weeks we publish."""
    if decision.get('action') == 'full' or live_week is None or not week_allowed(season, week):
        return decision
    if int(live_week) >= int(week):
        return decision
    # Not before Tuesday 8 AM ET after the previous week's last game (Tue..Mon cycle; Mon = MNF of the old week).
    if now_et.weekday() == 1 and (now_et.hour, now_et.minute) < (8, 0):
        return decision
    if now_et.weekday() == 0 and not events_started(events, now_et):
        return decision
    # 15-minute game-day ticks retry at most once an hour.
    if schedule in INTERVAL_CRONS and now_et.minute >= 15:
        return decision
    d = _result('full', games=[(e['away'], e['home']) for e in events if not e.get('final')], season=season, week=week,
                reason=f'catch-up: live slate is week {live_week}, week {week} full build missing')
    d['request_key'] = d['request_key'] + ':catchup'
    return d


def events_started(events, now_et):
    return any(e.get('final') or e['kickoff_et'] <= now_et for e in events)


def fetch_live_week(url=None):
    try:
        req = urllib.request.Request(url or LIVE_SLATE_META, headers={'User-Agent': 'football-weekly'})
        with urllib.request.urlopen(req, timeout=20) as r:
            w = (json.load(r) or {}).get('week')
        return int(w) if w not in (None, '') else None
    except Exception as exc:
        print(f'LIVE WEEK unknown: {exc}', file=sys.stderr)
        return None


def _emit(path, decision):
    if not path:
        return
    with open(path, 'a') as f:
        for k in ('skip', 'reason', 'action', 'publish_window', 'refresh_kind', 'changed_only', 'season', 'week', 'request_key'):
            val = decision.get(k)
            if isinstance(val, bool):
                val = 'true' if val else 'false'
            f.write(f'{k}={(val or "")}\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--season', type=int, default=2026)
    ap.add_argument('--week', type=int, default=0)
    ap.add_argument('--schedule', default=os.environ.get('IN_SCHEDULE', ''))
    ap.add_argument('--slot', default=os.environ.get('IN_SLOT', 'auto'))
    ap.add_argument('--window', default=os.environ.get('IN_WINDOW', ''))
    ap.add_argument('--now', default='')
    ap.add_argument('--events-json', default='')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--github-output', default=os.environ.get('GITHUB_OUTPUT', ''))
    args = ap.parse_args()
    now = datetime.fromisoformat(args.now).astimezone(ET) if args.now else datetime.now(timezone.utc).astimezone(ET)
    week = int(args.week or 0)
    events = []
    try:
        if args.events_json:
            raw = json.load(open(args.events_json))
            for e in raw:
                ko = e['kickoff_et']
                if isinstance(ko, str):
                    ko = datetime.fromisoformat(ko)
                if ko.tzinfo is None:
                    ko = ko.replace(tzinfo=ET)
                events.append({'away': e['away'], 'home': e['home'], 'kickoff_et': ko.astimezone(ET), 'final': bool(e.get('final'))})
        elif args.fetch:
            pinned = bool(week)
            week, events = fetch_scoreboard(args.season, week)
            if not pinned:
                week, events = roll_week(args.season, week, events)
        if not week and args.fetch:
            raise RuntimeError('week could not be resolved')
    except Exception as exc:
        print(f'FAIL schedule inputs: {exc}', file=sys.stderr)
        return 1
    if not week:
        print('FAIL week is required (pass --week or --fetch)', file=sys.stderr)
        return 1
    decision = decide(now, events, args.season, week, schedule=args.schedule, slot=args.slot or 'auto', publish_window=args.window)
    if args.fetch and not args.week and (args.slot or 'auto') == 'auto':
        live = fetch_live_week()
        print(f'LIVE WEEK {live} target week {week}', file=sys.stderr)
        decision = catchup_full(now, decision, events, args.season, week, live, schedule=args.schedule)
    print(json.dumps(decision, default=str))
    _emit(args.github_output, decision)
    return 0


if __name__ == '__main__':
    sys.exit(main())
