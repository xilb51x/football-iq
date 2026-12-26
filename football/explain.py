"""Deterministic per-line explanation records for Football IQ floor / prediction / ceiling.

The projection pipeline emits one record per player-stat (and one game-level record), then
templates turn those records into plain English. No LLM. Football metrics only: no betting,
line, or Kalshi fields. Safe to run in GitHub Actions / Notte; never required on the Grok box.

A failed explain step must never fail a build (callers wrap this in try/except).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

try:  # plain-football wording (Dec 4 2026); same folder
    import plain_words as PW
    import reconcile as RC
    import line_why as LW
except ImportError:  # pragma: no cover - package-style import
    from . import plain_words as PW
    from . import reconcile as RC
    from . import line_why as LW

# Categories we explain. Aliases map volume / published wording onto the dashboard stat names.
CATS = [
    "pass att", "completions", "pass yds", "pass TD", "INT",
    "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds",
    "team points", "team total yards", "team sacks",
]
ALIAS = {
    "pass attempts": "pass att", "attempts": "pass att",
    "comp": "completions", "completion": "completions",
    "pass yards": "pass yds", "passing yards": "pass yds",
    "pass td": "pass TD", "pass tds": "pass TD", "passing tds": "pass TD", "pass TDs": "pass TD",
    "int": "INT", "ints": "INT", "interceptions": "INT", "ints thrown": "INT",
    "rush attempts": "rush att", "carries": "rush att",
    "rush yards": "rush yds", "rushing yards": "rush yds",
    "reception": "receptions", "catches": "receptions",
    "rec yards": "rec yds", "receiving yards": "rec yds",
    "rush+rec yards": "rush+rec yds", "rush + rec yds": "rush+rec yds",
    "inTs": "INT",
}
YARD = {"pass yds", "rush yds", "rec yds", "rush+rec yds", "team total yards"}
LABEL = {
    "pass att": "Pass attempts", "completions": "Completions", "pass yds": "Passing yards",
    "pass TD": "Passing TDs", "INT": "Interceptions", "rush att": "Rush attempts",
    "rush yds": "Rushing yards", "receptions": "Receptions", "rec yds": "Receiving yards",
    "rush+rec yds": "Rush + receiving yards", "team points": "Team points",
    "team total yards": "Team total yards", "team sacks": "Team sacks",
    "team FGs": "Team field goals",   # P2 Dec 18 2026: was shown as "team fgs"
    "game": "Game totals and margin",
}

# Documented football metrics that the model checks, with the default "not applied" reason.
# R21 (PR #56): the metrics below are wired in football/metric_layer.py and must never be described as
# "not sourced", "display only", "dropped in R17", or "nflverse 404" on a write-up. When the layer is off
# for a build, checked_not_applied() names them once and gives the off-reason (missing METRICS_APPLIED.json, etc.).
WIRED_R21 = (
    "opponent pass/run defense, opponent points allowed, rush EPA, stadium kicker factor, situational spots, "
    "OL continuity / depth-chart starters, special-teams penalties, PROE / pace, QB-WR chemistry, "
    "referee crew tendencies, FTN blitz / box / backfield / PA / RPO / screen / INT-worthy, PFR pressure / blitz, "
    "NGS passing metrics, NGS rushing and receiving, ESPN trench win rates, SportsDataVerse defense / situational feeds, "
    "prior-season participation priors, Sharp Football 2026 personnel and coverage rates, OC/DC play-caller tenure, and same-personnel H2H"
)

# Genuinely still unsourced even when the layer is on. Do not put wired Stage 2 features here
# (OC/DC play-caller names, FTN/PFR/NGS, depth-chart OL, same-personnel H2H, referee tendencies).
# Referee crew is a per-game gap only, added when the assignment is unknown for that game.
GENUINE_GAPS = [
    {"metric": "true personnel groupings and coverage shells (2026 participation)",
     "reason": "True 2026 play-by-play personnel and coverage shells are not published until after the season (2026 nflverse pbp_participation is still 404). When Sharp Football's live 2026 team tables are available, weeks strictly after that snapshot use those rates (11/12/13/21/22, 2+ TE, 2+ RB, 3+ WR, man, zone, middle closed, middle open), blended ahead of the 2025 participation priors. If Sharp is unreachable or the markup changes, the layer falls back to the 2025 participation priors plus live 2026 proxies: snap-count WR/TE/RB on field, FTN box/blitz, NGS 8+ in the box, and the depth-chart base front. Cover 3 and Cover 4 stay on the 2025 prior. Sharp middle-closed is a 1-high proxy and middle-open is a 2-high proxy, not Cover 3 or Cover 4, and the committed walk-forward results do not show that proxy reduces absolute error, so it is not applied. 5+ rushers use charted n_pass_rushers from that season's ftn_charting file when earlier games exist (walk-forward, shrunk, blended with the 2025 prior) and otherwise stay on the 2025 prior. 2025 and earlier seasons never read the 2026 Sharp tables. These are team rates, not the true 2026 play-by-play shells."},
    {"metric": "PFF unit grades",
     "reason": "PFF grades are paid and are not used. The free stand-in is ESPN's team pass-block / run-block / pass-rush / run-stop win rates (team level, not player grades), applied once enough weekly snapshots have accumulated."},
]

# Game-tab "Metrics actively used" list (James t253u). role is the usual live treatment.
# "applied" can move the prediction; "control-only" is fit but not added again (already in volume/game);
# "mixed" has some features applied and some control-only.
ACTIVE_METRIC_GROUPS = [
    {"label": "opponent pass/run defense", "role": "applied",
     "note": "opp_pass and opp_run, last 10 games, shrunk"},
    {"label": "opponent points allowed", "role": "applied",
     "note": "opp_pts on player lines; control-only on team points (already in the Elo total blend)"},
    {"label": "rush EPA", "role": "applied",
     "note": "rush_epa matchup (3.9)"},
    {"label": "stadium kicker factor", "role": "applied",
     "note": "kick_stadium"},
    {"label": "situational spots", "role": "applied",
     "note": "letdown, look-ahead, revenge, hot-seat"},
    {"label": "OL continuity / depth-chart starters", "role": "applied",
     "note": "ol_cont from pre-kickoff named LT/LG/C/RG/RT starters; ol_out is control-only (already in F1 / inactives). Before official inactives, the upcoming week uses the current injury report (Out/Doubtful) and suspensions"},
    {"label": "special-teams penalties", "role": "applied",
     "note": "st_pen"},
    {"label": "PROE / pace", "role": "control-only",
     "note": "already in volume.py pass rate and opponent pace"},
    {"label": "QB-WR chemistry", "role": "applied",
     "note": "chem"},
    {"label": "referee crew tendencies", "role": "applied",
     "note": "ref_pen and ref_plays; fail-closed to 0 only when the crew is unknown for this game"},
    {"label": "FTN blitz / box / backfield / PA / RPO / screen / INT-worthy", "role": "applied",
     "note": "ftn_box, ftn_back, ftn_pa, ftn_rpo, ftn_screen, ftn_intw, plus PBP shotgun/no_huddle"},
    {"label": "PFR pressure / blitz", "role": "mixed",
     "note": "opp_blitz and opp_cov can move lines; opp_pressure is control-only (already in the 3.3 trigger)"},
    {"label": "NGS passing metrics", "role": "applied",
     "note": "qb_ttt, qb_agg, qb_cpoe, qb_acay (walk-forward; 0 when unpublished)"},
    {"label": "OC/DC play-caller tenure", "role": "applied",
     "note": "hc_ten is this team's offensive play-caller, opp_hc_ten is the opponent defensive play-caller; HC fallback if a team/week is missing"},
    {"label": "same-personnel H2H", "role": "applied",
     "note": "h2h weighted up when the same QB, coach, and OL continuity match"},
    # Stage 3 free sources: all walk-forward and shrunk, 0 when a feed is missing.
    {"label": "NGS rushing and receiving", "role": "applied",
     "note": "ngs_ryoe, ngs_box8, ngs_ttlos, ngs_sep, ngs_cush, ngs_yacoe, ngs_aysh from earlier weeks only (0 when the player has no earlier NGS row)"},
    {"label": "ESPN trench win rates (free OL/DL line-grade stand-in)", "role": "applied",
     "note": "ol_pbwr, ol_rbwr, opp_dl_prwr, opp_dl_rswr from the latest ESPN snapshot through a strictly earlier week (Wayback archives plus the live page). Held at 0 until the coverage gate has 160 completed rows"},
    {"label": "SportsDataVerse havoc, pass rush, base front and situational splits", "role": "applied",
     "note": "opp_havoc, opp_blitz_ngs, opp_qbsep, opp_front34 (pre-kickoff depth chart), sit_third, sit_rz, pu_3d_oe, pu_rz_td; earlier games only"},
    {"label": "Sharp Football 2026 personnel and coverage, with 2025 participation priors as fallback", "role": "applied",
     "note": "pers11, pers12, pers21, and opp_man use Sharp Football 2026 team rates on weeks strictly after a snapshot, blended ahead of the 2025 participation prior. pers13, pers22, pers_2te, pers_2rb, pers_3wr, opp_zone, opp_mid_closed, and opp_mid_open are the rest of that table and stay 0 until the coverage gate has 160 completed rows. opp_cov3 and opp_cov4 stay on the 2025 prior (the 1-high/2-high proxy is not applied). opp_rush5 uses charted 5+ rusher rates when earlier games exist, blended with the 2025 prior. If Sharp is unreachable or the markup changes, 11/12/21 and man fall back to the 2025 prior plus live proxies. 2025 and earlier seasons never use the 2026 tables"},
    {"label": "Sleeper injury body part and volume projection", "role": "context",
     "note": "shown with the player; never fitted or applied"},
]
# Backward-compatible alias: older callers/tests may still mention GAPS. It is the genuine-gap list only.
GAPS = GENUINE_GAPS

# Fallback parameters (same numbers as football/config/model_flags.json on main). The live build overwrites
# these from model_flags.json. RETIRED RECORD ONLY (James t236u, Nov 30 2026, "No hit rates"):
# publish_conservative (including count_floor_1 / drop_zero_floor), publish_triplet z, rec_yds_player_floor,
# and lower_probability rates must never set, block, or blank a published floor or ceiling. Floors and ceilings
# are described by floor_ceiling_record() as the model's own 10th / 90th percentiles.
DEFAULT_FLAGS = {
    "publish_conservative": {
        "fit_through_week": 7,
        "tau": {"completions": 0.9, "pass att": 0.92, "pass yds": 0.92, "rush att": 0.92,
                "rush yds": 0.75, "receptions": 0.85, "rec yds": 0.8, "rush+rec yds": 0.75,
                "team points": 0.9, "team sacks": 0.75, "team total yards": 0.96},
        "k": {"completions": 0.66, "pass att": 0.72, "pass yds": 0.59, "rush att": 0.47,
              "rush yds": 0.5, "receptions": 0.5, "rec yds": 0.49, "rush+rec yds": 0.69,
              "team points": 0.5, "team sacks": 0.74, "team total yards": 0.65},
        "poisson_tau": 0.75, "receptions_poisson_tau": 0.91, "sack_poisson_tau": 0.85,
        # Retired hit-rate-era flags (record only; floor_ceiling_record ignores them):
        "count_floor_1": True, "drop_zero_floor": True,
    },
    "publish_triplet": {
        "enabled": True, "family": "sqrt", "tau": 0.85,
        "z": {"pass att": 1.55, "completions": 1.3, "pass yds": 2.45, "rush att": 1.85,
              "rush yds": 1.75, "receptions": 1.45, "rec yds": 2.7, "rush+rec yds": 1.75,
              "team points": 2.15, "team sacks": 1.55, "team total yards": 1.75},
    },
    "publish_calibration": {
        "fit_through_week": 6,
        "k": {"rec yds": 0.94, "receptions": 0.94, "rush att": 0.95, "rush yds": 0.91},
    },
    "rec_yds_player_floor": {"enabled": True, "method": "A2_game_log_quantile", "q": 0.14, "min_games": 3, "max_games": 16},
    "lower_probability": {"enabled": True, "rates": {"receptions": 0.88, "rec yds": 0.81, "rush yds": 0.77, "rush+rec yds": 0.74, "team sacks": 0.85}},
    "total_elo_blend": {"enabled": True, "weight": 0.25},
}


def norm_stat(s):
    s = " ".join(str(s or "").strip().split())
    if s in CATS or s in LABEL:
        return s
    return ALIAS.get(s.lower(), s)


def load_flags(path=None, flags=None):
    out = json.loads(json.dumps(DEFAULT_FLAGS))
    path = path or "model_flags.json"
    if flags is None and os.path.exists(path):
        try:
            flags = json.load(open(path))
        except Exception:
            flags = None
    if flags:
        for k, v in flags.items():
            if str(k).startswith("_"):
                continue
            if isinstance(v, dict) and isinstance(out.get(k), dict):
                out[k] = {**out[k], **{kk: vv for kk, vv in v.items() if not str(kk).startswith("_")}}
            else:
                out[k] = v
    return out


def r5(x):
    return int(5 * round(float(x) / 5))


def same_player(a, b):
    """True when B.Young and Bryce Young (or identical strings) refer to the same person."""
    def parts(s):
        s = re.sub(r"\s+(Jr\.|Sr\.|II|III|IV)$", "", str(s or "").strip())
        if not s:
            return "", ""
        if "." in s and " " not in s:
            ini, last = s.split(".", 1)
            return ini[:1].lower(), last.lower()
        bits = s.split()
        return bits[0][:1].lower(), bits[-1].lower()
    return parts(a) == parts(b) and parts(a)[1] != ""


def adj(metric, input_value, delta=None, applied_to="prediction", note=""):
    d = {"metric": metric, "input": input_value, "applied_to": applied_to}
    if delta is not None:
        d["delta"] = delta
    if note:
        d["note"] = note
    return d


def parse_volume_driver(stat, drv, team=None, opp=None):
    """Turn a VOLUME_ALL.md 'Key driver' string into a baseline plus adjustments."""
    stat = norm_stat(stat)
    drv = str(drv or "").strip()
    baseline = {"source": drv, "value": None, "sample": {}}
    adjustments = []
    n = None
    m_n = re.search(r"\(n=(\d+)\)\s*$", drv)
    if m_n:
        n = int(m_n.group(1))
        baseline["sample"]["games"] = n
        drv = drv[:m_n.start()].rstrip()

    # pass attempts: plays x pass rate ... = db - sacks - scr
    m = re.search(
        r"plays\s+([\d.]+)\s+x\s+pass rate\s+([\d.]+)%\s+\(base\s+([\d.]+)%;\s*(.*?)\)\s+=\s+([\d.]+)\s+db\s+-\s+sacks\s+([\d.]+)\s+-\s+scr\s+([\d.]+)",
        drv,
    )
    if m and stat == "pass att":
        plays, pr, pr0 = float(m.group(1)), float(m.group(2)) / 100, float(m.group(3)) / 100
        inner, db, sacks, scr = m.group(4), float(m.group(5)), float(m.group(6)), float(m.group(7))
        att = db - sacks - scr
        baseline.update({
            "source": "team plays x pass rate, minus expected sacks and scrambles",
            "value": round(att, 2),
            "plays": plays,
            "pass_rate_base": round(pr0, 4),
            "pass_rate": round(pr, 4),
            "dropbacks": db,
            "sacks": sacks,
            "scrambles": scr,
        })
        bm = re.search(
            r"F14\.17 neutral-state dropback rate\s+([\d.]+)%\s+season\s+/\s+([\d.]+)%\s+last 4\s+\(n=(\d+)\s+snaps\),\s+F14\.26 60/40",
            inner,
        )
        if bm:
            baseline["season_pass_rate"] = float(bm.group(1)) / 100
            baseline["last4_pass_rate"] = float(bm.group(2)) / 100
            baseline["sample"]["neutral_snaps"] = int(bm.group(3))
            baseline["blend"] = "60% last 4 games / 40% season (F14.17, F14.26)"
        sm = re.search(r"script\s+([+-][\d.]+)", inner)
        if sm:
            s = float(sm.group(1))
            note = "Lead side is cut at half strength (variance fix)." if s < 0 else ""
            adjustments.append(adj("game script", f"pass-rate adjustment {s:+.3f}",
                                   delta=round(s * plays, 2), note=note))
        tm = re.search(r"trail pass boost\s+([+-][\d.]+)", inner)
        if tm:
            s = float(tm.group(1))
            adjustments.append(adj("trailing-team pass boost (Week 6 review K1)", f"{s:+.3f} pass rate",
                                   delta=round(s * plays, 2)))
        if "4.4 backup" in inner or "4.4 backup/new QB" in inner:
            adjustments.append(adj("4.4 backup or new starter", "pass rate -0.02", delta=round(-0.02 * plays, 2)))
        pm = re.search(r"R17 pace:\s+(\w+)\s+pass rate faced\s+([+-][\d.]+).*?;\s+plays\s+([+-][\d.]+)", inner)
        if pm:
            adjustments.append(adj(
                "R17 opponent pace",
                f"{pm.group(1)} pass rate faced {float(pm.group(2)):+.3f} (shrunk n/(n+3)); plays {float(pm.group(3)):+.1f}",
                delta=round(float(pm.group(2)) * plays, 2),
            ))
        if "8.1 wind" in inner:
            adjustments.append(adj("8.1 weather", "pass rate -0.02", delta=round(-0.02 * plays, 2)))
        adjustments.append(adj("expected sacks and scrambles", f"sacks {sacks:.1f}, scrambles {scr:.1f}",
                               delta=round(-(sacks + scr), 2), note="Attempts = dropbacks minus these."))
        return baseline, adjustments

    # completions
    m = re.search(r"att median x comp%\s+([\d.]+)%\s+\(shrunk to 2026 league\s+([\d.]+)%\s+w/(\d+)\s+att prior\)", drv)
    if m and stat == "completions":
        baseline.update({
            "source": "pass-attempt prediction x completion rate, shrunk toward the 2026 league rate",
            "value": None,
            "catch_rate": float(m.group(1)) / 100,
            "league_rate": float(m.group(2)) / 100,
            "prior_attempts": int(m.group(3)),
        })
        if "3.3/IQ -2%" in drv:
            adjustments.append(adj("3.3 pressure or IQ fade", "completion rate x0.98"))
        return baseline, adjustments

    # pass yds
    m = re.search(r"att x YPA\s+([\d.]+)\s+\(([^)]*season/L2[^)]*)\)", drv)
    if m and stat == "pass yds":
        baseline.update({
            # volume.py:115 blends 50% season / 50% last 2 (Refine R2). Its driver label still says "75/25 ... R13", which is stale.
            "source": "pass-attempt prediction x yards per attempt (50% season / 50% last 2 games, shrunk toward the league rate with a 100-attempt prior)",
            "ypa": float(m.group(1)),
        })
        if "IQ fade -10%" in drv:
            adjustments.append(adj("Football IQ fade (score 2+)", "pass yards x0.90"))
        if "8.2 circadian" in drv:
            adjustments.append(adj("8.2 circadian travel", "efficiency x0.93"))
        ie = re.search(r"7\.3/7\.4 official inactives x([\d.]+)", drv)
        if ie:
            adjustments.append(adj("7.3/7.4 official inactives", f"efficiency x{ie.group(1)}"))
        if "3.3 median pulled to floor band" in drv:
            adjustments.append(adj("3.3 pressure trigger", "prediction pulled halfway toward the model floor band"))
        dc = re.search(r"3\.3 via 4\.2 decline only: fixed -(\d+)%", drv)
        if dc:
            adjustments.append(adj("3.3 pressure trigger (via 4.2 QB decline)", f"pass yards -{dc.group(1)}%"))
        cap = re.search(r"IQ\+3\.3 stacked cut capped at -(\d+)%", drv)
        if cap:
            adjustments.append(adj("IQ + 3.3 stacked-cut cap", f"total cut limited to -{cap.group(1)}%",
                                   note="the IQ fade and 3.3 pull together may not cut more than this"))
        if "wind -5%" in drv or "8.1" in drv and "wind" in drv:
            adjustments.append(adj("8.1 weather", "pass yards x0.95"))
        return baseline, adjustments

    # rush att share
    m = re.search(r"team non-QB-designed rushes\s+([\d.]+)\s+x\s+non-QB carry share\s+([\d.]+)%", drv)
    if m and stat == "rush att":
        baseline.update({
            "source": "team non-QB designed rushes x this player's carry share",
            "team_rushes": float(m.group(1)),
            "share": float(m.group(2)) / 100,
        })
        vac = re.search(r"\+(\d+)pp vacated carry share", drv)
        if vac:
            adjustments.append(adj("injury redistribution", f"+{vac.group(1)} percentage points of vacated carry share (80% of an out player's share, to active RBs)"))
        cal = re.search(r"published calibration x([\d.]+)", drv)
        if cal:
            adjustments.append(adj("published-number calibration", f"x{cal.group(1)} after team reconciliation (walk-forward 2026 fit, never raises a number)", applied_to="prediction"))
        return baseline, adjustments

    # rush yds
    m = re.search(r"carries x YPC\s+([\d.]+)", drv)
    if m and stat == "rush yds":
        baseline.update({"source": "projected carries x yards per carry (shrunk toward league)", "ypc": float(m.group(1))})
        if "no opponent YPC factor: backtest R17" in drv:
            pass  # recorded in gaps
        if "script LEAD" in drv or "script TRAIL" in drv:
            lead = "LEAD" in drv
            adjustments.append(adj("game script", "LEAD x1.03" if lead else "TRAIL x0.97"))
        if "IQ lead-cut" in drv:
            adjustments.append(adj("Football IQ fade", "rush yards x0.92 when leading"))
        cal = re.search(r"published calibration x([\d.]+)", drv)
        if cal:
            adjustments.append(adj("published-number calibration", f"x{cal.group(1)}"))
        return baseline, adjustments

    # receptions
    m = re.search(r"team targets\s+([\d.]+)\s+x\s+tgt share\s+([\d.]+)%", drv)
    if m and stat == "receptions":
        baseline.update({
            "source": "team targets x target share x catch rate",
            "team_targets": float(m.group(1)),
            "share": float(m.group(2)) / 100,
        })
        cr = re.search(r"x catch%\s+([\d.]+)%", drv)
        if cr:
            baseline["catch_rate"] = float(cr.group(1)) / 100
        if "3.7 check-down +10%" in drv:
            adjustments.append(adj("3.7 check-down (pressure or IQ fade)", "RB/TE receptions x1.10"))
        rec = re.search(r"team-reconciled x([\d.]+)", drv)
        if rec:
            adjustments.append(adj("team receptions reconciled to the QB completions prediction", f"x{rec.group(1)}"))
        cal = re.search(r"published calibration x([\d.]+)", drv)
        if cal:
            adjustments.append(adj("published-number calibration", f"x{cal.group(1)}"))
        return baseline, adjustments

    # rec yds
    m = re.search(r"targets x yds/tgt\s+([\d.]+)", drv)
    if m and stat == "rec yds":
        baseline.update({"source": "projected targets x yards per target (shrunk toward a position prior)", "yds_per_target": float(m.group(1))})
        if "3.7 outside WR -10%" in drv:
            adjustments.append(adj("3.7 check-down (pressure or IQ fade)", "outside WR yards x0.90"))
        rec = re.search(r"team-reconciled x([\d.]+)", drv)
        if rec:
            adjustments.append(adj("team receiving yards reconciled to the QB passing-yards prediction", f"x{rec.group(1)}"))
        cal = re.search(r"published calibration x([\d.]+)", drv)
        if cal:
            adjustments.append(adj("published-number calibration", f"x{cal.group(1)}"))
        return baseline, adjustments

    if stat == "rush+rec yds":
        baseline["source"] = "rush yards + receiving yards (partial covariance), never below the rush-yards number"
        return baseline, adjustments

    # fallback: keep the raw driver as the baseline source
    baseline["source"] = drv or "volume model"
    return baseline, adjustments


def parse_volume_all(text):
    """Parse VOLUME_ALL.md into row dicts: away, home, team, player, stat, model_floor/pred/ceil, n, driver, script."""
    rows = []
    game = (None, None)
    team = None
    header_re = re.compile(r"^##\s+(\w+)\s+@\s+(\w+)\s+—")
    team_re = re.compile(r"^\*\*(\w+)\*\*\s+\((LEAD|TRAIL);\s*IQ score\s+(-?\d+);\s*3\.3\s+(TRIGGERED|no)")
    team_flags = {}
    # table rows
    for line in str(text or "").splitlines():
        hm = header_re.match(line)
        if hm:
            game = (hm.group(1), hm.group(2))
            team = None
            continue
        tm = team_re.match(line)
        if tm:
            team = tm.group(1)
            team_flags[(game, team)] = {"script": tm.group(2), "iq": int(tm.group(3)), "p33": tm.group(4) == "TRIGGERED"}
            continue
        tm2 = re.match(r"^\*\*(\w+)\*\*\s+\((LEAD|TRAIL)", line)
        if tm2 and not team:
            team = tm2.group(1)
            continue
        if not line.startswith("| ") or line.startswith("| Player") or line.startswith("|---"):
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 10:
            continue
        player, stat = parts[0], norm_stat(parts[1])
        if stat not in CATS and stat not in LABEL:
            continue
        # volume table: Player, Stat, Floor, Median, Ceiling, n, Method, a, b, driver
        # or sec11: Player (TEAM), Stat, Floor, Median, Ceiling, a, b, Lower, Script, driver
        team_here = team
        pm = re.match(r"^(.+?)\s+\((\w+)\)$", player)
        if pm:
            player, team_here = pm.group(1), pm.group(2)
        try:
            n = int(parts[5]) if parts[5].isdigit() else None
        except ValueError:
            n = None
        driver = parts[-1]
        flags = team_flags.get((game, team_here), {})
        rows.append({
            "away": game[0], "home": game[1], "team": team_here,
            "player": player, "stat": stat,
            "model_floor": _num(parts[2]), "model_prediction": _num(parts[3]), "model_ceiling": _num(parts[4]),
            "n": n, "driver": driver, "method": parts[6] if len(parts) > 6 else "",
            "p33": flags.get("p33"), "iq": flags.get("iq"), "script": flags.get("script"),
        })
    return rows


def _num(s):
    s = str(s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def parse_published_triplets(published):
    """Yield {away,home,team,player,player_short,stat,floor,prediction,ceiling} from PUBLISHED.json."""
    out = []
    trip_re = re.compile(
        r"^- (.+?): (pass att|completions|pass yds|pass TDs|INTs|rush att|rush yds|receptions|rec yds|rush\+rec yds|team points|team FGs|team sacks|team total yards) floor (\d+) / prediction (\d+) / ceiling (\d+)"
    )
    items = published.get("items") if isinstance(published, dict) else published
    for it in items or []:
        if not isinstance(it, dict) or not it.get("display"):
            continue
        for d in it["display"]:
            m = trip_re.match(str(d).split(" ▽")[0].strip())
            if not m:
                continue
            st = norm_stat(m.group(2))
            out.append({
                "away": it.get("a"), "home": it.get("h"), "team": it.get("team"),
                "player": it.get("full") or m.group(1), "player_short": it.get("name") or m.group(1),
                "stat": st, "floor": int(m.group(3)), "prediction": int(m.group(4)), "ceiling": int(m.group(5)),
                "game_header": it.get("game"),
            })
    return out


def parse_game_markdown(text, away=None, home=None):
    """Game-level record pieces from a CAR_at_TB.md style report (section 8–9)."""
    rec = {"kind": "game", "away": away, "home": home, "baseline": {}, "adjustments": [],
           "checked_not_applied": [], "notes": []}
    if not text:
        return rec
    first = (text.splitlines() or [""])[0]
    hm = re.search(r"#\s+(\w+)\s+@\s+(\w+),\s+(.+)", first)
    if hm:
        rec["away"] = rec["away"] or hm.group(1)
        rec["home"] = rec["home"] or hm.group(2)
        rec["kickoff"] = hm.group(3).strip()
    sm = re.search(
        r"Projected score:\s+\*\*(\w+)\s+([\d.]+)\s+[–-]\s+(\w+)\s+([\d.]+)\*\*\s+\(margin\s+(\w+)\s+by\s+([\d.]+),\s+total\s+([\d.]+)\)\.\s+Script:\s+(.+?),\s+confidence\s+(\w+)",
        text,
    )
    if sm:
        rec["away_pts"] = float(sm.group(2)); rec["home_pts"] = float(sm.group(4))
        rec["fav"] = sm.group(5); rec["margin"] = float(sm.group(6)); rec["total"] = float(sm.group(7))
        rec["script"] = sm.group(8).strip(); rec["confidence"] = sm.group(9)
        rec["baseline"] = {
            "source": "points = drives x points per drive (own offense, shrunk toward league; opponent defensive points-per-drive dropped in R17)",
            "value": rec["total"],
        }
    # weather: never dump a raw ESPN dict (it can contain URLs)
    wm = re.search(r"- Weather:\s+(.*)", text)
    if wm:
        w = wm.group(1).strip()
        missing = "NOT FOUND" in w or "not pulled" in w.lower()
        rec["weather_found"] = not missing
        rec["weather_summary"] = _plain_weather(w)
        rec["weather"] = PW.parse_weather(w, rec.get("kickoff"))
        rec["weather"]["fired"] = rec["weather"].get("fired") or ("WEATHER FLAG" in w)
        rec["weather_plain"] = PW.weather_sentence(rec["weather"])
        rec["weather_small"] = PW.weather_small_print(rec["weather"])
        if missing:
            rec["checked_not_applied"].append({
                "metric": "8.1 weather",
                "reason": "This build had no usable hourly forecast for the kickoff window, so the weather flag was not set and no wind or precipitation adjustment was applied.",
            })
        elif "WEATHER FLAG" in w or "8.1" in w and "FLAG" in w:
            rec["adjustments"].append(adj("8.1 weather", rec["weather_summary"], delta=-1, applied_to="team points",
                                          note="Pass rate -0.02, pass/rec yards -5%, each team score -1 when the flag fires."))
        else:
            rec["checked_not_applied"].append({
                "metric": "8.1 weather",
                "reason": f"Forecast was checked ({rec['weather_summary']}). The 8.1 flag did not fire (needs sustained wind 15+ mph, a 25+ mph gust in the kickoff window, or heavy precip).",
            })
    if re.search(r"Referee crew: NOT FOUND", text):
        rec["crew_status"] = "missing"
        rec["crew_note"] = "No crew assignment was pulled, so referee tendencies could not be applied (fail-closed to a neutral 0)."
        rec["checked_not_applied"].append({
            "metric": "referee crew tendencies",
            "reason": rec["crew_note"],
        })
    elif re.search(r"Referee crew:", text):
        _cm = re.search(r"Referee crew:\s+(.+?)\s+\[", text)
        if _cm:
            rec["crew_name"] = _cm.group(1).strip()
        # Crew is known. Tendencies are wired in the R21 metric layer (player cards show ref_pen / ref_plays,
        # including a true 0 when the crew is known and the prior is league-average). This is not a source gap.
        rec["crew_status"] = "assigned"
        rec["crew_note"] = ("Referee crew was listed. Penalty and pace tendencies are wired in the R21 metric layer "
                            "(a true 0 means the crew's prior matches the league, not that the crew is missing).")
    fr = PW.parse_freshness_from_markdown(text, rec)
    if fr:
        rec["freshness"] = fr

    for team in filter(None, [rec.get("away"), rec.get("home")]):
        tm = re.search(
            rf"- {team}: base = ([\d.]+) drives x ([\d.]+) pts/drive.*?=\s+([\d.]+); adjustments:\s+(.*?)\s+->\s+\*\*([\d.]+)\*\*",
            text,
        )
        if not tm:
            continue
        rec.setdefault("team_scores", {})[team] = {
            "drives": float(tm.group(1)), "ppd": float(tm.group(2)), "base": float(tm.group(3)),
            "score": float(tm.group(5)),
        }
        for piece in _split_adj_clause(tm.group(4)):
            name, val = piece
            rec["adjustments"].append(adj(f"{team}: {name}", name, delta=val, applied_to="team points"))
    return rec


def _split_adj_clause(s):
    """Split 'name +1.4; other name -1.3' into (name, value) pairs."""
    out = []
    # split on '; ' then parse trailing signed number
    for part in re.split(r";\s+(?=(?:\d\.\d|F\d|R\d|home field|§))", s):
        part = part.strip()
        if not part:
            continue
        m = re.search(r"([+-][\d.]+)\s*$", part)
        if m:
            out.append((part[:m.start()].strip(), float(m.group(1))))
        else:
            out.append((part, None))
    return out


def _plain_weather(raw):
    if "NOT FOUND" in raw:
        # keep the venue clause, drop any raw ESPN dict
        venue = raw.split(":")[0].strip()
        em = re.search(r"'temperature':\s*(\d+).*?'gust':\s*(\d+).*?'precipitation':\s*(\d+)", raw)
        if em:
            return f"{venue}: weather.gov hourly forecast was not found. ESPN report: {em.group(1)}F, gust {em.group(2)} mph, precip chance {em.group(3)}%."
        return f"{venue}: weather.gov hourly forecast was not found."
    return re.sub(r"\s+", " ", raw)[:400]


# ---- ROUND 21 metric layer (METRICS_APPLIED.json written by thresholds.py). Every audit metric is listed on every line it can touch,
# with its input value, fitted weight, shrink flag and the change it made, even when that change is zero.
ML_STAT = {"pass TD": "pass TDs", "INT": "INTs"}


def load_metric_layer(path):
    if not path or not os.path.exists(path):
        return None
    try:
        return json.load(open(path))
    except Exception:  # noqa: BLE001
        return None


# Dec 26 2026: QB pass att / completions / pass yds added to match r23_model.KEEP_STATS (r23-2, PR 192); without them the
# write-up matched no R23 record for QB lines and the fresh math check failed 52 QB lines (pub = R23, write-up = factor layer).
R23_STATS = ("pass att", "completions", "pass yds", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds")
_MED_R23 = re.compile(r"^- (?P<game>.+) \| (?P<line>[^|]+?) \| model (?P<v0>\d+) (?P<stat>[^|(]+?) \(R23 learned-model prediction (?P<pr>\d+)\)")  # game header itself holds " | "


def load_r23(build_dir):
    """R23 learned-model lines for this build (P0 Dec 18 2026). New builds: R23_APPLIED.json (exact unrounded median, ratio, clamp,
    model range inputs, the factor-layer record it replaced). Builds from before it: PUBLISHED_MEDIANS.md marks each R23 line with
    its starting number and rounded prediction (exact=False). Returns a list of dicts or None."""
    if not build_dir:
        return None
    p = os.path.join(build_dir, "R23_APPLIED.json")
    if os.path.exists(p):
        try:
            return [dict(ln, exact=True) for ln in (json.load(open(p)).get("lines") or [])]
        except Exception:  # noqa: BLE001
            pass
    p = os.path.join(build_dir, "PUBLISHED_MEDIANS.md")
    if not os.path.exists(p):
        return None
    out = []
    for raw in open(p).read().splitlines():
        m = _MED_R23.match(raw.strip())
        if not m:
            continue
        st = {"reception": "receptions"}.get(m.group("stat"), m.group("stat"))
        line = m.group("line")
        nm = re.match(r"^(.+?) \d+ (?:" + "|".join(re.escape(x) for x in ("rush att", "rush yds", "receptions", "reception", "rec yds", "rush+rec yds")) + r")$", line)
        out.append({"game": m.group("game"), "name": nm.group(1) if nm else line, "team": None, "stat": st,
                    "v0": int(m.group("v0")), "pred": int(m.group("pr")), "r23": None, "ratio": None, "exact": False})
    return out or None


LM_STAT = {"pass TD": "pass TDs", "INT": "INTs"}


def load_line_math(build_dir):
    """LINE_MATH.json (P0 Dec 18 2026): every published line with the numbers behind its prediction, floor and ceiling. None when
    the build predates it."""
    p = os.path.join(build_dir or ".", "LINE_MATH.json")
    if not build_dir or not os.path.exists(p):
        return None
    try:
        return json.load(open(p)).get("lines") or None
    except Exception:  # noqa: BLE001
        return None


def match_line_math(lm, pub):
    """The LINE_MATH record for this published line (same team, same stat, same player or team name, same published numbers)."""
    if not lm:
        return None
    st = LM_STAT.get(pub.get("stat"), pub.get("stat"))
    team_stat = str(st).startswith("team ")
    hits = []
    for ln in lm:
        if ln.get("stat") != st or (pub.get("team") and ln.get("team") and ln["team"] != pub["team"]):
            continue
        if team_stat:
            if pub.get("team") and ln.get("team") != pub.get("team"):
                continue
        elif not (same_player(ln.get("name"), pub.get("player")) or same_player(ln.get("name"), pub.get("player_short"))):
            continue
        hits.append(ln)
    if len(hits) > 1:
        def _fin(h):
            f = h.get("final") or {"floor": h.get("floor"), "prediction": h.get("pred"), "ceiling": h.get("ceiling")}
            return (f.get("floor"), f.get("prediction"), f.get("ceiling"))
        hits = [h for h in hits if _fin(h) == (pub.get("floor"), pub.get("prediction"), pub.get("ceiling"))] or hits[:0]
    return hits[0] if len(hits) == 1 else None


def _sib_ceil(published_rows, pub):
    """His highest rushing / receiving ceiling in the same game (the rush + receiving ceiling rule)."""
    if pub.get("stat") != "rush+rec yds":
        return None
    cs = [q.get("ceiling") for q in published_rows if q.get("stat") in ("rush yds", "rec yds") and q.get("team") == pub.get("team")
          and (q.get("away"), q.get("home")) == (pub.get("away"), pub.get("home")) and q.get("ceiling") is not None
          and same_player(q.get("player"), pub.get("player"))]
    return max(cs) if cs else None


def match_r23_line(r23, pub):
    """The R23 record for this published line, or None (the line kept the old path)."""
    if not r23 or pub.get("stat") not in R23_STATS:
        return None
    hits = []
    for ln in r23:
        if ln.get("stat") != pub.get("stat"):
            continue
        if ln.get("team") and pub.get("team") and ln["team"] != pub["team"]:
            continue
        if not (same_player(ln.get("name"), pub.get("player")) or same_player(ln.get("name"), pub.get("player_short"))):
            continue
        hits.append(ln)
    if len(hits) == 1:
        return hits[0]
    # older builds (PUBLISHED_MEDIANS.md) carry no team code and name the game by full team names: narrow by the published number
    hits = [h for h in hits if h.get("pred") is None or h.get("pred") == pub.get("prediction")]
    return hits[0] if len(hits) == 1 else None


def match_metric_line(ml, pub):
    if not ml or not ml.get("lines"):
        return None
    st = ML_STAT.get(pub.get("stat"), pub.get("stat"))
    for ln in ml["lines"]:
        if ln.get("dist"):
            continue   # FIX G: display-only (full-distribution) records never attach to a published line
        if ln.get("stat") != st or (pub.get("team") and ln.get("team") != pub.get("team")):
            continue
        if st == "team points" or same_player(ln.get("name"), pub.get("player")) or same_player(ln.get("name"), pub.get("player_short")):
            return ln
    return None


def unused_metrics(ml):
    """Registered metrics that reached no line in this build (shown on write-ups so an unused or unwired metric is never hidden)."""
    reg = (ml or {}).get("registry")
    if not isinstance(reg, list):
        return []
    used = {m.get("metric_id") for ln in (ml or {}).get("lines") or [] if not ln.get("dist") for m in ln.get("metrics") or []}
    out = []
    for r in reg:
        if not isinstance(r, dict) or r.get("id") in used or r.get("id") in getattr(PW, "FACTOR_SKIP", ()):
            continue
        # P2 Dec 18 2026: context-only items (shown, never used in a number) are not "unused", and the internal id is never printed
        # (Week 15 team-points write-ups said "... (sleeper_context)").
        if r.get("role") == "context" or (PW.FACTORS.get(r.get("id")) or (None,))[0] == PW.T_CTX:
            continue
        t = PW.factor_text(r.get("id"), None)
        nm = (t or {}).get("name") or r.get("label")
        if nm:
            out.append(nm)
    return out


def metric_rows(ln):
    """Group feature rows by metric: [{metric, inputs, weights, shrunk, delta, oos, status}]."""
    out, idx = [], {}
    for m in (ln or {}).get("metrics") or []:
        k = m.get("metric_id") or m.get("metric")
        if k not in idx:
            idx[k] = len(out)
            out.append({"metric": m.get("metric"), "metric_id": k, "status": m.get("status"), "features": [], "delta": 0.0})
        o = out[idx[k]]
        o["features"].append({kk: m.get(kk) for kk in ("feature", "input", "weight", "shrink", "delta", "oos", "applied", "covered_by", "fitted_delta")})
        o["delta"] = round(o["delta"] + float(m.get("delta") or 0.0), 2)
    return out


def _render_metric_layer(rec):
    ln = rec.get("metric_layer")
    if not ln:
        return []
    stat = norm_stat(rec.get("stat"))
    lines = [f"Every football metric we track, with its fitted weight (R21 metric layer, weights fit walk-forward out of sample through {ln.get('weights_through')}):"]
    cap = ln.get("cap") or {}
    lines.append(f"Prediction before the metric layer: {_fmt(ln.get('pred_in'), stat)}. Combined metric multiplier: ×{ln.get('mult')} "
                 f"(allowed range ×{cap.get('lo', 0.9)}–×{cap.get('hi', 1.1)}: the layer's own ±10%, and the volume modifiers plus this layer together stay within ±25% of the core median, rule 11.4). "
                 f"Prediction after: {_fmt(ln.get('pred'), stat)}.")
    for m in metric_rows(ln):
        parts = []
        for f in m["features"]:
            bit = f"{f['feature']} input {f['input'] if f['input'] is not None else 'n/a'}, weight {float(f['weight'] or 0):+.4f} per SD"
            if f.get("shrink") is not None and float(f["shrink"]) < 1:
                bit += f" (shrunk ×{float(f['shrink']):.2f}: it hurt out of sample on earlier weeks)"
            if f.get("oos") is not None:
                bit += f", out-of-sample effect {float(f['oos']):+.3f} per line"
            if f.get("applied") is False:
                bit += (f"; control only, not applied: the volume model already covers it ({f.get('covered_by')})"
                        + (f", so its fitted {float(f.get('fitted_delta') or 0):+.1f} is not added again" if f.get("fitted_delta") else ""))
            # Referee features are a deviation from league. A true 0 with a known crew means the prior
            # matches the league — do not call that "assignment missing". Only flag a 0 when the crew
            # is unknown for this game (fail-closed).
            if f.get("feature") in ("ref_pen", "ref_plays") and (f.get("input") in (0, 0.0) or f.get("input") is None):
                if rec.get("crew_status") != "assigned":
                    bit += "; assignment missing or neutral 0 (fail-closed when the crew is unknown)"
            parts.append(bit)
        tag = {"proxy": " [proxy source]", "partial-data": " [real source only where published]",
               "unavailable": " [this season's feed not published]", "stale": " [this season's feed behind]",
               "prior only": " [last season's rates plus live stand-ins]"}.get(m.get("status"), "")
        lines.append(f"- {m['metric']}{tag}: {'; '.join(parts)}. Moved this line {m['delta']:+.1f}.")
    if ln.get("range"):
        lines.append("The metric layer moves only the prediction. The floor and ceiling are the model's own 10th and 90th percentiles around "
                     "the adjusted prediction (the whole range moves with it); no hit-rate target is involved.")
    return lines


MR_FLOOR_Q, MR_CEIL_Q = 0.10, 0.90   # football/model_range.py (fixed quantiles of the model's own range; never fit to a hit rate)
_POIS_STATS = {"pass TD", "pass TDs", "INT", "INTs", "team FGs", "team sacks"}


def floor_ceiling_record(stat, prediction, flags=None, floor=None, ceiling=None, rec_log=None, a2_used=None, vol=None):
    """Describe how the published floor and ceiling were derived (MODEL RANGE, James t236u Nov 30 2026: "No hit rates").
    Floor = the model's own 10th percentile for the line, ceiling = its 90th percentile. No hit-rate target is involved.
    vol: the volume model row (model_floor / model_prediction / model_ceiling = its 20th / 50th / 80th percentiles)."""
    stat = norm_stat(stat)
    floor_rec = {"value": floor, "applied_to": "floor", "method": "model range", "quantile": MR_FLOOR_Q}
    ceil_rec = {"value": ceiling, "applied_to": "ceiling", "method": "model range", "quantile": MR_CEIL_Q}
    if stat in _POIS_STATS:
        src = "the model's Poisson rate for this line"
        floor_rec["source"] = ceil_rec["source"] = src
        floor_rec["sample"] = f"the largest count the model gives at least a {1 - MR_FLOOR_Q:.0%} chance of reaching"
        ceil_rec["sample"] = f"the count the model puts at its {MR_CEIL_Q:.0%} point"
    elif stat == "team points":
        floor_rec["source"] = ceil_rec["source"] = "the game simulation's spread of this team's points"
    else:
        lo, md, hi = ((vol or {}).get("model_floor"), (vol or {}).get("model_prediction"), (vol or {}).get("model_ceiling"))
        floor_rec["source"] = ceil_rec["source"] = "the volume model's own spread for this player (his game-to-game variation)"
        if lo is not None and md is not None and hi is not None:
            band = f"{_fmt(lo, stat)} / {_fmt(md, stat)} / {_fmt(hi, stat)}"
            floor_rec["band"] = ceil_rec["band"] = band
            floor_rec["sample"] = ceil_rec["sample"] = f"volume model band (20th / 50th / 80th percentile) {band}, read as a bell curve and extended to the 10th and 90th percentiles"
    return floor_rec, ceil_rec


def hit_rate(stat, flags=None, calibration=None):
    """Graded history for this stat type, INFORMATION ONLY (James t236u Nov 30 2026): it never sets, blocks or removes a line.
    Returns None when no measured graded history is provided (no design targets, no fitted tables)."""
    stat = norm_stat(stat)
    if calibration and stat in calibration and calibration[stat].get("n") and calibration[stat].get("source") == "graded":
        c = calibration[stat]
        return {"floor": c.get("p_floor"), "n": c.get("n"), "info_only": True,
                "source": "graded history from weeks before this one (earlier weeks used the older floor rules)"}
    return None


def layer_off_reason(metric_layer=None, flags=None, default="METRICS_APPLIED.json missing"):
    """Honest reason the R21 layer did not attach to a line. Never uses the stale pre-R21 'not sourced' list."""
    flags = flags or {}
    enabled = ((flags.get("metric_layer") or {}).get("enabled"))
    if enabled is False:
        return 'the metric layer is switched off (flags_override.json metric_layer.enabled is false)'
    if metric_layer and metric_layer.get("reason"):
        return metric_layer["reason"]
    if metric_layer and metric_layer.get("ok"):
        return "this line was not in the metric-layer state"
    return default


def checked_not_applied(applied_metrics, extra=None, metric_layer_on=False, metric_layer_reason=None):
    """Build the 'other notes / remaining gaps' list.

    When the metric layer is on, do not list wired R21 features as unused. When it is off, name them
    once with the off-reason. Genuine remaining source gaps (2026 participation shells, PFF paid grades)
    are always listed. `extra` carries line- or game-specific notes (weather, missing referee assignment).
    """
    used = {str(m).lower() for m in (applied_metrics or [])}
    out = []
    if not metric_layer_on:
        why = metric_layer_reason or "METRICS_APPLIED.json missing"
        out.append({
            "metric": "R21 metric layer",
            "reason": f"{WIRED_R21} are wired in the R21 metric layer, but were not applied to this line: {why}.",
        })
    for g in GENUINE_GAPS:
        key = g["metric"].lower()
        if any(u in key or key in u for u in used):
            continue
        out.append(dict(g))
    for e in extra or []:
        if e and e.get("metric"):
            # replace a generic gap with the specific reason
            out = [g for g in out if g["metric"].lower() not in e["metric"].lower() and e["metric"].lower() not in g["metric"].lower()]
            out.insert(0, e)
    return out


def render_player_tech(rec):
    """TECHNICAL write-up (rule codes, fitted weights, source notes). Engineering detail only: the dashboard keeps it
    behind a collapsed 'Technical details' control; the user-facing text is render_player()."""
    name = rec.get("player") or "This player"
    stat = norm_stat(rec.get("stat"))
    lab = LABEL.get(stat, stat)
    fl, pr, ce = rec.get("floor") or {}, rec.get("prediction"), rec.get("ceiling") or {}
    fv, pv, cv = fl.get("value"), pr, ce.get("value")
    lines = []
    title = f"{name} — {lab}"
    if fv is not None and pv is not None and cv is not None:
        title += f"\nFloor { _fmt(fv, stat) } / Prediction { _fmt(pv, stat) } / Ceiling { _fmt(cv, stat) }"
    lines.append(title)
    lines.append("")
    lines.append("These numbers come only from football metrics (play-by-play, usage, injuries, weather, travel, and ratings built from game results). They are not set from a betting line.")
    if rec.get("asof"):
        lines.append(f"Source build: {str(rec['asof']).rstrip('.')}.")
    lines.append("")

    b = rec.get("baseline") or {}
    n = (b.get("sample") or {}).get("games") or rec.get("games")
    if stat == "pass att" and b.get("plays") is not None:
        lines.append(_render_pass_att(rec, b, n))
    else:
        src = b.get("source") or "the volume model"
        if b.get("value") is not None:
            lines.append(f"Baseline: {src}. Starting value: {_fmt(b['value'], stat)}.")
        else:
            lines.append(f"Baseline: {src}.")
        if n:
            lines.append(f"The player's own sample is {n} game{'s' if n != 1 else ''} this season with at least 8 offensive snaps.")
        extras = []
        for key, label in (("ypa", "yards per attempt"), ("ypc", "yards per carry"), ("yds_per_target", "yards per target"),
                           ("catch_rate", "catch rate"), ("share", "share"), ("team_targets", "team targets"),
                           ("team_rushes", "team non-QB rushes")):
            if key in b and b[key] is not None:
                val = b[key]
                extras.append(f"{label} {val:.1%}" if isinstance(val, float) and val <= 1 and key in ("catch_rate", "share") else f"{label} {val}")
        if extras:
            lines.append("Inputs: " + "; ".join(extras) + ".")
        lines.append("")

    adjs = rec.get("adjustments") or []
    if adjs:
        lines.append("Adjustments that moved the prediction:")
        for a in adjs:
            bit = f"- {a['metric']}: {a.get('input') or ''}".rstrip(": ")
            if a.get("delta") is not None:
                bit += f" (about {a['delta']:+.1f} on the raw prediction)"
            if a.get("note"):
                bit += f". {a['note']}"
            lines.append(bit)
        lines.append("")

    if fl:
        lines.append(_render_floor(stat, fl, pv))
        lines.append("")
    if ce:
        lines.append(_render_ceiling(stat, ce, pv))
        lines.append("")

    hr = rec.get("hit_rate") or {}
    if hr.get("floor") is not None and hr.get("n"):
        lines.append(f"For information only: on {int(hr['n'])} graded {lab.lower()} lines from earlier weeks, the actual reached the published floor "
                     f"{hr['floor']:.0%} of the time. That history does not set this floor and never blocks or removes a line.")
        lines.append("")

    mll = _render_metric_layer(rec)
    if mll:
        lines.extend(mll)
        lines.append("")
    gaps = rec.get("checked_not_applied") or []
    if gaps:
        lines.append("Other notes and remaining source gaps:")
        for g in gaps:
            lines.append(f"- {g['metric']}: {g['reason']}")
    return "\n".join(lines).strip() + "\n"


def _render_pass_att(rec, b, n):
    bits = []
    season = b.get("season_pass_rate"); last4 = b.get("last4_pass_rate"); snaps = (b.get("sample") or {}).get("neutral_snaps")
    bits.append(
        f"The prediction starts from the team's expected pass volume in this game. "
        f"{rec.get('team') or 'The offense'} is projected for {b['plays']:.1f} offensive plays. "
        f"The pass rate starts at {b['pass_rate_base']:.1%}"
        + (f", a 60/40 blend of the last 4 games ({last4:.1%}) and the 2026 season ({season:.1%}) in neutral score states"
           + (f" ({snaps} snaps)" if snaps else "") if season is not None else "")
        + ". That is rule F14.17 / F14.26."
    )
    # adjustments described separately
    bits.append(
        f"After the adjustments below, the pass rate is {b['pass_rate']:.1%}, or {b['dropbacks']:.1f} dropbacks. "
        f"Pass attempts = dropbacks minus expected sacks ({b['sacks']:.1f}) and scrambles ({b['scrambles']:.1f})"
        + (f", which is about {b['value']:.1f}" if b.get("value") is not None else "")
        + (f", rounded to the published prediction of {_fmt(rec.get('prediction'), 'pass att')}" if rec.get("prediction") is not None else "")
        + "."
    )
    if n:
        bits.append(f"This uses {n} of the quarterback's 2026 games with at least 8 offensive snaps.")
    return "\n\n".join(bits) + "\n"


def _render_floor(stat, fl, pred):
    val = _fmt(fl.get("value"), stat)
    q = float(fl.get("quantile") or MR_FLOOR_Q)
    txt = (f"Floor {val} is the low end of the model's own range for this line: its {q:.0%} point, so the model expects the actual "
           f"to come in below it about {q:.0%} of the time. It comes from {fl.get('source') or 'the model distribution'}")
    if fl.get("sample"):
        txt += f" ({fl['sample']})"
    return txt + ". It is a fixed point of the model's range, not a number tuned to a past hit rate."


def _render_ceiling(stat, ce, pred):
    val = _fmt(ce.get("value"), stat)
    q = float(ce.get("quantile") or MR_CEIL_Q)
    txt = (f"Ceiling {val} is the high end of the same range: the model's {q:.0%} point, so it expects the actual to stay at or "
           f"under it about {q:.0%} of the time")
    if stat == "rush+rec yds":
        txt += " (never below the same player's rushing-yards or receiving-yards ceiling)"
    return txt + "."


def render_active_metrics(groups=None):
    """Concise Game-tab section listing every metric group that is actively used."""
    groups = groups or ACTIVE_METRIC_GROUPS
    lines = [
        "Metrics actively used",
        "The R21 metric layer is on. Every group below is wired and used. "
        "Applied groups can move the prediction; control-only groups are fit so they are not "
        "double-counted with the volume/game model. A group whose free feed has too little history yet is held at 0 "
        "(and says so below) until enough weeks have accumulated.",
    ]
    buckets = [
        ("Applied", "applied"),
        ("Control-only (already in the volume/game model)", "control-only"),
        ("Mixed (part applied, part control-only)", "mixed"),
        ("Context only (shown, never applied)", "context"),
    ]
    for title, role in buckets:
        chunk = [g for g in groups if g.get("role") == role]
        if not chunk:
            continue
        lines.append(f"{title}:")
        for g in chunk:
            note = f" — {g['note']}" if g.get("note") else ""
            lines.append(f"- {g['label']}{note}")
    lines.append(
        "Also wired, with the same applied vs control-only rules: explosive-play matchup, unit EPA matchup, "
        "red-zone opportunity share, line health (control-only, already in the 3.3 trigger), "
        "lead/trail role split (control-only, already in volume game script), and QB wind split / precipitation "
        "(control-only, already in the 8.1 weather flag)."
    )
    return "\n".join(lines)


def render_game_tech(rec):
    """TECHNICAL game write-up (see render_player_tech). User-facing text is render_game()."""
    away, home = rec.get("away") or "Away", rec.get("home") or "Home"
    lines = [f"{away} at {home} — team totals and margin"]
    if rec.get("kickoff"):
        lines[0] += f"\n{rec['kickoff']}"
    lines.append("")
    lines.append("These team numbers come only from football metrics. The projected margin is ours, not a betting spread.")
    lines.append("")
    if rec.get("away_pts") is not None:
        lines.append(
            f"Projected score: {away} {rec['away_pts']:.1f} – {home} {rec['home_pts']:.1f} "
            f"(margin {rec.get('fav')} by {rec.get('margin')}, total {rec.get('total')}). "
            f"Script: {rec.get('script')}. Confidence: {rec.get('confidence')}."
        )
        lines.append("")
    ts = rec.get("team_scores") or {}
    if ts:
        lines.append("How each team's points were built:")
        for team, d in ts.items():
            lines.append(f"- {team} base: {d['drives']:.1f} drives × {d['ppd']:.2f} points per drive = {d['base']:.1f}, finishing at {d['score']:.1f} after the adjustments below.")
        lines.append("")
    if rec.get("weather_summary"):
        lines.append(f"Weather: {rec['weather_summary']}")
        lines.append("")
    adjs = rec.get("adjustments") or []
    if adjs:
        lines.append("Adjustments that moved the team totals:")
        for a in adjs:
            inp = (a.get("input") or "").strip()
            bit = f"- {a['metric']}" if (not inp or inp == a['metric'] or a['metric'].endswith(inp)) else f"- {a['metric']}: {inp}"
            if a.get("delta") is not None:
                bit += f" ({a['delta']:+.1f} points)"
            lines.append(bit)
        lines.append("")
    if rec.get("metric_layer_summary"):
        lines.append(rec["metric_layer_summary"])
        lines.append("")
    if rec.get("metrics_active_text"):
        lines.append(rec["metrics_active_text"])
        lines.append("")
    if rec.get("crew_status") == "assigned" and rec.get("crew_note"):
        lines.append(rec["crew_note"])
        lines.append("")
    gaps = rec.get("checked_not_applied") or []
    if gaps:
        lines.append("Other notes and remaining source gaps:")
        for g in gaps:
            lines.append(f"- {g['metric']}: {g['reason']}")
    return "\n".join(lines).strip() + "\n"


# ======================================================================================================================
# PLAIN-FOOTBALL WRITE-UPS (James, Dec 4 2026: "talk more football vs this gibberish"). Wording and presentation only:
# every number below is one the model already produced. The old engineering text lives in render_*_tech().
# Format: lines starting "## " are section headings, "- " are bullets, "> " is small print; the dashboard styles them.
# ======================================================================================================================
def _clean_asof(asof):
    return re.sub(r"\s*\([^)]*\)\s*$", "", str(asof or "")).strip().rstrip(".")


def _other(rec, team=None):
    team = team or rec.get("team")
    return rec.get("home") if team == rec.get("away") else rec.get("away")


def summarize_factors(ml_lines):
    """Per-factor roll-up of one game's player lines: how many lines it moved and by what percent, on average."""
    agg = {}
    for ln in ml_lines or []:
        pin = abs(float(ln.get("pred_in") or 0)) or 1.0
        mov, quiet, els, nod = PW.classify_rows(metric_rows(ln))
        for kind, rows in (("moved", mov), ("quiet", quiet), ("elsewhere", els), ("nodata", nod)):
            for r in rows:
                a = agg.setdefault(r["metric_id"], dict(moved=0, quiet=0, elsewhere=0, nodata=0, pct=0.0, lines=0))
                a[kind] += 1
                a["lines"] += 1
                if kind == "moved":
                    a["pct"] += abs(r["delta"]) / max(pin, 1.0) * 100
    for a in agg.values():
        a["avg_pct"] = round(a["pct"] / a["moved"], 1) if a["moved"] else 0.0
        del a["pct"]
    return agg


