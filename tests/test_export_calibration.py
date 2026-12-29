"""export_slate.calibration cal v2 (Dec 21 2026): p_pred ignores lines whose prediction is 0 (they always hit)."""
import os
import sys

import pytest

duckdb = pytest.importorskip('duckdb')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'dashboard'))
import export_slate as E  # noqa: E402


def make_db(rows):
    con = duckdb.connect(':memory:')
    con.execute("""create table prediction_grades (game_id varchar, model_version varchar, pred_id varchar, kind varchar,
                   is_test boolean, player varchar, stat varchar, season int, week int, floor double, prediction double,
                   floor_hit int, pred_hit int, above_ceiling int)""")
    con.execute("create table predictions_frozen (pred_id varchar, created_at_et timestamp)")
    for i, (stat, floor, pred, fh, ph, ac) in enumerate(rows):
        g = f'2026_14_G{i % 7}'
        con.execute("insert into prediction_grades values (?, 'v1', ?, 'line', false, ?, ?, 2026, 14, ?, ?, ?, ?, ?)",
                    [g, f'{g}|v1', f'P{i}', stat, floor, pred, fh, ph, ac])
    con.execute("insert into predictions_frozen select distinct pred_id, timestamp '2026-12-13 12:00' from prediction_grades")
    return con


def int_rows(n_zero=44, n_one=70, hit_one=36):
    """Week 15's INT shape: predicted 0 always 'hits'; predicted 1 hits about half the time."""
    rows = [('INT', 0, 0, 1, 1, 0) for _ in range(n_zero)]
    rows += [('INT', 0, 1, 1, 1 if k < hit_one else 0, 0) for k in range(n_one)]
    return rows


def test_int_p_pred_ignores_zero_predictions():
    cal = E.calibration(make_db(int_rows()), 2026, 15, 30)['INT']
    assert cal['source'] == 'graded' and cal['n'] == 114
    assert cal['p_pred'] == pytest.approx(36 / 70, abs=1e-4)   # 0.5143, not the pooled 80/114 = 0.7018


def test_falls_back_to_pooled_when_too_few_positive_predictions():
    cal = E.calibration(make_db(int_rows(n_zero=40, n_one=20, hit_one=10)), 2026, 15, 30)['INT']
    assert cal['p_pred'] == pytest.approx(50 / 60, abs=1e-4)   # only 20 lines predicted > 0 (< 30): old pooled share


def test_yardage_stat_without_zero_predictions_is_unchanged():
    rows = [('rec yds', 10, 40, 1, 1 if k % 3 else 0, 0) for k in range(60)]
    cal = E.calibration(make_db(rows), 2026, 15, 30)['rec yds']
    assert cal['p_pred'] == pytest.approx(40 / 60, abs=1e-4)


def test_export_version_bumped():
    assert E.EXPORT_VERSION.startswith('2026.12.28-stakes1')   # stakes export; chance v2 export keeps cal v2 for lines without chance_at
