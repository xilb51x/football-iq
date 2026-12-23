import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import r23_model as R

ST = dict(season=2026, week=15, stats=R.KEEP_STATS, rows=[
    dict(team="KC", gsis="00-1", name="Isiah Pacheco", player="I.Pacheco", stats={"rush att": 14.2, "rush yds": 61.0}),
    dict(team="KC", gsis="00-2", name="Travis Kelce", player="T.Kelce", stats={"receptions": 5.1, "rec yds": 52.3}),
    dict(team="BUF", gsis="00-3", name="Josh Allen", player="J.Allen", stats={"rush att": 6.0}),
    dict(team="BUF", gsis="00-4", name="Jack Allen", player="J.Allen", stats={"rush att": 3.0})])


def test_lookup_by_full_or_short_name():
    L = R.Live(ST, 2026, 15)
    assert L.ok
    assert L.pred("KC", "Isiah Pacheco", "rush att") == 14.2
    assert L.pred("KC", "T.Kelce", "rec yds") == 52.3
    assert L.pred("KC", "Travis Kelce", "INT") is None           # not a keep stat
    assert L.pred("KC", "Travis Kelce", "pass yds") is None      # keep stat (r23-2), but no row for him
    assert L.pred("NYJ", "Travis Kelce", "rec yds") is None      # wrong team


def test_ambiguous_names_fail_closed():
    L = R.Live(ST, 2026, 15)
    assert L.pred("BUF", "Josh Allen", "rush att") is None       # J. Allen twice on BUF -> no guess


def test_stale_week_off():
    assert not R.Live(ST, 2026, 16).ok and "week 15" in R.Live(ST, 2026, 16).reason
    assert not R.Live(None, 2026, 15).ok


def test_stats_flag_narrows():
    L = R.Live(ST, 2026, 15, stats=["rec yds"])
    assert L.pred("KC", "Isiah Pacheco", "rush att") is None and L.pred("KC", "Travis Kelce", "rec yds") == 52.3


def test_upcoming_week_from_schedule():
    import pandas as pd
    s = pd.DataFrame(dict(season=[2026] * 4, week=[14, 14, 15, 16], game_type=["REG"] * 4, result=[3, -7, None, None]))
    assert R.upcoming_week(s, 2026) == (2026, 15)


def test_qb_stats_are_keep_stats():   # r23-2 (Dec 22 2026)
    assert {"pass att", "completions", "pass yds"} <= set(R.KEEP_STATS)
    st = dict(ST, stats=R.KEEP_STATS, rows=ST["rows"] + [dict(team="KC", gsis="00-5", name="Patrick Mahomes", player="P.Mahomes", stats={"pass yds": 241.5})])
    assert R.Live(st, 2026, 15).pred("KC", "P.Mahomes", "pass yds") == 241.5