def _factor_status(a):
    if a["moved"]:
        return "moved"
    if a["elsewhere"] and a["elsewhere"] == a["lines"]:
        return "elsewhere"
    if a["nodata"] and a["quiet"] == 0:
        return "nodata"
    return "quiet"


def _lc(t):
    return t[:1].lower() + t[1:] if t else t


def _elsewhere_items(mids, opp=None):
    out = []
    for m in mids:
        t = PW.factor_text(m, opp)
        why = f" ({_lc(t['elsewhere']).rstrip('.')})" if t.get("elsewhere") else ""
        out.append(f"{t['name']}{why}")
    return out


TINY_PCT = 0.5   # average change below this (in percent) counts as barely moving a number


def render_factors_game(rec):
    """Game-level 'which football factors we use' section, grouped by theme. Plain words only."""
    agg = rec.get("factor_summary")
    lines = ["## Which football factors we use"]
    if not agg:
        lines.append("The detailed factor-by-factor check did not run for this build, so the factors below are not being applied to player lines.")
        agg = {}
        ml_on = False
    else:
        ml_on = True
        n = rec.get("factor_lines")
        lines.append("We check every factor below on every player line" + (f" ({n} player lines in this game)" if n else "") +
                     ". 'Moved' means it changed that player's projection, and the percent is the average change on the lines it moved.")
    status = {}
    for mid in PW.FACTORS:
        if mid in agg:
            status[mid] = _factor_status(agg[mid])
        elif PW.FACTORS[mid][0] == PW.T_CTX:
            status[mid] = "context"
        elif not ml_on:
            status[mid] = "off"
        else:
            status[mid] = "quiet"
    for theme in PW.THEME_ORDER:
        mids = [m for m in PW.FACTORS if PW.FACTORS[m][0] == theme]
        if not mids:
            continue
        lines.append("")
        lines.append(theme)
        moved = sorted((m for m in mids if status[m] == "moved"), key=lambda m: -agg[m]["avg_pct"])
        big = [m for m in moved if agg[m]["avg_pct"] >= TINY_PCT]
        tiny = [m for m in moved if agg[m]["avg_pct"] < TINY_PCT]
        for m in big:
            t, a = PW.factor_text(m), agg[m]
            lines.append(f"- {t['name']}: {t['what']}. Moved {a['moved']} of {a['lines']} lines, by about {a['avg_pct']:.1f}% on average.")
        if tiny:
            lines.append(f"- Barely moved anything (under {TINY_PCT:g}% on average): " +
                         "; ".join(f"{PW.factor_text(m)['name']} ({agg[m]['avg_pct']:.1f}%)" for m in tiny) + ".")
        q = [PW.factor_text(m)["name"] for m in mids if status[m] == "quiet"]
        if q:
            lines.append("- Checked, no effect in this game: " + "; ".join(q) + ".")
        e = _elsewhere_items([m for m in mids if status[m] == "elsewhere"])
        if e:
            lines.append("- Counted somewhere else, so not added twice: " + "; ".join(e) + ".")
        nd = [PW.factor_text(m)["name"] for m in mids if status[m] == "nodata"]
        if nd:
            lines.append("- Not enough weeks of data yet to move a number: " + "; ".join(nd) + ".")
        c = [PW.factor_text(m)["name"] for m in mids if status[m] == "context"]
        if c:
            lines.append("- Shown for context only: " + "; ".join(c) + ".")
        o = [PW.factor_text(m)["name"] for m in mids if status[m] == "off"]
        if o:
            lines.append("- Not applied in this build: " + "; ".join(o) + ".")
    return lines


