#!/usr/bin/env python3
"""Chance model v2 (v2.0, Dec 21 2026 ET): the Over/Under chance for every player line.

James (Dec 21 2026): "do better at picking the over under ... flawed football metric data analysis and producing
improper ... probability and prediction models". Graded weeks 8-15 showed the model's projection is no closer to the
real stat than the player's own season average (rush att MAE 4.24 vs 3.85), and the old chance curve (three pooled
anchors at floor / prediction / ceiling joined by straight lines) ran low on yardage.

v2, football numbers only (no prices, no betting lines):
  center = 0.5 x the model's prediction + 0.5 x the player's recent games (that stat; newest game counts most, half
           weight lost every 6 games; last 24 games; last season's games at half weight). No history: the prediction.
  spread = how far real results landed from that center on our own graded past lines of the same stat, divided by
           sqrt(center), weighted toward lines whose center was close to this one.
  P(stat >= x) = share of those graded misses that would put this player at x or more (each whole-number result
                 spread over +-0.5).
Walk-forward (test weeks 12-15, each scored with only earlier weeks): Brier 0.1417 -> 0.1344, better in every week
(backtest/CHANCE_V2_WALKFORWARD_20261221.md, backtest/chance_v2_walkforward.py).

The export attaches `chance_at` = [[x, P(stat >= x)], ...] to each player line (not anytime TD, which keeps its
Poisson td_prob). The page reads it in pAtLeast(); a line without it keeps the old curve.
"""
from __future__ import annotations
import csv, io, math, os, re, sys, unicodedata, urllib.request

CHANCE_VERSION = "2.0"
BLEND = 0.5            # weight on the model's prediction; the rest on the player's recent games
HALF_LIFE = 6.0        # games
PREV_SEASON_W = 0.5    # last season's games count half
LOOKBACK = 24          # games
KERNEL = 0.25          # how fast weight falls off as graded centers differ from this one (log scale)
MIN_GRADED = 30        # graded lines a stat needs before v2 is used for it
STATS = {"pass att": ("attempts",), "completions": ("completions",), "pass yds": ("passing_yards",),
         "pass TD": ("passing_tds",), "INT": ("passing_interceptions",), "rush att": ("carries",),
         "rush yds": ("rushing_yards",), "receptions": ("receptions",), "rec yds": ("receiving_yards",),
         "rush+rec yds": ("rushing_yards", "receiving_yards")}
YARD_STEP = {"pass yds": 5, "rush yds": 5, "rec yds": 5, "rush+rec yds": 5}
REL = "https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{y}.csv"


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b\.?", "", s)
    return re.sub(r"[^a-z]", "", s)


def _val(row, stat):
    t = 0.0
    for c in STATS[stat]:
        try:
            t += float(row.get(c) or 0)
        except (TypeError, ValueError):
            pass
    return t


def load_history(csv_texts):
    """nflverse weekly player stats (regular season) -> {norm name: [(season, week, row), ...]} oldest first."""
    by = {}
    for text in csv_texts:
        for r in csv.DictReader(io.StringIO(text)):
            if r.get("season_type", "REG") != "REG":
                continue
            try:
                key = (int(r["season"]), int(r["week"]))
            except (KeyError, TypeError, ValueError):
                continue
            by.setdefault(norm(r.get("player_display_name") or r.get("player_name")), []).append((key[0], key[1], r))
    for v in by.values():
        v.sort(key=lambda t: (t[0], t[1]))
    return by


def fetch_history(season, cache_dir=None, log=print):
    """This season's and last season's nflverse weekly stats. Returns {} when neither can be read (v2 then stays off)."""
    texts = []
    for y in (season - 1, season):
        path = os.path.join(cache_dir, f"stats_player_week_{y}.csv") if cache_dir else None
        try:
            if path and os.path.exists(path):
                texts.append(open(path, encoding="utf-8").read())
                continue
            with urllib.request.urlopen(REL.format(y=y), timeout=60) as r:
                t = r.read().decode("utf-8")
            texts.append(t)
            if path:
                os.makedirs(cache_dir, exist_ok=True)
                open(path, "w", encoding="utf-8").write(t)
        except Exception as e:  # pragma: no cover - network
            log(f"CHANCE v2: could not read nflverse weekly stats {y}: {e}")
    return load_history(texts) if texts else {}


