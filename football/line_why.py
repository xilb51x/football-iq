"""One 'Why these numbers' write-up per dashboard line (football numbers only; no betting data).

Every line the dashboard shows gets its own write-up: published lines, full-distribution lines, anytime-TD lines.
A write-up shows the real arithmetic the model printed (start value -> each adjustment with its number -> running
total -> published numbers), then flags what it could not show. Nothing here invents a number: a step the model
did not record is listed as missing, never filled in.

Plain text with light structure ('## ' heading, '- ' bullet, '> ' small print), same as explain.py.
"""
from __future__ import annotations
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reconcile as RC  # noqa: E402

STRONG_NO = 0.65          # dashboard/web/app.js STRONG_NO
TD_PTS = 6.95             # football/user_stats.py: team TDs = (points - 3 * field goals) / 6.95
LABEL = {"pass att": "pass attempts", "completions": "completions", "pass yds": "passing yards", "pass TD": "passing TDs",
         "INT": "interceptions", "rush att": "rush attempts", "rush yds": "rushing yards", "receptions": "receptions",
         "rec yds": "receiving yards", "rush+rec yds": "rush + receiving yards", "anytime TD": "anytime touchdown",
         "game winner": "game winner", "spread": "margin (spread)", "total pts": "total points"}
YARD = {"pass yds", "rush yds", "rec yds", "rush+rec yds"}


def _asof_txt(asof):
    """'2026-12-05T14:00:35' -> 'Dec 05, 2026 2:00 PM ET' (a time with no offset is the Eastern build clock; a time with an
    offset, e.g. slate.json's UTC generated_at, is converted to Eastern first); anything else is returned as given."""
    if not asof:
        return None
    import datetime as _dt
    try:
        d = _dt.datetime.fromisoformat(str(asof).strip().replace("Z", "+00:00"))
    except ValueError:
        return str(asof)
    if d.tzinfo is not None:  # P1 item 5 (Dec 18 2026): slate.json generated_at is UTC; it used to be cut to 19 chars and printed as ET
        try:
            from zoneinfo import ZoneInfo
            d = d.astimezone(ZoneInfo("America/New_York"))
        except Exception:
            d = d.astimezone(_dt.timezone(_dt.timedelta(hours=-5)))
    return d.strftime("%b %d, %Y ") + d.strftime("%I:%M %p").lstrip("0") + " ET"


def pct(p, nd=0):
    return "–" if p is None else f"{p * 100:.{nd}f}%"


def _n(v):
    if v is None:
        return "–"
    v = float(v)
    return str(int(round(v))) if abs(v - round(v)) < 0.05 else f"{v:.1f}"


def td_chance_from_etd(etd):
    """Same as dashboard/full_dist.p_td: chance of at least one TD when TDs are Poisson with mean etd (capped at 99%)."""
    if etd is None or not math.isfinite(etd) or etd < 0:
        return None
    return min(0.99, max(0.0, 1.0 - math.exp(-float(etd))))


def etd_from_chance(p):
    """Exact inverse of the Poisson step (used when the build did not record the expected TDs)."""
    if p is None or not (0 <= p < 1):
        return None
    return -math.log(1.0 - p)


def label_note(no_p):
    """What 'Strong No' means, in the dashboard's own words and cutoff."""
    if no_p >= STRONG_NO:
        return f"Strong No: the No side is {pct(no_p)}, at or above the {pct(STRONG_NO)} cutoff."
    return f"No tag: the No side is {pct(no_p)}, under the {pct(STRONG_NO)} cutoff for a 'Strong No'."


# ---------------------------------------------------------------------------------------------------- starter change note
def _load_starter_changes():
    """{team: QB_AUTO record} for the current week, from notes/week<N>_auto.json (written by qb_reconfirm.py).

    Looked up under FOOTBALL_ROOT, the working directory, /workspace/football, then this folder. Empty when there is
    no week.json or no auto file (nothing changed). Merged with the hand notes, so a newer hand edit hides a stale swap.
    """
    import json
    import notes_lib as NL
    seen = []
    for root in (os.environ.get("FOOTBALL_ROOT") or "", os.getcwd(), "/workspace/football", HERE):
        if not root or root in seen:
            continue
        seen.append(root)
        try:
            wk = json.load(open(os.path.join(root, "week.json")))["week"]
        except Exception:
            continue
        path = os.path.join(root, "notes", f"week{wk}.json")
        if os.path.exists(NL.auto_path(path)):
            return dict(NL.load_notes_path(path).get("QB_AUTO") or {})
        return {}
    return {}


