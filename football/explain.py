"""Deterministic per-line explanation records for Football IQ floor / prediction / ceiling.

The projection pipeline emits one record per player-stat (and one game-level record), then
templates turn those records into plain English. No LLM. Football metrics only: no betting,
line, or Kalshi fields. Safe to run in GitHub Actions / Notte; never required on the Grok box.

A failed explain step must never fail a build (callers wrap this in try/except).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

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
    "game": "Game totals and margin",
}

# Documented football metrics that the model checks, with the default "not applied" reason.
# R21: all of these are wired in metric_layer.py; this list is shown only when the metric layer is off for a build (with the reason).
# If a record already applied the metric, it is omitted from checked_not_applied.
GAPS = [
    {"metric": "opponent pass/run defense quality", "reason": "Continuous opponent yards-per-attempt, yards-per-carry and points-allowed terms were removed in backtest R17 (they hurt MAE on both splits); a later retry, R19-03, failed the keep rule. The one piece still used: the opponent's pass-rush hit/sack rate is one of the conditions that can switch on the 3.3 pressure trigger (and IQ F1). Opponent pace is used separately."},
    {"metric": "referee crew tendencies", "reason": "The crew is listed when the ESPN game summary has it. Crew tendencies are not sourced, so there is no adjustment."},
    {"metric": "play-caller identity and defensive-coordinator tenure (F2)", "reason": "Not in the pulled sources. IQ factor F2 is scored 0."},
    {"metric": "personnel grouping matchups (rule 5.3)", "reason": "2026 participation and FTN files are not available (nflverse 404)."},
    {"metric": "NGS / FTN / PFF pressure, blitz rate, and coverage", "reason": "2026 NGS, FTN, participation and PFR advanced stats are still 404 on nflverse."},
    {"metric": "head-to-head with the same personnel", "reason": "Not evaluated, so there is no head-to-head lean."},
    {"metric": "situational spots (let-down, look-ahead, revenge, hot-seat)", "reason": "Not sourced. Division-game familiarity is the one 8.6 item that can move home-field (minus 0.5)."},
    {"metric": "stadium kicker adjustment", "reason": "Not sourced. Distance field-goal rates are shown, shrunk toward the league, but no stadium factor is applied."},
    {"metric": "OL continuity, seconds per play, special-teams penalties, and PROE", "reason": "These can appear in the game report when the data exists. They are display only and do not move floor, prediction, or ceiling."},
    {"metric": "opponent points allowed", "reason": "Dropped from team points in backtest R17. The only opponent-informed total is the 25% Elo total blend, which is built from football results only."},
    {"metric": "3.9 rush-EPA matchup notch", "reason": "Dropped in backtest R17 with the other automated rush adjustments."},
    {"metric": "QB chemistry / years-together terms", "reason": "No sourced chemistry metric is wired into floor, prediction, or ceiling."},
]

# Fallback conservative / ceiling parameters (same numbers as football/config/model_flags.json on main).
# The live build overwrites these from model_flags.json.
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
        rec["checked_not_applied"].append({"metric": "referee crew tendencies", "reason": "No crew assignment was pulled, so there was no adjustment."})
    elif re.search(r"Referee crew:", text):
        rec["checked_not_applied"].append({"metric": "referee crew tendencies", "reason": "The crew was listed. Tendencies are not sourced, so there was no adjustment."})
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
    for part in re.split(r";\s+(?=(?:4\.|8\.|9\.|F\d|R\d|home field|§))", s):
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


def match_metric_line(ml, pub):
    if not ml or not ml.get("lines"):
        return None
    st = ML_STAT.get(pub.get("stat"), pub.get("stat"))
    for ln in ml["lines"]:
        if ln.get("stat") != st or (pub.get("team") and ln.get("team") != pub.get("team")):
            continue
        if st == "team points" or same_player(ln.get("name"), pub.get("player")) or same_player(ln.get("name"), pub.get("player_short")):
            return ln
    return None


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
            parts.append(bit)
        tag = {"proxy": " [proxy source]", "partial-data": " [real source only where published]"}.get(m.get("status"), "")
        lines.append(f"- {m['metric']}{tag}: {'; '.join(parts)}. Moved this line {m['delta']:+.1f}.")
    b = ln.get("band") or {}
    if b.get("lo") is not None:
        lines.append(f"Floor/ceiling band: floor = prediction × {float(b['lo']):.3f}, ceiling = prediction × {float(b['hi']):.3f}. "
                     f"Each ratio blends this player's own last {b.get('n') or 0} active games (quantile {b.get('q')} for the floor, {b.get('qh')} for the ceiling) "
                     f"with his position's ratio ({b.get('pos_lo')}, {b.get('pos_hi')}) at {int(8)} pseudo-games. The quantile is refit every week so earlier weeks hit the floor at least 90% of the time.")
    return lines


def floor_ceiling_record(stat, prediction, flags=None, floor=None, ceiling=None, rec_log=None, a2_used=None):
    """Describe how the published floor and ceiling were derived. Does not re-compute unless values are missing."""
    flags = load_flags(flags=flags)
    stat = norm_stat(stat)
    cons = flags.get("publish_conservative") or {}
    trip = flags.get("publish_triplet") or {}
    k = (cons.get("k") or {}).get(stat)
    tau = (cons.get("tau") or {}).get(stat)
    z = (trip.get("z") or {}).get(stat)
    fit_k = cons.get("fit_through_week")
    rec_tau = cons.get("receptions_poisson_tau")
    sack_tau = cons.get("sack_poisson_tau")
    pois_tau = cons.get("poisson_tau")

    floor_rec = {"value": floor, "applied_to": "floor"}
    if stat == "rec yds" and (a2_used or (rec_log and len(rec_log) >= 3)):
        ry = flags.get("rec_yds_player_floor") or {}
        floor_rec.update({
            "method": "A2_game_log_quantile",
            "q": ry.get("q", 0.14),
            "sample": f"the player's own last {min(len(rec_log or []), int(ry.get('max_games', 16)))} active-game receiving-yard totals (minimum {ry.get('min_games', 3)} games)",
            "note": "floor = round-to-5(prediction x the 14th percentile of his own log / the mean of that log). Fitted walk-forward through week 11. If he has too few games, the k-formula is used instead.",
        })
    elif stat == "receptions" and rec_tau:
        floor_rec.update({
            "method": "Poisson quantile",
            "tau": rec_tau,
            "sample": f"Poisson at the rounded prediction, tau {rec_tau:.0%} (Round 14). A count the model puts at 1+ never publishes as 0.",
        })
    elif stat == "team sacks" and sack_tau:
        floor_rec.update({"method": "Poisson quantile", "tau": sack_tau, "sample": f"Poisson at the model median, tau {sack_tau:.0%} (Round 13)."})
    elif stat in ("pass TD", "INT", "team FGs") and pois_tau:
        floor_rec.update({"method": "Poisson quantile", "tau": pois_tau, "sample": f"Highest count with Poisson P(X >= n) >= {pois_tau:.0%}, never above the prediction."})
    elif k is not None:
        floor_rec.update({
            "method": "k x prediction",
            "k": k,
            "tau": tau,
            "fit_through_week": fit_k,
            "sample": f"walk-forward 2026 fit through week {fit_k}: the largest k <= 1 whose prior-week hit rate (actual >= floor) reached the category target" + (f" ({tau:.0%})" if tau else ""),
            "note": "The published floor is a fixed transform of this line's prediction, not this player's own lowest game. The volume model also computes a per-player 20th-percentile band; that band is not what is published (except receiving yards under A2).",
        })
    else:
        floor_rec["method"] = "published number"

    # Honesty check (CTO review Nov 30 2026): never describe a formula that does not reproduce the published floor.
    if floor_rec.get("method") == "k x prediction" and floor is not None and prediction is not None:
        kf = _k_floor(stat, prediction, k, cons)
        floor_rec["k_formula_value"] = kf
        if kf != floor:
            ry = flags.get("rec_yds_player_floor") or {}
            if stat == "rec yds" and ry.get("enabled", True):
                floor_rec.update({
                    "method": "A2_game_log_quantile",
                    "q": ry.get("q", 0.14),
                    "sample": f"the player's own last {int(ry.get('max_games', 16))} or fewer active-game receiving-yard totals (minimum {ry.get('min_games', 3)} games)",
                    "note": f"floor = round-to-5(prediction x the {float(ry.get('q', 0.14))*100:.0f}th percentile of his own log / the mean of that log), never above the prediction. The plain k formula would have given {kf}.",
                })
                for x in ("k", "tau", "fit_through_week"):
                    floor_rec.pop(x, None)
            else:
                floor_rec.update({
                    "method": "published number",
                    "note": f"The published floor {floor} does not match the k formula ({k} x {prediction} = {kf}); the write-up does not know which rule set it.",
                })

    ceil_rec = {"value": ceiling, "applied_to": "ceiling"}
    if trip.get("family") == "sqrt" and z is not None:
        ceil_rec.update({
            "method": "prediction + z x sqrt(prediction x s)",
            "z": z,
            "s": 10 if stat in YARD else 1,
            "tau": trip.get("tau", 0.85),
            "sample": f"walk-forward 2026 fit: smallest z whose prior-week coverage (actual <= ceiling) reached {trip.get('tau', 0.85):.0%}",
        })
    elif stat in ("pass TD", "INT", "team FGs") and pois_tau:
        ceil_rec.update({"method": "Poisson quantile", "tau": trip.get("poisson_tau", 0.80)})
    else:
        ceil_rec["method"] = "published ceiling"
    if ceil_rec.get("method", "").startswith("prediction + z") and ceiling is not None and prediction is not None:
        cf = _z_ceiling(stat, prediction, z, trip)
        ceil_rec["formula_value"] = cf
        if cf != ceiling:
            if stat in YARD and int(round(float(prediction))) == 0 and ceiling >= 5:
                ceil_rec["note"] = ("The prediction rounds to 0, so the ceiling is built from the unrounded model number "
                                    "(minimum 5 yards) with the same formula.")
            elif stat == "rush+rec yds" and ceiling > cf:
                ceil_rec["note"] = (f"The formula gives {cf}; the published ceiling is raised to {ceiling} because a rush + receiving "
                                    "ceiling is never set below the same player's rushing-yards or receiving-yards ceiling.")
            else:
                ceil_rec.update({"method": "published ceiling",
                                 "note": f"The published ceiling {ceiling} does not match the z formula ({cf}); the write-up does not know which rule set it."})
    return floor_rec, ceil_rec


def _k_floor(stat, pred, k, cons):
    """Same arithmetic as thresholds.py _cons_lines for the k path."""
    v = int(round(float(pred)))
    if k is None or float(k) >= 1:
        return v
    nv = r5(float(k) * v) if stat in YARD else int(round(float(k) * v))
    if stat not in YARD and v >= 1 and (cons or {}).get("count_floor_1"):
        nv = max(nv, 1)
    return nv


def _z_ceiling(stat, pred, z, trip):
    """Same arithmetic as triplet_lib.ceiling for the sqrt family (no raw-median fallback)."""
    med = int(round(float(pred)))
    v = med + float(z) * (max(med, 0) * (10.0 if stat in YARD else 1.0)) ** 0.5
    c = r5(v) if stat in YARD else int(round(v))
    if stat not in YARD and (trip or {}).get("count_plus1", True):
        c = max(c, med + 1)
    return max(c, med)


def hit_rate(stat, flags=None, calibration=None):
    """Historical floor hit rate for this stat type (graded history when provided, else lower-probability table)."""
    stat = norm_stat(stat)
    if calibration and stat in calibration and calibration[stat].get("n"):
        c = calibration[stat]
        return {"floor": c.get("p_floor"), "prediction": c.get("p_pred"), "ceiling_exceeded": c.get("p_ceil"),
                "n": c.get("n"), "source": c.get("source") or "graded history from weeks before this one"}
    flags = load_flags(flags=flags)
    lp = (flags.get("lower_probability") or {}).get("rates") or {}
    cons = flags.get("publish_conservative") or {}
    if stat in lp:
        return {"floor": lp[stat], "n": None, "source": "lower-probability table in model_flags (2026 fit; tag is shown on the dashboard when the rate is under 90%)"}
    tau = (cons.get("tau") or {}).get(stat)
    if tau:
        return {"floor": tau, "n": None, "source": f"design target for the conservative floor (fit through week {cons.get('fit_through_week')}); this is the target, not a measured post-fit rate on later weeks"}
    return {"floor": 0.80, "n": 0, "source": "default design target (80%)"}


def checked_not_applied(applied_metrics, extra=None, metric_layer_on=False, metric_layer_reason=None):
    used = {str(m).lower() for m in (applied_metrics or [])}
    out = []
    for g in ([] if metric_layer_on else GAPS):
        if metric_layer_reason:
            g = {"metric": g["metric"], "reason": f"Wired in the R21 metric layer, but not applied to this line: {metric_layer_reason}."}
        key = g["metric"].lower()
        if any(u in key or key in u for u in used):
            continue
        # special cases already covered by a more specific extra reason
        out.append(dict(g))
    for e in extra or []:
        if e and e.get("metric"):
            # replace a generic gap with the specific reason
            out = [g for g in out if g["metric"].lower() not in e["metric"].lower() and e["metric"].lower() not in g["metric"].lower()]
            out.insert(0, e)
    return out


def render_player(rec):
    """Plain-English write-up from a player-stat record. Templates only."""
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
    if hr.get("floor") is not None:
        ntxt = f" on {int(hr['n'])} graded lines" if hr.get("n") else ""
        src = (hr.get("source") or "").strip()
        if src and src[0].islower():
            src = src[0].upper() + src[1:]
        if src and not src.endswith("."):
            src += "."
        lines.append(f"Historical hit rate for {lab.lower()}: the floor has been reached {hr['floor']:.0%} of the time{ntxt}. {src}".strip())
        lines.append("")

    mll = _render_metric_layer(rec)
    if mll:
        lines.extend(mll)
        lines.append("")
    gaps = rec.get("checked_not_applied") or []
    if gaps:
        lines.append("Metrics that were checked but did not change this line:")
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
    method = fl.get("method") or ""
    val = _fmt(fl.get("value"), stat)
    if method == "k x prediction" and fl.get("k") is not None:
        return (f"Floor {val} is not this player's lowest game. It is the conservative published number: "
                f"{fl['k']} × the prediction"
                + (f" ({_fmt(pred, stat)})" if pred is not None else "")
                + ", rounded"
                + (f", from a walk-forward 2026 fit through week {fl.get('fit_through_week')}" if fl.get("fit_through_week") else "")
                + (f" that targeted a {fl['tau']:.0%} hit rate (actual ≥ floor)" if fl.get("tau") else "")
                + ". "
                + (fl.get("note") or ""))
    if method == "per-player band (R21)":
        return (f"Floor {val} is this player's own band: the prediction × {float(fl.get('ratio') or 0):.3f}, rounded. "
                "The ratio comes from his own recent games shrunk to his position, refit weekly to a 90% at-or-above target (details in the metric list below).")
    if method == "A2_game_log_quantile":
        return (f"Floor {val} is the A2 per-player receiving-yards floor: it uses the {float(fl.get('q') or 0.14)*100:.0f}th percentile of this player's own recent receiving-yard games, scaled to this prediction "
                f"({fl.get('sample') or ''}). {fl.get('note') or ''}").strip()
    if method == "Poisson quantile":
        return f"Floor {val} is a Poisson count: {fl.get('sample') or 'the highest count whose Poisson chance stays at or above the target tau'}."
    return f"Floor {val} ({method or 'published conservative number'})." + (f" {fl['note']}" if fl.get("note") else "")


def _render_ceiling(stat, ce, pred):
    method = ce.get("method") or ""
    val = _fmt(ce.get("value"), stat)
    if method == "per-player band (R21)":
        return (f"Ceiling {val} is this player's own band: the prediction × {float(ce.get('ratio') or 0):.3f}, rounded, "
                "refit weekly to the live coverage target (actual at or under the ceiling about 85-90% of the time).")
    if method.startswith("prediction + z") and ce.get("z") is not None:
        s = ce.get("s") or (10 if stat in YARD else 1)
        return (f"Ceiling {val} is the published high number: prediction"
                + (f" ({_fmt(pred, stat)})" if pred is not None else "")
                + f" + {ce['z']} × √(prediction × {s}), a walk-forward 2026 fit aimed at covering about {ce.get('tau', 0.85):.0%} of actuals (actual ≤ ceiling)."
                + (f" {ce['note']}" if ce.get("note") else ""))
    if method == "Poisson quantile":
        return f"Ceiling {val} is a Poisson high quantile of the model rate."
    return f"Ceiling {val} ({method or 'published high number'})." + (f" {ce['note']}" if ce.get("note") else "")


def render_game(rec):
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
    gaps = rec.get("checked_not_applied") or []
    if gaps:
        lines.append("Metrics that were checked but did not change the score:")
        for g in gaps:
            lines.append(f"- {g['metric']}: {g['reason']}")
    return "\n".join(lines).strip() + "\n"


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


def build_records(volume_rows, published_rows, flags=None, games=None, calibration=None, asof=None, metric_layer=None):
    """Join volume drivers to published triplets and render text."""
    flags = load_flags(flags=flags)
    ml_ok = bool(metric_layer and metric_layer.get("ok"))
    recs = []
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
                                      floor=pub.get("floor"), ceiling=pub.get("ceiling"))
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
        mln = match_metric_line(metric_layer, pub) if ml_ok else None
        if mln:
            rec["metric_layer"] = mln
            rec["floor"] = {"value": pub.get("floor"), "method": "per-player band (R21)", "ratio": (mln.get("band") or {}).get("lo")}
            rec["ceiling"] = {"value": pub.get("ceiling"), "method": "per-player band (R21)", "ratio": (mln.get("band") or {}).get("hi")}
            rec["checked_not_applied"] = checked_not_applied(applied, extra, metric_layer_on=True)
        else:
            why = (metric_layer or {}).get("reason") or ("this line was not in the metric-layer state" if ml_ok else "METRICS_APPLIED.json missing")
            rec["checked_not_applied"] = checked_not_applied(applied, extra, metric_layer_reason=why)
        rec["text"] = render_player(rec)
        recs.append(rec)
    for g in games or []:
        g = dict(g)
        g["kind"] = "game"
        g["checked_not_applied"] = checked_not_applied([a.get("metric", "") for a in g.get("adjustments") or []], g.get("checked_not_applied"))
        g["text"] = render_game(g)
        recs.append(g)
    return recs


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


def attach_to_slate(slate, records):
    """Add why text to matching slate lines and a game-level why on each game. Returns the same object."""
    by_line = {}
    by_game = {}
    season, week = slate.get("season"), slate.get("week")
    for rec in records or []:
        if rec.get("kind") == "game":
            gid = rec.get("game_id") or (game_id(season, week, rec["away"], rec["home"]) if season and rec.get("away") else None)
            if gid:
                by_game[gid] = {"text": rec.get("text"), "away_pts": rec.get("away_pts"), "home_pts": rec.get("home_pts"),
                                "margin": rec.get("margin"), "total": rec.get("total"), "script": rec.get("script"),
                                "confidence": rec.get("confidence"), "asof": rec.get("asof")}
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
                rec = rec0
                break
        if rec and not _numbers_match(rec, line):
            # The write-up was built from a different build than the numbers on the page: show nothing rather than a wrong story.
            rec = None
        if rec:
            # Slate copy is text only and drops the generic "checked but not applied" list (it is on the Game tab).
            # Full structured records stay in WHY.json. Keeps a full-week slate well under the 6 MB function limit.
            line["why"] = {"text": slim_text(rec), "asof": rec.get("asof")}
    for g in slate.get("games") or []:
        if g.get("game_id") in by_game:
            g["why"] = by_game[g["game_id"]]
        else:
            # try away/home match
            for rec in records or []:
                if rec.get("kind") == "game" and rec.get("away") == g.get("away") and rec.get("home") == g.get("home"):
                    g["why"] = {"text": rec.get("text"), "away_pts": rec.get("away_pts"), "home_pts": rec.get("home_pts"),
                                "margin": rec.get("margin"), "total": rec.get("total"), "script": rec.get("script"),
                                "confidence": rec.get("confidence"), "asof": rec.get("asof")}
                    break
    return slate


_GENERIC = {g["metric"] for g in GAPS}


def slim_text(rec):
    """Player write-up without the generic gap list (shown once on the Game tab); line-specific checks stay."""
    r = dict(rec)
    keep = [g for g in rec.get("checked_not_applied") or [] if g.get("metric") not in _GENERIC]
    r["checked_not_applied"] = keep
    t = render_player(r).rstrip("\n")
    t += "\n\nOther metrics that were checked and do not change any line (opponent defense quality, referees, personnel, NGS/FTN/PFF, QB chemistry and more) are listed on the Game tab.\n"
    return t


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
    ml = load_metric_layer(os.path.join(os.path.dirname(published_path or "."), "METRICS_APPLIED.json")) if published_path else None
    recs = build_records(vol, published_rows, flags=flags, games=games, asof=asof, metric_layer=ml)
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


def _assert_clean(obj, path=""):
    """Refuse keys that the no-market guard would flag. Called before any write into the slate path."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, os.path.join(os.path.dirname(here), "football-db"))
        from no_market_guard import banned
    except Exception:
        banned = lambda k: bool(re.search(r"(spread_line|moneyline|odds|vegas|implied_total|total_line)", str(k), re.I))
    if isinstance(obj, dict):
        for k, v in obj.items():
            if banned(k):
                raise ValueError(f"explain: banned key {k} at {path}")
            _assert_clean(v, path + "." + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _assert_clean(v, path + f"[{i}]")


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
        asof = dt.datetime.now().astimezone().strftime("%b %d, %Y %-I:%M %p ET")
    except Exception:
        pass
    recs = build_from_files(vol if os.path.exists(vol) else None, pub, game_mds, flags_path, asof=asof,
                            out_path=os.path.join(out_dir, "WHY.json"))
    print(f"explain: wrote {out_dir}/WHY.json ({sum(1 for r in recs if r.get('kind')!='game')} player lines, {sum(1 for r in recs if r.get('kind')=='game')} games)")
    return os.path.join(out_dir, "WHY.json")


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
        print(r.get("text") or "")
        print("---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