def recent(hist, player, stat, season, week):
    """Weighted average of the player's games before (season, week); None with no games."""
    h = hist.get(norm(player)) or []
    prior = [(s, w, _val(r, stat)) for s, w, r in h if (s, w) < (season, week)][-LOOKBACK:]
    num = den = 0.0
    for i, (s, w, v) in enumerate(reversed(prior)):
        k = 0.5 ** (i / HALF_LIFE) * (1.0 if s == season else PREV_SEASON_W)
        num += k * v
        den += k
    return num / den if den else None


def center(pred, rec):
    return float(pred) if rec is None else BLEND * float(pred) + (1 - BLEND) * rec


def scale(c):
    return math.sqrt(max(c, 1.0))


def residuals(graded, hist):
    """graded: iterable of dicts with season, week, player, stat, prediction, actual -> {stat: [(u, half, center)]}."""
    res = {st: [] for st in STATS}
    for g in graded:
        st = g["stat"]
        if st not in res or g.get("prediction") is None or g.get("actual") is None:
            continue
        c = center(g["prediction"], recent(hist, g["player"], st, g["season"], g["week"]))
        s = scale(c)
        res[st].append(((float(g["actual"]) - c) / s, 0.5 / s, c))
    return res


def p_at_least(table, c, x):
    """P(stat >= x) for a line centered at c, from the graded table of its stat."""
    s = scale(c)
    cut = (x - 0.5 - c) / s
    num = den = 0.0
    lc = math.log(max(c, 0.0) + 1)
    for u, h, cc in table:
        w = math.exp(-abs(math.log(max(cc, 0.0) + 1) - lc) / KERNEL)
        lo, hi = u - h, u + h
        f = 1.0 if cut <= lo else 0.0 if cut >= hi else (hi - cut) / (hi - lo)
        num += w * f
        den += w
    p = (num + 0.5) / (den + 1) if den else 0.5
    return min(0.99, max(0.01, p))


def ladder(table, c, stat):
    """[[x, P(stat >= x)], ...] from the first step up to where the chance falls to 1%."""
    step = YARD_STEP.get(stat, 1)
    out, x = [], step
    top = max(c * 4 + 10 * step, 6 * step)
    while x <= top:
        p = p_at_least(table, c, x)
        out.append([x, round(p, 4)])
        if p <= 0.01:
            break
        x += step
    return out


def attach(lines, graded, hist, season, week, log=print):
    """Add chance_at (+ chance_center) to each player line with a prediction. Returns how many lines got one."""
    if not hist:
        log("CHANCE v2: OFF (no player game history); the page keeps the old curve")
        return 0
    res = residuals(graded, hist)
    n = 0
    for l in lines:
        st = l.get("stat")
        if st not in STATS or l.get("prediction") is None or len(res[st]) < MIN_GRADED:
            continue
        c = center(l["prediction"], recent(hist, l.get("player"), st, season, week))
        l["chance_at"] = ladder(res[st], c, st)
        l["chance_center"] = round(c, 2)
        n += 1
    log(f"CHANCE v2.{CHANCE_VERSION[2:]}: chance_at on {n}/{len(lines)} lines; graded per stat " +
        ", ".join(f"{k} {len(v)}" for k, v in res.items()))
    return n


def graded_from_db(con, season, week):
    """Graded live player lines before (season, week), one frozen version per game (same rule as calibration())."""
    try:
        return [dict(season=s, week=w, player=p, stat=st, prediction=pr, actual=a) for s, w, p, st, pr, a in con.execute(
            """with versions as (
                 select g.game_id, g.model_version, max(f.created_at_et) as created_at_et,
                        cast(g.model_version like '%_post_inactives' as integer) as pri
                 from prediction_grades g left join predictions_frozen f on f.pred_id = g.pred_id
                 where g.kind = 'line' and not coalesce(g.is_test, false) and g.player is not null
                   and g.floor_hit is not null and (g.season < ? or (g.season = ? and g.week < ?))
                 group by g.game_id, g.model_version
               ), keep as (
                 select game_id, model_version from versions
                 qualify row_number() over (partition by game_id order by pri desc, created_at_et desc nulls last) = 1
               )
               select g.season, g.week, g.player, g.stat, g.prediction, g.actual
               from prediction_grades g join keep k on k.game_id = g.game_id and k.model_version = g.model_version
               where g.kind = 'line' and not coalesce(g.is_test, false) and g.player is not null
                 and g.floor_hit is not null and g.actual is not null and g.prediction is not null
                 and (g.season < ? or (g.season = ? and g.week < ?))""",
            [season, season, week, season, season, week]).fetchall()]
    except Exception as e:
        print(f"WARN chance v2 graded lines: {e}", file=sys.stderr)
        return []