CANT_SEE = ("Exact personnel groupings and coverage calls for this season are not published until after it ends, so we use each team's "
            "tendencies and snap counts instead. Paid player-level line grades are not used; team-level blocking and pass-rush win rates stand in.")


def _render_game_core(rec):
    """User-facing game write-up in plain football English."""
    away, home = rec.get("away") or "Away", rec.get("home") or "Home"
    fa, fh = PW.team_full(away), PW.team_full(home)
    sa, sh = PW.team_short(away), PW.team_short(home)
    L = [f"{fa} at {fh}: how we see this game"]
    if rec.get("kickoff"):
        parts = [p.strip() for p in str(rec["kickoff"]).split(",")]
        ko = " · ".join(parts[:3])
        if len(parts) > 3:
            ko += " (" + ", ".join({"fieldturf": "FieldTurf"}.get(x.lower(), x) for x in parts[3:]) + ")"
        L.append(ko)
    L.append("")
    if rec.get("away_pts") is not None:
        fav = rec.get("fav")
        L.append(f"Projected score: {sa} {rec['away_pts']:.1f}, {sh} {rec['home_pts']:.1f} ({rec.get('total'):.1f} total).")
        if rec.get("published_margin") is None and rec.get("margin") is not None:
            L.append(f"That's {PW.team_short(fav) if fav else 'even'} by {rec.get('margin'):.1f}.")
        for line in PW.published_margin_lines(rec):
            L.append(line)
        po = PW.play_out_sentence(rec)
        if po:
            L.append(f"How it should play out: {po}")
        cs = PW.confidence_sentence(rec.get("confidence"))
        if cs:
            L.append(cs)
        L.append("> Built only from football data (play-by-play, usage, injuries, weather, travel). The margin is our own projection, not a betting spread.")
        L.append("")
        if rec.get("freshness") or rec.get("weather") or rec.get("asof"):
            if not rec.get("freshness"):
                PW.enrich_freshness(rec)
            L.extend(PW.render_freshness(rec))
            L.append("")
    ts = rec.get("team_scores") or {}
    qbs = rec.get("qbs") or {}
    if ts:
        L.append("## How each team's points were built")
        ds = {t: round(d["drives"]) for t, d in ts.items()}
        if len(set(ds.values())) == 1 and len(ts) == 2:
            (t1, d1), (t2, d2) = list(ts.items())
            L.append(f"Each team gets about {ds[t1]} possessions. {PW.team_short(t1)} averages about {d1['ppd']:.1f} points per drive and "
                     f"{PW.team_short(t2)} about {d2['ppd']:.1f}, which works out to {d1['base']:.1f} vs {d2['base']:.1f} points before adjustments.")
        else:
            for t, d in ts.items():
                L.append(f"{cap_first(PW.team_short(t))} gets about {d['drives']:.0f} possessions at about {d['ppd']:.1f} points per drive, "
                         f"or {d['base']:.1f} points before adjustments.")
        for t, d in ts.items():
            opp = home if t == away else away
            items, minor = [], []
            for a in rec.get("adjustments") or []:
                nm = str(a.get("metric", ""))
                if not nm.startswith(f"{t}: "):
                    continue
                raw = nm.split(": ", 1)[1]
                sent, kind = PW.plain_team_adjustment(raw, a.get("delta"), t, opp, qbs)
                (minor if kind == "minor" else items).append((sent, a.get("delta")))
            L.append("")
            L.append(f"What moved {PW.team_poss(t)} total ({d['base']:.1f} before adjustments, {d['score']:.1f} after):")
            items.sort(key=lambda x: -abs(x[1] or 0))
            for sent, dl in items:
                L.append(f"- {sent}" + (f" ({PW.signed(dl)})" if dl is not None else ""))
            if minor:
                tot = sum(x[1] or 0 for x in minor)
                L.append("- Minor tweaks: " + "; ".join(x[0][:1].lower() + x[0][1:] for x in minor) + f" ({PW.signed(tot)})")
            if not items and not minor:
                L.append("- No adjustments: this is just the base number.")
        L.append("")
    if rec.get("weather_plain"):
        L.append("## Weather")
        L.append(rec["weather_plain"])
        if rec.get("weather_small"):
            L.append(f"> {rec['weather_small']}")
        L.append("")
    cs = rec.get("crew_status")
    if cs:
        L.append("## Referee crew")
        if cs == "assigned":
            who = f" ({rec['crew_name']})" if rec.get("crew_name") else ""
            L.append(f"The crew is set{who}. How many penalties they call and how many plays they let run are built into the player projections.")
        else:
            L.append("The crew has not been announced yet, so there is no referee effect in these numbers.")
        L.append("")
    L.extend(render_factors_game(rec))
    L.append("")
    L.append("## What we can't see yet")
    L.append(CANT_SEE)
    return "\n".join(L).strip() + "\n"


