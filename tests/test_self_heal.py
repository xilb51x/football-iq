"""tools/self_heal.py: failure -> relay task (no network)."""
import os, sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'tools'))
import self_heal as H

LOG = """2026-12-31T01:06:01.1Z ##[group]Run python3 football/weekly_schedule.py
2026-12-31T01:06:02.1Z Traceback (most recent call last):
2026-12-31T01:06:02.2Z   File "football/weekly_schedule.py", line 125, in fixed_slot
2026-12-31T01:06:02.3Z     return int(hour), int(minute)
2026-12-31T01:06:02.4Z ValueError: invalid literal for int() with base 10: '*/2'
2026-12-31T01:06:02.5Z ##[error]Process completed with exit code 1.
2026-12-31T01:06:02.6Z token ghp_abcdefghijklmnopqrstuvwxyz0123456789 leaked
"""


def test_error_lines_keep_the_traceback_and_cut_secrets():
    out = H.error_lines(LOG)
    assert out[0] == 'Traceback (most recent call last):'
    assert any("invalid literal for int()" in l for l in out)
    assert not any('ghp_' in l for l in out)
    assert all(not l.startswith('2026-') for l in out)


def test_numbering_and_one_open_task_per_workflow_per_day():
    names = [('inbox', '221-x.md'), ('outbox', '219-y.md'), ('outbox', 'ring-r1-grok.md'),
             ('inbox', '200-selfheal-football-weekly-20261231.md')]
    assert H.next_number(names) == 222
    assert H.open_task_for(names, 'selfheal-football-weekly-20261231') == '200-selfheal-football-weekly-20261231.md'
    names.append(('outbox', '200-selfheal-football-weekly-20261231.md'))
    assert H.open_task_for(names, 'selfheal-football-weekly-20261231') is None


def test_task_routes_auto_dev_with_reply_path():
    meta = {'workflow': 'football-weekly', 'run_id': '52', 'url': 'https://github.com/x/y/actions/runs/52',
            'sha': 'abcdef1234', 'event': 'schedule', 'when': 'Thu Dec 31 2026 9:40 AM ET'}
    t = H.task_text(222, 'selfheal-football-weekly-20261231', meta, [('decide', ['Decide'], ['ValueError: boom'])])
    lines = t.splitlines()
    assert lines[0] == '# 222 - Self-heal: football-weekly failed'
    assert 'TO: auto' in lines and 'ROLE: dev' in lines and not any(l.startswith('LOCK:') for l in lines)
    assert 'outbox/222-selfheal-football-weekly-20261231.md' in lines
    assert 'ValueError: boom' in t and 'Bearer' not in t
