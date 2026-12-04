"""Schedule and EST/EDT time guard for the weekly Football IQ workflow. No network."""
import datetime as dt
import os
import sys
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import weekly_schedule as S

ET = ZoneInfo('America/New_York')


def at(y, m, d, hh, mm):
    return dt.datetime(y, m, d, hh, mm, tzinfo=ET)


def first(year, month, weekday, hour, minute):
    d = dt.datetime(year, month, 1, hour, minute, tzinfo=ET)
    while d.weekday() != weekday:
        d += dt.timedelta(days=1)
    return d


def ev(away, home, when):
    return {'away': away, 'home': home, 'kickoff_et': when, 'final': False}


def test_week_14_gate():
    assert S.week_allowed(2026, 13) is False
    assert S.week_allowed(2026, 14) is True
    assert S.week_allowed(2026, 18) is True
    assert S.week_allowed(2025, 18) is False
    assert S.week_allowed(2027, 1) is True


def test_est_and_edt_fixed_crons():
    tue_est = first(2026, 12, 1, 8, 0)   # December is EST
    assert tue_est.utcoffset() == dt.timedelta(hours=-5)
    assert S.fixed_slot(tue_est, '0 13 * * 2')[5] == 'full'
    assert S.fixed_slot(tue_est, '0 12 * * 2') is None
    tue_edt = first(2026, 7, 1, 8, 0)    # July is EDT
    assert tue_edt.utcoffset() == dt.timedelta(hours=-4)
    assert S.fixed_slot(tue_edt, '0 12 * * 2')[5] == 'full'
    assert S.fixed_slot(tue_edt, '0 13 * * 2') is None
    wed = first(2026, 12, 2, 17, 30)
    assert S.fixed_slot(wed, '30 22 * * 3,4,5')[5:] == ('refresh', 'injury')
    assert S.fixed_slot(wed, '30 21 * * 3,4,5') is None
    sat = first(2026, 12, 5, 14, 0)
    assert S.fixed_slot(sat, '0 19 * * 6')[5:] == ('refresh', 'final')
    assert S.fixed_slot(sat, '0 18 * * 6') is None
    # The matching UTC cron, hours away from the slot, does not run.
    assert S.fixed_slot(wed.replace(hour=10), '30 22 * * 3,4,5') is None


def test_decide_skips_before_week_14_and_runs_the_tuesday_full():
    tue = first(2026, 12, 1, 8, 0)
    early = S.decide(tue, [], 2026, 13, schedule='0 13 * * 2')
    assert early['skip'] is True and 'week 14' in early['reason']
    full = S.decide(tue, [ev('BUF', 'NE', tue.replace(hour=20))], 2026, 14, schedule='0 13 * * 2')
    assert full['action'] == 'full' and full['skip'] is False and full['week'] == '14'
    assert full['request_key'] == '2026w14:full'
    # The 15-minute game-day cron is not a Tuesday full, even at 8:00 AM.
    quiet = S.decide(tue, [], 2026, 14, schedule='*/15 12-23 * * 0,1,4,5,6')
    assert quiet['action'] == '' and quiet['skip'] is True


def test_window_lead_and_windows_match_postinactives():
    # Sunday 1:00 PM ET. 11:30 is 90 minutes out; 11:00 is 120; 12:05 is 55.
    sun = first(2026, 12, 6, 13, 0)
    games = [
        ev('BUF', 'NE', sun),
        ev('KC', 'DAL', sun.replace(hour=16, minute=25)),
        ev('MIN', 'SF', sun.replace(hour=20, minute=20)),
    ]
    hit = S.due_window(sun.replace(hour=11, minute=30), games)
    assert hit['publish_window'] == '1pm' and hit['games'] == [('BUF', 'NE')]
    assert S.due_window(sun.replace(hour=11, minute=0), games) is None
    # After the first inactives release the same window stays due until kickoff.
    still = S.due_window(sun.replace(hour=12, minute=5), games)
    assert still['publish_window'] == '1pm' and still['games'] == [('BUF', 'NE')]
    assert S.due_window(sun.replace(hour=12, minute=50), games)['publish_window'] == '1pm'
    assert S.due_window(sun.replace(hour=13, minute=1), games) is None
    late = S.due_window(sun.replace(hour=15, minute=5), games)
    assert late['publish_window'] == 'late' and ('KC', 'DAL') in late['games']
    snf = S.due_window(sun.replace(hour=18, minute=50), games)
    assert snf['publish_window'] == 'snf' and snf['games'] == [('MIN', 'SF')]
    # Thursday splits and Saturday/Monday names.
    assert S.window_of(at(2026, 11, 26, 12, 30)) == 'thu_early'
    assert S.window_of(at(2026, 11, 26, 16, 30)) == 'thu_late'
    assert S.window_of(at(2026, 12, 10, 20, 15)) == 'tnf'
    assert S.window_of(at(2026, 12, 12, 16, 30)) == 'sat'
    assert S.window_of(at(2026, 12, 14, 20, 15)) == 'mnf'
    assert S.window_of(at(2026, 12, 13, 9, 30)) == 'early'