def render_game(rec):
    """Game write-up; says so first when a starting QB changed (qb_reconfirm auto swap)."""
    return LW.with_starter_note(_render_game_core(rec), None, rec.get("away"), rec.get("home"))


def render_player(rec):
    """Player-line write-up; says so first when a starting QB changed for this game."""
    return LW.with_starter_note(_render_player_core(rec), rec.get("team"), rec.get("away"), rec.get("home"))


def cap_first(s):
    return PW.cap1(s)


def _range_paragraph(rec, stat, name, noun):
    fl, ce = rec.get("floor") or {}, rec.get("ceiling") or {}
    fv, cv, pv = fl.get("value"), ce.get("value"), rec.get("prediction")
    if fv is None or cv is None or pv is None:
        return []
    f, p, c = _fmt(fv, stat), _fmt(pv, stat), _fmt(cv, stat)
    team_stat = stat in ("team points", "team total yards", "team sacks")
    first = name if (name and name != "This player") else "He"
    out = [f"In a bad game, {first} should land around {f} {noun}. We expect about {p}. In a big game, around {c} is realistic."
           if not team_stat else
           f"In a bad game, we would expect around {f} {noun}. We expect about {p}. In a big game, around {c} is realistic."]
    out.append("About 1 game in 10 should come in below the floor, and about 1 in 10 above the ceiling.")
    if stat in ("pass TD", "INT", "team sacks"):
        why = "The range comes from how often our model expects this to happen in a game like this one."
    elif stat == "team points":
        why = "The range comes from simulating this game's drives many times."
    else:
        n = rec.get("games") or (rec.get("baseline") or {}).get("sample", {}).get("games")
        who = "their" if team_stat else "his"
        why = f"The range comes from how much {who} {noun} swing from game to game" + (f" ({n} games this season)" if n else "") + "."
    if fv in (0, 0.0):
        why += " A floor of 0 just means a game with none is well within the normal range."
    if stat == "rush+rec yds":
        why += " The ceiling is never below his rushing-only or receiving-only ceiling."
    out.append(why)
    return out


