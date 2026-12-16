"""MODEL RANGE floors/ceilings (James t236u, Nov 30 2026: "No hit rates it's flawed and you block things that may not be true").
Floors/ceilings are fixed 10th/90th percentiles of the model's own distribution; nothing is fit to a hit rate; no line is
blocked because of hit-rate history."""
import importlib.util
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "football"))
import model_range as MR  # noqa: E402


def test_fixed_documented_quantiles():
    assert MR.FLOOR_Q == 0.10 and MR.CEIL_Q == 0.90 and MR.METHOD == "model_range_p10_p90"
    assert abs(MR.Z_FLOOR - 1.2815515655446004) < 1e-12


def test_normal_band_from_volume_band():
    # volume band 160/200/240 (20th/50th/80th) -> SD 47.6 -> 10th 139 -> 140, 90th 261 -> 260
    assert MR.band("pass yds", 200.0, dict(kind="normal", p20=160, p50=200, p80=240)) == (140, 260)
    # lower side clipped at 0 by the volume model: floor 0, ceiling from the upper side
    fl, ce = MR.band("rec yds", 25.0, dict(kind="normal", p20=0.0, p50=25.0, p80=50.0))
    assert fl == 0 and ce == 65
    # counts round to whole numbers, floor <= prediction <= ceiling
    fl, ce = MR.band("receptions", 4.0, dict(kind="normal", p20=2.5, p50=4.0, p80=5.5))
    assert (fl, ce) == (2, 6)
    # the whole range scales with the metric-layer multiplier
    assert MR.band("pass yds", 220.0, dict(kind="normal", p20=160, p50=200, p80=240), scale=1.1) == (155, 285)


def test_poisson_and_simulation_bands():
    assert MR.poisson_band(1.6) == (0, 3)          # P(X >= 1) = .80 < .90 -> 0; 90th percentile 3
    assert MR.poisson_band(4.0)[0] == 2            # P(X >= 2) = .908
    import numpy as np
    x = np.random.default_rng(1).normal(24, 8, 20000)
    fl, ce = MR.band("team points", 24.0, dict(kind="samples", x=x))
    assert 12 <= fl <= 15 and 33 <= ce <= 36


def test_fail_closed_without_a_model_range():
    assert MR.band("pass yds", 200.0, None) is None
    assert MR.band("pass yds", 200.0, dict(kind="normal")) is None
    assert MR.band("pass yds", 200.0, dict(kind="mystery")) is None
    assert MR.poisson_band(float("nan")) is None


def test_band_takes_no_history_or_target():
    """The band is a pure function of the model's own distribution: no hit-rate history, target, k or tau argument exists."""
    import inspect
    for fn in (MR.band, MR.normal_band, MR.poisson_band, MR.sample_band):
        params = set(inspect.signature(fn).parameters)
        assert not params & {"target", "tau", "k", "history", "hit_rate", "hits"}, (fn.__name__, params)


def test_thresholds_publish_path_has_no_hit_rate_gates():
    src = (ROOT / "football" / "thresholds.py").read_text()
    cons = src[src.index("def _cons_lines("):src.index("def _pq(")]
    assert "_MR.band(" in cons
    for bad in ("zero_floor_blank(", "_ryf_floor(", "_CK.get(", "receptions_poisson_tau", "sack_poisson_tau", "count_floor_1"):
        assert bad not in cons, bad
    assert "_RYF_ON=False" in src and "_CK={};_CPT=0" in src


def test_no_per_stat_hit_rate_tags_and_zero_floors_published():
    import triplet_lib as TL
    assert TL.LP_RATE == {}
    for cat in ("rec yds", "rush yds", "receptions", "team sacks"):
        assert TL.lp_tag(cat, 0.5) == ""
    assert TL.zero_floor_blank("- Ray Davis 0 receptions") is None     # default: a 0 floor is published, not blanked
    assert "hit" not in TL.lp_legend().replace("hit-rate tag", "")
    note = TL.note()
    assert "10% point" in note and "90% point" in note and "tuned to a past hit rate" in note
    flags = json.load(open(ROOT / "football" / "config" / "model_flags.json"))
    assert flags["publish_conservative"]["drop_zero_floor"] is False
    assert flags["rec_yds_player_floor"]["enabled"] is False
    assert json.load(open(ROOT / "football" / "rules" / "flags_override.json"))["rec_yds_player_floor"]["enabled"] is False


def test_gameday_strongest_floors_not_ranked_by_hit_rate():
    spec = importlib.util.spec_from_file_location("gr", ROOT / "code/notte/football-gameday-report/main.py")
    gr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gr)
    slate = dict(calibration={"rec yds": {"p_floor": 0.99}, "pass yds": {"p_floor": 0.10}},
                 lines=[dict(game_id="g", player="A", stat="rec yds", floor=10, prediction=50),
                        dict(game_id="g", player="B", stat="pass yds", floor=180, prediction=220)])
    out = gr.strongest_floors(slate, [dict(game_id="g")])
    assert out[0].startswith("B pass yds 180+") and not any("hist" in x for x in out)


def test_metric_layer_has_no_floor_target():
    import metric_layer as ML
    assert not hasattr(ML, "FLOOR_TARGET") and not hasattr(ML, "ceil_target")


def test_small_n_z_textbook_values():
    from football import model_range as M
    from scipy.stats import t
    assert M.small_n_z(2) is None and M.small_n_z(None) is None
    assert abs(M.small_n_z(5) - t.ppf(0.9, 4) * (1.2) ** 0.5) < 1e-12
    assert M.small_n_z(10) > M.small_n_z(40) > M.Z_CEIL   # shrinks toward the normal z as games add up


def test_small_n_only_when_enabled_and_n_ge_3():
    from football import model_range as M
    base = M.normal_band('rec yds', 50, 30, 70, p50=50)
    assert M.normal_band('rec yds', 50, 30, 70, p50=50, n=5, small_n=False) == base
    assert M.normal_band('rec yds', 50, 30, 70, p50=50, n=2, small_n=True) == base
    wide = M.normal_band('rec yds', 50, 30, 70, p50=50, n=5, small_n=True)
    assert wide[0] <= base[0] and wide[1] > base[1]
    # band() passes n from the range record; default follows SMALL_N_STATS
    rec = dict(kind='normal', p20=30, p50=50, p80=70, n=5)
    expect = wide if 'rec yds' in M.SMALL_N_STATS else base
    assert M.band('rec yds', 50, rec) == expect
