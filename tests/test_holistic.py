"""Holistic model 1.0 (backtest/holistic): chance math and walk-forward order on small made-up data."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backtest", "holistic"))
import model as MO

def test_version():
    assert MO.HOLISTIC_VERSION == "1.0"

def test_oos_chance_uses_only_earlier_weeks():
    R = pd.DataFrame({"week": [1] * 300 + [2] * 300, "h_z": [0.0] * 300 + [5.0] * 300})
    rows = pd.DataFrame({"h_med": [10.0], "h_sp": [2.0]})
    # earlier misses were all 0, so a line just under the median is always reached and one above never is
    assert MO.p_at_least_oos(R, "rec yds", 2, rows, [9.0])[0] == 1.0
    assert MO.p_at_least_oos(R, "rec yds", 2, rows, [12.0])[0] == 0.0
    assert MO.p_at_least_oos(R, "rec yds", 1, rows, [9.0]) is None       # no earlier weeks yet

def test_poisson_stats_have_no_oos_pool():
    R = pd.DataFrame({"week": [1] * 300, "h_z": [0.0] * 300})
    assert MO.p_at_least_oos(R, "anytime TD", 2, pd.DataFrame({"h_med": [0.5], "h_sp": [1.0]}), [1]) is None

def test_walk_forward_never_trains_on_test_week():
    rng = np.random.default_rng(0); n = 1200
    F = pd.DataFrame({"week": np.repeat(np.arange(1, 7), n // 6), "targets_avg": 5.0, "carries_avg": 0.0, "attempts_avg": 0.0,
                      "pos": 2.0, "x": rng.normal(size=n)})
    F["y_receptions"] = 3 + 2 * F.x + rng.normal(size=n) * 0.1
    res, models, cols = MO.walk_forward(F, [5, 6], ["receptions"])
    assert "x" in cols and "week" not in cols
    assert set(res["receptions"].week) == {5, 6}
    assert abs(res["receptions"].h_z.median()) < 1
