"""grade_catchup.py (Dec 11 2026, P0): dispatch football-grade for final games that were never graded (Week 14 TNF)."""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'football'))
import grade_catchup as G  # noqa: E402
import weekly_schedule as WS  # noqa: E402

UTC = dt.timezone.utc


def ev(a, h, ko, final=True):
    return {'away': a, 'home': h, 'kickoff_et': ko.astimezone(WS.ET), 'final': final}


NOW = dt.datetime(2026, 12, 11, 19, 0, tzinfo=UTC)
TNF = dt.datetime(2026, 12, 11, 1, 15, tzinfo=UTC)   # Thu Dec 10 8:15 PM ET


def test_tnf_final_and_ungraded_is_due():
    events = [ev('MIN', 'NE', TNF), ev('KC', 'CIN', dt.datetime(2026, 12, 13, 18, tzinfo=UTC), final=False)]
    assert G.due_games(events, [], 2026, 14, NOW) == [('2026_14_MIN_NE', 'MIN@NE')]
    assert G.due_games(events, ['2026_14_MIN_NE'], 2026, 14, NOW) == []


def test_too_soon_and_too_old_games_wait_or_drop():
    assert G.due_games([ev('MIN', 'NE', NOW - dt.timedelta(hours=2))], [], 2026, 14, NOW) == []
    assert G.due_games([ev('MIN', 'NE', NOW - dt.timedelta(hours=200))], [], 2026, 14, NOW) == []


def test_recent_or_running_grade_run_blocks_dispatch():
    assert 'in_progress' in G.recent_grade_run([{'id': 1, 'status': 'in_progress', 'created_at': '2026-12-11T10:00:00Z'}], NOW)
    assert 'min ago' in G.recent_grade_run([{'id': 2, 'status': 'completed', 'created_at': '2026-12-11T18:30:00Z'}], NOW)
    assert G.recent_grade_run([{'id': 3, 'status': 'completed', 'created_at': '2026-12-11T10:00:00Z'}], NOW) is None


def test_main_checks_current_and_previous_week_and_writes_outputs(tmp_path, monkeypatch, capsys):
    mnf = dt.datetime(2026, 12, 8, 1, 15, tzinfo=UTC)
    boards = {15: [], 14: [ev('MIN', 'NE', TNF)], 13: [ev('PIT', 'JAX', mnf)]}
    monkeypatch.setattr(WS, 'fetch_scoreboard', lambda s, w: (w, boards[w]))
    monkeypatch.setattr(G.dt, 'datetime', type('D', (dt.datetime,), {'now': staticmethod(lambda tz=None: NOW)}))
    d = tmp_path / 'graded'
    d.mkdir()
    (d / 'week13.json').write_text(json.dumps({'graded_game_ids': ['2026_13_PIT_JAX']}))
    out = tmp_path / 'gho'
    monkeypatch.setenv('GITHUB_OUTPUT', str(out))
    assert G.main(['--season', '2026', '--week', '14', '--summary-dir', str(d)]) == 0
    assert 'DISPATCH week=14 games=MIN@NE' in capsys.readouterr().out
    assert 'dispatch=true' in out.read_text() and 'games=MIN@NE' in out.read_text()


def test_weekly_workflow_has_grade_catchup_job():
    y = open(os.path.join(ROOT, '.github', 'workflows', 'football-weekly.yml')).read()
    assert 'grade_catchup:' in y and 'grade_catchup.py' in y and 'football-grade.yml/dispatches' in y
    assert 'actions: write' in y
