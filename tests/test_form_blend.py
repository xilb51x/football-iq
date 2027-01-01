"""form blend 1.0 (football/r23_model.py): pure blend toward recent form. Run: python3 -m pytest -q tests/test_form_blend.py"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import r23_model as R


def test_blend_math():
    # pred 14, last 3 avg 20, season avg 16, a 0.8, w3 0.25 -> recent 17, new 14 + 0.8*3 = 16.4
    assert math.isclose(R.form_blend(14, 20, 16, 0.8, 0.25), 16.4)


def test_missing_form_keeps_prediction():
    assert R.form_blend(14, None, 16, 0.8, 0.25) == 14
    assert R.form_blend(14, float("nan"), 16, 0.8, 0.25) == 14


def test_never_negative():
    assert R.form_blend(2, 0, 0, 1.0, 1.0) == 0.0


def test_only_four_stats():
    assert set(R.FORM_BLEND) == {"rush att", "rush yds", "completions", "pass att"}
    assert R.FORM_BLEND_VERSION == "1.0"
