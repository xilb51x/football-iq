"""game_isolate.py: one game's failure drops that game only (Week 15 JAX outage, Dec 20 2026)."""
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import game_isolate as GI  # noqa: E402

W15_1PM = [('JAX', 'HOU'), ('CIN', 'CAR'), ('CLE', 'NYG'), ('BAL', 'PIT'), ('IND', 'TEN'), ('MIA', 'GB'), ('NO', 'TB')]


def order(tmp_path, games, extra=None):
    p = tmp_path / 'order.json'
    o = {'pulled': '2026-12-20 11:30', 'postinactives_window': '1pm',
         'events': [{'a': a, 'h': h, 'final': False, 'eid': str(i)} for i, (a, h) in enumerate(games)]}
    o.update(extra or {})
    p.write_text(json.dumps(o))
    return str(p)


def runner(path, bad_teams=(), bad_step='qb_reconfirm.py', combo_fail=False, calls=None):
    """Fake step runner: bad_step fails whenever order.json holds a game with a bad team."""
    def run(cmd):
        teams = {t for e in json.load(open(path))['events'] for t in (e['a'], e['h'])}
        if calls is not None:
            calls.append((cmd, sorted(teams)))
        if bad_step in cmd and teams & set(bad_teams):
            return 1
        if combo_fail and 'gen.py' in cmd and len(teams) > 2:
            return 1
        return 0
    return run


def test_all_games_pass_runs_once(tmp_path):
    p = order(tmp_path, W15_1PM)
    calls = []
    kept, dropped = GI.run_isolated(['qb_reconfirm.py --window 1pm', 'stale_qb_check.py --strict'], p, runner(p, calls=calls), log=lambda *_: None)
    assert kept == W15_1PM and dropped == []
    assert len(calls) == 2  # no per-game probing when the whole window passes


def test_week15_jax_qb_failure_drops_only_jax(tmp_path):
    p = order(tmp_path, W15_1PM)
    steps = ['qb_reconfirm.py --window 1pm', 'stale_qb_check.py --strict', 'inactives_fetch.py --window 1pm --min 3']
    kept, dropped = GI.run_isolated(steps, p, runner(p, bad_teams={'JAX'}, bad_step='stale_qb_check.py'), log=lambda *_: None)
    assert kept == W15_1PM[1:]
    assert dropped == [{'game': 'JAX@HOU', 'step': 'stale_qb_check.py --strict', 'rc': 1}]
    # order.json is left holding the kept games, so gate/gen/freeze only see those
    left = [(e['a'], e['h']) for e in json.load(open(p))['events']]
    assert left == W15_1PM[1:]
    assert json.load(open(p))['postinactives_window'] == '1pm'  # other keys kept


def test_christmas_fri_window_inactives_not_out_for_later_games(tmp_path):
    fri = [('GB', 'CHI'), ('BUF', 'DEN'), ('LA', 'SEA')]  # 1:00, 4:30, 8:15 PM ET, all window "fri"
    p = order(tmp_path, fri)
    kept, dropped = GI.run_isolated(['inactives_fetch.py --window fri --min 3'], p,
                                    runner(p, bad_teams={'BUF', 'DEN', 'LA', 'SEA'}, bad_step='inactives_fetch.py'), log=lambda *_: None)
    assert kept == [('GB', 'CHI')]
    assert [d['game'] for d in dropped] == ['BUF@DEN', 'LA@SEA']


def test_failure_only_together_stops_the_run(tmp_path):
    p = order(tmp_path, W15_1PM[:4])
    with pytest.raises(GI.IsolationFail, match='every game passes on its own'):
        GI.run_isolated(['gate.py', 'gen.py'], p, runner(p, combo_fail=True), log=lambda *_: None)
    assert len(json.load(open(p))['events']) == 4  # order.json restored


