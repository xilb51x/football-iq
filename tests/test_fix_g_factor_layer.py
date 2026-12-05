"""Fix G (Dec 5 2026): the football-factor layer reaches full-distribution lines, never leaks into published lines."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard"))
import explain as EX  # noqa: E402
import full_dist as FD  # noqa: E402


def _ln(dist=True, apply=False):
    return {"info_only": not apply, "mult_info": 0.96, "game": "g", "team": "CIN", "name": "Chase Brown", "stat": "rush att", "pred_in": 10.4, "mult": 0.96 if apply else 1.0, "pred": 10,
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


def test_live_non_core_row_is_info_only_and_leaves_the_number():
    import metric_layer as ML
    feats = list(ML.FEATS)
    n = len(feats)
    W = {"beta": [0.05] * n, "mu": [0.0] * n, "sd": [1.0] * n, "shrink": [1.0] * n}
    x = {f: 1.0 for f in feats}
    state = {"version": 1, "season": 2026, "week": 13, "feats": feats, "weights": {"rush att": W},
             "rows": {"CIN|a": {"team": "CIN", "name": "Chase Brown", "x_by_stat": {"rush att": x}, "core": {"rush att": False}},
                      "CLE|b": {"team": "CLE", "name": "Quinshon Judkins", "x_by_stat": {"rush att": x}}}}
    L = ML.Live(state, 2026, 13)
    rng = {"kind": "normal", "p20": 7.0, "p50": 10.0, "p80": 13.0}
    a = L.apply("CIN", "Chase Brown", "rush att", 10.0, ctx={"range": rng, "vol_ratio": 1.0})
    assert a["info_only"] and a["mult"] == 1.0 and a["pred"] == 10 and a["mult_info"] != 1.0
    b = L.apply("CLE", "Quinshon Judkins", "rush att", 10.0, ctx={"range": rng, "vol_ratio": 1.0})   # old state rows (no 'core' map) stay applied
    assert not b.get("info_only") and b["mult"] != 1.0
