"""Fix A (Dec 5 2026): anytime-TD share model v2 (td_share_v2).

Replaces the 50/50 split of each team TD pool (rush: projected rush-yards share / inside-10 carry share;
receiving: projected rec-yards share / inside-20 target share) with weights refit walk-forward on
nflverse regular-season play-by-play 2019-2026 (weeks 1-12), then a position-aware calibration so the
published Yes chance matches how often players with that profile actually scored.
Backtest: backtest/FIX_A_TD_SHARE_20261205.md (log loss and Brier better than the current formula in
7 of 7 test seasons 2020-2026). Football data only.

Kill switch: set env FIQ_TD_SHARE=v1 (or ENABLED=False below) to return to the old formula.
Consumers keep using p = 1 - exp(-etd): this module returns the calibrated chance and the matching
etd = -ln(1 - p), so every existing reader of US['etd'] shows the v2 chance without code changes.
"""
import math, os

ENABLED = True
VERSION = "td_share_v2"
RUSH_W = {"proj_rush_yds_share": 0.5176, "proj_carry_share": 0.0968, "inside10_carry_share": 0.2019, "inside5_carry_share": 0.0383}
REC_W = {"proj_rec_yds_share": 0.2524, "target_share": 0.5987, "inside20_target_share": 0.0067, "inside10_target_share": 0.0551}
CAL = {"form": "p = 1/(1+exp(-(a + b*ln(e) + c*e + pos_offset))), e = max(etd,0.005)", "a": -0.5501602892964572, "b": 0.5576810941390234, "c": 1.4840266342690815, "pos_offset": {"RB": -0.328625465350257, "WR": -0.30017644961779055, "TE": -0.17060070876802758, "QB": 0.00440567719255216}, "other_pos_offset": 0.0}


def enabled():
    return ENABLED and os.environ.get("FIQ_TD_SHARE", "v2").lower() != "v1"


def raw_etd(rushTD, passTD, s, is_qb):
    """s: shares within the team's listed players. Returns (rush_part, rec_part, raw expected TDs)."""
    rp = rushTD * sum(RUSH_W[k] * s.get(k, 0.0) for k in RUSH_W)
    cp = 0.0 if is_qb else passTD * sum(REC_W[k] * s.get(k, 0.0) for k in REC_W)
    return rp, cp, rp + cp


def calibrated_p(e, pos):
    e = max(float(e), 0.005)
    z = CAL["a"] + CAL["b"] * math.log(e) + CAL["c"] * e + CAL["pos_offset"].get(pos, CAL["other_pos_offset"])
    return min(0.99, 1.0 / (1.0 + math.exp(-z)))


def etd_equiv(p):
    return -math.log(1.0 - min(0.99, max(0.0, p)))
