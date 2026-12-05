"""Fix G (Dec 5 2026): the football-factor layer reaches full-distribution lines, never leaks into published lines."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard"))
import explain as EX  # noqa: E402
import full_dist as FD  # noqa: E402


def _ln(dist=True, apply=False):
    return {"game": "g", "team": "CIN", "name": "Chase Brown", "stat": "rush att", "pred_in": 10.4, "mult": 0.96, "pred": 10,
            "floor": 5, "ceiling": 15, "cap": {"lo": 0.9, "hi": 1.1}, "dist": dist, "dist_apply": apply,
            "metrics": [{"metric": "Opponent pass/run defense", "metric_id": "opp_defense", "feature": "opp_run", "input": -0.8,
                         "weight": 0.02, "shrink": 1.0, "applied": True, "covered_by": None, "delta": -0.4, "fitted_delta": -0.4,
                         "oos": 0.001, "status": "pbp"}]}


def test_dist_record_never_matches_a_published_line():
    ml = {"lines": [_ln(dist=True)]}
    assert EX.match_metric_line(ml, {"stat": "rush att", "team": "CIN", "player": "Chase Brown"}) is None
    ml = {"lines": [_ln(dist=False)]}
    assert EX.match_metric_line(ml, {"stat": "rush att", "team": "CIN", "player": "Chase Brown"}) is not None


def test_dist_factor_text_lists_factors_and_says_when_not_applied():
    row = {"game_id": "2026_13_CIN_CLE", "team": "CIN", "player": "Chase Brown", "stat": "rush att"}
    t = FD._factor_text(row, _ln(dist=True, apply=False))
    assert "football factors" in t.lower() and "NOT applied" in t
    t2 = FD._factor_text(row, _ln(dist=True, apply=True))
    assert "NOT applied" not in t2
    t3 = FD._factor_text(row, None)
    assert "did not run" in t3