def test_every_game_failing_stops_the_run(tmp_path):
    p = order(tmp_path, W15_1PM[:3])
    with pytest.raises(GI.IsolationFail, match='every game fails'):
        GI.run_isolated(['qb_reconfirm.py'], p, runner(p, bad_teams={'JAX', 'CIN', 'CLE'}), log=lambda *_: None)


def test_single_game_failure_stops_the_run(tmp_path):
    p = order(tmp_path, [('JAX', 'DAL')])
    with pytest.raises(GI.IsolationFail, match='only game'):
        GI.run_isolated(['qb_reconfirm.py'], p, runner(p, bad_teams={'JAX'}), log=lambda *_: None)


def test_empty_order_is_a_no_op(tmp_path):
    p = order(tmp_path, [])
    assert GI.run_isolated(['qb_reconfirm.py'], p, runner(p), log=lambda *_: None) == ([], [])


def test_record_drops_alert_lines_and_waits(tmp_path):
    txt, js = str(tmp_path / 'd.txt'), str(tmp_path / 'd.json')
    n = GI.record_drops('week 16 window fri', [
        {'game': 'BUF@DEN', 'step': '.venv/bin/python inactives_fetch.py --window fri', 'rc': 1, 'alert': False, 'why': '210 min to kickoff'},
        {'game': 'JAX@DAL', 'step': '.venv/bin/python stale_qb_check.py --strict', 'rc': 1, 'alert': True, 'why': '60 min to kickoff'},
    ], out_txt=txt, out_json=js)
    assert n == 1
    lines = open(txt).read().splitlines()
    assert lines == ['week 16 window fri: JAX@DAL not refreshed (stale_qb_check.py failed for this game; 60 min to kickoff); previous numbers kept']
    rows = json.load(open(js))
    assert [r['game'] for r in rows] == ['BUF@DEN', 'JAX@DAL'] and rows[0]['context'] == 'week 16 window fri'
    GI.record_drops('week 16 refresh injury', [{'game': 'NYG@DET', 'step': 'gen.py', 'rc': 1}], out_txt=txt, out_json=js)
    assert len(json.load(open(js))) == 3 and len(open(txt).read().splitlines()) == 2


def test_step_name():
    assert GI.step_name('.venv/bin/python qb_reconfirm.py --window 1pm') == 'qb_reconfirm.py'
    assert GI.step_name('rm -rf build && mkdir -p build') == 'rm -rf build && mkdir -p build'


def test_postinactives_and_refresh_use_isolation():
    src = open(os.path.join(REPO, 'football', 'postinactives.py')).read()
    assert 'GI.run_isolated' in src and "isolate([x for x in pre if any(t in x for t in TEAM_STEPS)],'QB/inactives')" in src
    assert "isolate(iso,'gate/gen')" in src and 'POST-INACTIVES v2.0' in src
    src = open(os.path.join(REPO, 'football', 'refresh_changed.py')).read()
    assert 'GI.run_isolated(iso' in src and 'REFRESH OK v2.0' in src
    wf = open(os.path.join(REPO, '.github', 'workflows', 'football-publish.yml')).read()
    assert 'Alert games not refreshed (rest of the slate published)' in wf


def test_cut_last_window_keeps_only_refreshed_games(tmp_path):
    p = tmp_path / 'last_window.json'
    p.write_text(json.dumps({'window': 'fri', 'pulled': '2026-12-25 11:35', 'games': [['GB', 'CHI'], ['BUF', 'DEN']],
                             'teams': ['BUF', 'CHI', 'DEN', 'GB'], 'sources': {'GB': 'x', 'CHI': 'y', 'BUF': 'z', 'DEN': 'w'}}))
    assert GI.cut_last_window(str(p), [('GB', 'CHI')])
    d = json.load(open(p))
    assert d['games'] == [['GB', 'CHI']] and d['teams'] == ['CHI', 'GB'] and set(d['sources']) == {'GB', 'CHI'}
    assert d['window'] == 'fri'
    assert not GI.cut_last_window(str(tmp_path / 'missing.json'), [])
