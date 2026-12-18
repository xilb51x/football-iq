"""Reconciliation: the printed arithmetic chain must multiply out to the published number, or the line is flagged."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
import explain as E       # noqa: E402
import reconcile as RC    # noqa: E402
import line_why as LW     # noqa: E402

FX = os.path.join(HERE, "fixtures", "week_math")


def _vol(driver, stat="receptions", med=3.0, fl=1.6, ce=4.3):
    return {"model_floor": fl, "model_prediction": med, "model_ceiling": ce, "driver": driver, "team": "CLE", "player": "X", "stat": stat}


def test_check_down_and_cap_chain_multiplies_out():
    # Bijan-style: start 36.4 x 14.1% x 79% = 4.05; check-down +10% = 4.46 = core 3.2 x 1.39; cap trims to +25% = 4.0;
    # team-reconciled x0.96 = 3.84 (uncal 3.8); calibration x0.94 = 3.6
    drv = ("team targets 36.4 x tgt share 14.1% (season) x catch% 79%; 3.7 check-down +10%; 11.4 TWO-NOTCH CAP: modifiers moved median +39% vs core 3.2, trimmed to +25% "
           "(modifiers in play: 3.7 check-down, 8.1 wind, script TRAIL (RB yds x0.97)); team-reconciled x0.96 (team rec = QB comp median 22.9; unlisted 5.0); "
           "published calibration x0.94 (uncalibrated median 3.8; walk-forward 2026 fit)")
    res = RC.reconcile_volume_line("receptions", _vol(drv, med=3.6), pub=None)
    assert not [i for i in res["issues"] if i["code"] == "chain_break"], res["issues"]
    ids = [s["id"] for s in res["steps"]]
    assert ids[:2] == ["start", "mod"] and "cap" in ids and "cal" in ids
    cap = next(s for s in res["steps"] if s["id"] == "cap")
    assert abs(cap["after"] - 4.0) < 0.01
    # the cap clause names modifiers without their numbers: still reported (as a note, Dec 18 2026: the combined effect is
    # printed and the cap replaces it, so the arithmetic from core to the capped number is complete)
    assert any(i["code"] == "cap_names" and i["severity"] == "note" for i in res["issues"])


def test_unstated_adjustment_is_a_break():
    drv = "team targets 30 x tgt share 20% x catch% 70%; published calibration x1.00 (uncalibrated median 6.5; walk-forward 2026 fit)"   # 30*.2*.7 = 4.2, model says 6.5
    res = RC.reconcile_volume_line("receptions", _vol(drv, med=6.5), pub=None)
    assert any(i["code"] == "chain_break" and i["severity"] == "break" for i in res["issues"]), res["issues"]
    assert not res["ok"] and res["summary"].startswith("Math doesn't add up yet")


def test_unnumbered_script_adjustment_gets_an_implied_size_and_a_flag():
    # carries x ypc = 20 x 4 = 80, model median 76.8 after "script TRAIL" which has no number
    drv = "carries x YPC 4.00 (shrunk 50 car); script TRAIL; published calibration x1.00 (uncalibrated median 76.8; walk-forward 2026 fit)"
    sib = {"rush att": {"median": 20.0, "uncal": 20.0}}
    res = RC.reconcile_volume_line("rush yds", _vol(drv, stat="rush yds", med=76.8, fl=40, ce=110), pub=None, sibling=sib)
    imp = [s for s in res["steps"] if s["id"] == "implied"]
    assert imp and abs(imp[0]["factor"] - 0.96) < 0.001
    f = [i for i in res["issues"] if i["code"] == "no_number"]
    assert f and "-4.0%" in f[0]["text"] and f[0]["severity"] == "gap"


def test_range_is_recomputed_from_the_stated_band():
    # With a layer: floor/ceiling must be pred -/+ 1.2816 sd, sd from the 20th/80th band /0.84 x mult. A wrong published ceiling is a break.
    drv = "team targets 30 x tgt share 20% x catch% 70%; published calibration x1.00 (uncalibrated median 4.2; walk-forward 2026 fit)"
    vol = _vol(drv, med=4.2, fl=2.0, ce=6.4)
    layer = {"pred_in": 4.0, "mult": 1.0, "pred": 4, "floor": 1, "ceiling": 7, "metrics": [], "cap": {"lo": 0.9, "hi": 1.1}}
    good = RC.reconcile_volume_line("receptions", vol, layer=layer, pub={"floor": 1, "prediction": 4, "ceiling": 7})
    assert not [i for i in good["issues"] if i["code"] == "range_break"], good["issues"]
    layer_bad = dict(layer, ceiling=12)
    bad = RC.reconcile_volume_line("receptions", vol, layer=layer_bad, pub={"floor": 1, "prediction": 4, "ceiling": 12})
    assert any(i["code"] == "range_break" for i in bad["issues"]), bad["issues"]


def test_fixture_game_has_no_unexplained_breaks_and_flags_are_listed():
    vol = E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read())
    pub = E.parse_published_triplets(json.load(open(os.path.join(FX, "PUBLISHED.json"))))
    ml = E.load_metric_layer(os.path.join(FX, "METRICS_APPLIED.json"))
    recs = E.build_records(vol, pub, metric_layer=ml)
    players = [r for r in recs if r.get("kind") == "player" and r["stat"] in ("pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds")]
    assert players
    for r in players:
        assert r.get("chain"), (r["player"], r["stat"])           # every published line shows its chain
        assert r["math"]["kind"] == "stat"
        assert "The arithmetic, step by step" in r["text"]
    sampson = next(r for r in players if r["player"] == "Dylan Sampson" and r["stat"] == "receptions")
    assert "3.2 → 3.5" in sampson["text"] or "3.2 → 3.6" in sampson["text"] or "→" in sampson["text"]
    # the old 'from 3 to 3' smell: the factor sentence now shows the unrounded result
    assert "before rounding" in sampson["text"] and "from 3 to 3 before" not in sampson["text"]
