"""Football IQ metric layer (Round 21, Nov 30 2026; James t233u "wire all metrics thats the whole point").

Every metric in docs/METRIC-AUDIT.md that was "not wired" or "partial" gets a real input path here, a weight fitted
walk-forward out of sample (backtest/r21/r21_bt.py, GitHub Actions only), and a visible line in each why-record.

  * Inputs are FOOTBALL DATA ONLY: nflverse play-by-play, schedules (games.csv: referee, coaches, stadium, starting QB ids),
    snap counts, players, and NGS passing when nflverse has it. No betting, line, odds or Kalshi column is ever read
    (BAN regex asserted on every frame).
  * Pre-kickoff only: every feature for a game uses games strictly before it (groupby + shift), except inputs that are
    known before kickoff (schedule, referee assignment, starting QB, inactive OL from the game's snap list, weather).
  * Prediction adjustment: mult = 1 + clip(sum_j s_j * b_j * (x_j - mu_j) / sd_j, -cap, +cap); b fitted by ridge on the
    ratio residual actual/prediction - 1, refit every week on earlier weeks only; s_j = 1, or SHRINK (0.25) when the
    feature's own out-of-sample ablation on earlier weeks says it hurt. Nothing is dropped.
  * Floors/ceilings: per-player band = prediction x (n * own quantile ratio + n0 * position ratio) / (n + n0), with the
    quantile refit weekly so prior weeks hit the target (floor: actual >= floor 90%).

Live use (thresholds.py) only reads metric_state.json built by the weekly Actions refit; this module never fetches data
in the publish path. Fail-soft: callers wrap everything in try/except.
"""
from __future__ import annotations

import json
import os
import re
import subprocess

import numpy as np

BAN = re.compile(r"spread|total_line|odds|moneyline|vegas|_line$|over_under|implied|kalshi|book", re.I)