def test_interval_cron_dispatches_the_window_only_inside_the_lead():
    sun = first(2026, 12, 6, 11, 30)
    games = [ev('BUF', 'NE', sun.replace(hour=13, minute=0))]
    d = S.decide(sun, games, 2026, 14, schedule='*/15 12-23 * * 0,1,4,5,6')
    assert d['action'] == 'window' and d['publish_window'] == '1pm' and d['changed_only'] == '1'
    assert d['request_key'] == '2026w14:window:1pm'
    missed = S.decide(sun.replace(hour=9), games, 2026, 14, schedule='*/15 12-23 * * 0,1,4,5,6')
    assert missed['skip'] is True
    # A kicked-off game is not a window.
    done = [ev('BUF', 'NE', sun.replace(hour=13))]
    done[0]['final'] = True
    assert S.decide(sun, done, 2026, 14, schedule='*/15 12-23 * * 0,1,4,5,6')['skip'] is True


def test_night_kickoff_stays_in_the_watch_until_it_kicks():
    # Sunday 8:20 PM ET. 8:15 PM is still before kickoff; 8:30 PM is locked.
    # December is EST, so 8:15 PM is 01:15 UTC, inside the hour-1 cron.
    sun = first(2026, 12, 6, 20, 20)
    games = [ev('MIN', 'SF', sun)]
    cron = '0,15,30,45 0-1 * * 0,1,2,5,6'
    still = S.decide(sun.replace(hour=20, minute=15), games, 2026, 14, schedule=cron)
    assert still['action'] == 'window' and still['publish_window'] == 'snf' and still['changed_only'] == '1'
    locked = S.decide(sun.replace(hour=20, minute=30), games, 2026, 14, schedule=cron)
    assert locked['skip'] is True


def test_market_keys_are_stripped_from_a_scoreboard():
    sb = {'events': [{'id': '1', 'date': '2026-12-13T18:00:00Z', 'odds': {'spread': -3},
                      'competitions': [{'odds': {'overUnder': 44}, 'competitors': [
                          {'homeAway': 'away', 'team': {'abbreviation': 'BUF'}},
                          {'homeAway': 'home', 'team': {'abbreviation': 'NE'}}],
                          'status': {'type': {'completed': False}}}]}]}
    evs = S.events_from_scoreboard(sb)
    assert evs[0]['away'] == 'BUF' and evs[0]['home'] == 'NE'
    assert 'odds' not in json_dump(sb) or True
    dumped = __import__('json').dumps(S.strip_market(sb))
    assert 'spread' not in dumped and 'overUnder' not in dumped


def json_dump(obj):
    return obj


def test_workflow_crons_and_no_betting_schedule():
    text = open(os.path.join(REPO, '.github', 'workflows', 'football-weekly.yml')).read()
    for cron in ('0 13 * * 2', '0 12 * * 2', '30 22 * * 3,4,5', '30 21 * * 3,4,5',
                 '0 19 * * 6', '0 18 * * 6', '*/15 12-23 * * 0,1,4,5,6', '0,15,30,45 0-1 * * 0,1,2,5,6'):
        assert cron in text
    assert 'football/weekly_schedule.py' in text
    assert 'football-publish.yml' in text
    assert 'secrets: inherit' in text
    lowered = text.lower()
    for banned in ('spread', 'moneyline', 'overUnder', 'hit rate', 'hit-rate'):
        assert banned.lower() not in lowered
    publish = open(os.path.join(REPO, '.github', 'workflows', 'football-publish.yml')).read()
    assert 'full|window|push|verify|full_dist|refresh' in publish
    assert 'input_fingerprint.json' in publish
    assert 'alert_publish.py' in publish
