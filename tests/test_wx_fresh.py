"""Weather freshness gate, plain Weather: line, and cheap input fillers (Nov 23 2026)."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOT = os.path.join(REPO, 'football')
sys.path.insert(0, FOOT)
import wx_fresh as W
import input_metrics as IM

ET = ZoneInfo('America/New_York')
KO = dt.datetime(2026, 11, 23, 20, 15, tzinfo=ET)  # 8:15 PM ET
CIN_WAS = {'a': 'CIN', 'h': 'WAS', 'date': '2026-11-24T01:15:00Z', 'final': False}
ROWS = [
    ['11-23T20:00', 57, '9 mph', 'NW', 8, 'Mostly Clear'],
    ['11-23T21:00', 55, '9 mph', 'NW', 10, 'Mostly Clear'],
    ['11-23T22:00', 53, '9 mph', 'NW', 12, 'Partly Cloudy'],
    ['gusts_mph_that_day', [['2026-11-24T01:00', 12]]],
]
VENUE_OUT = {('CIN', 'WAS'): {'roof': 'outdoors', 'stadium': 'Northwest Stadium'}}
VENUE_DOME = {('CIN', 'WAS'): {'roof': 'dome', 'stadium': 'Ford Field'}}


def _wx(rows=ROWS, pulled='2026-11-23 18:35 ET'):
    return {'_pulled': pulled, '_pulled_games': {'CIN_WAS': pulled}, 'CIN_WAS': rows}


def test_missing_wx_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ok, fails, _ = W.check(now=KO - dt.timedelta(hours=2), wx=None, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is False and any('wx.json missing' in f for f in fails)


def test_missing_game_key_fails():
    ok, fails, _ = W.check(now=KO - dt.timedelta(hours=2), wx={'_pulled': '2026-11-23 18:35 ET'}, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is False and any('NOT FOUND' in f for f in fails)


def test_dome_exempt_without_forecast():
    ok, fails, info = W.check(now=KO - dt.timedelta(hours=1), wx={'_pulled': '2026-11-23 18:35 ET'}, events=[CIN_WAS], venues=VENUE_DOME)
    assert ok is True and fails == []
    assert any('indoor' in x for x in info)


def test_fresh_hourly_ok():
    ok, fails, info = W.check(now=KO - dt.timedelta(hours=1), wx=_wx(), events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is True and fails == [], fails
    assert any('hourly ok' in x for x in info)


def test_stale_pull_inside_6h_fails():
    # pulled Monday 10:00 AM ET, kickoff 8:15 PM — more than 6h before kickoff, checked at 7:00 PM
    wx = _wx(pulled='2026-11-23 10:00 ET')
    ok, fails, _ = W.check(now=dt.datetime(2026, 11, 23, 19, 0, tzinfo=ET), wx=wx, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is False and any('stale' in f for f in fails)


def test_old_pull_ok_when_still_outside_6h_window():
    # Wednesday pull, checked Thursday (still well before T-6h of Monday kickoff)
    wx = _wx(pulled='2026-11-18 12:00 ET')
    ok, fails, _ = W.check(now=dt.datetime(2026, 11, 19, 12, 0, tzinfo=ET), wx=wx, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is True and fails == [], fails


def test_not_yet_in_window_ok_early_fails_on_gameday():
    wx = _wx(rows='kickoff hour 2026-11-23T20 not yet in the weather.gov hourly window', pulled='2026-11-16 12:00 ET')
    ok_early, fails_early, info = W.check(now=dt.datetime(2026, 11, 16, 12, 0, tzinfo=ET), wx=wx, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok_early is True and fails_early == []
    assert any('not open yet' in x for x in info)
    ok_late, fails_late, _ = W.check(now=KO - dt.timedelta(hours=1), wx=wx, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok_late is False and any('failed' in f for f in fails_late)


def test_exception_string_always_fails():
    wx = _wx(rows='HTTP Error 503: Service Unavailable', pulled='2026-11-23 18:35 ET')
    ok, fails, _ = W.check(now=dt.datetime(2026, 11, 19, 12, 0, tzinfo=ET), wx=wx, events=[CIN_WAS], venues=VENUE_OUT)
    assert ok is False and any('503' in f for f in fails)


def test_plain_weather_line_neutral_and_windy():
    s = W.plain_weather_line(ROWS, windy=False)
    assert s.startswith('Weather: 57F at kickoff falling to 53F, wind 9 mph NW, PoP 8-12%')
    assert 'no adjustment, conditions neutral' in s
    w = W.plain_weather_line(ROWS, windy=True)
    assert 'WIND FLAG (8.1)' in w
    indoor = W.plain_weather_line(None, indoor=True, stadium='Ford Field')
    assert 'indoor' in indoor and 'no adjustment, conditions neutral' in indoor


def test_published_sync_copies_weather_line(tmp_path):
    # Weather lives on order[].weather (not in graded game-item lines). MESSAGE is rendered from that field.
    sys.path.insert(0, FOOT)
    from pathlib import Path
    out = tmp_path / 'out'
    out.mkdir()
    header = '## Mon 8:15 PM ET | Cincinnati Bengals at Washington Commanders'
    weather = '- Weather: 57F at kickoff, wind 9 mph NW, PoP 10%, Mostly Clear; no adjustment, conditions neutral'
    items = [
        dict(game='Mon 8:15 PM ET | Cincinnati Bengals at Washington Commanders', a='CIN', h='WAS', team=None, name=None, full=None,
             lines=['- Winning margin: Cincinnati by 6.3', '- Total points: 52',
                    '- First TD scorer: Ja\'Marr Chase (19%)', '- Most rushing yards: Jayden Daniels (50%)',
                    '- Most receiving yards: Ja\'Marr Chase (59%)']),
        dict(game='Mon 8:15 PM ET | Cincinnati Bengals at Washington Commanders', a='CIN', h='WAS', team='CIN', name=None, full='Cincinnati',
             lines=['- Cincinnati 14 team points']),
    ]
    json.dump(dict(order=[dict(header=header, a='CIN', h='WAS', ko='8:15 PM ET', away='Cincinnati Bengals', home='Washington Commanders', weather=weather)], items=items), open(out/'PUBLISHED.json','w'))
    (out/'USER_STATS.md').write_text(header + '\n**Game:** total points x | winning margin: x | first team to score a TD: x\n**Most rushing yards:** x | **Most receiving yards:** x\n\n')
    json.dump({'season': 2026, 'week': 11}, open(tmp_path/'week.json','w'))
    json.dump({'events':[dict(a='CIN',h='WAS',date='2026-11-24T01:15:00Z',final=False,day='Mon',ko='8:15 PM ET')]}, open(tmp_path/'order.json','w'))
    env = dict(os.environ, OUT=str(out), PYTHONPATH=FOOT)
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(FOOT, 'published_sync.py')], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    msg = (out/'MESSAGE.md').read_text()
    assert 'Weather: 57F at kickoff' in msg
    assert 'no adjustment, conditions neutral' in msg
    assert 'Winning margin: Cincinnati by 6.3' in msg


def test_sec_per_play_and_officials():
    rows = []
    t0 = dt.datetime(2026, 11, 1, 17, 0, tzinfo=dt.timezone.utc)
    for i in range(40):
        rows.append(dict(posteam='CIN', play_type='pass', game_id='g1', play_id=i, time_of_day=(t0 + dt.timedelta(seconds=25*i)).isoformat()))
    pbp = pd.DataFrame(rows)
    spp = IM.sec_per_play(pbp, 'CIN')
    assert spp is not None and 20 <= spp <= 30
    crew = IM.espn_officials({'gameInfo': {'officials': [
        {'fullName': 'Bill Vinovich', 'displayName': 'Bill Vinovich', 'position': {'displayName': 'Referee'}},
        {'fullName': 'Jimmy Buchanan', 'displayName': 'Jimmy Buchanan', 'position': {'displayName': 'Line Judge'}},
    ]}})
    assert 'Referee Bill Vinovich' in crew and 'Line Judge Jimmy Buchanan' in crew
    line = IM.format_officials_line(crew, 'Nov 23 20:40 ET')
    assert line.startswith('Referee crew: Referee Bill Vinovich') and 'single source' in line
    assert 'crew tendencies are wired in the R21 metric layer' in line
    assert 'tendencies not sourced' not in line


def test_run_sh_and_postinactives_call_wx_and_depth():
    sh = open(os.path.join(FOOT, 'run.sh')).read()
    assert 'python wx.py' in sh
    assert 'data_refresh.py --files depth.csv.gz,snaps.csv' in sh
    src = open(os.path.join(FOOT, 'postinactives.py')).read()
    assert 'wx.py' in src and 'data_refresh.py --files depth.csv.gz,snaps.csv' in src
    gate = open(os.path.join(FOOT, 'gate.py')).read()
    assert 'wx_fresh' in gate and 'GATE FAIL: WEATHER FRESHNESS' in gate


def test_gameday_report_does_not_run_pipeline():
    src = open(os.path.join(REPO, 'code/notte/football-gameday-report/main.py')).read()
    assert 'does NOT run the projection pipeline' in src
    assert 'existing alert (a) fires' in src


def test_weather_line_not_in_game_props():
    """Weather is a separate PUBLISHED.json field and must not land in pred_lib game_props (or predictions_frozen.game_props_json)."""
    sys.path.insert(0, os.path.join(REPO, 'football-db'))
    import pred_lib as P
    weather = '- Weather: 57F at kickoff, wind 9 mph NW, PoP 10%, Mostly Cloudy; no adjustment, conditions neutral'
    d = dict(
        order=[dict(header='## Mon 8:15 PM ET | Cincinnati Bengals at Washington Commanders',
                    a='CIN', h='WAS', ko='8:15 PM ET', away='Cincinnati Bengals', home='Washington Commanders',
                    weather=weather)],
        items=[dict(game='Mon 8:15 PM ET | Cincinnati Bengals at Washington Commanders', a='CIN', h='WAS',
                    team=None, name=None, full=None,
                    lines=['- Winning margin: Cincinnati by 6.3', '- Total points: 52',
                           '- Both teams score points: yes (99%)', '- Overtime: no (3% yes)'])],
        triplet=True,
    )
    g, _lines = P.parse_game(d, 'CIN', 'WAS', team_full={'Cincinnati': 'CIN', 'Cincinnati Bengals': 'CIN',
                                                         'Washington': 'WAS', 'Washington Commanders': 'WAS'})
    assert g is not None
    assert g['pred_margin'] == 6.3 and g['pred_total'] == 52
    joined = ' | '.join(g['game_props']).lower()
    assert 'weather' not in joined
    assert all('weather' not in x.lower() for x in g['game_props'])
    assert 'weather' not in json.dumps(g['game_props']).lower()
    # The weather field itself is still present for MESSAGE.md, just not graded.
    assert d['order'][0]['weather'].startswith('- Weather:')
    # If weather had been left in item lines, parse_game would have appended it — prove that path too.
    bad = json.loads(json.dumps(d))
    bad['items'][0]['lines'] = [weather] + bad['items'][0]['lines']
    g2, _ = P.parse_game(bad, 'CIN', 'WAS', team_full={'Cincinnati': 'CIN', 'Cincinnati Bengals': 'CIN',
                                                       'Washington': 'WAS', 'Washington Commanders': 'WAS'})
    assert any('weather' in x.lower() for x in g2['game_props']), 'sanity: a Weather item line would be graded'


def test_neutral_site_without_override_is_exempt():
    venue = {'roof': 'outdoors', 'stadium': 'Wembley Stadium', 'neutral': True, 'override': False}
    assert W.needs_forecast(venue) is False
    ev = {'a': 'NYG', 'h': 'GB', 'date': '2026-10-18T13:30:00Z', 'final': False}
    ok, fails, info = W.check(now=dt.datetime(2026, 10, 18, 8, 0, tzinfo=ET), wx={'_pulled': '2026-10-18 07:00 ET'},
                              events=[ev], venues={('NYG', 'GB'): venue})
    assert ok is True and fails == []
    assert any('neutral' in x.lower() and 'not required' in x for x in info)


def test_neutral_site_with_override_still_needs_forecast():
    venue = {'roof': 'outdoors', 'stadium': 'Wembley Stadium', 'neutral': True, 'override': True, 'wx_source': 'open-meteo'}
    assert W.needs_forecast(venue) is True
    ev = {'a': 'NYG', 'h': 'GB', 'date': '2026-10-18T13:30:00Z', 'final': False}
    ok, fails, _ = W.check(now=dt.datetime(2026, 10, 18, 8, 0, tzinfo=ET), wx={'_pulled': '2026-10-18 07:00 ET'},
                           events=[ev], venues={('NYG', 'GB'): venue})
    assert ok is False and any('NOT FOUND' in f for f in fails)


def test_parse_pulled_wraps_year_at_new_year():
    now = dt.datetime(2027, 1, 1, 0, 30, tzinfo=ET)
    t = W._parse_pulled('Dec 31 23:50', now=now)
    assert t is not None and t.year == 2026 and t.month == 12 and t.day == 31
    t2 = W._parse_pulled('Jan 01 00:10', now=now)
    assert t2 is not None and t2.year == 2027 and t2.month == 1 and t2.day == 1


def test_postinact_auto_classifies_gate_fail_from_whole_log():
    """postinact_auto must find GATE FAIL in the whole log, not the last 600 characters.

    After the gate line come buffered WEATHER FRESHNESS stdout lines and about 190
    characters of trailing 'POST-INACTIVES FAIL at…' / 'FAIL postinactives.py…'.
    A tail-only search misses GATE FAIL and the run is classified as 'see log'.
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'postinact_auto', os.path.join(REPO, 'box', 'postinact_auto.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    gate_line = ('GATE FAIL: WEATHER FRESHNESS - CIN_WAS: weather.gov hourly NOT FOUND (run wx.py); '
                 'IND_HOU: weather.gov hourly NOT FOUND (run wx.py)')
    trailing = (
        'POST-INACTIVES FAIL at: .venv/bin/python gate.py (exit 1); nothing frozen\n'
        'FAIL postinactives.py --window mnf (exit 1); '
        'log=/workspace/football/postinact_auto_logs/2026w11_mnf_20261123_1835.log\n'
    )
    assert 180 <= len(trailing) <= 220  # the ~190-character trailer the review called out
    # Enough stdout after GATE FAIL that the last 600 chars do not include it.
    after = '\n'.join(f'WEATHER FRESHNESS: filler line {i} ' + ('x' * 40) for i in range(20))
    log = '\n'.join([
        'WEATHER FRESHNESS: checking CIN_WAS',
        gate_line,
        after,
        trailing.rstrip(),
    ]) + '\n'
    assert 'GATE FAIL' not in log[-600:], 'fixture must push GATE FAIL out of the 600-char tail'
    tail_gate = [x for x in log[-600:].splitlines() if x.startswith('GATE FAIL')]
    assert tail_gate == []
    gate, why, not_out = mod.classify_refreeze_log(log)
    assert gate == [gate_line]
    assert why == gate_line
    assert not_out is False

    # Inactives-not-out and generic failures still classify from the whole log.
    late = 'INACTIVES FAIL: official list not out yet\n' + trailing
    g2, why2, n2 = mod.classify_refreeze_log(late)
    assert g2 == [] and n2 is True and why2 == 'inactives not out yet'
    g3, why3, n3 = mod.classify_refreeze_log('something else went wrong\n' + trailing)
    assert g3 == [] and n3 is False and why3 == 'see log'

    src = open(os.path.join(FOOT, 'gate.py')).read()
    assert 'sys.stdout.flush()' in src