# ---- registry: the 22 audit items (8 partial + 14 not wired) -> features -------------------------------------------
# status: "pbp" = computed from nflverse play-by-play / schedules / snaps (free); "proxy" = a PBP-derived stand-in for a
# source we do not have (stated in the write-up); "partial-data" = real source where it exists, neutral (league value) else.
METRICS = [
    # partial in the audit
    dict(id="depth_chart_ol_out", audit="Depth charts", label="OL starters out (depth chart)", feats=["ol_out"], status="pbp",
         source="nflverse snap counts: the team's top-5 OL by snaps over its last 4 games who are not on this game's snap list (inactive proxy; live = 0 until inactives)"),
    dict(id="line_health", audit="Line health", label="Line health (pressure allowed)", feats=["line_health"], status="pbp",
         source="nflverse pbp: (sacks + QB hits) per dropback allowed by this offense, last 10 games, shrunk to league"),
    dict(id="career_weather_split", audit="Career weather splits", label="QB career wind split", feats=["wind_split"], status="pbp",
         source="nflverse pbp + schedule wind: starting QB's EPA/dropback in 15+ mph outdoor games minus calm, shrunk (n/(n+150)); applies only when the game is windy"),
    dict(id="explosive", audit="Explosive-play rates", label="Explosive-play matchup", feats=["explosive"], status="pbp",
         source="nflverse pbp: offense 20+ yard play rate plus opponent 20+ yard rate allowed, each vs league"),
    dict(id="game_state_split", audit="Game-state role splits (5.5)", label="Lead/trail role split", feats=["state_split"], status="pbp",
         source="nflverse pbp: player's share when trailing by 8+ minus share when leading by 8+, times our expected margin from prior point differential (no lines)"),
    dict(id="unit_matchup", audit="People / place / matchup write-ups", label="Unit matchup (EPA)", feats=["matchup"], status="pbp",
         source="nflverse pbp: offense EPA/play vs league plus opponent defense EPA/play allowed vs league"),
    dict(id="redzone_share", audit="Anytime-TD model", label="Red-zone opportunity share", feats=["rz_share"], status="pbp",
         source="nflverse pbp: player's share of team targets+carries inside the 20 minus his overall share (anytime-TD model input)"),
    dict(id="player_bands", audit="Per-player distribution floors", label="Per-player floor/ceiling band", feats=[], status="pbp",
         source="player's own last <=16 active games, quantile ratio shrunk to the position ratio; quantile refit weekly to the 90% floor target"),
    # not wired in the audit
    dict(id="referee_crew", audit="Officials / referee crews", label="Referee crew tendencies", feats=["ref_pen", "ref_plays"], status="pbp",
         source="nflverse games.csv referee + pbp: crew's accepted penalties and total offensive plays per game, prior games, shrunk (k=8)"),
    dict(id="seconds_per_play", audit="Seconds per play", label="Seconds per play (pace)", feats=["pace"], status="pbp",
         source="nflverse pbp: game-clock seconds between snaps on the same drive in neutral states (|score diff| <= 8, Q1-3), both teams, vs league"),
    dict(id="ol_continuity", audit="OL continuity", label="OL continuity", feats=["ol_cont"], status="pbp",
         source="nflverse snap counts: overlap of the last two games' top-5 OL by snaps"),
    dict(id="st_penalties", audit="ST penalties", label="Special-teams penalty yards", feats=["st_pen"], status="pbp",
         source="nflverse pbp: penalty yards charged to this team on special-teams plays per game, shrunk"),
    dict(id="proe", audit="PROE", label="Pass rate over expected (PROE)", feats=["proe"], status="pbp",
         source="nflverse pbp pass_oe (nflfastR expected pass model; football state only)"),
    dict(id="opp_defense", audit="Opponent pass/run defense quality", label="Opponent pass/run defense", feats=["opp_pass", "opp_run"], status="pbp",
         source="nflverse pbp: opponent net yards per dropback allowed and yards per carry allowed, last 10 games, shrunk k=4 (re-built shrunk after R17/R19-03)"),
    dict(id="opp_points_allowed", audit="Opponent points allowed", label="Opponent points allowed", feats=["opp_pts"], status="pbp",
         source="nflverse games.csv scores: opponent points allowed per game, last 10, shrunk"),
    dict(id="play_caller_tenure", audit="Play-caller identity / DC tenure (F2)", label="Play-caller and coordinator tenure", feats=["hc_ten", "opp_hc_ten"], status="proxy",
         source="nflverse games.csv coach names 1999+: head-coach seasons with the team (play-caller proxy) for both teams. Coordinator (OC/DC) names are not in free structured data; stage 2 adds PFR team pages"),
    dict(id="personnel", audit="Personnel grouping matchups (5.3)", label="Personnel usage (same-position players on field)", feats=["personnel"], status="proxy",
         source="nflverse snap counts: summed offense snap % of the player's position group (WR / TE / RB) = average count on the field, last 4 games, vs league (participation/FTN 2026 404)"),
    dict(id="ngs_pressure_coverage", audit="NGS / FTN / PFF pressure, blitz, coverage", label="Pressure, coverage and time to throw", feats=["opp_pressure", "opp_cov", "qb_ttt"], status="partial-data",
         source="pbp proxies: opponent (sacks + QB hits)/dropback and completion % over expected allowed; NGS avg time to throw when nflverse has the season (neutral when 404)"),
    dict(id="h2h", audit="Head-to-head, same personnel", label="Head-to-head vs this opponent", feats=["h2h"], status="pbp",
         source="nflverse pbp: player's prior games vs this opponent, actual / his prior trailing mean, shrunk n/(n+4)"),
    dict(id="situational", audit="Situational 8.6", label="Situational spots", feats=["letdown", "lookahead", "revenge", "hotseat"], status="pbp",
         source="nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games)"),
    dict(id="stadium_kicker", audit="Stadium kicker adjustment", label="Stadium kicking factor", feats=["kick_stadium"], status="pbp",
         source="nflverse pbp: FG makes minus distance-expected makes at this stadium (prior seasons' league rate by 5-yd bin), shrunk k=40 kicks"),
    dict(id="qb_chemistry", audit="QB chemistry / years-together", label="QB-receiver chemistry", feats=["chem"], status="pbp",
         source="nflverse pbp + games.csv starting QB id: receiver's completion over expected on prior targets from this game's starting QB, shrunk k=30"),
    dict(id="blitz_38", audit="3.8 blitz rate", label="Blitz rate (3.8)", feats=["opp_blitz"], status="proxy",
         source="nflverse pbp: share of the opponent's sacks/QB hits credited to defensive backs (blitz proxy; FTN blitz data 2026 404)"),
    dict(id="rush_epa_39", audit="3.9 rush-EPA matchup notch", label="Rush-EPA matchup (3.9)", feats=["rush_epa"], status="pbp",
         source="nflverse pbp: offense rush EPA/carry vs league plus opponent rush EPA allowed vs league"),
    dict(id="weather_precip", audit="Weather 8.1 precipitation effect size", label="Precipitation", feats=["precip"], status="pbp",
         source="backtest: nflverse pbp game weather text (rain/snow/showers) outdoors; live: the hourly forecast line (weather.gov / Open-Meteo)"),
]
FEATS = [f for m in METRICS for f in m["feats"]]
FEAT_METRIC = {f: m["id"] for m in METRICS for f in m["feats"]}
METRIC_BY_ID = {m["id"]: m for m in METRICS}
# features that depend on live game-day context (recomputed live, not taken from the state snapshot)
LIVE_CTX = {"wind_split", "precip", "ol_out"}