def starter_text(team=None, away=None, home=None, changes=None):
    """Plain-English paragraph saying a starting QB changed and why, for a line on `team` in away@home.

    team=None (game write-up) covers every changed team in the game. Returns None when nothing changed.
    """
    ch = _load_starter_changes() if changes is None else changes
    if not ch:
        return None
    teams = [t for t in (away, home) if t and t in ch] if (away or home) else ([team] if team in ch else [])
    if team and not (away or home):
        teams = [team] if team in ch else []
    if not teams:
        return None
    parts = []
    for t in teams:
        c = ch[t]
        mine = (team is None) or (team == t)
        who = c.get("to_qb") or "the backup"
        old = c.get("from_qb") or "the projected starter"
        why = str(c.get("why") or "").rstrip(".")
        if mine:
            parts.append(
                f"{who} is starting at quarterback for {t} instead of {old}: {why}. This game was rebuilt after that news, so this "
                f"number already uses {who}'s passing and rushing history and the {t} volume (carries, targets, red-zone work) that "
                f"follows from a {'returning regular starter' if c.get('returning') else 'backup or new starter'} at QB.")
        else:
            parts.append(
                f"{t}'s starting quarterback changed from {old} to {who}: {why}. This game was rebuilt after that news, so the "
                f"opposing offense and the game script behind this number already reflect it.")
    return " ".join(parts)


def with_starter_note(text, team=None, away=None, home=None, changes=None):
    """Insert a '## Starter change' section right after the first line of a write-up (unchanged when no QB changed)."""
    if not text:
        return text
    note = starter_text(team, away, home, changes)
    if not note or "## Starter change" in text:
        return text
    head, sep, rest = text.partition("\n")
    return f"{head}\n\n## Starter change\n{note}\n{sep}{rest.lstrip(chr(10)) if rest else ''}".rstrip("\n") + "\n"


def _line_game(line):
    """(away, home) from a slate/full-dist line's game id (season_week_AWAY_HOME), else (None, None)."""
    gid = str(line.get("game_id") or "")
    parts = gid.split("_")
    if len(parts) >= 4:
        return parts[2], parts[3]
    return line.get("away"), line.get("home")