def factor_section(ln, stat, unit, opp, pred_in, unused=None, name=None):
    """The 'football factors' part of a write-up from one metric-layer record (published lines and, since Fix G Dec 5 2026,
    full-distribution lines). Returns the lines; an absent record gives the 'not attached' paragraph."""
    L = []
    if ln:
        movers, quiet, elsewhere, nodata = PW.classify_rows(metric_rows(ln))
        L.append("")
        L.append("## What else moved it: football factors")
        net = (float(ln["pred"]) - pred_in) if ln.get("pred") is not None else None
        total = sum(m["delta"] for m in movers)
        any_reduced = False
        if ln.get("info_only"):
            _mi = float(ln.get("mult_info") or 1.0)
            L.append(f"Shown for information, NOT applied: if applied, these factors would take the starting number from {RC.num(pred_in, stat)} "
                     f"to {RC.num(pred_in * _mi, stat)} (×{_mi:.3f}). They are not applied to this line because the walk-forward backtest on lines "
                     "like this one (players outside the set the weights are fit on, and display-only lines) showed no gain (Fix G, Dec 5 2026). "
                     "The numbers above are the model's numbers without them.")
        if ln.get("superseded_by") == "r23" and not ln.get("info_only"):
            _ms = float(ln.get("mult") or 1.0)
            L.append(f"Shown for information, NOT used for this line: these factors would take the starting number from {RC.num(pred_in, stat)} "
                     f"to {RC.num(pred_in * _ms, stat)} (×{_ms:.3f}), but this stat's prediction comes from the learned model "
                     "(the step-by-step arithmetic above), which replaced the factor layer for it on Dec 16 2026.")
        if movers:
            _raw = pred_in * float(ln.get("mult") or 1.0)
            if ln.get("info_only") or ln.get("superseded_by") == "r23":
                L.append("Biggest would-be effects first:")
            else:
                L.append(f"These factors take the starting number from {RC.num(pred_in, stat)} to {RC.num(_raw, stat)} before rounding "
                         f"(×{float(ln.get('mult') or 1.0):.3f}); it publishes as {_fmt(ln.get('pred'), stat)}. Biggest effects first:")
            for m in movers[:8]:
                t = PW.factor_text(m["metric_id"], opp)
                red = " (reduced strength)" if m.get("reduced") else ""
                any_reduced = any_reduced or bool(m.get("reduced"))
                L.append(f"- {t['name']}: {PW.signed(m['delta'])} {unit}{red}. {PW.cap1(t['what'])}.")
            rest = movers[8:]
            if rest:
                L.append("- Smaller effects: " + "; ".join(f"{PW.factor_text(m['metric_id'], opp)['name']} ({PW.signed(m['delta'])})" for m in rest) + ".")
            if any_reduced:
                L.append("Factors marked 'reduced strength' have not been reliable in earlier weeks, so they only count for a fraction of their size.")
            cap = ln.get("cap") or {}
            if not ln.get("info_only") and ln.get("superseded_by") != "r23" and net is not None and abs(abs(total) - abs(net)) > 1.0 and abs(total) > abs(net):
                lim = round((1 - float(cap.get("lo", 0.9))) * 100)
                L.append(f"Added up, these would change the number by {PW.signed(total)}, but the factors together are limited to a {lim}% change, "
                         f"so the net change is {PW.signed(net)}.")
        else:
            L.append("None of the football factors moved this number.")
        L.append("")
        L.append("## Checked, but no effect on this line")
        sect = False
        for theme, rows in PW.by_theme([(m["metric_id"], None) for m in quiet], opp):
            names = "; ".join(r[0] for r in rows)
            L.append(f"- {names}." if names == theme else f"- {theme}: {names}.")
            sect = True
        if elsewhere:
            L.append("- Counted somewhere else, so not added twice: " + "; ".join(_elsewhere_items([m["metric_id"] for m in elsewhere], opp)) + ".")
            sect = True
        if nodata:
            L.append("- Not enough weeks of data yet to move a number: " + "; ".join(PW.factor_text(m["metric_id"], opp)["name"] for m in nodata) + ".")
            sect = True
        for _fs, _txt in (("unavailable", "This season's data feed is not published, so these stay at their earlier-season values"),
                          ("stale", "This season's data feed is more than a week behind, so these use the newest week that is published")):
            _ids = [m["metric_id"] for m in metric_rows(ln) if m.get("status") == _fs and m["metric_id"] not in PW.FACTOR_SKIP]
            if _ids:   # P2 item 7 (Dec 18 2026): a missing or late feed is named, never shown as if it were current
                L.append(f"- {_txt}: " + "; ".join((PW.factor_text(i, opp) or {}).get("name") or i for i in _ids) + ".")
                sect = True
        if unused:
            L.append("- Flagged, used in no number on any line this week: " + "; ".join(unused) + ".")
            sect = True
        if not sect:
            L.append("- Nothing else.")
    else:
        L.append("")
        L.append("## Football factors")
        L.append("The detailed factor check (opposing defense, line health, referees, situational spots and so on) was not attached to this line in this build, "
                 "so none of it is applied here. The game tab lists what each factor measures.")
    return L