STATS = ["pass att", "completions", "pass yds", "pass TDs", "INTs", "rush att", "rush yds", "receptions", "rec yds",
         "rush+rec yds", "team points"]
COL = {"pass att": "pass_att", "completions": "completions", "pass yds": "pass_yds", "pass TDs": "pass_td", "INTs": "ints",
       "rush att": "rush_att", "rush yds": "rush_yds", "receptions": "receptions", "rec yds": "rec_yds",
       "rush+rec yds": "rush_rec_yds", "team points": "pts"}
YD = {"pass yds", "rush yds", "rec yds", "rush+rec yds"}
COUNT_POIS = {"pass TDs", "INTs"}
FLOOR_TARGET = 0.90
CEIL_TARGET = {"pass yds": .88, "rush att": .90, "rush yds": .88}  # live publish_triplet tau_by_cat (default .85)
CAP = 0.25           # rule 11.4: total metric move capped at +-25%
SHRINK = 0.25        # weight multiplier for a feature whose out-of-sample ablation on earlier weeks hurt
N0 = 8.0             # pseudo-games for the position prior in the per-player band


def ceil_target(stat):
    return CEIL_TARGET.get(stat, 0.85)


def rnd(x, stat):
    x = np.asarray(x, float)
    return 5 * np.round(x / 5) if stat in YD else np.round(x)


def floor_fix(f, p, stat):
    """Published-floor rounding (same as thresholds.py): yards to 5s, counts whole (min 1 when the prediction is 1+), never above the prediction."""
    f = rnd(np.maximum(f, 0), stat)
    if stat not in YD and stat not in COUNT_POIS:
        f = np.where(np.asarray(p) >= 1, np.maximum(f, 1), f)
    return np.minimum(f, rnd(p, stat))


def ceil_fix(c, p, stat):
    c = rnd(c, stat)
    pr = rnd(p, stat)
    if stat not in YD:
        c = np.maximum(c, pr + 1)
    return np.maximum(c, pr)


def combine(x, beta, mu, sd, shrink, feats=None):
    """x: dict or array of raw features; returns (mult, {feature: fraction})."""
    feats = feats or FEATS
    contrib = {}
    tot = 0.0
    for j, f in enumerate(feats):
        xv = x.get(f) if isinstance(x, dict) else x[j]
        if xv is None or (isinstance(xv, float) and np.isnan(xv)):
            xv = mu[j]
        c = float(shrink[j]) * float(beta[j]) * (float(xv) - float(mu[j])) / max(float(sd[j]), 1e-9)
        contrib[f] = c
        tot += c
    return 1.0 + float(np.clip(tot, -CAP, CAP)), contrib


def own_ratio(vals, q):
    """quantile_q(own prior values) / mean(own prior values); None when fewer than 3 values."""
    v = np.asarray([x for x in (vals or []) if x is not None and not np.isnan(x)], float)[-16:]
    if len(v) < 3 or v.mean() <= 0:
        return None, len(v)
    return float(np.quantile(v, q) / v.mean()), len(v)


def band_ratio(vals, q, pos_ratio, n0=N0):
    own, n = own_ratio(vals, q)
    if own is None:
        return float(pos_ratio), n
    return float((n * own + n0 * pos_ratio) / (n + n0)), n


# ---- live ------------------------------------------------------------------------------------------------------------
def _norm_name(s):
    s = re.sub(r"\s+(Jr\.?|Sr\.?|II|III|IV|V)$", "", str(s or "").strip())
    s = re.sub(r"[^A-Za-z. ]", "", s)
    if "." in s and " " not in s:
        ini, last = s.split(".", 1)
        return ini[:1].lower(), last.lower()
    bits = s.split()
    return (bits[0][:1].lower(), bits[-1].lower()) if bits else ("", "")