# ---------------------------------------------------------------------------------------------------- anytime TD
def _render_td_core(line, team_pts=None, opp=None, etd_why=None, asof=None):
    """Anytime-TD write-up. `etd_why` is the dict recorded by user_stats.py (see ETD_WHY_KEYS); None = not recorded."""
    name = line.get("player") or "This player"
    team = line.get("team") or ""
    yes = line.get("td_prob")
    if yes is None:
        return {"text": f"{name}: anytime touchdown\nNo TD chance is published for this player yet, so there is nothing to explain.\n", "math": {"ok": False, "flag": "gap", "summary": "No TD chance on this line."}}
    no = 1.0 - yes
    etd = (etd_why or {}).get("etd")
    implied = etd_from_chance(yes)
    L = [f"{name} ({team}): anytime touchdown",
         f"Chance he scores: {pct(yes)} · Chance he does not: {pct(no)}" + (f" · {label_note(no)}" if no >= STRONG_NO else ""),
         "",
         "## What the two percentages mean",
         f"- Yes {pct(yes, 1)} = our chance he scores at least one rushing or receiving TD in this game.",
         f"- No {pct(no, 1)} = 100% − {pct(yes, 1)}. It is not a separate forecast: No is always 100% minus Yes.",
         f"- {label_note(no)} Only the No (or Under) side is ever tagged. The dashboard has no 'Strong Yes' label, so a high Yes chance shows no tag.",
         ""]
    L.extend(_td_multi_lines(yes))
    L.append("## How the number was built")
    ok_math, flag, issues = True, None, []
    if etd_why:
        e = etd_why
        L.append(f"1. Team points: {team} is projected at {_n(e['pts'])} points.")
        L.append(f"2. Take out field goals: {_n(e['fg'])} expected field goals × 3 = {_n(3 * e['fg'])} points. ({_n(e['pts'])} − {_n(3 * e['fg'])}) ÷ {TD_PTS} points per touchdown (6 plus the usual extra point) = {e['tds']:.2f} team touchdowns (never below 0.5).")
        L.append(f"3. Split passing and rushing: pass share = 50% × {pct(e['shp'])} (the share of {team}'s touchdowns that were passes this season) + 50% × {pct(e['pass_yd_share'])} (the passing share of projected yards: {_n(e['pyd'])} pass / {_n(e['ryd'])} rush yards) = {pct(e['pass_share'])}. "
                 f"That gives {e['passTD_raw']:.2f} passing and {e['rushTD']:.2f} rushing touchdowns."
                 + (f" A quarterback cap then held the passing TDs to {e['passTD']:.2f} (his median TDs in earlier games, never below 0.8) and rushing = {e['rushTD']:.2f}." if e.get("qb_cap") else ""))
        v2 = e.get("v2")
        if e.get("is_qb"):
            L.append("4. He is a quarterback, so only his rushing piece counts (a passing TD goes to the receiver, not to him).")
        if v2:
            sh, W = v2["shares"], _v2_weights()
            n0 = 4 if not e.get("is_qb") else 5
            rw = " + ".join(f"{W['rush'][k]:.3f} × {pct(sh.get(k, 0))} {_V2_LAB[k]}" for k in W["rush"])
            L.append(f"{n0}. His rushing piece: {v2['rushTD']:.2f} rushing TDs × ({rw}) = {v2['rush_part']:.3f}.")
            if not e.get("is_qb"):
                cw = " + ".join(f"{W['rec'][k]:.3f} × {pct(sh.get(k, 0))} {_V2_LAB[k]}" for k in W["rec"])
                L.append(f"{n0 + 1}. His receiving piece: {v2['passTD']:.2f} passing TDs × ({cw}) = {v2['rec_part']:.3f}.")
            L.append(f"Raw expected TDs = {v2['rush_part']:.3f} + {v2['rec_part']:.3f} = {v2['raw_etd']:.3f}.")
            L.append(f"History check (calibration): fitted on 2019-2026 play-by-play, a {v2['pos']} with {v2['raw_etd']:.3f} raw expected TDs scores at least once about {pct(v2['p'], 1)} of the time "
                     f"(formula logistic({_CAL['a']:.3f} + {_CAL['b']:.3f} × ln({max(v2['raw_etd'], 0.005):.3f}) + {_CAL['c']:.3f} × {max(v2['raw_etd'], 0.005):.3f} {_CAL['pos_offset'].get(v2['pos'], 0.0):+.3f} {v2['pos']} offset)). "
                     f"This replaces the plain 1 − e^(−expected TDs) step, which ran too low for small roles and too high for big ones.")
            L.append(f"For comparison, the old formula (50/50 yards and red-zone shares, no calibration) gave {pct(v2.get('p_v1'), 1)}.")
            p_chk = v2["p"]
            if abs((p_chk or 0) - yes) > 0.006:
                ok_math, flag = False, "break"
                issues.append(f"The calibrated chance is {pct(p_chk, 1)}, but the line shows {pct(yes, 1)}.")
        else:
            L.append(f"{4 if not e.get('is_qb') else 5}. His rushing piece: {e['rushTD']:.2f} rushing TDs × (50% × {pct(e['ry_share'])} his share of projected rush yards ({_n(e['ry'])} of {_n(e['rush_tot'])}) + 50% × {pct(e['rz_share'])} his share of {team}'s carries inside the 10-yard line) = {e['rush_part']:.3f}.")
            if not e.get("is_qb"):
                L.append(f"5. His receiving piece: {e['passTD']:.2f} passing TDs × (50% × {pct(e['cy_share'])} his share of projected receiving yards ({_n(e['cy'])} of {_n(e['rec_tot'])}) + 50% × {pct(e['rzt_share'])} his share of {team}'s targets inside the 20-yard line) = {e['rec_part']:.3f}.")
            L.append(f"Expected TDs = {e['rush_part']:.3f} + {e['rec_part']:.3f} = {e['etd']:.3f}.")
            p_chk = td_chance_from_etd(e["etd"])
            L.append(f"Chance of at least one TD (Poisson: 1 − e^(−{e['etd']:.3f})) = {pct(p_chk, 1)}.")
            if abs((p_chk or 0) - yes) > 0.006:
                ok_math, flag = False, "break"
                issues.append(f"1 − e^(−{e['etd']:.3f}) = {pct(p_chk, 1)}, but the line shows {pct(yes, 1)}.")
        notes = []
        if e.get("blank_teammates"):
            notes.append(f"{e['blank_teammates']} of {team}'s listed skill players had blank projections (Questionable, small sample or volatile role), so their yardage counts as zero in this calculation, which moves everyone else's share.")
        if notes:
            L.append("")
            L.append("Flagged:")
            for t in notes:
                L.append(f"- {t}")
    else:
        L.append(f"This build did not record the step-by-step inputs for this line, so only the last two steps can be checked. Nothing below is estimated.")
        L.append(f"- Chance of at least one TD = 1 − e^(−expected TDs). Working back from {pct(yes, 1)}: expected TDs = −ln(1 − {yes:.4f}) = {implied:.3f} (exact).")
        if team_pts:
            teamtds = team_pts / TD_PTS
            L.append(f"- {team} is projected at {_n(team_pts)} points. At {TD_PTS} points per touchdown that is at most {teamtds:.2f} team touchdowns before field goals come out, so his {implied:.3f} is about {implied / teamtds * 100:.0f}% of {team}'s touchdown potential.")
        L.append("- Not recorded in this build: field goals taken out, the pass/rush split, his share of rush yards, receiving yards, goal-line carries and red-zone targets. The next scheduled publish records all of them.")
        ok_math, flag = True, "gap"
        issues.append("Step-by-step inputs were not recorded for this line, so the arithmetic cannot be shown past the Poisson step.")
    L.append("")
    rng = line.get("td_range")
    if rng and line.get("td_floor") is not None and line.get("td_ceiling") is not None:
        L.extend(_td_range_lines(line, rng, yes))
        L.append("")
    facts = (etd_why or {}).get("facts")
    if facts:
        L.extend(_facts_lines(name, team, facts))
    L.append("## Inputs that go into the TD chance, and ones that do not")
    L.append("- Used: the team's projected points (built from the team's own points per drive, quarterback form, home field, turnovers, rest, weather and an Elo blend), the team's pass-vs-rush touchdown mix, his share of projected yards and carries, his target share, and his share of red-zone and goal-line work this season.")
    L.append("- Not used: the opponent's defense. It is not in the team points either, because the points model dropped the opponent-defense term after backtest R17. Also not used: the opponent's red-zone defense, the player's own TD history beyond the red-zone shares, snap share, and a separate quarterback-status adjustment (the only quarterback effect is a cap on the team's passing TDs for some quarterbacks). The football facts above are shown for context and are not inputs.")
    L.append("- Not feeding this number: the display-only TD model (football/td_live.py) and any betting or money-flow data.")
    L.append("")
    L.append("> Football data only. A flagged line means the model did not record a step; the missing step is listed, never filled in." + (f" Built {_asof_txt(asof)}." if asof else ""))
    return {"text": "\n".join(L) + "\n", "math": {"ok": ok_math, "flag": flag, "summary": ("; ".join(issues) if issues else "Adds up."), "kind": "td"}}



