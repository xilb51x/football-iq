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
Walk-forward on every graded week (test weeks 10-15, 3,543 lines, each scored with only earlier weeks): Brier 0.1419 ->
0.1351, better in 5 of 6 weeks and on all 10 stats (backtest/CHANCE_V2_WALKFORWARD_20261221.md).

v2.1 anytime TD (James, Dec 21 2026: "The TD legs were ones that I lost on so this needs to be calculated too"): history
number = 0.2 x his recent TDs + 0.8 x (recent carries x his position's TDs per carry + recent targets x TDs per target),
rates from every earlier game of that position; expected TDs = half that + half the model's (from td_prob); P(k or more)
from a Poisson. The old td_prob gave QBs about 3% (5 of 31 QB legs scored, weeks 13-15). Kalshi TD legs weeks 13-15
(216): Brier 0.1537 -> 0.1483; every published TD line weeks 8-14 (77): 0.2299 -> 0.2275; history number calibrated on
every QB/RB/WR/TE game 2019-2026 (39,796) (backtest/TD_CHANCE_V21_20261221.md,
backtest/td_chance_walkforward.py).

The export attaches `chance_at` = [[x, P(stat >= x)], ...] to each player line (anytime TD: x = 1, 2, 3). The page reads
it in pAtLeast(); a line without it keeps the old curve (TD: td_prob).
"""
from __future__ import annotations
import csv, io, json, math, os, re, sys, unicodedata, urllib.request

CHANCE_VERSION = "2.2"   # 2.2: spread from R23 walk-forward misses on every week of 5 seasons; 2.1: anytime TD from carries, targets, TDs (Poisson)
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


TD_WEIGHT = 0.2        # weight on his own recent TDs (best of 0-0.5 on every 2019-2026 game); the rest on carries and targets x his position's TD rates
TD_POS = ("QB", "RB", "WR", "TE")
TD_BLEND = 0.5         # final expected TDs = half the model's (from td_prob) + half the history number above


def _f(row, c):
    try:
        return float(row.get(c) or 0)
    except (TypeError, ValueError):
        return 0.0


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


def td_rates(hist, season, week):
    """TDs per carry and per target for each position group, from every game before (season, week)."""
    a = {}
    for games in hist.values():
        for s, w, r in games:
            if (s, w) >= (season, week):
                continue
            t = a.setdefault(r.get("position_group") or r.get("position") or "", [0.0, 0.0, 0.0, 0.0])
            t[0] += _f(r, "rushing_tds"); t[1] += _f(r, "carries"); t[2] += _f(r, "receiving_tds"); t[3] += _f(r, "targets")
    return {p: (t[0] / t[1] if t[1] else 0.0, t[2] / t[3] if t[3] else 0.0) for p, t in a.items()}


def td_lambda(hist, player, season, week, rates):
    """Expected rushing + receiving TDs this game; None with no earlier games."""
    h = [(s, w, r) for s, w, r in (hist.get(norm(player)) or []) if (s, w) < (season, week)][-LOOKBACK:]
    if not h:
        return None
    car = tgt = td = den = 0.0
    for i, (s, w, r) in enumerate(reversed(h)):
        k = 0.5 ** (i / HALF_LIFE) * (1.0 if s == season else PREV_SEASON_W)
        car += k * _f(r, "carries"); tgt += k * _f(r, "targets"); td += k * (_f(r, "rushing_tds") + _f(r, "receiving_tds"))
        den += k
    pos = h[-1][2].get("position_group") or h[-1][2].get("position") or ""
    rc, rt = rates.get(pos, (0.0, 0.0))
    return max(1e-4, TD_WEIGHT * td / den + (1 - TD_WEIGHT) * (rc * car / den + rt * tgt / den))


def td_at_least(lam, k):
    c, t = 0.0, math.exp(-lam)
    for i in range(k):
        c += t
        t *= lam / (i + 1)
    return min(0.99, max(0.01, 1 - c))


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


def load_r23_residuals(git_dir=None, timeout=30):
    """2.2 (Dec 22 2026): the spread table built from R23's walk-forward predictions on every week of the last 5 seasons
    (football/r23_model.py --history, football-r23-refit.yml -> football-metrics branch r23_residuals.json). None if missing."""
    p = os.environ.get("R23_RESIDUALS", "r23_residuals.json")
    try:
        if os.path.exists(p):
            return json.load(open(p))
        gd = git_dir or os.environ.get("GITHUB_WORKSPACE")
        if not gd or not os.path.isdir(gd):
            return None
        import subprocess
        subprocess.run(["git", "-C", gd, "fetch", "-q", "--depth=1", "origin", "football-metrics:refs/remotes/origin/football-metrics"],
                       timeout=timeout, check=True, capture_output=True)
        o = subprocess.run(["git", "-C", gd, "show", "origin/football-metrics:r23_residuals.json"], timeout=timeout, check=True, capture_output=True)
        return json.loads(o.stdout)
    except Exception as e:  # pragma: no cover - fail-soft
        print("CHANCE v2: no r23_residuals.json:", str(e)[:160])
        return None


def r23_table(r23, season, week):
    """{stat: [(u, half, center)]} from load_r23_residuals(), or None when it is missing or not strictly before (season, week)."""
    if not r23 or not isinstance(r23.get("table"), dict):
        return None
    th = r23.get("through") or []
    if len(th) != 2 or tuple(th) >= (season, week):
        return None
    return {st: [tuple(x) for x in v] for st, v in r23["table"].items() if st in STATS}


def attach(lines, graded, hist, season, week, log=print, r23=None):
    """Add chance_at (+ chance_center) to each player line with a prediction. Returns how many lines got one.
    r23: load_r23_residuals() output; per stat its table is used when it has MIN_GRADED rows (2.2), else our graded lines."""
    if not hist:
        log("CHANCE v2: OFF (no player game history); the page keeps the old curve")
        return 0
    res = residuals(graded, hist)
    rt = r23_table(r23, season, week)
    src = {st: "graded" for st in STATS}
    if rt:
        for st in STATS:
            if len(rt.get(st) or []) >= MIN_GRADED:
                res[st] = rt[st]; src[st] = "r23"
    log(f"CHANCE v{CHANCE_VERSION}: spread source " + ("R23 every-week history through " + str((r23 or {}).get("through")) if rt else "our graded lines (no R23 history)"))
    rates = td_rates(hist, season, week)
    n = n_td = 0
    for l in lines:
        st = l.get("stat")
        if st == "anytime TD":
            lam = td_lambda(hist, l.get("player"), season, week, rates)
            tdp = l.get("td_prob")
            if lam is not None and isinstance(tdp, (int, float)) and 0 <= tdp < 1:   # half the model's expected TDs
                lam = TD_BLEND * -math.log(1 - min(float(tdp), 0.99)) + (1 - TD_BLEND) * lam
            if lam is not None:
                l["chance_at"] = [[k, round(td_at_least(lam, k), 4)] for k in (1, 2, 3)]
                l["chance_center"] = round(lam, 3)
                n_td += 1
            continue
        if st not in STATS or l.get("prediction") is None or len(res[st]) < MIN_GRADED:
            continue
        c = center(l["prediction"], recent(hist, l.get("player"), st, season, week))
        l["chance_at"] = ladder(res[st], c, st)
        l["chance_center"] = round(c, 2)
        n += 1
    log(f"CHANCE v{CHANCE_VERSION}: chance_at on {n} stat lines + {n_td} anytime TD lines of {len(lines)}; graded per stat " +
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
