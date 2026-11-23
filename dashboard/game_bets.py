"""Model-only game markets for the Football IQ dashboard (game winner, spread, and total points).

HARD RULE: numbers come only from our football projections (winner, margin, total) and our graded
history. Never read or copy a book or betting line into the slate. The trade bot may match
these legs to markets after the slip is sent.

p_win uses the same Normal(pred_margin, 13.5) as pred_lib.P_WIN_SD / export_slate.
Totals use a Normal(pred_total, TOTAL_SD) whose SD is measured on graded game totals (weeks
before the exported week), falling back to TOTAL_SD_DEFAULT when the sample is thin.
"""
from __future__ import annotations
import math

P_WIN_SD = 13.5
# Fallback when fewer than MIN_TOTAL_GRADES graded games are available. 13.7 is the population
# SD of (actual_total - pred_total) on 19 graded live games before 2026 week 11.
TOTAL_SD_DEFAULT = 13.7
MIN_TOTAL_GRADES = 8
TOTAL_LADDER = (-2, -1, 0, 1, 2)  # whole-number totals around the model total (not market lines)


def phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def clamp_p(p: float) -> float:
    if p is None or not math.isfinite(p):
        return None
    return min(0.99, max(0.01, float(p)))


def p_game_winner(margin, sd=P_WIN_SD):
    """P(favorite wins) from our margin. None if no margin."""
    if margin is None or not math.isfinite(margin) or sd <= 0:
        return None
    if margin == 0:
        return 0.5
    return clamp_p(phi(margin / sd))


def p_cover_favorite(margin, spread, sd=P_WIN_SD):
    """P(favorite's actual margin > spread). At spread == pred margin this is ~0.5."""
    if margin is None or spread is None or not math.isfinite(margin) or not math.isfinite(spread) or sd <= 0:
        return None
    return clamp_p(1.0 - phi((spread - margin) / sd))


def p_total_at_least(pred, thresh, sd=TOTAL_SD_DEFAULT):
    """P(actual total >= thresh) with a continuity correction (NFL scores are integers)."""
    if pred is None or thresh is None or not math.isfinite(pred) or not math.isfinite(thresh) or sd <= 0:
        return None
    return clamp_p(1.0 - phi(((thresh - 0.5) - pred) / sd))


def total_sd_from_grades(con, season, week, min_graded=MIN_TOTAL_GRADES, default=TOTAL_SD_DEFAULT):
    """Population SD of (actual - pred) total on graded games before (season, week)."""
    try:
        row = con.execute(
            """select count(*) n, stddev_pop(actual_total - pred_total) sd
               from prediction_grades
               where kind = 'game' and pred_total is not null and actual_total is not null
                 and not coalesce(is_test, false)
                 and (season < ? or (season = ? and week < ?))""",
            [season, season, week],
        ).fetchone()
    except Exception:
        return default, 0
    n, sd = (row or (0, None))
    n = int(n or 0)
    if n < min_graded or sd is None or not math.isfinite(sd) or sd <= 0:
        return default, n
    return round(float(sd), 2), n


def _team_abbrev_ok(s):
    return isinstance(s, str) and 2 <= len(s) <= 4


def make_game_bets(game, total_sd=TOTAL_SD_DEFAULT):
    """Build the public game-bet list for one slate game. Pure model numbers; no market lines.

    Each item is a slip-ready line: line_id, game_id, team, player, stat, side, threshold, model_p.
    player is the team abbrev (or "GAME" for totals). threshold is 1 for game winner, an X.5
    strike near the model margin for spread, and a whole-number total for totals. Spread legs
    always name the favorite as team/player: side over = favorite, side under = underdog.
    """
    if not game or not game.get("game_id"):
        return []
    gid = game["game_id"]
    away, home = game.get("away"), game.get("home")
    winner, margin, total = game.get("winner"), game.get("margin"), game.get("total_pts")
    out = []

    pw = game.get("p_win")
    if pw is None:
        pw = p_game_winner(margin)
    if winner not in (None, "TIE") and _team_abbrev_ok(winner) and pw is not None:
        dog = home if winner == away else away
        out.append(_bet(gid, "game winner", winner, "over", 1, pw, label=f"{winner} to win"))
        if _team_abbrev_ok(dog):
            out.append(_bet(gid, "game winner", dog, "over", 1, clamp_p(1.0 - pw), label=f"{dog} to win"))

    if winner not in (None, "TIE") and margin is not None and math.isfinite(margin) and margin > 0:
        dog = home if winner == away else away
        for spr in spread_strikes(margin):
            p_fav = p_cover_favorite(margin, spr)
            if p_fav is None:
                continue
            # Favorite is always team/player. Over = favorite covers; under = underdog covers (same market).
            out.append(_bet(gid, "spread", winner, "over", spr, p_fav, label=f"{winner} -{_fmt_spread(spr)}"))
            if _team_abbrev_ok(dog):
                out.append(_bet(gid, "spread", winner, "under", spr, clamp_p(1.0 - p_fav), label=f"{dog} +{_fmt_spread(spr)}"))

    if total is not None and math.isfinite(total):
        center = int(round(float(total)))
        if center < 1:
            center = 1
        seen = set()
        for d in TOTAL_LADDER:
            t = center + d
            if t < 1 or t in seen:
                continue
            seen.add(t)
            p_over = p_total_at_least(float(total), t, total_sd)
            if p_over is None:
                continue
            out.append(_bet(gid, "total pts", "GAME", "over", t, p_over, label=f"Over {t}"))
            out.append(_bet(gid, "total pts", "GAME", "under", t, clamp_p(1.0 - p_over), label=f"Under {t}"))
    return out


def spread_strikes(margin, deltas=(-2, -1, 0, 1, 2)):
    """Whole-and-a-half strikes around the model margin (e.g. 4.5, 5.5, 6.5, 7.5, 8.5).
    Built only from our margin; never from a listed book number."""
    if margin is None or not math.isfinite(margin) or margin <= 0:
        return []
    center = math.floor(float(margin)) + 0.5
    out, seen = [], set()
    for d in deltas:
        s = center + d
        if s <= 0 or s in seen:
            continue
        seen.add(s)
        out.append(s)
    return out


def canon_thr(threshold):
    """Stable line_id token: 7 and 7.0 -> '7', 6.5 -> '6.5'."""
    t = float(threshold)
    if abs(t - round(t)) < 1e-9:
        return str(int(round(t)))
    return f"{t:.1f}"


def _fmt_spread(x):
    return canon_thr(x)


def _bet(gid, stat, team, side, threshold, model_p, label):
    tid = team if team != "GAME" else "GAME"
    line_id = f"{gid}|game|{stat}|{tid}|{side}|{canon_thr(threshold)}"
    if model_p is not None:
        model_p = round(float(model_p), 4)
    return {
        "line_id": line_id,
        "game_id": gid,
        "team": team,
        "player": team,
        "stat": stat,
        "side": side,
        "threshold": threshold,
        "model_p": model_p,
        "kind": "game",
        "label": label,
        "floor": None,
        "prediction": None,
        "ceiling": None,
        "td_prob": None,
        "lower_prob": False,
    }


def attach_game_bets(games, total_sd=TOTAL_SD_DEFAULT):
    """Mutates each game dict, setting game['bets']. Returns a flat list of all bets."""
    flat = []
    for g in games if isinstance(games, list) else games.values():
        bets = make_game_bets(g, total_sd=total_sd)
        g["bets"] = bets
        flat.extend(bets)
    return flat