def td_at_least(td_prob, x):
    """P(x or more TDs) from the 1+ TD chance, Poisson with expected TDs = -ln(1 - td_prob). Same as the dashboard's tdAtLeast."""
    if td_prob is None or x > 3:
        return None
    lam = -math.log(1 - min(max(float(td_prob), 0.0), 0.99))
    cdf, term = 0.0, math.exp(-lam)
    for k in range(x):
        cdf += term
        term *= lam / (k + 1)
    return max(0.0, min(1.0, 1 - cdf))


def _td_multi_lines(yes):
    lam = -math.log(1 - min(max(float(yes), 0.0), 0.99))
    out = ["## 2+ and 3+ TDs: Yes and No",
           f"- Expected TDs = −ln(1 − {min(float(yes), 0.99):.4f}) = {lam:.3f}. P(x or more TDs) = 1 − (chance of 0, 1, … x−1 TDs), Poisson."]
    for x in (2, 3):
        py = td_at_least(yes, x)
        pn = 1 - py
        out.append(f"- {x}+ TDs: Yes {pct(py, 1)}. No, under {x} TDs {pct(pn, 1)} = 100% − {pct(py, 1)}."
                   + (f" Strong No: the No side is {pct(pn)}, at or above the 65% cutoff." if pn >= 0.65 else f" No tag: the No side is {pct(pn)}, under the 65% cutoff."))
    out.append("")
    return out


def _td_range_lines(line, r, yes):
    """Display-only 10th/90th range for the anytime-TD chance (td_share.p_range). Same arithmetic, written out."""
    lo, hi = line["td_floor"], line["td_ceiling"]
    L_, H_ = r["lo_step"], r["hi_step"]
    team = line.get("team") or ""
    z, sd, tsd = r["z"], r["pts_sd"], r["total_sd"]
    _s = r.get("total_sd_source")
    src = f"{r.get('total_sd_n')} graded games" if _s == "graded games" else ("given" if _s == "given" else "the 13.7 default, too few graded games")
    out = [f"## How sure is this chance? Range {pct(lo, 0)}\u2013{pct(hi, 0)}, prediction {pct(yes, 0)}",
           f"- Range {pct(lo, 1)} to {pct(hi, 1)} (10th to 90th percentile), prediction {pct(yes, 1)}. The prediction is the number above and is unchanged; the range is display only and does not change any pick or its grading (he still counts as a hit if he scores).",
           f"1. The biggest uncertainty the model records is {team}'s projected points ({_n(r['pts'])}). The model's own game-total miss is {tsd:g} points (standard deviation, {src}); shared by two teams: {tsd:g} \u00f7 \u221a2 = {sd:.2f} points per team.",
           f"2. 10th and 90th percentile of {team} points (normal curve, \u00b1{z:.3f} spreads): {_n(r['pts'])} \u2212 {z:.3f} \u00d7 {sd:.2f} = {_n(L_['pts'])} and {_n(r['pts'])} + {z:.3f} \u00d7 {sd:.2f} = {_n(H_['pts'])}.",
           f"3. Same steps as above (take out {_n(3 * r['fg'])} field-goal points, divide by {TD_PTS}, never below 0.5): {L_['team_tds']:.2f} and {H_['team_tds']:.2f} team touchdowns, which is \u00d7{L_['k']:.3f} and \u00d7{H_['k']:.3f} of the published team TDs. The pass/rush mix and his shares stay as published" + (", and the quarterback cap on passing TDs still applies." if r.get("qb_cap") else "."),
           f"4. Rushing TDs {L_['rushTD']:.2f} / {H_['rushTD']:.2f}, passing TDs {L_['passTD']:.2f} / {H_['passTD']:.2f} give raw expected TDs {L_['raw_etd']:.3f} (low) and {H_['raw_etd']:.3f} (high).",
           f"5. The same history calibration as the prediction turns those into {pct(lo, 1)} (low) and {pct(hi, 1)} (high).",
           "Flagged: this range only reflects uncertainty in team points. The model does not record a spread for his shares of yards, carries and targets or for the pass/rush mix, so the real uncertainty is wider than shown."]
    return out


