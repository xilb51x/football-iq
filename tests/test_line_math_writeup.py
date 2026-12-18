"""P0 Dec 18 2026: team, Poisson and rush + receiving lines show every number and end at the published floor / prediction / ceiling."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import model_range as MR  # noqa: E402
import reconcile as RC  # noqa: E402
import plain_words as PW  # noqa: E402


def _rec(stat, v0, pred, rng, mode="model", scale=1.0, **kw):
    det = MR.band_detail({"pass TD": "pass TDs", "INT": "INTs"}.get(stat, stat), v0 * scale, rng, scale=scale)
    fl, ce = min(det["band"][0], pred), max(det["band"][1], pred)
    return dict(stat=stat, mode=mode, v0=v0, pred=pred, floor=fl, ceiling=ce, detail=det, **kw), {"floor": fl, "prediction": pred, "ceiling": ce}


def _ok(res, pred):
    lines = RC.chain_lines(res, "x")
    assert res["ok"], res["summary"]
    assert any(f"prediction {pred}" in ln for ln in lines), lines
    assert not [i for i in res["issues"] if i["severity"] in ("break", "gap")]
    for ln in lines:
        assert not PW.find_leaks(ln), (ln, PW.find_leaks(ln))
    return lines


def test_team_total_yards_normal_band():
    lm, pub = _rec("team total yards", 340, 340, dict(kind="normal", p20=290, p50=340))
    _ok(RC.reconcile_line_math("team total yards", lm, pub), 340)


def test_team_points_samples():
    x = np.random.default_rng(3).normal(24, 8, 4000)
    lm, pub = _rec("team points", 24, 24, dict(kind="samples", x=x))
    _ok(RC.reconcile_line_math("team points", lm, pub), 24)


def test_poisson_pass_td_and_wrong_published_breaks():
    from scipy.stats import poisson
    lam = 1.62
    med = int(poisson.median(lam))
    b = MR.poisson_band(lam)
    lm = dict(stat="pass TD", mode="poisson", v0=lam, lam=lam, pred=med, floor=min(b[0], med), ceiling=max(b[1], med),
              detail=MR.band_detail("pass TDs", med, dict(kind="poisson", lam=lam)))
    pub = {"floor": min(b[0], med), "prediction": med, "ceiling": max(b[1], med)}
    _ok(RC.reconcile_line_math("pass TD", lm, pub), med)
    bad = RC.reconcile_line_math("pass TD", lm, dict(pub, ceiling=pub["ceiling"] + 2))
    assert not bad["ok"] and any(i["code"] == "range_break" for i in bad["issues"])


def test_team_fgs_and_sacks_poisson():
    for stat, lam in (("team FGs", 1.7), ("team sacks", 2.6)):
        from scipy.stats import poisson
        med = int(poisson.median(lam))
        b = MR.poisson_band(lam)
        lm = dict(stat=stat, mode="poisson", v0=lam, lam=lam, pred=med, detail=MR.band_detail(stat, med, dict(kind="poisson", lam=lam)))
        _ok(RC.reconcile_line_math(stat, lm, {"floor": min(b[0], med), "prediction": med, "ceiling": max(b[1], med)}), med)


def test_rush_rec_ceiling_rule_is_a_step_not_a_break():
    lm, pub = _rec("rush+rec yds", 45, 45, dict(kind="normal", p20=30, p50=45, p80=60, n=12))
    raised = dict(pub, ceiling=pub["ceiling"] + 10)
    res = RC.reconcile_line_math("rush+rec yds", lm, raised, sib_ceil=raised["ceiling"], parts={"rush yds": 5, "rec yds": 38})
    lines = _ok(res, 45)
    assert any("never below his own rushing or receiving ceiling" in ln for ln in lines)
    # without the sibling ceiling the raised ceiling is a real break
    assert not RC.reconcile_line_math("rush+rec yds", lm, raised)["ok"]


def test_factor_layer_scale_shown():
    lm, pub = _rec("team total yards", 340, 355, dict(kind="normal", p20=290, p50=340), mode="ml", scale=355 / 340)
    lines = _ok(RC.reconcile_line_math("team total yards", lm, pub), 355)
    assert any("Football-factor layer" in ln for ln in lines)


def test_pass_yds_pull_and_stacked_cap_add_up():
    """NYG McCarthy Week 15: IQ fade -10%, pull 213 -> 189, stacked cut capped at -15% -> 201."""
    drv = ("att x YPA 7.04 (75/25 season/L2 per backtest R13, shrunk) 1.00; IQ fade -10%; 3.3 median pulled to floor band 213 -> 189 (-11%); "
           "IQ+3.3 stacked cut capped at -15% (TNF fix 1)")
    vol = {"model_floor": 150, "model_prediction": 201.0, "model_ceiling": 250, "driver": drv}
    sib = {"pass att": {"median": 213 / 0.9 / 7.04}}
    res = RC.reconcile_volume_line("pass yds", vol, pub={"floor": 150, "prediction": 205, "ceiling": 250}, sibling=sib)
    bad = [i for i in res["issues"] if i["severity"] in ("break", "gap")]
    assert not bad, bad
    assert any("Combined cut limited to -15%" in s["label"] for s in res["steps"])
    assert res["steps"][-1]["label"] == "Published: floor 150, prediction 205, ceiling 250."


def test_rec_yds_start_uses_printed_target_count():
    drv = ("targets x yds/tgt 4.80 (targets 3.05); team-reconciled x1.12 (team rec yds = QB pass yds median 273; unlisted 36); "
           "published calibration x0.94 (uncalibrated median 16.4; walk-forward 2026 fit)")
    vol = {"model_floor": 5, "model_prediction": 15.4, "model_ceiling": 30, "driver": drv}
    res = RC.reconcile_volume_line("rec yds", vol, pub={"floor": 5, "prediction": 15, "ceiling": 30})
    assert res["steps"][0]["label"].startswith("Start: 3.05 targets")
    assert not [i for i in res["issues"] if i["severity"] in ("break", "gap")], res["issues"]


def test_qb_rush_yds_start_uses_printed_attempts():
    drv = ("rush att 6.70 x YPC 5.00 (shrunk toward 5.0 over 20 att); published calibration x0.91 (uncalibrated median 33.5; walk-forward 2026 fit)")
    vol = {"model_floor": 15, "model_prediction": 30.5, "model_ceiling": 50, "driver": drv}
    res = RC.reconcile_volume_line("rush yds", vol, pub={"floor": 15, "prediction": 30, "ceiling": 50})
    assert not [i for i in res["issues"] if i["severity"] in ("break", "gap")], res["issues"]