def _render_player_core(rec):
    """User-facing player-line write-up: floor / prediction / ceiling in plain words, then the football reasons."""
    name = rec.get("player") or "This player"
    stat = norm_stat(rec.get("stat"))
    lab = LABEL.get(stat, stat)
    noun = PW.NOUN.get(stat, lab.lower())
    unit = PW.UNIT.get(stat, "")
    team = rec.get("team")
    opp = _other(rec, team)
    fl, ce, pv = rec.get("floor") or {}, rec.get("ceiling") or {}, rec.get("prediction")
    L = [f"{name}: {lab.lower()}"]
    if fl.get("value") is not None and pv is not None and ce.get("value") is not None:
        L.append(f"Floor {_fmt(fl['value'], stat)} · Prediction {_fmt(pv, stat)} · Ceiling {_fmt(ce['value'], stat)}")
    note = PW.freshness_player_note(rec)
    if note:
        L.append(f"> {note}")
    L.append("")
    L.append("## What these numbers mean")
    L.extend(_range_paragraph(rec, stat, name, noun))
    L.append("")
    ch = rec.get("chain")
    if ch and (ch.get("lines") or ch.get("issues")):
        L.append("## The arithmetic, step by step")
        L.extend(ch["lines"] or ["- No step-by-step record was attached to this line."])
        L.append("")
        flagged = [i for i in ch.get("issues") or [] if i["severity"] in ("break", "gap")]
        if flagged:
            L.append("## Flagged: the math does not fully add up yet" if any(i["severity"] == "break" for i in flagged) else "## Flagged: some steps have no number")
            for i in flagged:
                L.append(f"- {i['text']}")
            L.append("")
        for i in [i for i in ch.get("issues") or [] if i["severity"] == "note"][:4]:
            L.append(f"- Note: {i['text']}")
        if any(i["severity"] == "note" for i in ch.get("issues") or []):
            L.append("")

    ln = rec.get("metric_layer")
    pred_in = float(ln["pred_in"]) if ln and ln.get("pred_in") is not None else None
    L.append(f"## How we got to {_fmt(pv, stat)}" if pv is not None else "## How we got this number")
    L.append(PW.plain_baseline(rec, pred_in))
    vadj = rec.get("adjustments") or []
    sentences = []
    for a in vadj:
        sent, d = PW.plain_volume_adjustment(a, rec)
        if stat == "pass att" and a.get("metric") == "expected sacks and scrambles":
            continue   # already in the starting-point paragraph
        sentences.append((sent, d))
    if sentences:
        L.append("")
        L.append("Game-situation adjustments:")
        for sent, d in sentences:
            L.append(f"- {sent}" + (f" (about {PW.signed(d)} {unit})" if d is not None else ""))
    if rec.get("p33") and stat in ("pass att", "rush att"):
        L.append("")
        L.append("Pass-rush mismatch: this QB is flagged for trouble against the pass rush. It does not change this number, "
                 "but it pulls his passing yards toward the low end and trims his completion rate by 2%.")
    if rec.get("weather_plain"):
        L.append("")
        L.append(f"Weather: {rec['weather_plain']}")

    L.extend(factor_section(ln, stat, unit, opp, pred_in, rec.get("unused_metrics"), name=name))
    L.append("")
    L.append("> Football data only: play-by-play, usage, injuries, weather and travel, never betting lines."
             + (f" Built {_clean_asof(rec.get('asof'))}." if rec.get("asof") else ""))
    return "\n".join(L).strip() + "\n"



