"""Model-only game markets for the Football IQ dashboard (game winner, spread, and total points).

HARD RULE: numbers come only from our football projections (winner, margin, total) and our graded
history. Never read or copy a book or betting line into the slate. The trade bot may match
these legs to markets after the slip is sent.

p_win uses the same Normal(pred_margin, 13.5) as pred_lib.P_WIN_SD / export_slate.
Totals use a Normal(pred_total, SD_game). FIB-33 (Dec 10 2026): SD_game = graded flat SD (weeks before the exported
week, else TOTAL_SD_DEFAULT) x a per-game shape from football inputs (projected total, dome, wind 15+ mph, projected
margin), fit walk-forward in football-db/backtest/game_sd_backtest.py and stored in game_sd_coef.json. The margin /
winner per-game shape did NOT beat the flat 13.5 out of sample, so margins stay flat (reported, not shipped).
Strikes: every listed Kalshi strike value for the game (thresholds only, never prices; kalshi_game_strikes.py) plus a
wide model grid (totals: projected total +-10 whole numbers; spreads: X.5 for both teams within +-10 of the margin).
"""
from __future__ import annotations
import json, math, os

P_WIN_SD = 13.5
GRID_HALF_WIDTH = 10   # fallback grid: totals proj +-10, spreads margin +-10 (X.5 steps)
_COEF_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game_sd_coef.json")
try:
    with open(_COEF_PATH) as _f:
        SD_COEF = json.load(_f)
except Exception:   # pragma: no cover - missing coef file -> flat SD everywhere (flagged in the write-up)
    SD_COEF = None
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


def game_total_sd(level, total, margin=None, dome=False, wind_mph=None, coef=None):
    """Per-game total-points SD = level x exp(b1 ln(total/44) + b2 dome + b3 [wind>=15] + b4 |margin|/7) / shape_mean.
    Returns (sd, steps). steps carries every input and factor so the write-up can show the arithmetic."""
    coef = SD_COEF if coef is None else coef
    level = float(level or TOTAL_SD_DEFAULT)
    if not coef or total is None or not math.isfinite(float(total)):
        return round(level, 2), {"level": round(level, 2), "shipped": False, "reason": "no shape coefficients or no projected total"}
    b = coef["total"]["b"]
    sm = float(coef["total"]["shape_mean"])
    lt = math.log(max(float(total), 20.0) / 44.0)
    w15 = 1.0 if (not dome and wind_mph is not None and float(wind_mph) >= 15) else 0.0
    am = abs(float(margin or 0.0)) / 7.0
    parts = [("projected total", round(float(total), 1), round(b[1] * lt, 4)),
             ("dome / closed roof", bool(dome), round(b[2] * (1.0 if dome else 0.0), 4)),
             ("wind 15+ mph", None if wind_mph is None else int(round(float(wind_mph))), round(b[3] * w15, 4)),
             ("projected margin", round(abs(float(margin or 0.0)), 1), round(b[4] * am, 4))]
    expo = sum(x[2] for x in parts)
    factor = math.exp(expo) / sm
    sd = level * factor
    steps = {"level": round(level, 2), "shipped": True, "parts": [{"input": n, "value": v, "log_term": t} for n, v, t in parts],
             "coef": [round(x, 4) for x in b[1:]], "sum_log": round(expo, 4), "shape_mean": round(sm, 4),
             "factor": round(factor, 4), "sd": round(sd, 2), "wind_known": wind_mph is not None}
    return round(sd, 2), steps


def total_strikes(total, listed=None, half_width=GRID_HALF_WIDTH):
    """Whole-number thresholds N (event: total >= N, i.e. Over N-0.5). Grid round(total)+-half_width plus every listed
    Kalshi strike (floor_strike X.5 -> N = X+1). Listed strike values are thresholds only, never prices."""
    out = set()
    if total is not None and math.isfinite(float(total)):
        c = int(round(float(total)))
        out.update(t for t in range(c - half_width, c + half_width + 1) if t >= 1)
    for x in listed or []:
        try:
            n = int(math.floor(float(x)) + 1)
        except (TypeError, ValueError):
            continue
        if n >= 1:
            out.add(n)
    return sorted(out)


def spread_grid(margin, half_width=GRID_HALF_WIDTH):
    """(fav_strikes, dog_strikes): X.5 values s where 'favorite wins by more than s' (fav) or 'underdog wins by more
    than s' (dog) sit within +-half_width of our margin. Margin 0 gives both teams 0.5..half_width-0.5."""
    m = abs(float(margin or 0.0))
    fav = [k + 0.5 for k in range(0, int(math.floor(m + half_width)) + 1) if k + 0.5 <= m + half_width]
    dog = [k + 0.5 for k in range(0, int(math.floor(half_width - m)) + 1) if k + 0.5 <= half_width - m]
    return fav, dog


def _team_abbrev_ok(s):
    return isinstance(s, str) and 2 <= len(s) <= 4