# ---------------------------------------------------------------------------------------------------- TD v2 + facts
_V2_LAB = {"proj_rush_yds_share": "share of projected rush yards", "proj_carry_share": "share of projected carries",
           "inside10_carry_share": "share of carries inside the 10", "inside5_carry_share": "share of carries inside the 5",
           "proj_rec_yds_share": "share of projected receiving yards", "target_share": "target share",
           "inside20_target_share": "share of targets inside the 20", "inside10_target_share": "share of targets inside the 10"}
try:
    import td_share as _TSM  # noqa: E402
    _CAL = _TSM.CAL
except Exception:  # pragma: no cover
    _TSM, _CAL = None, {"a": 0, "b": 0, "c": 0, "pos_offset": {}}


def _v2_weights():
    return {"rush": dict(_TSM.RUSH_W), "rec": dict(_TSM.REC_W)} if _TSM else {"rush": {}, "rec": {}}


def _ord(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _facts_lines(name, team, f):
    nt = f.get("n_teams") or 32
    L = ["## Football facts behind it (2026 season to date, play-by-play)"]
    L.append(f"- {name}: {f['car']} carries and {f['tgt']} targets in {f['player_games']} games with a touch; {f['tds']} rushing/receiving TDs this season ({team} has {f['team_tds']}).")
    L.append(f"- Red zone: {f['car20']} of {team}'s {f['team_car20']} carries inside the 20, {f['car10']} of {f['team_car10']} inside the 10, {f['car5']} of {f['team_car5']} inside the 5; "
             f"{f['tgt20']} of {f['team_tgt20']} targets inside the 20, {f['tgt10']} of {f['team_tgt10']} inside the 10.")
    if f.get("gl_leader"):
        (gn, gc), = f["gl_leader"].items()
        L.append(f"- Goal line: {gn} has {gc} of {team}'s {f['team_car5']} carries inside the 5.")
    o = f.get("off")
    if o:
        L.append(f"- {team} offense: {o['trips_pg']:.2f} red-zone trips a game ({_ord(o['rank_trips'])} most of {nt}), touchdowns on {pct(o['td_rate'])} of them ({_ord(o['rank_td_rate'])} of {nt}).")
    d = f.get("opp")
    if d:
        L.append(f"- {d['team']} defense: allows {d['trips_pg']:.2f} red-zone trips a game and touchdowns on {pct(d['td_rate'])} of them ({_ord(d['rank_td_rate'])} best of {nt}); "
                 f"{d['rush_td_pg']:.2f} rushing TDs allowed a game on designed runs ({_ord(d['rank_rush_td'])} fewest).")
    L.append("- Not in this data: snap share by week (the pipeline does not load snap counts).")
    L.append("")
    return L

# ---------------------------------------------------------------------------------------------------- yardage / count
def _render_stat_core(line, vol=None, layer=None, sibling=None, calibration=None, band="10th/90th", asof=None, opp=None, published=True):
    """Write-up for one player stat line from the model's own printed numbers (no old write-up needed)."""
    name = line.get("player") or "This player"
    team = line.get("team") or ""
    stat = line.get("stat")
    lab = LABEL.get(stat, stat)
    fl, pv, ce = line.get("floor"), line.get("prediction"), line.get("ceiling")
    L = [f"{name} ({team}): {lab}"]
    if fl is not None and pv is not None and ce is not None:
        L.append(f"Floor {_n(fl)} · Prediction {_n(pv)} · Ceiling {_n(ce)}")
    L.append("")
    L.append("## What the three numbers mean")
    if band == "20th/80th":
        L.append(f"- Prediction {_n(pv)}: the model's most likely single number for his {lab}.")
        L.append(f"- Floor {_n(fl)} and ceiling {_n(ce)}: for this line they are the model's 20th and 80th percentile (about 1 game in 5 below the floor and 1 in 5 above the ceiling).")
        L.append("- Flagged: published lines use the wider 10th and 90th percentile. This line is not on the published list, so its floor is higher and its ceiling lower than a published floor and ceiling would be.")
    else:
        L.append(f"- Prediction {_n(pv)}: the model's most likely single number for his {lab} after the football factors.")
        L.append(f"- Floor {_n(fl)}: the model's 10th percentile. About 1 game in 10 should come in below it.")
        L.append(f"- Ceiling {_n(ce)}: the model's 90th percentile. About 1 game in 10 should come in above it.")
        if not published:
            L.append("- This line is not on the published list. Its floor and ceiling are the volume model's 20th/80th band (median -/+ 0.84 SD) widened to the 10th/90th (median -/+ 1.2816 SD), the same reading the published lines use (Fix C, Dec 5 2026).")
    cal = (calibration or {}).get(stat) or {}
    if cal:
        L.append(f"- Over/Under percentages on the buttons are not read off that range. They come from graded past weeks (n={cal.get('n')}): at the floor {pct(cal.get('p_floor'))} of players got there, at the prediction {pct(cal.get('p_pred'))}, at the ceiling {pct(cal.get('p_ceil'))}, joined with straight lines in between. "
                 f"A model floor that really is a 10th percentile would show about 90% at the floor and about 10% at the ceiling; where the graded numbers differ, the range is too narrow or too wide for this stat.")
    L.append(f"- 'Strong Under' tag: shown when the Under side of the prediction button is {pct(STRONG_NO)} or more. It reads the graded-results curve above, not the model range. Only the Under side is ever tagged; there is no 'Strong Over'.")
    L.append("")
    math_state = {"ok": True, "flag": None, "summary": "Adds up.", "kind": "stat"}
    if vol:
        res = RC.reconcile_volume_line(stat, vol, layer=layer, pub={"floor": fl, "prediction": pv, "ceiling": ce} if published else None, sibling=sibling or {})
        L.append("## The arithmetic, step by step")
        L.extend(RC.chain_lines(res, stat))
        L.append("")
        flagged = [i for i in res["issues"] if i["severity"] in ("break", "gap")]
        notes = [i for i in res["issues"] if i["severity"] == "note"]
        if flagged:
            L.append("## Flagged: the math does not fully add up yet" if any(i["severity"] == "break" for i in flagged) else "## Flagged: some steps have no number")
            for i in flagged:
                L.append(f"- {i['text']}")
            L.append("")
        if notes:
            L.append("## Worth knowing")
            for i in notes:
                L.append(f"- {i['text']}")
            L.append("")
        math_state = {"ok": res["ok"], "flag": ("break" if any(i["severity"] == "break" for i in flagged) else ("gap" if flagged else None)),
                      "summary": res["summary"], "kind": "stat", "issues": [i["code"] for i in res["issues"]]}
    elif stat in ("pass TD", "INT") and fl is not None:
        res = RC.reconcile_poisson_line(stat, {"floor": fl, "prediction": pv, "ceiling": ce})
        L.append("## The arithmetic, step by step")
        L.extend(RC.chain_lines(res, stat))
        L.append("")
        L.append("## Flagged: some steps have no number")
        for i in res["issues"]:
            if i["severity"] in ("break", "gap"):
                L.append(f"- {i['text']}")
        L.append("")
        math_state = {"ok": res["ok"], "flag": ("break" if not res["ok"] else "gap"), "summary": res["summary"], "kind": "stat"}
    else:
        L.append("## The arithmetic")
        L.append("The build did not attach this line's volume record, so the start value and adjustments cannot be shown. The three numbers above are what the model published; they have not been recomputed.")
        L.append("")
        math_state = {"ok": False, "flag": "gap", "summary": "No volume record attached to this line.", "kind": "stat"}
    L.append("> Football data only: play-by-play, usage, injuries, weather and travel, never betting lines." + (f" Built {_asof_txt(asof)}." if asof else ""))
    return {"text": "\n".join(L).strip() + "\n", "math": math_state}


def render_td(line, team_pts=None, opp=None, etd_why=None, asof=None):
    out = _render_td_core(line, team_pts=team_pts, opp=opp, etd_why=etd_why, asof=asof)
    a, h = _line_game(line)
    out["text"] = with_starter_note(out["text"], line.get("team"), a, h)
    return out


def render_stat(line, vol=None, layer=None, sibling=None, calibration=None, band="10th/90th", asof=None, opp=None, published=True):
    out = _render_stat_core(line, vol=vol, layer=layer, sibling=sibling, calibration=calibration, band=band, asof=asof, opp=opp, published=published)
    a, h = _line_game(line)
    out["text"] = with_starter_note(out["text"], line.get("team"), a, h)
    return out


# ---------------------------------------------------------------------------------------------------- game bets
def _phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _example_rows(bets, stat):
    """Up to 3 published rows (near even, and one each side) for the worked check."""
    rows = [b for b in (bets or []) if b.get("stat") == stat and b.get("side") == "over" and b.get("model_p") is not None]
    if not rows:
        return []
    rows.sort(key=lambda b: abs(b["model_p"] - 0.5))
    pick = [rows[0]]
    hi = [b for b in rows if b["model_p"] >= 0.70]
    lo = [b for b in rows if b["model_p"] <= 0.30]
    if hi:
        pick.append(min(hi, key=lambda b: b["model_p"]))
    if lo:
        pick.append(max(lo, key=lambda b: b["model_p"]))
    return pick


def _render_game_bet_core(game, stat, bets=None, total_sd=None, asof=None):
    """One write-up for a game-level line group (winner / spread / total), with the per-game SD steps (FIB-33)."""
    away, home = game.get("away"), game.get("home")
    margin, total, winner = game.get("margin"), game.get("total_pts"), game.get("winner")
    bets = bets if bets is not None else (game.get("bets") or [])
    msd = float(game.get("margin_sd") or 13.5)
    tsd = float(game.get("total_sd") or total_sd or 13.7)
    sm = game.get("sd_math") or {}
    dog = home if winner == away else away
    m = float(margin or 0.0)
    L = [f"{away} @ {home}: {LABEL.get(stat, stat)}", ""]
    L.append("## Our numbers")
    L.append(f"- Projected margin: {winner} by {_n(margin)}; projected total: {_n(total)} points.")
    L.append("")
    L.append("## How the percentages are built")
    if stat in ("game winner", "spread"):
        L.append(f"- The final margin is treated as a bell curve centred on our projected margin ({winner} by {_n(margin)}) with a width (standard deviation) of {msd:g} points.")
        L.append("- Why the same width for every game: we tested a per-game width (projected total, dome, wind 15+ mph, projected margin) on 2,481 games walk-forward (2015-2026, each season fit only on earlier seasons) and on our own 30 graded 2026 games. It did not beat the flat width for the winner (Brier 0.22528 vs 0.22510; log loss 0.64216 vs 0.64173) or the continuous score (4.00220 vs 4.00193), so the margin keeps the flat width.")
        L.append("- QB volatility: tested, not used. Inputs: each starter's shrunk game-to-game points SD in his earlier starts, backup/first-start flag (<3 starts), QB change vs last game, starter Questionable/Doubtful. Walk-forward on 2,481 games: margin NLL 4.00318 vs flat 4.00193 (worse); winner Brier 0.22497 vs 0.22510; our 30 graded 2026 games winner Brier 0.18944 vs 0.18925 (worse). Not shipped (FIB-34).")
        if stat == "game winner":
            z = m / msd
            L.append(f"- P({winner} wins) = Φ(projected margin ÷ width) = Φ({_n(margin)} ÷ {msd:g}) = Φ({z:.3f}) = {pct(_phi(z), 1)}. {dog} = 100% − that = {pct(1 - _phi(z), 1)}.")
            if game.get("p_win") is not None:
                L.append(f"- Published on the board: {winner} {pct(game['p_win'], 1)} (the model's own rounded value).")
        else:
            L.append(f"- '{winner} −s' (wins by more than s) = 1 − Φ((s − {_n(margin)}) ÷ {msd:g}). '{dog} −s' ({dog} wins by more than s) = Φ((−s − {_n(margin)}) ÷ {msd:g}). Each No/+ side is 100% minus its Yes side.")
            for b in _example_rows(bets, "spread")[:3]:
                s_ = float(b["threshold"])
                if b.get("team") == winner:
                    z = (s_ - m) / msd
                    L.append(f"- Check {b['label']}: 1 − Φ(({s_:g} − {_n(margin)}) ÷ {msd:g}) = 1 − Φ({z:.3f}) = {pct(1 - _phi(z), 1)} (board {pct(b['model_p'], 1)}).")
                else:
                    z = (-s_ - m) / msd
                    L.append(f"- Check {b['label']}: Φ((−{s_:g} − {_n(margin)}) ÷ {msd:g}) = Φ({z:.3f}) = {pct(_phi(z), 1)} (board {pct(b['model_p'], 1)}).")
    else:
        L.append(f"- The final total is treated as a bell curve centred on our projected total ({_n(total)}) with a per-game width of {tsd:g} points.")
        if sm.get("shipped"):
            pr = {p_["input"]: p_ for p_ in sm.get("parts") or []}
            b1, b2, b3, b4 = (sm.get("coef") or [0, 0, 0, 0])[:4]
            lt = pr.get("projected total", {})
            dm = pr.get("dome / closed roof", {})
            wd = pr.get("wind 15+ mph", {})
            mg = pr.get("projected margin", {})
            src = f"{sm.get('level_n')} graded games" if sm.get("level_n") else "the 13.7 default (too few graded games)"
            L.append("- Step 1, league width: " + f"{sm.get('level'):g} points = spread of (actual − projected) totals on {src} before this week.")
            L.append(f"- Step 2, this game's adjustments (log scale, fitted on 4,350 games 2006-2026):")
            L.append(f"  - Projected total: {b1:g} × ln({_n(lt.get('value'))} ÷ 44) = {lt.get('log_term', 0):+.4f} (higher-scoring games swing more).")
            L.append(f"  - Dome / closed roof: {'yes' if dm.get('value') else 'no'} → {dm.get('log_term', 0):+.4f} (coefficient {b2:g}).")
            if wd.get("value") is None:
                L.append(f"  - Wind 15+ mph: no forecast attached to this build, counted as under 15 mph → +0.0000. Flagged.")
            else:
                L.append(f"  - Wind 15+ mph: forecast {wd.get('value')} mph{' (' + sm['wind_source'] + ')' if sm.get('wind_source') else ''} → {wd.get('log_term', 0):+.4f} (coefficient {b3:g} when 15+).")
            L.append(f"  - Projected margin: {b4:g} × {_n(mg.get('value'))} ÷ 7 = {mg.get('log_term', 0):+.4f} (lopsided games are a little tighter on the total).")
            L.append(f"- Step 3: sum {sm.get('sum_log', 0):+.4f}; factor = e^{sm.get('sum_log', 0):+.4f} ÷ {sm.get('shape_mean'):g} (average shape, so the league average stays {sm.get('level'):g}) = {sm.get('factor'):.4f}.")
            L.append(f"- Step 4: width = {sm.get('level'):g} × {sm.get('factor'):.4f} = {tsd:g} points.")
            L.append("- Backtest (walk-forward, 2,481 games 2015-2026): per-game width beat the flat width on the continuous score (4.02658 vs 4.02796), strike Brier (0.21984 vs 0.21989) and strike log loss (0.63052 vs 0.63064); on our own 30 graded 2026 games 4.08835 vs 4.09427. The effect is real but small: widths run about 13 to 15 points. Pace (plays per game) was tested and moved nothing (dropped).")
            L.append("- QB volatility: tested, not used. Inputs: each starter's shrunk game-to-game points SD in his earlier starts, backup/first-start flag (<3 starts), QB change vs last game, starter Questionable/Doubtful. Walk-forward on 2,481 games: total NLL 4.02651 vs 4.02658 now (a tie: difference -0.00007, standard error 0.00097, better in 7 of 12 seasons); strike Brier 0.21984 both; our 30 graded 2026 games 4.09385 vs 4.08835 (worse). Not shipped (FIB-34).")
        else:
            L.append(f"- Flat width {tsd:g} points (per-game shape not attached: {sm.get('reason', 'no record')}). Flagged.")
        L.append(f"- Chance of 'Over X.5' (X+1 or more points) = 1 − Φ((X.5 − {_n(total)}) ÷ {tsd:g}). The Under side is 100% minus the Over side.")
        for b in _example_rows(bets, "total pts")[:3]:
            t = float(b["threshold"]) - 0.5
            z = (t - float(total or 0)) / tsd
            L.append(f"- Check {b['label']}: 1 − Φ(({t:g} − {_n(total)}) ÷ {tsd:g}) = 1 − Φ({z:.3f}) = {pct(1 - _phi(z), 1)} (board {pct(b['model_p'], 1)}).")
    n_rows = len({(b.get("team"), b.get("threshold")) for b in bets if b.get("stat") == stat})
    if stat != "game winner":
        L.append(f"- Lines priced: {n_rows} ({game.get('strikes_source') or 'model grid'}). Listed strike values are used only as thresholds; no prices or market numbers enter our projection or width.")
    L.append("- 'Strong No/Under' means the No or Under side is at or above 65%.")
    L.append("")
    L.append("## Where the projected margin and total come from")
    L.append("See the game overview for each team's drives, points per drive and adjustments. The projected score there is the source for both numbers above.")
    L.append("")
    L.append("> Football data only. These are our model's probabilities, not betting lines." + (f" Built {_asof_txt(asof)}." if asof else ""))
    return {"text": "\n".join(L) + "\n", "math": {"ok": True, "flag": None, "summary": "Adds up.", "kind": "game"}}


def render_game_bet(game, stat, bets=None, total_sd=None, asof=None):
    out = _render_game_bet_core(game, stat, bets=bets, total_sd=total_sd, asof=asof)
    out["text"] = with_starter_note(out["text"], None, game.get("away"), game.get("home"))
    return out


# ---------------------------------------------------------------------------------------------------- helpers
import re as _re


def _last(name):
    if not name:
        return ""
    n = _re.sub(r"\s+(Jr\.|Sr\.|II|III|IV)$", "", str(name).strip())
    if "." in n and " " not in n:      # "J.Goff" -> "goff"
        n = n.split(".", 1)[1]
    return n.split()[-1].lower() if n.split() else ""


def index_volume(rows):
    """{(team, last name, stat): volume row} from explain.parse_volume_all rows."""
    out = {}
    for r in rows or []:
        out.setdefault((r.get("team"), _last(r.get("player") or r.get("player_raw")), r.get("stat")), r)
    return out


def siblings_for(idx, team, player):
    """Start-value context from the same player's other volume lines (targets, carries, attempts)."""
    out = {}
    for stat in ("receptions", "rec yds", "rush att", "rush yds", "pass att", "pass yds", "completions"):
        r = idx.get((team, _last(player), stat))
        if not r:
            continue
        d = RC.parse_driver(stat, r.get("driver"))
        out[stat] = {"median": r["model_prediction"], "uncal": d.get("uncal"), "targets": d.get("targets")}
    return out
