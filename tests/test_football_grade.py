"""Pure-function tests for tools/football_grade.py (no DB, no network, football metrics only)."""
import datetime as dt, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import football_grade as G

KO = dt.datetime(2026, 11, 26, 16, 30)


def cand(asof, kind="full", games=None, a="PHI", h="DAL", run=1):
    return dict(asof=asof, kind=kind, games=games, data={"items": [{"a": a, "h": h}]}, run=run, variant="old")


def test_game_final_needs_score_and_stats():
    assert G.game_final(None, 0)[0] is False
    ok, why = G.game_final(24, 5)
    assert not ok and "stats not loaded" in why
    assert G.game_final(24, 40) == (True, "final")


def test_pick_candidate_never_uses_post_kickoff_source():
    pre = cand(dt.datetime(2026, 11, 26, 12, 0), run=1)
    post = cand(dt.datetime(2026, 11, 26, 17, 0), run=2)
    assert G.pick_candidate([pre, post], "PHI", "DAL", KO)["run"] == 1
    assert G.pick_candidate([post], "PHI", "DAL", KO) is None
    assert G.pick_candidate([cand(KO)], "PHI", "DAL", KO) is None          # as-of == kickoff is refused


def test_pick_candidate_prefers_latest_then_post_inactives_and_honors_window_games():
    a = cand(dt.datetime(2026, 11, 26, 12, 0), kind="full", run=1)
    b = cand(dt.datetime(2026, 11, 26, 15, 0), kind="post_inactives", games={"PHI@DAL"}, run=2)
    c = cand(dt.datetime(2026, 11, 26, 15, 30), kind="post_inactives", games={"KC@BUF"}, run=3)
    assert G.pick_candidate([a, b, c], "PHI", "DAL", KO)["run"] == 2
    tie = cand(dt.datetime(2026, 11, 26, 15, 0), kind="full", run=4)
    assert G.pick_candidate([tie, b], "PHI", "DAL", KO)["run"] == 2


def test_rec_verdict_flags_slip_only_with_enough_lines():
    assert G.rec_verdict(0, 0) == "NO DATA"
    assert G.rec_verdict(50, 0.84).startswith("OK")
    assert G.rec_verdict(50, 0.74).startswith("SLIPPING")
    assert "small n" in G.rec_verdict(10, 0.5)
    assert "watch" in G.rec_verdict(10, 0.9)


def test_wide_miss_and_tags():
    miss = dict(stat="rec yds", floor=40, prediction=60, ceiling=90, actual=10, status="ok")
    assert G.wide_miss(miss)
    assert not G.wide_miss(dict(miss, actual=35))
    assert G.wide_miss(dict(miss, actual=140))                      # busted the ceiling by >= 50%
    assert not G.wide_miss(dict(stat="anytime TD", floor=None, prediction=1, ceiling=None, actual=0, status="ok"))
    t = G.root_cause_tags(dict(stat="rec yds", status="ok", cause_summary=""), dict(prediction=5, actual=2))
    assert t == ["volume"]
    t = G.root_cause_tags(dict(stat="rec yds", status="ok", cause_summary=""), dict(prediction=5, actual=5))
    assert t == ["efficiency"]
    assert G.root_cause_tags(dict(stat="rush yds", status="ok", cause_summary=""), None) == ["randomness"]
    t = G.root_cause_tags(dict(stat="rec yds", status="dnp_or_unmatched", cause_role=True, cause_script=True), None)
    assert t[:3] == ["missed_inactive", "stale_role", "game_script"]


def test_rate_and_wilson():
    assert G.rate([True, False, None, float("nan")]) == (0.5, 2)
    lo, hi = G.wilson(40, 50)
    assert 0.6 < lo < 0.8 < hi < 0.92
