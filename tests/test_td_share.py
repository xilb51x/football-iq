"""Fix A (td_share_v2): weights and calibration load, the v1 kill switch works, and consumers' 1-exp(-etd) returns the calibrated chance."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import td_share as T


def test_weights_nonneg_and_named():
    assert set(T.RUSH_W) == {"proj_rush_yds_share", "proj_carry_share", "inside10_carry_share", "inside5_carry_share"}
    assert set(T.REC_W) == {"proj_rec_yds_share", "target_share", "inside20_target_share", "inside10_target_share"}
    assert all(v >= 0 for v in list(T.RUSH_W.values()) + list(T.REC_W.values()))


def test_etd_equiv_roundtrip():
    for p in (0.01, 0.135, 0.5, 0.9):
        assert abs((1 - math.exp(-T.etd_equiv(p))) - p) < 1e-12


def test_sampson_week13_reconstruction():
    # CLE week 13 pools reconstructed from the published etds (rushTD 0.738, passTD 1.125) and 2026 wk1-12 usage
    s = dict(proj_rush_yds_share=0.141, proj_carry_share=0.143, inside10_carry_share=0.0, inside5_carry_share=0.0,
             proj_rec_yds_share=0.138, target_share=0.164, inside20_target_share=0.034, inside10_target_share=0.0)
    rp, cp, raw = T.raw_etd(0.738, 1.125, s, False)
    assert abs(raw - 0.214) < 0.003
    assert abs(T.calibrated_p(raw, "RB") - 0.194) < 0.003


def test_qb_gets_no_receiving_part():
    s = dict(proj_rush_yds_share=0.5, proj_rec_yds_share=0.5, target_share=0.5)
    assert T.raw_etd(1.0, 1.0, s, True)[1] == 0.0


def test_kill_switch(monkeypatch):
    monkeypatch.setenv("FIQ_TD_SHARE", "v1")
    assert not T.enabled()
    monkeypatch.setenv("FIQ_TD_SHARE", "v2")
    assert T.enabled()


def test_td_writeup_v2_chain_and_facts():
    import json
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
    import line_why as LW
    e = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "etd_why_v2_taylor_w11.json")))
    w = LW.render_td({"player": "Jonathan Taylor", "team": "IND", "td_prob": e["v2"]["p"]}, etd_why=e)
    t = w["text"]
    assert w["math"]["ok"] and w["math"]["flag"] is None
    assert "History check (calibration)" in t and "Raw expected TDs" in t
    assert "Football facts behind it" in t and "inside the 5" in t
    assert "not in the team points" in t and "already carry the opponent" not in t
    w2 = LW.render_td({"player": "Jonathan Taylor", "team": "IND", "td_prob": e["v2"]["p"] + 0.05}, etd_why=e)
    assert w2["math"]["flag"] == "break"