def _fmt(v, stat=None):
    if v is None:
        return "—"
    if stat in YARD or (isinstance(v, float) and stat in (None, "pass yds", "rush yds", "rec yds")):
        try:
            return str(int(round(float(v))))
        except (TypeError, ValueError):
            return str(v)
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def build_records(volume_rows, published_rows, flags=None, games=None, calibration=None, asof=None, metric_layer=None, r23=None, line_math=None):
    """Join volume drivers to published triplets and render text."""
    flags = load_flags(flags=flags)
    ml_ok = bool(metric_layer and metric_layer.get("ok"))
    recs = []
    _vidx = LW.index_volume(volume_rows)
    _unused = unused_metrics(metric_layer) if ml_ok else []
    _game_by_ah = {(g.get("away"), g.get("home")): g for g in (games or []) if g}
    for pub in published_rows:
        vol = _match_row(volume_rows, pub)
        drv = (vol or {}).get("driver") or ""
        baseline, adjustments = parse_volume_driver(pub["stat"], drv, pub.get("team"), None)
        if vol and vol.get("n") and not baseline.get("sample", {}).get("games"):
            baseline.setdefault("sample", {})["games"] = vol["n"]
        applied = [a["metric"] for a in adjustments]
        extra = []
        if (vol or {}).get("p33") and pub["stat"] in ("pass att", "rush att"):
            extra.append({"metric": "3.3 pressure trigger",
                          "reason": "The 3.3 trigger is on for this quarterback, but it does not change this attempt line. It can pull passing yards toward the floor band and trim the completion rate by 2%."})
        if not any("8.1" in (a.get("metric") or "") or "weather" in (a.get("metric") or "").lower() for a in adjustments):
            for g in games or []:
                if g.get("away") == pub.get("away") and g.get("home") == pub.get("home"):
                    for e in g.get("checked_not_applied") or []:
                        if "8.1" in (e.get("metric") or "") or "weather" in (e.get("metric") or "").lower():
                            extra.append(e)
                    break
        fl, ce = floor_ceiling_record(pub["stat"], pub.get("prediction"), flags=flags,
                                      floor=pub.get("floor"), ceiling=pub.get("ceiling"), vol=vol)
        rec = {
            "kind": "player",
            "away": pub.get("away"), "home": pub.get("home"), "team": pub.get("team"),
            "player": pub.get("player"), "player_short": pub.get("player_short") or pub.get("player"),
            "stat": pub["stat"],
            "prediction": pub.get("prediction"),
            "baseline": baseline,
            "adjustments": adjustments,
            "floor": fl,
            "ceiling": ce,
            "hit_rate": hit_rate(pub["stat"], flags=flags, calibration=calibration),
            "games": (vol or {}).get("n"),
            "asof": asof,
            "model_prediction": (vol or {}).get("model_prediction"),
        }
        _g = _game_by_ah.get((pub.get("away"), pub.get("home"))) or {}
        if _g.get("weather_plain"):
            rec["weather_plain"] = _g["weather_plain"]
        if (vol or {}).get("p33") and pub["stat"] in ("pass att", "rush att"):
            rec["p33"] = True
        if _g.get("crew_status"):
            rec["crew_status"] = _g.get("crew_status")
            if _g.get("crew_note"):
                rec["crew_note"] = _g.get("crew_note")
        mln = match_metric_line(metric_layer, pub) if ml_ok else None
        r23ln = match_r23_line(r23, pub)
        if r23ln is not None:
            rec["r23"] = {k: r23ln.get(k) for k in ("v0", "r23", "ratio", "pred", "clamp", "model", "exact")}
            if mln:
                mln = dict(mln, superseded_by="r23")   # P0 Dec 18 2026: the factor layer no longer sets this number
        if mln:
            rec["metric_layer"] = mln
            rec["unused_metrics"] = _unused
            rec["checked_not_applied"] = checked_not_applied(applied, extra, metric_layer_on=True)
        else:
            why = layer_off_reason(metric_layer, flags)
            rec["checked_not_applied"] = checked_not_applied(applied, extra, metric_layer_on=False, metric_layer_reason=why)
        try:
            _pubd = {"floor": pub.get("floor"), "prediction": pub.get("prediction"), "ceiling": pub.get("ceiling")}
            _lmr = match_line_math(line_math, pub)
            if r23ln is not None:
                _res = RC.reconcile_r23_line(pub["stat"], vol, r23ln, layer=mln, pub=_pubd, sibling=LW.siblings_for(_vidx, pub.get("team"), pub.get("player")),
                                             sib_ceil=_sib_ceil(published_rows, pub))
            elif vol:
                _res = RC.reconcile_volume_line(pub["stat"], vol, layer=mln, pub=_pubd, sibling=LW.siblings_for(_vidx, pub.get("team"), pub.get("player")))
            elif _lmr is not None:   # P0 Dec 18 2026: team, Poisson and rush + receiving lines with every number saved by thresholds.py
                _parts = {st: next((q.get("prediction") for q in published_rows if q.get("stat") == st and q.get("team") == pub.get("team")
                                    and (q.get("away"), q.get("home")) == (pub.get("away"), pub.get("home")) and same_player(q.get("player"), pub.get("player"))), None)
                          for st in ("rush yds", "rec yds")} if pub["stat"] == "rush+rec yds" else None
                _res = RC.reconcile_line_math(pub["stat"], _lmr, pub=_pubd, sib_ceil=_sib_ceil(published_rows, pub), parts=_parts)
            elif pub["stat"] in ("pass TD", "INT"):
                _res = RC.reconcile_poisson_line(pub["stat"], _pubd)
            elif pub["stat"] == "rush+rec yds":
                _comp = {st: next(({"floor": q.get("floor"), "prediction": q.get("prediction"), "ceiling": q.get("ceiling")} for q in published_rows
                                   if q.get("stat") == st and q.get("team") == pub.get("team") and (q.get("away"), q.get("home")) == (pub.get("away"), pub.get("home"))
                                   and same_player(q.get("player"), pub.get("player"))), None) for st in ("rush yds", "rec yds")}
                _res = RC.reconcile_sum_line(_pubd, _comp)
            else:
                _res = RC.reconcile_missing(pub["stat"])
        except Exception:
            _res = None
        if _res:
            _bad = [i for i in _res["issues"] if i["severity"] in ("break", "gap")]
            rec["chain"] = {"lines": RC.chain_lines(_res, pub["stat"]), "issues": _res["issues"], "ok": _res["ok"], "summary": _res["summary"]}
            rec["math"] = {"ok": _res["ok"], "flag": ("break" if any(i["severity"] == "break" for i in _bad) else ("gap" if _bad else None)),
                           "summary": _res["summary"], "kind": "stat"}
        rec["text"] = render_player(rec)
        recs.append(rec)
    off_why = None if ml_ok else layer_off_reason(metric_layer, flags)
    for g in games or []:
        g = dict(g)
        g["kind"] = "game"
        if asof and not g.get("asof"):
            g["asof"] = asof
        g["qbs"] = {t: PW._qb_for(t, [p for p in published_rows if (p.get("away"), p.get("home")) == (g.get("away"), g.get("home"))])
                    for t in (g.get("away"), g.get("home")) if t}
        _mls = [r["metric_layer"] for r in recs if r.get("metric_layer") and _same_game(r, g)]
        if ml_ok and _mls:
            g["factor_summary"] = summarize_factors(_mls)
            g["factor_lines"] = len(_mls)
        extras = list(g.get("checked_not_applied") or [])
        n_applied = sum(1 for r in recs if r.get("metric_layer") and _same_game(r, g))
        if ml_ok and n_applied:
            g["metric_layer_summary"] = (
                f"The R21 metric layer was applied to {n_applied} player line{'s' if n_applied != 1 else ''} in this game. "
                "Each player card lists every wired metric with its input, fitted weight, shrink flag, whether it was "
                "applied or control-only, and the change to that line (including 0 and assignment-missing). "
                "The layer moves only the prediction. Floors and ceilings are the model's own 10th and 90th percentiles; "
                "no hit-rate target is involved."
            )
        elif ml_ok:
            g["metric_layer_summary"] = (
                "The R21 metric layer ran for this build, but no player line in this game was in the metric-layer state."
            )
        if ml_ok:
            g["metrics_active_text"] = render_active_metrics()
        g["checked_not_applied"] = checked_not_applied(
            [a.get("metric", "") for a in g.get("adjustments") or []],
            extras,
            metric_layer_on=ml_ok,
            metric_layer_reason=off_why,
        )
        PW.enrich_freshness(g)
        g["text"] = render_game(g)
        g["tech_text"] = render_game_tech(g)   # engineering detail; the dashboard shows it only behind a collapsed control
        recs.append(g)
    # player cards get a short preliminary/final note from the same freshness record
    by_ah = {(g.get("away"), g.get("home")): g for g in recs if g.get("kind") == "game"}
    for r in recs:
        if r.get("kind") == "game":
            continue
        g = by_ah.get((r.get("away"), r.get("home"))) or {}
        if g.get("freshness"):
            r["freshness"] = g["freshness"]
            r["text"] = render_player(r)
    return recs


def _same_game(row, game):
    """True if a player record belongs to this Game-tab matchup (game_id or away/home)."""
    if not row or not game:
        return False
    if row.get("game_id") and game.get("game_id") and str(row["game_id"]) == str(game["game_id"]):
        return True
    return bool(row.get("away") and game.get("away") and row.get("home") and game.get("home")
                and row["away"] == game["away"] and row["home"] == game["home"])


def _match_row(rows, pub):
    for r in rows or []:
        if r.get("stat") != pub.get("stat"):
            continue
        if r.get("away") and pub.get("away") and r["away"] != pub["away"]:
            continue
        if r.get("home") and pub.get("home") and r["home"] != pub["home"]:
            continue
        if r.get("team") and pub.get("team") and r["team"] != pub["team"]:
            continue
        if same_player(r.get("player"), pub.get("player")) or same_player(r.get("player"), pub.get("player_short")):
            return r
    return None


def game_id(season, week, away, home):
    return f"{int(season)}_{int(week):02d}_{away}_{home}"



def _apply_slate_game(rec, g=None):
    """Copy published board numbers and timestamps from a slate game onto a why-record, then re-render."""
    g = g or {}
    if g.get("margin") is not None:
        rec["published_margin"] = g.get("margin")
        rec["published_total"] = g.get("total_pts")
        rec["published_winner"] = g.get("winner")
    for k in ("model_version", "frozen", "frozen_at_et", "published_at_et", "kickoff_et"):
        if g.get(k) is not None:
            rec[k] = g[k]
    PW.enrich_freshness(rec, g)
    rec["text"] = render_game(rec)
    if rec.get("tech_text") is None:
        rec["tech_text"] = render_game_tech(rec)
    return {"text": rec.get("text"), "away_pts": rec.get("away_pts"), "home_pts": rec.get("home_pts"),
            "margin": rec.get("margin"), "total": rec.get("total"), "script": rec.get("script"),
            "confidence": rec.get("confidence"), "asof": rec.get("asof"), "tech": rec.get("tech_text"),
            "published_margin": rec.get("published_margin"), "published_total": rec.get("published_total"),
            "published_winner": rec.get("published_winner"), "freshness": rec.get("freshness")}


def attach_to_slate(slate, records):
    """Add why text to matching slate lines and a game-level why on each game. Returns the same object."""
    by_line = {}
    by_game = {}
    season, week = slate.get("season"), slate.get("week")
    for rec in records or []:
        if rec.get("kind") == "game":
            gid = rec.get("game_id") or (game_id(season, week, rec["away"], rec["home"]) if season and rec.get("away") else None)
            if gid and gid not in by_game:  # newest record wins (records are passed newest first)
                by_game[gid] = {"text": rec.get("text"), "away_pts": rec.get("away_pts"), "home_pts": rec.get("home_pts"),
                                "margin": rec.get("margin"), "total": rec.get("total"), "script": rec.get("script"),
                                "confidence": rec.get("confidence"), "asof": rec.get("asof"), "tech": rec.get("tech_text")}
            continue
        key = (rec.get("away"), rec.get("home"), rec.get("team"), rec.get("stat"), _last(rec.get("player")), _last(rec.get("player_short")))
        by_line.setdefault(key, rec)
    for line in slate.get("lines") or []:
        g = next((x for x in (slate.get("games") or []) if x.get("game_id") == line.get("game_id")), None)
        away, home = (g or {}).get("away"), (g or {}).get("home")
        rec = None
        for rec0 in records or []:
            if rec0.get("kind") == "game":
                continue
            if rec0.get("stat") != line.get("stat"):
                continue
            if rec0.get("team") and line.get("team") and rec0["team"] != line["team"]:
                continue
            if away and rec0.get("away") and rec0["away"] != away:
                continue
            if home and rec0.get("home") and rec0["home"] != home:
                continue
            if same_player(rec0.get("player"), line.get("player")) or same_player(rec0.get("player_short"), line.get("player")):
                # Records can come from several windows (newest first). Take the first one whose numbers equal the line's;
                # a write-up from a different build than the numbers on the page is never shown.
                if _numbers_match(rec0, line):
                    rec = rec0
                    break
        if rec:
            # Slate copy is text only and drops the generic "checked but not applied" list (it is on the Game tab).
            # Full structured records stay in WHY.json. Keeps a full-week slate well under the 6 MB function limit.
            line["why"] = {"text": slim_text(rec), "asof": rec.get("asof")}
            if rec.get("math"):
                line["why"]["math"] = rec["math"]
        elif not line.get("why"):
            # No build record with the same numbers (a TD line, or a line whose numbers changed since the record was built):
            # still give it its own write-up from the line's own numbers, with the missing steps flagged, never skipped.
            line["why"] = fallback_line_why(line, slate, g, by_game)
    rec_by_gid = {}
    rec_by_ah = {}
    for rec in records or []:
        if rec.get("kind") != "game":
            continue
        gid = rec.get("game_id") or (game_id(season, week, rec["away"], rec["home"]) if season and rec.get("away") else None)
        if gid:
            rec_by_gid.setdefault(gid, rec)
        if rec.get("away") and rec.get("home"):
            rec_by_ah.setdefault((rec["away"], rec["home"]), rec)
    for g in slate.get("games") or []:
        # keys are not betting words (the slate guard bans a "spread" key); the page maps game winner/spread/total pts onto these
        g["bets_why"] = {key: LW.render_game_bet(g, st, total_sd=slate.get("total_sd"), asof=slate.get("generated_at"))
                         for key, st in (("winner", "game winner"), ("margin", "spread"), ("total", "total pts"))}
        rec = rec_by_gid.get(g.get("game_id")) or rec_by_ah.get((g.get("away"), g.get("home")))
        if rec:
            g["why"] = _apply_slate_game(rec, g)
        elif g.get("game_id") in by_game:
            g["why"] = by_game[g["game_id"]]
    return slate


