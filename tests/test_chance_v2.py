"""dashboard/chance_v2.py (chance v2.0, Dec 21 2026)."""
import math, os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dashboard"))
import chance_v2 as C  # noqa: E402

HDR = "player_display_name,season,week,season_type,receptions,receiving_yards,carries,rushing_yards\n"


def hist(rows):
    return C.load_history([HDR + "\n".join(rows) + "\n"])


def test_recent_weights_newest_games_and_last_season_half():
    h = hist(["A Player,2026,1,REG,2,20,0,0", "A Player,2026,2,REG,8,80,0,0", "A Player,2026,3,REG,9,90,0,0"])
    r = C.recent(h, "A Player", "receptions", 2026, 3)          # games before week 3 only
    w1, w2 = 0.5 ** (1 / C.HALF_LIFE), 1.0                       # week 2 is newest
    assert r == pytest.approx((2 * w1 + 8 * w2) / (w1 + w2))
    h2 = hist(["A Player,2025,17,REG,10,0,0,0", "A Player,2026,1,REG,0,0,0,0"])
    r2 = C.recent(h2, "A Player", "receptions", 2026, 2)
    k = 0.5 ** (1 / C.HALF_LIFE) * C.PREV_SEASON_W
    assert r2 == pytest.approx(10 * k / (1 + k))
    assert C.recent(h, "Nobody", "receptions", 2026, 3) is None
    assert C.recent(hist(["A Player,2026,1,POST,9,0,0,0"]), "A Player", "receptions", 2026, 5) is None


def test_rush_rec_yds_adds_both_and_names_match_loosely():
    h = hist(["Kenneth Walker III,2026,1,REG,3,30,15,70"])
    assert C.recent(h, "Kenneth Walker", "rush+rec yds", 2026, 2) == pytest.approx(100)


def test_center_blends_half_and_falls_back_to_prediction():
    assert C.center(10, 20) == pytest.approx(15)
    assert C.center(10, None) == 10


def graded(n, stat="receptions", pred=4, actuals=(2, 3, 4, 5, 6)):
    return [dict(season=2026, week=5, player=f"P{i}", stat=stat, prediction=pred, actual=actuals[i % len(actuals)]) for i in range(n)]


def test_ladder_is_non_increasing_and_ends_at_one_percent():
    res = C.residuals(graded(50), {})
    lad = C.ladder(res["receptions"], 4.0, "receptions")
    ps = [p for _, p in lad]
    assert lad[0][0] == 1 and all(b[0] - a[0] == 1 for a, b in zip(lad, lad[1:]))
    assert all(b <= a + 1e-12 for a, b in zip(ps, ps[1:]))
    assert ps[-1] <= 0.01 and ps[0] >= 0.95
    # 2,3,4,5,6 around a center of 4: about 3 in 5 reach 4 (each result spread over +-0.5)
    assert C.p_at_least(res["receptions"], 4.0, 4) == pytest.approx((30 + 0.5) / 51, abs=1e-9)
    yd = C.ladder(C.residuals(graded(40, "rec yds", 40, (20, 35, 40, 55, 70)), {})["rec yds"], 40.0, "rec yds")
    assert yd[0][0] == 5 and yd[1][0] == 10


def test_attach_skips_td_missing_prediction_and_thin_stats():
    lines = [dict(stat="receptions", player="P", prediction=4), dict(stat="anytime TD", player="P", prediction=None, td_prob=.3),
             dict(stat="receptions", player="Q", prediction=None), dict(stat="rec yds", player="P", prediction=40)]
    n = C.attach(lines, graded(40), {"x": []}, 2026, 6, log=lambda *_: None)
    assert n == 1 and "chance_at" in lines[0] and lines[0]["chance_center"] == 4
    assert all("chance_at" not in l for l in lines[1:])        # TD, no prediction, rec yds has under MIN_GRADED graded


def test_attach_is_off_without_history():
    lines = [dict(stat="receptions", player="P", prediction=4)]
    assert C.attach(lines, graded(40), {}, 2026, 6, log=lambda *_: None) == 0 and "chance_at" not in lines[0]


def test_no_market_words_in_new_keys():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football-db"))
    from no_market_guard import banned
    assert not any(banned(k) for k in ("chance_at", "chance_center", "chance_model"))


def test_graded_from_db_one_version_per_game():
    duckdb = pytest.importorskip("duckdb")
    con = duckdb.connect()
    con.execute("""create table prediction_grades (game_id varchar, model_version varchar, pred_id varchar, kind varchar,
                   is_test boolean, player varchar, floor_hit boolean, season int, week int, stat varchar, prediction double, actual double)""")
    con.execute("create table predictions_frozen (pred_id varchar, created_at_et timestamp)")
    con.execute("""insert into prediction_grades values
      ('G1','v1','a','line',false,'P',true,2026,5,'receptions',4,5),
      ('G1','v1_post_inactives','b','line',false,'P',true,2026,5,'receptions',3,5),
      ('G2','v1','c','line',true,'P',true,2026,5,'receptions',4,5),
      ('G3','v1','d','line',false,'P',true,2026,6,'receptions',4,5)""")
    rows = C.graded_from_db(con, 2026, 6)
    assert [(r["prediction"], r["week"]) for r in rows] == [(3, 5)]


