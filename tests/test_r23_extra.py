"""r23_extra (Dec 23 2026): every rolling value comes from games before the one predicted, and nothing reads betting data."""
import os, re, sys
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import r23_extra as E  # noqa: E402


def _X():
    return pd.DataFrame({"gsis": ["a"] * 4 + ["b"] * 4, "season": [2026] * 8, "week": [1, 2, 3, 4] * 2,
                         "team": ["KC"] * 4 + ["BUF"] * 4, "opponent": ["BUF"] * 4 + ["KC"] * 4}).assign(gkey=lambda d: d.season * 100 + d.week)


def test_asof_uses_only_earlier_games():
    X = _X()
    d = pd.DataFrame({"gsis": ["a", "a", "a"], "season": [2026] * 3, "week": [1, 2, 3], "v": [10.0, 20.0, 30.0]})
    X2, cols = E._asof(X, d, "gsis", ["v"])
    a = X2[X2.gsis == "a"].set_index("week")["v_r"]
    assert pd.isna(a[1])            # nothing before week 1
    assert a[2] == 10.0             # week 1 only
    assert a[3] == 15.0             # weeks 1-2, never week 3 itself
    assert a[4] == 20.0             # weeks 1-3 carry to the upcoming week
    assert X2[X2.gsis == "b"].v_r.isna().all()
    assert list(X2.gsis) == list(X.gsis) and cols == ["v_r"]


def test_asof_rolls_eight_games():
    X = pd.DataFrame({"gsis": ["a"], "season": [2026], "week": [12], "gkey": [202612]})
    d = pd.DataFrame({"gsis": ["a"] * 11, "season": [2026] * 11, "week": list(range(1, 12)), "v": [float(i) for i in range(1, 12)]})
    X2, _ = E._asof(X, d, "gsis", ["v"])
    assert X2.v_r.iloc[0] == sum(range(4, 12)) / 8


def test_injury_report_vacated_share():
    X = _X().assign(tshare_s=[.1, .1, .1, .1, .3, .3, .3, .3], cshare_s=0.0, ashare_s=0.0, pass_att_s=0.0, n_season=[0, 1, 2, 3] * 2)
    X["team"] = "KC"
    I = pd.DataFrame({"season": [2026], "week": [4], "team": ["KC"], "gsis_id": ["b"], "report_status": ["Out"], "game_type": ["REG"],
                      "practice_status": ["Did Not Participate In Practice"]})
    X2, cols = E.g_out(X, I, {})
    w4 = X2[X2.week == 4]
    assert (w4.vac_t == 0.3).all()          # b's share before week 4 is left open for teammates
    assert (X2[X2.week < 4].vac_t == 0).all()
    assert X2[(X2.week == 4) & (X2.gsis == "b")].self_dnp.iloc[0] == 1.0


def test_no_betting_columns():
    src = open(E.__file__).read()
    assert not re.search(r"spread|total_line|moneyline|vegas|over_under|implied|odds", src, re.I)


def test_extra_stats_are_runner_stats_only():
    assert E.EXTRA_STATS == {"rush att", "rush yds", "rush+rec yds"}


def test_feats_for_adds_extra_only_for_runner_stats():
    import r23_model as R
    assert R.feats_for("rush yds", ["a"], ["x", "a"]) == ["a", "x"]
    assert R.feats_for("rec yds", ["a"], ["x"]) == ["a"]
    assert R.feats_for("pass yds", ["a"], ["x"]) == ["a"]
    assert R.feats_for("rush yds", ["a"], None) == ["a"]
