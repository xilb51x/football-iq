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


# ---------------------------------------------------------------------------------------------------------------
# Display-only uncertainty range for the anytime-TD chance (FIB-31, Dec 10 2026). Does NOT change the published
# chance, any projection, or grading (a TD line is still HIT if the player scores). Football data only.
#
# Method (uses only values the model already records in US['etd_why'] / US['td_v2']):
#   1. The single biggest recorded uncertainty behind a player's expected TDs is his team's projected points.
#      The model's own game-total spread (slate total_sd, the SD of actual-minus-projected game totals over graded
#      games; 13.7 when fewer than 8 graded games) is split over the two teams: team-points SD = total_sd / sqrt(2)
#      (equal share, independent teams).
#   2. The 10th / 90th percentile of team points = pts -/+ 1.2816 x SD (normal curve).
#   3. Each of those goes back through the model's own steps: team TDs = max(0.5, (pts - 3 x FG) / 6.95), the
#      pass/rush mix and the player's shares are held at their published values, so rushing TDs and passing TDs scale
#      by the same ratio k = team TDs(percentile) / team TDs(published). A quarterback cap on passing TDs stays a cap.
#   4. Raw expected TDs scale piece by piece: rush_part x (rushTD_k / rushTD) + rec_part x (passTD_k / passTD).
#   5. The model's own calibration (calibrated_p) turns that raw number into a chance. The chance rises with team
#      points, so the 10th-percentile points give the range floor and the 90th give the ceiling.
# Not included (flagged in the write-up): uncertainty in the player's shares and in the pass/rush mix; the model
# does not record a spread for them. So the range is a lower bound on the real uncertainty.
Z90 = 1.2815515655446004
TD_PTS = 6.95
MIN_TEAM_TDS = 0.5
TOTAL_SD_DEFAULT = 13.7


def team_pts_sd(total_sd):
    return float(total_sd) / math.sqrt(2.0)


def _team_tds(pts, fg):
    return max(MIN_TEAM_TDS, (pts - 3.0 * fg) / TD_PTS)


def p_range(why, total_sd=TOTAL_SD_DEFAULT, z=Z90):
    """10th/90th percentile of the anytime-TD chance, or None when the inputs were not recorded.
    why: the etd_why dict (needs pts, fg, passTD, passTD_raw, qb_cap, is_qb, v2{rushTD, passTD, rush_part, rec_part, pos, p}).
    Returns {lo, hi, p, z, total_sd, pts_sd, lo_step, hi_step} where each step holds the arithmetic."""
    v2 = (why or {}).get("v2")
    if not v2 or why.get("pts") is None or why.get("fg") is None:
        return None
    pts, fg = float(why["pts"]), float(why["fg"])
    sd = team_pts_sd(total_sd)
    tds0 = _team_tds(pts, fg)
    rush0, pass0 = float(v2["rushTD"]), float(v2["passTD"])
    rp, cp, pos = float(v2["rush_part"]), float(v2["rec_part"]), v2.get("pos")
    cap = bool(why.get("qb_cap"))
    pass_raw = float(why.get("passTD_raw") or pass0)

    def step(zz):
        pz = pts + zz * sd
        tz = _team_tds(pz, fg)
        k = tz / tds0 if tds0 > 0 else 1.0
        rz = rush0 * k
        qz = min(pass_raw * k, pass0) if cap else pass0 * k
        raw = rp * (rz / rush0 if rush0 > 0 else 1.0) + (cp * (qz / pass0) if pass0 > 0 else 0.0)
        return dict(pts=pz, team_tds=tz, k=k, rushTD=rz, passTD=qz, raw_etd=raw, p=calibrated_p(raw, pos))

    mid, lo, hi = step(0.0), step(-z), step(z)
    if abs(mid["p"] - float(v2["p"])) > 0.002:   # inputs do not reproduce the published chance: show no range
        return None
    return dict(lo=lo["p"], hi=hi["p"], p=float(v2["p"]), z=z, total_sd=float(total_sd), pts_sd=sd,
                pts=pts, fg=fg, pos=pos, lo_step=lo, hi_step=hi, qb_cap=cap)