def load_state(paths=None, git_ref="origin/football-metrics", git_dir=None, timeout=30):
    """metric_state.json from an explicit path, the working dir, or the football-metrics data branch (fail-soft: None)."""
    for p in paths or [os.environ.get("METRIC_STATE", ""), "metric_state.json", "config/metric_state.json", "rules/metric_state.json"]:
        if p and os.path.exists(p):
            try:
                return json.load(open(p))
            except Exception as e:  # noqa: BLE001
                print("metric_layer: state read failed", p, e)
    gd = git_dir or os.environ.get("GITHUB_WORKSPACE")
    if not gd or not os.path.isdir(gd):
        return None
    try:
        subprocess.run(["git", "-C", gd, "fetch", "-q", "--depth=1", "origin", "football-metrics:refs/remotes/origin/football-metrics"],
                       timeout=timeout, check=True, capture_output=True)
        out = subprocess.run(["git", "-C", gd, "show", f"{git_ref}:metric_state.json"], timeout=timeout, check=True, capture_output=True)
        return json.loads(out.stdout)
    except Exception as e:  # noqa: BLE001
        print("metric_layer: no metric_state on football-metrics branch:", str(e)[:200])
        return None


WX_PRECIP = re.compile(r"\b(?:rain|snow|showers?|drizzle|sleet|thunderstorms?|flurries)\b", re.I)


class Live:
    """Applies the fitted weights and per-player bands from metric_state.json to a live published number."""

    def __init__(self, state, season=None, week=None):
        self.state = state or {}
        self.ok = bool(state) and state.get("version") == 1
        self.why = []
        self.reason = None if self.ok else "metric_state.json not found (weekly refit has not run)"
        if self.ok and season is not None and week is not None:
            if int(state.get("season", -1)) != int(season) or int(state.get("week", -1)) != int(week):
                self.ok = False
                self.reason = f"metric_state is for {state.get('season')} week {state.get('week')}, this build is {season} week {week}"
        self._idx = {}
        if self.ok:
            for key, r in (state.get("rows") or {}).items():
                self._idx.setdefault((r["team"], _norm_name(r["name"])), r)

    def row(self, team, name):
        r = self._idx.get((team, _norm_name(name)))
        if r is None and name:
            ini, last = _norm_name(name)
            c = [v for (t, (i, l)), v in self._idx.items() if t == team and l == last]
            r = c[0] if len(c) == 1 else None
        return r

    def apply(self, team, name, stat, value, ctx=None, game=None):
        """value = live published prediction (before the floor rule). Returns dict(pred, floor, ceiling, metrics) or None."""
        if not self.ok or stat not in STATS:
            return None
        r = self.row(team, name)
        if r is None or stat not in (r.get("x_by_stat") or {}):
            return None
        W = (self.state.get("weights") or {}).get(stat)
        if not W:
            return None
        ctx = ctx or {}
        x = dict(r["x_by_stat"][stat])
        windy = 1.0 if ctx.get("windy") else 0.0
        x["wind_split"] = windy * float(r.get("wind_split_raw") or 0.0)
        x["precip"] = 1.0 if (ctx.get("precip") and not ctx.get("indoor")) else 0.0
        x["ol_out"] = float(ctx.get("ol_out") or 0.0)
        mult, contrib = combine(x, W["beta"], W["mu"], W["sd"], W["shrink"])
        pred = float(value) * mult
        b = (r.get("band") or {}).get(stat) or {}
        lo, hi = b.get("lo"), b.get("hi")
        if lo is None or hi is None:
            return None
        fl = int(floor_fix(pred * lo, pred, stat))
        ce = int(ceil_fix(pred * hi, pred, stat))
        pr = int(rnd(pred, stat))
        mets = []
        for j, f in enumerate(FEATS):
            m = METRIC_BY_ID[FEAT_METRIC[f]]
            mets.append(dict(metric=m["label"], metric_id=m["id"], feature=f, input=None if x.get(f) is None else round(float(x[f]), 4),
                             weight=round(float(W["beta"][j]), 5), shrink=float(W["shrink"][j]),
                             delta=round(float(value) * contrib[f], 2), oos=(W.get("oos") or {}).get(f), status=m["status"]))
        out = dict(game=game, team=team, name=name, stat=stat, pred_in=float(value), mult=round(mult, 4), pred=pr, floor=fl, ceiling=ce,
                   band=dict(lo=lo, hi=hi, n=b.get("n"), q=b.get("q"), qh=b.get("qh"), pos_lo=b.get("pos_lo"), pos_hi=b.get("pos_hi")),
                   metrics=mets, asof=self.state.get("built"), weights_through=self.state.get("fit_through"))
        self.why.append(out)
        return out

    def dump(self, path):
        json.dump(dict(rule="Football metrics only. No betting, line, odds or Kalshi data.", ok=self.ok, reason=self.reason,
                       built=self.state.get("built"), fit_through=self.state.get("fit_through"), lines=self.why,
                       registry=[{k: m[k] for k in ("id", "audit", "label", "feats", "status", "source")} for m in METRICS]),
                  open(path, "w"), indent=1)
