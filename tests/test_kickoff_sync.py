"""kickoff_sync.py (Dec 11 2026, P0): ESPN kickoff -> kickoff_overrides.json for flex moves (Week 14 KC@CIN)."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'football'))
import kickoff_sync as K  # noqa: E402
import weekly_schedule as WS  # noqa: E402

ET = ZoneInfo('America/New_York')


def sb(*games):
    return {'events': [{'date': d, 'competitions': [{'competitors': [
        {'homeAway': 'home', 'team': {'abbreviation': h}}, {'homeAway': 'away', 'team': {'abbreviation': a}}],
        'status': {'type': {'completed': False}}}]} for a, h, d in games]}


def test_flexed_game_is_detected_and_written():
    ev = WS.events_from_scoreboard(sb(('KC', 'CIN', '2026-12-13T18:00Z'), ('LAR', 'SF', '2026-12-13T21:25Z')))
    sched = {'2026_14_KC_CIN': ('2026-12-13', '16:25'), '2026_14_LA_SF': ('2026-12-13', '16:25')}
    diffs = K.diff_kickoffs(ev, sched, 2026, 14)
    assert diffs == [('2026_14_KC_CIN', ('2026-12-13', '13:00'), ('2026-12-13', '16:25'))]
    doc = {'games': {}}
    assert K.merge_overrides(doc, diffs, dt.datetime(2026, 12, 11, 9, tzinfo=ET)) == ['2026_14_KC_CIN']
    e = doc['games']['2026_14_KC_CIN']
    assert (e['gameday'], e['gametime'], e['was']) == ('2026-12-13', '13:00', '2026-12-13 16:25')
    assert 'ESPN' in e['source']


def test_existing_matching_override_is_left_alone_and_unknown_games_skipped():
    ev = WS.events_from_scoreboard(sb(('KC', 'CIN', '2026-12-13T18:00Z'), ('XXX', 'YYY', '2026-12-13T18:00Z')))
    diffs = K.diff_kickoffs(ev, {'2026_14_KC_CIN': ('2026-12-13', '16:25')}, 2026, 14)
    doc = {'games': {'2026_14_KC_CIN': {'gameday': '2026-12-13', 'gametime': '13:00', 'source': 'manual'}}}
    assert K.merge_overrides(doc, diffs, dt.datetime(2026, 12, 11, tzinfo=ET)) == []
    assert doc['games']['2026_14_KC_CIN']['source'] == 'manual'


def test_espn_failure_exits_2_and_writes_nothing(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise OSError('down')
    monkeypatch.setattr(WS, 'fetch_scoreboard', boom)
    ov = tmp_path / 'ov.json'
    ov.write_text(json.dumps({'games': {}}))
    sc = tmp_path / 'sched.csv'
    sc.write_text('game_id,season,week,gameday,gametime\n2026_14_KC_CIN,2026,14,2026-12-13,16:25\n')
    assert K.main(['--season', '2026', '--week', '14', '--sched', str(sc), '--overrides', str(ov)]) == 2
    assert 'KICKOFF SYNC FAIL' in capsys.readouterr().out
    assert json.loads(ov.read_text()) == {'games': {}}


def test_main_writes_override_from_sched(tmp_path, monkeypatch):
    monkeypatch.setattr(WS, 'fetch_scoreboard', lambda s, w: (14, WS.events_from_scoreboard(sb(('KC', 'CIN', '2026-12-13T18:00Z')))))
    ov = tmp_path / 'ov.json'
    ov.write_text(json.dumps({'_doc': 'x', 'games': {}}))
    sc = tmp_path / 'sched.csv'
    sc.write_text('game_id,season,week,gameday,gametime\n2026_14_KC_CIN,2026,14,2026-12-13,16:25\n2026_13_A_B,2026,13,2026-12-06,13:00\n')
    assert K.main(['--season', '2026', '--week', '14', '--sched', str(sc), '--overrides', str(ov)]) == 0
    d = json.loads(ov.read_text())
    assert d['games']['2026_14_KC_CIN']['gametime'] == '13:00' and d['_doc'] == 'x'


def test_committed_overrides_include_week14_kc_cin_and_freeze_watch_config_exists():
    d = json.load(open(os.path.join(ROOT, 'football-db', 'kickoff_overrides.json')))
    assert d['games']['2026_14_KC_CIN']['gametime'] == '13:00'
    assert os.path.getsize(os.path.join(ROOT, 'football', 'freeze_watch.json')) > 0


def test_publish_workflow_overlays_code_config_and_applies_kickoffs():
    y = open(os.path.join(ROOT, '.github', 'workflows', 'football-publish.yml')).read()
    assert 'for f in football/*.json' in y
    assert 'football-db/kickoff_overrides.json' in y and 'kickoff_sync.py' in y and 'apply_kickoff_overrides.py' in y
    r = open(os.path.join(ROOT, 'box', 'publish_runner.sh')).read()
    assert r.index('data_refresh.py') < r.index('apply_kickoff_overrides.py')


def test_publish_overlay_ships_backtest_grading_for_verify():
    y = open(os.path.join(ROOT, '.github', 'workflows', 'football-publish.yml')).read()
    assert 'cp -f backtest/grading.py /workspace/football/backtest/grading.py' in y
    assert os.path.exists(os.path.join(ROOT, 'backtest', 'grading.py'))


def test_refresh_scratch_copy_is_posix_and_requires_grading():
    s = open(os.path.join(ROOT, 'football', 'refresh_changed.py')).read()
    assert 'if compgen' not in s and 'for f in {root}/backtest/*.py' in s
    assert 'backtest/grading.py ]' in s