def make_game_bets(game, total_sd=TOTAL_SD_DEFAULT, listed=None):
    """Build the public game-bet list for one slate game. Pure model numbers; listed strike VALUES only as thresholds.

    Each item is a slip-ready line: line_id, game_id, team, player, stat, side, threshold, model_p.
    player is the team abbrev (or "GAME" for totals). threshold is 1 for game winner, an X.5 strike for spread, and a
    whole-number N for totals (Over N-0.5). Spread legs name the team whose win-by is measured: side over = that team
    wins by more than the strike (Kalshi YES), side under = it does not (NO). Favorite rows match the pre-FIB-33 ids.
    game['total_sd'] (per-game, see game_total_sd) is used for totals when present; else the total_sd argument.
    listed = {"total": [X.5,...], "fav": [X.5,...], "dog": [X.5,...]} from kalshi_game_strikes (optional).
    """
    if not game or not game.get("game_id"):
        return []
    listed = listed or {}
    gid = game["game_id"]
    away, home = game.get("away"), game.get("home")
    winner, margin, total = game.get("winner"), game.get("margin"), game.get("total_pts")
    out = []
    msd = float(game.get("margin_sd") or P_WIN_SD)
    tsd = float(game.get("total_sd") or total_sd or TOTAL_SD_DEFAULT)

    pw = game.get("p_win")
    if pw is None:
        pw = p_game_winner(margin, msd)
    if winner not in (None, "TIE") and _team_abbrev_ok(winner) and pw is not None:
        dog = home if winner == away else away
        out.append(_bet(gid, "game winner", winner, "over", 1, pw, label=f"{winner} to win"))
        if _team_abbrev_ok(dog):
            out.append(_bet(gid, "game winner", dog, "over", 1, clamp_p(1.0 - pw), label=f"{dog} to win"))

    if winner not in (None, "TIE") and _team_abbrev_ok(winner) and margin is not None and math.isfinite(margin) and margin >= 0:
        dog = home if winner == away else away
        fav_s, dog_s = spread_grid(margin)
        fav_s = sorted(set(fav_s) | {float(x) for x in listed.get("fav") or [] if float(x) > 0})
        dog_s = sorted(set(dog_s) | {float(x) for x in listed.get("dog") or [] if float(x) > 0})
        for spr in fav_s:
            p_fav = p_cover_favorite(margin, spr, msd)
            if p_fav is None:
                continue
            # Favorite is team/player. Over = favorite wins by more than spr; under = underdog +spr (same market, NO).
            out.append(_bet(gid, "spread", winner, "over", spr, p_fav, label=f"{winner} -{_fmt_spread(spr)}"))
            if _team_abbrev_ok(dog):
                out.append(_bet(gid, "spread", winner, "under", spr, clamp_p(1.0 - p_fav), label=f"{dog} +{_fmt_spread(spr)}"))
        if _team_abbrev_ok(dog):
            for spr in dog_s:
                # Underdog wins by more than spr: favorite's margin < -spr.
                p_dog = clamp_p(phi((-spr - float(margin)) / msd)) if msd > 0 else None
                if p_dog is None:
                    continue
                out.append(_bet(gid, "spread", dog, "over", spr, p_dog, label=f"{dog} -{_fmt_spread(spr)}"))
                out.append(_bet(gid, "spread", dog, "under", spr, clamp_p(1.0 - p_dog), label=f"{winner} +{_fmt_spread(spr)}"))

    if total is not None and math.isfinite(total):
        for t in total_strikes(float(total), listed.get("total")):
            p_over = p_total_at_least(float(total), t, tsd)
            if p_over is None:
                continue
            k = _fmt_spread(t - 0.5)
            out.append(_bet(gid, "total pts", "GAME", "over", t, p_over, label=f"Over {k}"))
            out.append(_bet(gid, "total pts", "GAME", "under", t, clamp_p(1.0 - p_over), label=f"Under {k}"))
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


def attach_game_bets(games, total_sd=TOTAL_SD_DEFAULT, total_sd_n=0, ctx=None, listed=None):
    """Mutates each game dict: sets game['total_sd'] (per-game), game['margin_sd'] (flat), game['sd_math'] (steps),
    game['strikes_source'] and game['bets']. ctx[game_id] = {"dome": bool, "wind_mph": int|None}; listed[game_id] =
    {"total": [...], "fav": [...], "dog": [...]}. Returns a flat list of all bets."""
    flat = []
    ctx = ctx or {}
    listed = listed or {}
    for g in games if isinstance(games, list) else games.values():
        c = ctx.get(g.get("game_id")) or {}
        sd, steps = game_total_sd(total_sd, g.get("total_pts"), g.get("margin"), dome=bool(c.get("dome")), wind_mph=c.get("wind_mph"))
        steps["level_n"] = int(total_sd_n or 0)
        steps["wind_source"] = c.get("wind_source")
        g["total_sd"] = sd
        g["margin_sd"] = P_WIN_SD
        g["sd_math"] = steps
        ls = listed.get(g.get("game_id")) or {}
        g["strikes_source"] = "kalshi listed strikes + model grid" if any(ls.get(k) for k in ("total", "fav", "dog")) else "model grid (no listed strikes found)"
        bets = make_game_bets(g, total_sd=sd, listed=ls)
        g["bets"] = bets
        flat.extend(bets)
    return flat
