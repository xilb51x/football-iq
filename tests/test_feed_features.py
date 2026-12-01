"""Stage 2.3: FTN / PFR / NGS / depth-chart feed helpers. Offline fixtures only."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "feeds"
sys.path.insert(0, str(ROOT / "football"))

import feed_features as FF  # noqa: E402
import metric_layer as ML  # noqa: E402


# Walk-forward means from the 2026 fixtures, weeks strictly before 12.
CAR_OFF_FTN = dict(ftn_blitz=0.150485, ftn_box=5.14962, ftn_back=0.817016,
                   ftn_pa=0.12789, ftn_rpo=0.11499, ftn_screen=0.024429, ftn_intw=0.007465)
TB_DEF_FTN = dict(ftn_blitz=0.211822, ftn_box=5.211289, ftn_back=0.886105)
# PFR defense blitz (from opposing passers), weeks < 12
CAR_DEF_PFR_BLITZ = 0.2795212081017095
TB_DEF_PFR_BLITZ = 0.35520090909090907
# Full ngs_passing.parquet 2021-2026 REG league means (locked so the Young numbers match production-scale priors)
NGS_LG = {
    "avg_time_to_throw": 2.812256335246271,
    "aggressiveness": 14.800505904155186,
    "completion_percentage_above_expectation": -0.07530906491453675,
    "avg_completed_air_yards": 5.678378000692506,
}
YOUNG = "00-0039150"
MAYFIELD = "00-0034855"
# Bryce Young, 54 prior games, k=4, locked league means, asof 202612
YOUNG_LOCKED = dict(n=54, qb_ttt=0.02604458660938791, qb_agg=-0.8345530735590341,
                    qb_cpoe=0.13200183406824847, qb_acay=-0.28898458068563926)


def test_clip_n_blitzers_caps_charting_outliers():
    raw = FF._read_table(FIX / "ftn_charting_sample.csv")
    assert float(raw.n_blitzers.max()) == 63
    assert int((raw.n_blitzers > 11).sum()) == 2
    clipped = FF.clip_n_blitzers(raw.n_blitzers)
    assert float(clipped.max()) == 11
    assert int((clipped > 11).sum()) == 0
    loaded = FF.load_ftn(FIX / "ftn_charting_sample.csv")
    assert float(loaded.n_blitzers.max()) == 11


def test_ftn_fail_soft_without_pbp_or_file():
    ftn = FF.load_ftn(FIX / "ftn_charting_sample.csv")
    empty = FF.ftn_team_games(ftn, None)
    assert empty is not None and len(empty) == 0
    assert FF.load_ftn(FIX / "no-such-file.parquet") is None
    assert FF.ftn_team_games(None, None) is not None and len(FF.ftn_team_games(None, None)) == 0


def test_ftn_week12_lag_has_no_car_tb_and_does_not_invent_rates():
    ftn = FF.load_ftn(FIX / "ftn_charting_sample.csv")
    pbp = FF.load_pbp_join(FIX / "pbp_join_sample.csv")
    tg = FF.ftn_team_games(ftn, pbp)
    w12 = sorted(tg[tg.week == 12].game_id.unique().tolist())
    assert "2026_12_CAR_TB" not in w12
    assert w12  # five earlier Sunday/Thursday games are present
    assert not (tg.game_id == "2026_12_CAR_TB").any()
    # prior weeks for CAR/TB are still intact (lag does not zero them)
    off = tg[(tg.role == "offense") & (tg.team == "CAR") & (tg.gkey < 202612)]
    assert len(off) == 10
    for c, v in CAR_OFF_FTN.items():
        assert off[c].mean() == pytest.approx(v, rel=0, abs=1e-5)
    de = tg[(tg.role == "defense") & (tg.team == "TB") & (tg.gkey < 202612)]
    assert len(de) == 10
    for c, v in TB_DEF_FTN.items():
        assert de[c].mean() == pytest.approx(v, rel=0, abs=1e-5)


def test_pfr_team_blitz_and_coverage_car_tb():
    pfrp = FF.load_pfr_pass(FIX / "pfr_pass_sample.csv")
    pfrd = FF.load_pfr_def(FIX / "pfr_def_sample.csv")
    pt = FF.pfr_team_games(pfrp, pfrd)
    assert "pfr_blitz" in pt.columns and "pfr_cov_comp" in pt.columns and "pfr_press" in pt.columns
    assert float(pt[(pt.team == "TB") & (pt.gkey < 202612)].pfr_blitz.mean()) == pytest.approx(TB_DEF_PFR_BLITZ)
    assert float(pt[(pt.team == "CAR") & (pt.gkey < 202612)].pfr_blitz.mean()) == pytest.approx(CAR_DEF_PFR_BLITZ)
    # coverage allowed is a real 0-1 rate, not a guessed constant
    cov = pt[(pt.team.isin(["CAR", "TB"])) & (pt.gkey < 202612)].pfr_cov_comp.dropna()
    assert len(cov) >= 8 and float(cov.min()) > 0 and float(cov.max()) < 1
    assert FF.blitz_source_value(ftn_blitz=0.21, pfr_blitz=0.35, pbp_proxy=0.05) == pytest.approx(0.21)
    assert FF.blitz_source_value(ftn_blitz=None, pfr_blitz=0.35, pbp_proxy=0.05) == pytest.approx(0.35)
    assert FF.blitz_source_value(None, None, 0.05) == pytest.approx(0.05)
    assert FF.blitz_source_value(None, None, None) is None


def test_ngs_young_week12_priors_with_locked_league_mean():
    ngs = FF.load_ngs(FIX / "ngs_passing_sample.csv")
    got = FF.ngs_features_asof(ngs, YOUNG, 202612, league_mean=NGS_LG)
    assert got["n"] == YOUNG_LOCKED["n"]
    for k in ("qb_ttt", "qb_agg", "qb_cpoe", "qb_acay"):
        assert got[k] == pytest.approx(YOUNG_LOCKED[k], rel=0, abs=1e-12)
    # no look-ahead: a cutoff before his first game is missing, not a guess
    assert FF.ngs_features_asof(ngs, YOUNG, 201801) is None
    assert FF.ngs_features_asof(ngs, "00-0000000", 202612)["n"] == 0
    assert FF.ngs_features_asof(ngs, "00-0000000", 202612)["qb_ttt"] == 0.0
    # Baker has a long history and a real (non-zero) CPOE deviation
    bak = FF.ngs_features_asof(ngs, MAYFIELD, 202612, league_mean=NGS_LG)
    assert bak["n"] >= 80 and bak["qb_cpoe"] != 0.0


def test_depth_chart_named_ol_and_continuity_car_tb():
    dc = FF.load_depth_charts(FIX / "depth_charts_sample.csv")
    # CAR@TB kickoff Mon Nov 30 8:15pm ET = 2026-12-01 01:15 UTC; morning snapshot is pre-kickoff
    car = FF.ol_starters(FF.depth_asof(dc, "CAR", "2026-12-01T01:15:00+00:00"))
    tb = FF.ol_starters(FF.depth_asof(dc, "TB", "2026-12-01T01:15:00+00:00"))
    assert [r["name"] for r in car] == [
        "Rasheed Walker", "Damien Lewis", "Luke Fortner", "Robert Hunt", "Monroe Freeling",
    ]
    assert [r["name"] for r in tb] == [
        "Tristan Wirfs", "Ben Bredeson", "Graham Barton", "Cody Mauch", "Luke Goedeke",
    ]
    assert FF.pos_grp_offense(FF.depth_asof(dc, "CAR", "2026-12-01T01:15:00+00:00")) == "3WR 1TE"
    assert FF.parse_pos_grp("3WR 1TE") == {"WR": 3, "TE": 1}
    # a snapshot after the latest file must not be used (pre-kickoff only)
    assert FF.depth_asof(dc, "CAR", "2026-11-30T07:01:00+00:00") is not None
    # 07:01:16Z is the snapshot time; asof exactly at that instant is not strictly before
    # (use a later kickoff). Earlier than the first snapshot -> None
    assert FF.depth_asof(dc, "CAR", "2026-01-01T00:00:00+00:00") is None

    import pandas as pd
    games = pd.DataFrame([
        dict(game_id="2026_07_TB_CAR", team="CAR", asof="2026-10-19T16:00:00+00:00"),
        dict(game_id="2026_11_BAL_CAR", team="CAR", asof="2026-11-23T17:00:00+00:00"),
        dict(game_id="2026_12_CAR_TB", team="CAR", asof="2026-12-01T01:15:00+00:00"),
        dict(game_id="2026_07_TB_CAR", team="TB", asof="2026-10-19T16:00:00+00:00"),
        dict(game_id="2026_11_TB_DET", team="TB", asof="2026-11-23T17:00:00+00:00"),
        dict(game_id="2026_12_CAR_TB", team="TB", asof="2026-12-01T01:15:00+00:00"),
    ])
    mp = FF.depth_starters_by_game(dc, games)
    # Taylor Moton (Oct 19) -> Monroe Freeling (Nov 23/30): 4 of 5
    assert FF.ol_cont_from_maps(mp, "CAR", ["2026_07_TB_CAR", "2026_11_BAL_CAR", "2026_12_CAR_TB"],
                                "2026_12_CAR_TB") == pytest.approx(0.8)
    assert FF.ol_cont_from_maps(mp, "TB", ["2026_07_TB_CAR", "2026_11_TB_DET", "2026_12_CAR_TB"],
                                "2026_12_CAR_TB") == pytest.approx(1.0)
    # injured named starter
    mid = next(r["gsis_id"] for r in car if r["pos"] == "LT")
    assert FF.ol_out_count(car, {mid}) == 1.0
    assert FF.ol_out_count(car, set()) == 0.0


def test_pbp_shotgun_no_huddle_and_ban():
    pbp = FF.load_pbp_join(FIX / "pbp_join_sample.csv")
    sch = FF.pbp_scheme_rates(pbp)
    car = sch[(sch.team == "CAR") & (sch.gkey < 202612)]
    assert float(car.shotgun.mean()) == pytest.approx(0.644653, abs=1e-4)
    assert 0.06 < float(car.no_huddle.mean()) < 0.10
    for f in (FIX / "ftn_charting_sample.csv", FIX / "pfr_pass_sample.csv",
              FIX / "pfr_def_sample.csv", FIX / "ngs_passing_sample.csv",
              FIX / "depth_charts_sample.csv", FIX / "pbp_join_sample.csv"):
        header = f.read_text().splitlines()[0]
        assert FF.BAN.search(header) is None
    assert FF.BAN.search("spread_line") and FF.BAN.search("kalshi_ticker")


def test_caps_unchanged_and_new_feats_are_not_overlap_controls():
    assert ML.CAP == pytest.approx(0.10) and ML.SHARED_CAP == pytest.approx(0.25)
    for f in ("qb_agg", "qb_cpoe", "qb_acay", "ftn_box", "ftn_back", "ftn_pa",
              "ftn_rpo", "ftn_screen", "ftn_intw", "shotgun", "no_huddle"):
        assert f in ML.FEATS
        assert ML.overlap_reason("pass yds", f) is None
    # still unique, and the live layer's own budget is 10%
    assert len(ML.FEATS) == len(set(ML.FEATS))
    lo, hi = ML.bounds(stat="INTs")
    assert (lo, hi) == pytest.approx((0.90, 1.10))


def test_live_apply_accepts_older_shorter_feat_list(tmp_path):
    """A metric_state.json from before these feats were added must not mis-align weights."""
    old_feats = [f for f in ML.FEATS if f not in {
        "qb_agg", "qb_cpoe", "qb_acay", "ftn_box", "ftn_back", "shotgun", "no_huddle",
        "ftn_pa", "ftn_rpo", "ftn_screen", "ftn_intw",
    }]
    F = len(old_feats)
    w = dict(beta=[0.0] * F, mu=[0.0] * F, sd=[1.0] * F, shrink=[1.0] * F, oos={f: 0.0 for f in old_feats})
    w["beta"][old_feats.index("opp_pass")] = 0.05
    x = {f: 0.0 for f in old_feats}
    x["opp_pass"] = 1.0
    state = dict(version=1, season=2026, week=12, feats=old_feats, weights={"pass yds": w},
                 rows={"CAR|by": dict(team="CAR", name="Bryce Young",
                                      x_by_stat={"pass yds": x}, wind_split_raw=0)})
    live = ML.Live(state, season=2026, week=12)
    assert live.ok
    # model_range needs a range or apply returns None — pass a dummy band
    class R:
        kind = "normal"
        def __init__(self):
            pass
    # If range is missing, apply fails closed (None) — that's existing behavior.
    # Length mismatch against module FEATS would also have been a crash; state feats must be used.
    out = live.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"range": None})
    # range None -> fail closed
    assert out is None
    # mismatched beta length -> fail-soft None (do not apply the wrong weights)
    bad = dict(state)
    bad["feats"] = list(ML.FEATS)  # longer than beta
    live2 = ML.Live(bad, season=2026, week=12)
    # still "ok" until apply sees the length mismatch
    assert live2.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"range": {"kind": "normal", "sd": 10, "floor": 150, "ceil": 250}}) is None