def _team_points(game, team, by_game):
    """Projected points for `team` from the game write-up record, else from the slate game's margin and total."""
    bg = (by_game or {}).get((game or {}).get("game_id")) or {}
    if bg.get("away_pts") is not None and game:
        return bg["away_pts"] if team == game.get("away") else bg.get("home_pts")
    if game and game.get("margin") is not None and game.get("total_pts") is not None and game.get("winner"):
        hi, lo = (game["total_pts"] + game["margin"]) / 2.0, (game["total_pts"] - game["margin"]) / 2.0
        return hi if team == game["winner"] else lo
    return None


def fallback_line_why(line, slate, game, by_game):
    """Write-up for a line with no matching build record. Uses only the line's own numbers; flags what is missing."""
    try:
        if line.get("stat") == "anytime TD":
            w = LW.render_td(line, team_pts=_team_points(game, line.get("team"), by_game), asof=slate.get("generated_at"))
        else:
            w = LW.render_stat(line, vol=None, calibration=slate.get("calibration"), asof=slate.get("generated_at"))
        return {"text": w["text"], "math": w["math"], "asof": slate.get("generated_at")}
    except Exception as e:  # never leave a line without a write-up
        return {"text": f"{line.get('player')}: {line.get('stat')}\nThe write-up could not be built for this line ({type(e).__name__}). Floor {line.get('floor')}, prediction {line.get('prediction')}, ceiling {line.get('ceiling')}.\n",
                "math": {"ok": False, "flag": "gap", "summary": "Write-up could not be built.", "kind": "error"}, "asof": slate.get("generated_at")}


_GENERIC = {g["metric"] for g in GENUINE_GAPS} | {"R21 metric layer"}


def slim_text(rec):
    """Player slate copy = the plain-football card (it has no generic gap bullets; those live once on the Game tab)."""
    return render_player(rec)


def _numbers_match(rec, line):
    """True when the record's floor / prediction / ceiling equal the slate line's (missing values are not compared)."""
    pairs = ((rec.get("prediction"), line.get("prediction")),
             ((rec.get("floor") or {}).get("value"), line.get("floor")),
             ((rec.get("ceiling") or {}).get("value"), line.get("ceiling")))
    for a, b in pairs:
        if a is None or b is None:
            continue
        try:
            if abs(float(a) - float(b)) > 0.5:
                return False
        except (TypeError, ValueError):
            return False
    return True


def _last(name):
    if not name:
        return ""
    return re.sub(r"\s+(Jr\.|Sr\.|II|III|IV)$", "", str(name)).split()[-1].lower()



def parse_published_game(published, away, home):
    """Published (board) winner, margin and total from a PUBLISHED.json game-level item. These can differ from the
    model's raw score difference because the published margin blends a little of our long-run team ratings (elo_pick.pub,
    wording only here). The published total is the model total rounded to a whole number."""
    items = published.get("items") if isinstance(published, dict) else published
    out = {}
    for it in items or []:
        if not isinstance(it, dict) or it.get("a") != away or it.get("h") != home:
            continue
        if it.get("team") is not None:
            continue
        for s in list(it.get("lines") or []) + list(it.get("display") or []):
            s = str(s).split(" ▽")[0].strip()
            m = re.match(r"^- Winning margin: (?:(.+?) by ([\d.]+)|even)", s)
            if m and m.group(1):
                who = m.group(1).strip()
                # full name or abbreviation
                ab = away if (who == away or who.lower() in (PW.team_full(away).lower(), PW.team_short(away).lower())) else (
                    home if (who == home or who.lower() in (PW.team_full(home).lower(), PW.team_short(home).lower())) else None)
                if ab is None:
                    # last-word match: "Dallas Cowboys" / "Seattle Seahawks"
                    for t in (away, home):
                        if PW.team_full(t).lower().endswith(who.lower()) or who.lower() in PW.team_full(t).lower():
                            ab = t
                            break
                out["published_winner"] = ab
                out["published_margin"] = float(m.group(2))
            elif re.match(r"^- Winning margin: even", s):
                out["published_winner"] = "TIE"
                out["published_margin"] = 0.0
            t = re.match(r"^- Total points: ([\d.]+)", s)
            if t:
                out["published_total"] = float(t.group(1))
    return out


def build_from_files(volume_path, published_path, game_md=None, flags_path=None, asof=None, out_path=None):
    flags = load_flags(flags_path)
    vol = parse_volume_all(open(volume_path).read()) if volume_path and os.path.exists(volume_path) else []
    pub = json.load(open(published_path)) if published_path and os.path.exists(published_path) else {}
    published_rows = parse_published_triplets(pub)
    games = []
    if game_md:
        paths = game_md if isinstance(game_md, (list, tuple)) else [game_md]
        for p in paths:
            if p and os.path.exists(p):
                games.append(parse_game_markdown(open(p).read()))
        for g in games:
            pg = parse_published_game(pub, g.get("away"), g.get("home"))
            g.update({k: v for k, v in pg.items() if v is not None})
    ml = load_metric_layer(os.path.join(os.path.dirname(published_path or "."), "METRICS_APPLIED.json")) if published_path else None
    r23 = load_r23(os.path.dirname(published_path or ".")) if published_path else None
    lmath = load_line_math(os.path.dirname(published_path or ".")) if published_path else None
    recs = build_records(vol, published_rows, flags=flags, games=games, asof=asof, metric_layer=ml, r23=r23, line_math=lmath)
    if out_path:
        write_why(out_path, recs, asof=asof)
    return recs


def write_why(path, records, asof=None):
    payload = {"asof": asof, "rule": "Football metrics only. No betting, line, or Kalshi data.",
               "records": records}
    _assert_clean(payload)
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(payload, f, indent=1, default=str)
    os.replace(tmp, path)
    return path


_BANNED = []  # resolved once per process (see _banned_fn)


def _banned_fn():
    """The no-market guard's banned() check, resolved ONCE per process.

    Dec 13 2026 (P0, Week 14 1 PM window outage): this used to run sys.path.insert + import on every node of the
    payload. In the post-inactives scratch copy (/workspace/football_postinact/<window>) there is no sibling
    football-db/, so the import failed every time and scanned an ever-growing sys.path: O(nodes^2) file lookups.
    1 game took 90 s, 3 games 12 min, the 9-game 1 PM window hung past the 60-minute job limit and nothing published.
    Now: look in FOOTBALL_DB, the sibling football-db/, /workspace/football-db and the repo copy, without touching
    sys.path; fall back to the built-in pattern only if none loads."""
    if _BANNED:
        return _BANNED[0]
    fn = None
    here = os.path.dirname(os.path.abspath(__file__))
    cands = [os.environ.get("FOOTBALL_DB") or "", os.path.join(os.path.dirname(here), "football-db"), "/workspace/football-db"]
    for d in cands:
        f = os.path.join(d, "no_market_guard.py") if d else ""
        if f and os.path.isfile(f):
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("_fiq_no_market_guard", f)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                fn = mod.banned
                break
            except Exception:
                fn = None
    if fn is None:
        pat = re.compile(r"(spread_line|moneyline|odds|vegas|implied_total|total_line)", re.I)
        fn = lambda k: bool(pat.search(str(k)))
    _BANNED.append(fn)
    return fn


def _assert_clean(obj, path=""):
    """Refuse keys that the no-market guard would flag. Called before any write into the slate path. Iterative (no recursion
    limit on deep payloads) and the guard is resolved once."""
    banned = _banned_fn()
    stack = [(obj, path)]
    while stack:
        o, p = stack.pop()
        if isinstance(o, dict):
            for k, v in o.items():
                if banned(str(k)):
                    raise ValueError(f"explain: banned key {k} at {p}")
                if isinstance(v, (dict, list)):
                    stack.append((v, p + "." + str(k)))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                if isinstance(v, (dict, list)):
                    stack.append((v, p + f"[{i}]"))


def dump_volume(VP, R, path):
    """Optional live hook from volume.py: write raw volume rows for thresholds to join."""
    rows = []
    for (a, h), bl in (VP or {}).items():
        for t, o, V, nr, *rest in bl:
            for item in nr:
                nm, st = item[0], item[1]
                K = item[2][2] if item[2] is not None else (None, None, None)
                n = item[3] if len(item) > 3 else None
                drv = item[4] if len(item) > 4 else ""
                rows.append({
                    "away": a, "home": h, "team": t, "player": nm, "stat": norm_stat(st),
                    "model_floor": float(K[0]) if K is not None else None,
                    "model_prediction": float(K[1]) if K is not None else None,
                    "model_ceiling": float(K[2]) if K is not None else None,
                    "n": int(n) if n is not None else None, "driver": drv,
                })
    write_why(path, rows)
    return path


def build_after_thresholds(out_dir, flags_path="model_flags.json"):
    """Fail-soft hook at the end of thresholds.py. Writes OUT/WHY.json from this build's artifacts."""
    vol = os.path.join(out_dir, "VOLUME_ALL.md")
    pub = os.path.join(out_dir, "PUBLISHED.json")
    if not os.path.exists(pub):
        print("explain: no PUBLISHED.json, skip")
        return None
    game_mds = []
    if os.path.isdir(out_dir):
        game_mds = [os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.endswith(".md") and "_at_" in f]
    asof = None
    try:
        import datetime as dt
        from zoneinfo import ZoneInfo  # P1 item 5: Eastern clock whatever the runner's TZ is
        asof = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%b %d, %Y %-I:%M %p ET")
    except Exception:
        pass
    recs = build_from_files(vol if os.path.exists(vol) else None, pub, game_mds, flags_path, asof=asof,
                            out_path=os.path.join(out_dir, "WHY.json"))
    print(f"explain: wrote {out_dir}/WHY.json ({sum(1 for r in recs if r.get('kind')!='game')} player lines, {sum(1 for r in recs if r.get('kind')=='game')} games)")
    return os.path.join(out_dir, "WHY.json")


def find_whys(week, roots=None):
    """Every WHY.json for this week under the given roots (full publish + each post-inactives window), newest first."""
    cands = {}
    roots = roots or [os.environ.get("FOOTBALL_ROOT", ""), ".", os.path.join(os.path.dirname(__file__), "..")]
    for root in roots:
        if not root:
            continue
        for rel in [f"week{week}/WHY.json", f"week{week}/pre_inactives/WHY.json"] + \
                   [os.path.relpath(p, root) for p in glob.glob(os.path.join(root, f"week{week}", "post_inactives", "*", "WHY.json"))]:
            p = os.path.realpath(os.path.join(root, rel))
            if os.path.exists(p):
                cands[p] = os.path.getmtime(p)
    return [p for p, _ in sorted(cands.items(), key=lambda kv: -kv[1])]


def load_whys(paths):
    """Concatenate records from several WHY.json files in the given order (unreadable files are skipped)."""
    recs = []
    for p in paths or []:
        try:
            recs.extend(json.load(open(p)).get("records") or [])
        except Exception as e:  # noqa: BLE001
            print(f"explain: skip {p}: {e}")
    return recs


def find_why(week, roots=None):
    """Search common published folders for the newest WHY.json for this week."""
    cands = []
    roots = roots or [os.environ.get("FOOTBALL_ROOT", ""), ".", os.path.join(os.path.dirname(__file__), "..")]
    for root in roots:
        if not root:
            continue
        for rel in (f"week{week}/WHY.json", f"week{week}/pre_inactives/WHY.json",
                    f"week{week}/post_inactives/tnf/WHY.json", f"week{week}/post_inactives/early/WHY.json",
                    f"week{week}/post_inactives/1pm/WHY.json", f"week{week}/post_inactives/late/WHY.json",
                    f"week{week}/post_inactives/snf/WHY.json", f"week{week}/post_inactives/mnf/WHY.json"):
            p = os.path.join(root, rel)
            if os.path.exists(p):
                cands.append((os.path.getmtime(p), p))
    return max(cands)[1] if cands else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build deterministic why-records from a published slate (football only).")
    ap.add_argument("--volume", help="VOLUME_ALL.md")
    ap.add_argument("--published", help="PUBLISHED.json")
    ap.add_argument("--game-md", action="append", default=[], help="Game markdown (repeatable)")
    ap.add_argument("--flags", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--asof", default=None)
    ap.add_argument("--player", default=None)
    ap.add_argument("--stat", default=None)
    ap.add_argument("--away", default=None)
    ap.add_argument("--home", default=None)
    ap.add_argument("--tech", action="store_true", help="print the technical (rule-code) text instead of the plain-football text")
    a = ap.parse_args(argv)
    recs = build_from_files(a.volume, a.published, a.game_md, a.flags, asof=a.asof, out_path=a.out)
    show = recs
    if a.player or a.stat or a.away:
        show = [r for r in recs
                if (not a.stat or r.get("stat") == norm_stat(a.stat))
                and (not a.player or same_player(r.get("player"), a.player) or same_player(r.get("player_short"), a.player))
                and (not a.away or r.get("away") == a.away)
                and (not a.home or r.get("home") == a.home)]
    for r in show:
        if a.tech:
            print((render_game_tech(r) if r.get("kind") == "game" else render_player_tech(r)) or "")
        else:
            print(r.get("text") or "")
        print("---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