HDR_TD = "player_display_name,season,week,season_type,position_group,carries,targets,rushing_tds,receiving_tds\n"


def test_td_lambda_uses_position_rates_and_his_tds():
    h = C.load_history([HDR_TD + "\n".join([
        "Runner One,2026,1,REG,RB,20,2,2,0", "Runner One,2026,2,REG,RB,20,2,0,0",
        "Pass Man,2026,1,REG,QB,5,0,1,0", "Pass Man,2026,2,REG,QB,3,0,0,0",
        "Wide Out,2026,1,REG,WR,0,10,0,1", "Wide Out,2026,2,REG,WR,0,10,0,0"]) + "\n"])
    rates = C.td_rates(h, 2026, 3)
    assert rates["RB"] == pytest.approx((2 / 40, 0 / 4))
    assert rates["QB"] == pytest.approx((1 / 8, 0))
    lam = C.td_lambda(h, "Runner One", 2026, 3, rates)
    k = 0.5 ** (1 / C.HALF_LIFE)
    car, td = (20 + 20 * k) / (1 + k), (0 + 2 * k) / (1 + k)
    assert lam == pytest.approx(C.TD_WEIGHT * td + (1 - C.TD_WEIGHT) * (0.05 * car))
    assert C.td_lambda(h, "Nobody", 2026, 3, rates) is None
    assert C.td_lambda(h, "Pass Man", 2026, 3, rates) > 0.2     # a running QB is not ~1%


def test_td_at_least_is_poisson_tail():
    assert C.td_at_least(0.5, 1) == pytest.approx(1 - math.exp(-0.5))
    assert C.td_at_least(0.5, 2) == pytest.approx(1 - math.exp(-0.5) * 1.5)
    assert C.td_at_least(1e-6, 1) == 0.01 and C.td_at_least(50, 1) == 0.99


def test_attach_gives_anytime_td_a_1_to_3_ladder():
    h = C.load_history([HDR_TD + "Runner One,2026,1,REG,RB,20,2,2,0\n"])
    lines = [dict(stat="anytime TD", player="Runner One", td_prob=0.2)]
    C.attach(lines, [], h, 2026, 2, log=lambda *_: None)
    lad = lines[0]["chance_at"]
    assert [x for x, _ in lad] == [1, 2, 3] and lad[0][1] > lad[1][1] > lad[2][1]


def test_td_blends_half_with_the_models_td_prob():
    h = C.load_history([HDR_TD + "Runner One,2026,1,REG,RB,20,2,2,0\n"])
    a = [dict(stat="anytime TD", player="Runner One")]
    b = [dict(stat="anytime TD", player="Runner One", td_prob=0.5)]
    C.attach(a, [], h, 2026, 2, log=lambda *_: None)
    C.attach(b, [], h, 2026, 2, log=lambda *_: None)
    assert b[0]["chance_center"] == pytest.approx(0.5 * math.log(2) + 0.5 * a[0]["chance_center"], abs=2e-3)


# ---- 2.2 (Dec 22 2026): spread from R23 every-week history
def test_r23_table_only_when_strictly_before_this_week():
    r23 = {"through": [2026, 15], "table": {"rec yds": [[0.1, 0.2, 30.0]], "bogus": [[1, 1, 1]]}}
    assert C.r23_table(r23, 2026, 16) == {"rec yds": [(0.1, 0.2, 30.0)]}
    assert C.r23_table(r23, 2026, 15) is None          # history must end before the week being priced (no look-ahead)
    assert C.r23_table(None, 2026, 16) is None and C.r23_table({"through": [2026, 1]}, 2026, 16) is None


def test_attach_uses_r23_table_and_falls_back_per_stat():
    h = hist(["A Player,2026,1,REG,5,50,0,0", "A Player,2026,2,REG,5,50,0,0"])
    wide = [[u / 10.0, 0.05, 50.0] for u in range(-30, 31)]        # wide misses -> lower chance at 60
    r23 = {"through": [2026, 2], "table": {"rec yds": wide, "receptions": wide[:5]}}   # receptions too thin -> our graded lines
    tight = [dict(season=2026, week=1, player="A Player", stat=s, prediction=p, actual=p) for s, p in (("rec yds", 50), ("receptions", 5)) for _ in range(40)]
    a = [dict(player="A Player", stat="rec yds", prediction=50), dict(player="A Player", stat="receptions", prediction=5)]
    b = [dict(x) for x in a]
    logs = []
    C.attach(a, tight, h, 2026, 3, log=logs.append)
    C.attach(b, tight, h, 2026, 3, log=lambda *_: None, r23=r23)
    p = lambda l, x: dict(l["chance_at"])[x]
    assert p(b[0], 60) != p(a[0], 60)                                    # rec yds spread came from the R23 table
    assert b[1]["chance_at"] == a[1]["chance_at"]                          # receptions kept our graded lines
    assert any("graded lines" in str(m) for m in logs)
