"""Football IQ metric layer (Round 21, Nov 30 2026; James t233u "wire all metrics thats the whole point").

v1.2 (Dec 18 2026): each record also saves mult_raw, the exact multiplier behind its floor / ceiling (the publish uses it).
v1.1 (Dec 18 2026, P2 item 7): feed status per metric (load_feed_status, registry): a metric whose current-season feed
is missing or stale is labeled so on every line and in the registry; control-only features name the rule that carries them.
Display only: no weight, input or number changes.

Every metric in docs/METRIC-AUDIT.md that was "not wired" or "partial" gets a real input path here, a weight fitted
walk-forward out of sample (backtest/r21/r21_bt.py, GitHub Actions only), and a visible line in each why-record.

  * Inputs are FOOTBALL DATA ONLY: nflverse play-by-play, schedules (games.csv: referee, coaches, stadium, starting QB ids),
    snap counts, players, NGS passing, FTN charting, PFR advstats, and depth charts when nflverse has them.
    No betting, line, odds or Kalshi column is ever read
    (BAN regex asserted on every frame).
  * Pre-kickoff only: every feature for a game uses games strictly before it (groupby + shift), except inputs that are
    known before kickoff (schedule, referee assignment, starting QB, inactive OL from the game's snap list, weather).
  * Prediction adjustment: mult = 1 + clip(sum_j s_j * b_j * (x_j - mu_j) / sd_j, -cap, +cap); b fitted by ridge on the
    ratio residual actual/prediction - 1, refit every week on earlier weeks only; s_j = 1, or SHRINK (0.25) when the
    feature's own out-of-sample ablation on earlier weeks says it hurt. Nothing is dropped.
  * Floors/ceilings (James t236u, Nov 30 2026, "No hit rates"): the metric layer only moves the PREDICTION. Floors and
    ceilings are the model's own fixed 10th / 90th percentiles around that prediction (football/model_range.py); nothing is
    fit to a hit-rate target. The per-player band (own last <=16 games shrunk to the position prior) is kept at the same
    FIXED quantiles for the backtest comparison only.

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
         source="nflverse depth_charts named LT/LG/C/RG/RT starters (latest snapshot strictly before kickoff) who are Out or Doubtful on the official injury report; falls back to the last-4-games snap top-5 when the depth-chart feed is missing. The upcoming week uses the current injury report (Out/Doubtful) and suspensions until that week's report is in the nflverse file"),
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
         source="player's own last <=16 active games, fixed 10th/90th quantile ratio shrunk to the position ratio (backtest comparison only; live floors/ceilings = the model range, football/model_range.py)"),
    dict(id="referee_crew", audit="Officials / referee crews", label="Referee crew tendencies", feats=["ref_pen", "ref_plays"], status="pbp",
         source="nflverse games.csv / officials.csv referee when populated, else Football Zebras weekly assignments (or ESPN game-summary officials); PBP accepted penalties and offensive plays per game, prior games only, shrunk (k=8). Fail-closed to 0 when the crew is unknown."),
    dict(id="seconds_per_play", audit="Seconds per play", label="Seconds per play (pace)", feats=["pace"], status="pbp",
         source="nflverse pbp: game-clock seconds between snaps on the same drive in neutral states (|score diff| <= 8, Q1-3), both teams, vs league"),
    dict(id="ol_continuity", audit="OL continuity", label="OL continuity", feats=["ol_cont"], status="pbp",
         source="nflverse depth_charts: overlap of the named LT/LG/C/RG/RT starters from the two previous games' pre-kickoff snapshots; falls back to snap-count top-5 overlap when the depth-chart feed is missing"),
    dict(id="st_penalties", audit="ST penalties", label="Special-teams penalty yards", feats=["st_pen"], status="pbp",
         source="nflverse pbp: penalty yards charged to this team on special-teams plays per game, shrunk"),
    dict(id="proe", audit="PROE", label="Pass rate over expected (PROE)", feats=["proe"], status="pbp",
         source="nflverse pbp pass_oe (nflfastR expected pass model; football state only)"),
    dict(id="opp_defense", audit="Opponent pass/run defense quality", label="Opponent pass/run defense", feats=["opp_pass", "opp_run"], status="pbp",
         source="nflverse pbp: opponent net yards per dropback allowed and yards per carry allowed, last 10 games, shrunk k=4 (re-built shrunk after R17/R19-03)"),
    dict(id="opp_points_allowed", audit="Opponent points allowed", label="Opponent points allowed", feats=["opp_pts"], status="pbp",
         source="nflverse games.csv scores: opponent points allowed per game, last 10, shrunk"),
    dict(id="play_caller_tenure", audit="Play-caller identity / DC tenure (F2)", label="Play-caller and coordinator tenure", feats=["hc_ten", "opp_hc_ten"], status="pbp",
         source="football/data/coaches_2026.csv (Wikipedia current OC/DC/HC lists + reported play-caller roles): hc_ten is this team's offensive play-caller tenure, opp_hc_ten is the opponent's defensive play-caller tenure (log1p seasons including the current year). Falls back to games.csv head-coach tenure when a team/season is not in the table"),
    dict(id="personnel", audit="Personnel grouping matchups (5.3)", label="Personnel usage (same-position players on field)", feats=["personnel", "ftn_box", "ftn_back", "shotgun", "no_huddle"], status="partial-data",
         source="snap-count position-group share (WR/TE/RB) plus FTN n_defense_box / n_offense_backfield, PBP shotgun/no_huddle, and the depth-chart offense package (e.g. 3WR 1TE) when those 2026 feeds are present; 2026 pbp_participation is still 404 so true coverage shells are not used"),
    dict(id="ngs_pressure_coverage", audit="NGS / FTN / PFF pressure, blitz, coverage", label="Pressure, coverage and time to throw", feats=["opp_pressure", "opp_cov", "qb_ttt", "qb_agg", "qb_cpoe", "qb_acay"], status="partial-data",
         source="PFR advstats times_pressured_pct and coverage-allowed comp % / yards per target when present, else PBP (sacks+QB hits)/dropback and CPOE allowed; NGS avg time to throw, aggressiveness, completion % above expectation, and avg completed air yards (walk-forward, neutral 0 when the season or QB is missing)"),
    dict(id="h2h", audit="Head-to-head, same personnel", label="Head-to-head vs this opponent", feats=["h2h"], status="pbp",
         source="nflverse pbp residual (actual / pre-game trailing mean) vs this opponent, weighted higher when the same starting QB (games.csv *_qb_id), the same coach (games.csv *_coach), and the same top-5 OL (snap-count overlap >= 4/5) match; shrunk n_eff/(n_eff+4). Earlier games only"),
    dict(id="situational", audit="Situational 8.6", label="Situational spots", feats=["letdown", "lookahead", "revenge", "hotseat"], status="pbp",
         source="nflverse games.csv: let-down (won last game by 17+), look-ahead (next game is a division game), revenge (lost the last meeting by 14+), hot seat (HC 2+ seasons, win% < .30 after 5+ games)"),
    dict(id="stadium_kicker", audit="Stadium kicker adjustment", label="Stadium kicking factor", feats=["kick_stadium"], status="pbp",
         source="nflverse pbp: FG makes minus distance-expected makes at this stadium (prior seasons' league rate by 5-yd bin), shrunk k=40 kicks"),
    dict(id="qb_chemistry", audit="QB chemistry / years-together", label="QB-receiver chemistry", feats=["chem"], status="pbp",
         source="nflverse pbp + games.csv starting QB id: receiver's completion over expected on prior targets from this game's starting QB, shrunk k=30"),
    dict(id="ftn_charting", audit="FTN charting (play action / RPO / screen / INT-worthy)", label="FTN play-action, RPO, screen and INT-worthy rates", feats=["ftn_pa", "ftn_rpo", "ftn_screen", "ftn_intw"], status="partial-data",
         source="nflverse ftn_charting: team rates of is_play_action, is_rpo, is_screen_pass, is_interception_worthy on earlier games only. Fail-soft when FTN lags the latest Sunday games (feature stays at the walk-forward prior; other features are untouched)"),
    dict(id="blitz_38", audit="3.8 blitz rate", label="Blitz rate (3.8)", feats=["opp_blitz"], status="partial-data",
         source="FTN n_blitzers (clipped 0..11) blitz rate when the charting file has the game, else PFR times_blitzed per implied dropback, else the PBP share of sacks/QB hits credited to defensive backs (fallback only)"),
    dict(id="rush_epa_39", audit="3.9 rush-EPA matchup notch", label="Rush-EPA matchup (3.9)", feats=["rush_epa"], status="pbp",
         source="nflverse pbp: offense rush EPA/carry vs league plus opponent rush EPA allowed vs league"),
    dict(id="weather_precip", audit="Weather 8.1 precipitation effect size", label="Precipitation", feats=["precip"], status="pbp",
         source="backtest: nflverse pbp game weather text (rain/snow/showers) outdoors; live: the hourly forecast line (weather.gov / Open-Meteo)"),
    # ---- Stage 3 free sources (football/free_sources.py). Walk-forward, shrunk, 0 when a feed is missing; fitted by the same ridge.
    dict(id="ngs_rush_rec", audit="Free source: NGS rushing and receiving", label="NGS rushing and receiving tracking",
         feats=["ngs_ryoe", "ngs_box8", "ngs_ttlos", "ngs_sep", "ngs_cush", "ngs_yacoe", "ngs_aysh"], status="partial-data",
         source="nflverse nextgen_stats ngs_rushing / ngs_receiving (regular season, weeks before the target week only): rush yards over expected per attempt, share of attempts against 8+ defenders, time to line of scrimmage; separation, cushion, YAC above expectation, share of intended air yards. Volume-weighted, shrunk to the earlier-weeks league mean; 0 when the player has no earlier NGS row"),
    dict(id="espn_trench_win_rates", audit="Free source: ESPN trench win rates", label="ESPN trench win rates (free OL / DL line-grade stand-in)",
         feats=["ol_pbwr", "ol_rbwr", "opp_dl_prwr", "opp_dl_rswr"], status="partial-data",
         source="ESPN weekly team win rates (pass-block, run-block, pass-rush, run-stop), a free stand-in for PFF line grades. Own offensive line and the opposing front as deviations from the league in the latest snapshot from a strictly earlier week. Wayback archives of the same article supply the earlier 2026 weeks; the feature stays 0 until the coverage gate has 160 completed rows"),
    dict(id="sdv_defense_situational", audit="Free source: SportsDataVerse defense and situational feeds", label="Havoc, NGS pass rush, base front and situational splits",
         feats=["opp_havoc", "opp_blitz_ngs", "opp_qbsep", "opp_front34", "sit_third", "sit_rz", "pu_3d_oe", "pu_rz_td"], status="partial-data",
         source="SportsDataVerse release assets (direct URLs): ESPN advanced defensive havoc rate, NGS gamecenter pass-rusher blitz count and separation to QB, ESPN depth-chart base front (3-4 vs 4-3, latest snapshot strictly before kickoff), ESPN situational third-down / red-zone success rate, ESPN player usage third-down conversion over expected and red-zone TD rate. Earlier games only, shrunk"),
    dict(id="participation_priors", audit="Free source: prior-season participation priors",
         label="Personnel and coverage (Sharp Football 2026, 2025 priors as fallback)",
         feats=["pers11", "pers12", "pers21", "opp_man", "opp_cov3", "opp_cov4", "opp_rush5",
                "pers13", "pers22", "pers_2te", "pers_2rb", "pers_3wr", "opp_zone", "opp_mid_closed", "opp_mid_open"],
         status="partial-data",
         source="For 2025 and earlier seasons, nflverse pbp_participation from the PREVIOUS season only: team 11 / 12 / 21 personnel and opposing Cover 3 / Cover 4 / man / 5+ rusher rates, shrunk to the league and blended with live proxies (snap-count WR / TE / RB on field). For the active 2026 season, Sharp Football team tables (11 / 12 / 13 / 21 / 22, 2+ TE, 2+ RB, 3+ WR, man, zone, middle closed, middle open), including Wayback copies stamped from the page's updated date, apply on weeks strictly after a snapshot and are blended ahead of that prior. If Sharp is unreachable or the markup changes, the 2025 prior remains. Cover 3 and Cover 4 stay on the prior: middle closed / middle open are a 1-high / 2-high proxy and the backtest has not shown it helps. 5+ rushers use ftn_charting n_pass_rushers for that season, walk-forward and shrunk, blended with the prior. True 2026 play-by-play participation is not published until after the season"),
    dict(id="sleeper_context", audit="Free source: Sleeper injury body part and volume projection", label="Sleeper injury body part and volume projection (context)",
         feats=[], status="partial-data",
         source="Sleeper public API: injury status and body part, plus a football-volume projection (attempts, targets, yards, TDs). Context only: shown with the player, never fitted or applied, so it cannot move a number. Market-ID fields in the payload are dropped by a whitelist"),
]
FEATS = [f for m in METRICS for f in m["feats"]]
FEAT_METRIC = {f: m["id"] for m in METRICS for f in m["feats"]}
METRIC_BY_ID = {m["id"]: m for m in METRICS}
# CTO review of PR #56 (blocker 3, double counting): features the live volume / game model ALREADY uses are fit as CONTROLS only.
# They stay in the ridge fit, so the applied weights are partial effects net of them. They are shown in every write-up with their
# fitted weight, but they never move a live number (their delta is 0 and the write-up says which volume rule covers them).
OVERLAP = {
    "pace": "volume.py opponent pace (plays allowed, pass rate faced, R17)",
    "proe": "volume.py neutral-state pass rate (F14.17 / F14.26) and opponent pass rate faced",
    "state_split": "volume.py game script from our projected margin (LEAD/TRAIL)",
    "wind_split": "8.1 weather rule (wind) and the career wind-split exception",
    "precip": "8.1 weather rule (heavy precipitation trigger)",
    "opp_pressure": "3.3 pressure trigger / 3.5 / 3.7",
    "line_health": "3.3 pressure trigger conditions (OL hit/sack rate)",
    "ol_out": "IQ factor F1 (OL starter out) and the inactives cascade",
}
TEAM_OVERLAP = {
    "opp_pts": "team-points model: 25% Elo total blend (opponent-informed)",
    "matchup": "team-points model: points-per-drive base and the Elo blend",
    "explosive": "team-points model: points-per-drive base",
}


def overlap_reason(stat, feat):
    if feat in OVERLAP:
        return OVERLAP[feat]
    if stat == "team points" and feat in TEAM_OVERLAP:
        return TEAM_OVERLAP[feat]
    return None


def applied_mask(stat, feats=None):
    feats = feats or FEATS
    if os.environ.get("FIQ_R21_APPLY_OVERLAP") == "1":   # P2 item 7 backtest experiment ONLY (football-metrics-r21 input
        return np.ones(len(feats), bool)                   # apply_overlap=1 on a branch); live never sets it
    return np.array([overlap_reason(stat, f) is None for f in feats], bool)

STATS = ["pass att", "completions", "pass yds", "pass TDs", "INTs", "rush att", "rush yds", "receptions", "rec yds",
         "rush+rec yds", "team points"]
COL = {"pass att": "pass_att", "completions": "completions", "pass yds": "pass_yds", "pass TDs": "pass_td", "INTs": "ints",
       "rush att": "rush_att", "rush yds": "rush_yds", "receptions": "receptions", "rec yds": "rec_yds",
       "rush+rec yds": "rush_rec_yds", "team points": "pts"}
YD = {"pass yds", "rush yds", "rec yds", "rush+rec yds"}
COUNT_POIS = {"pass TDs", "INTs"}
try:
    from model_range import FLOOR_Q, CEIL_Q   # fixed quantiles of the model's own range (no hit-rate target anywhere)
    import model_range as MR
except ImportError:  # imported as football.metric_layer
    from football.model_range import FLOOR_Q, CEIL_Q
    from football import model_range as MR
CAP = 0.10           # metric layer's own budget (CTO: the layer must not stack a second +-25% on top of volume.py's 11.4 cap)
SHARED_CAP = 0.25    # rule 11.4: volume modifiers x metric layer together stay within +-25% of the core (unmodified) median
SHRINK = 0.25        # weight multiplier for a feature whose out-of-sample ablation on earlier weeks hurt
N0 = 8.0             # pseudo-games for the position prior in the per-player band


def rnd(x, stat):
    x = np.asarray(x, float)
    return 5 * np.round(x / 5) if stat in YD else np.round(x)


def floor_fix(f, p, stat):
    """Floor rounding (backtest comparison only): yards to 5s, counts whole, never above the prediction. The old "count 1+ never
    publishes 0" override (count_floor_1) was a hit-rate rule and is retired (James t236u, Nov 30 2026)."""
    f = rnd(np.maximum(f, 0), stat)
    return np.minimum(f, rnd(p, stat))


def ceil_fix(c, p, stat):
    c = rnd(c, stat)
    pr = rnd(p, stat)
    if stat not in YD:
        c = np.maximum(c, pr + 1)
    return np.maximum(c, pr)


VOL_STATS = {"pass att", "completions", "pass yds", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds"}  # volume.py rows (11.4 cap)


def _valid_ratio(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and v > 0 else None


def load_vpc(path="VPC.pkl"):
    """volume.py's {(team, name, stat): volume/core ratio}. Missing or unreadable -> {} (volume stats then get mult 1.0)."""
    import os
    import pickle
    if not os.path.exists(path):
        print(f"{path} missing -> metric layer multiplier 1.0 on volume stats (bands only)")
        return {}
    try:
        with open(path, "rb") as fh:
            d = pickle.load(fh)
        if not isinstance(d, dict):
            raise ValueError("not a dict")
        return d
    except Exception as e:
        print(f"{path} read failed -> metric layer multiplier 1.0 on volume stats (bands only): {e}")
        return {}


def vol_ratio_lookup(vpc, team, name, stat):
    """Exact (team, name, stat) key, else a unique normalized-name match; anything else -> None (mult 1.0 on volume stats)."""
    if not vpc:
        return None
    r = vpc.get((team, name, stat))
    if r is None:
        k = _norm_name(name)
        c = [v for (t_, n_, s_), v in vpc.items() if t_ == team and s_ == stat and _norm_name(n_) == k]
        r = c[0] if len(c) == 1 else None
    return _valid_ratio(r)


def bounds(vol_ratio=None, stat=None):
    """Allowed metric multiplier range. vol_ratio = volume model median / core median (after its own 11.4 cap).
    CTO review 6120213011: for a volume stat (VOL_STATS) the volume ratio is required. When VPC.pkl is missing or
    unreadable, or the player's name lookup misses, the multiplier is fixed at 1.0, so layer x volume can never pass +-25%.
    Pass TDs, INTs and team points come from the game model, not volume.py modifiers, so only the layer's own +-10% applies."""
    lo, hi = 1.0 - CAP, 1.0 + CAP
    vr = _valid_ratio(vol_ratio)
    if stat in VOL_STATS and vr is None:
        return 1.0, 1.0
    if vr is not None:
        lo, hi = max(lo, (1.0 - SHARED_CAP) / vr), min(hi, (1.0 + SHARED_CAP) / vr)
        if lo > hi:
            lo = hi = 1.0
    return lo, hi


def combine(x, beta, mu, sd, shrink, feats=None, mask=None, vol_ratio=None, stat=None):
    """x: dict or array of raw features. Returns (mult, {feature: applied fraction}, {feature: fitted fraction}).
    Only features in `mask` (default: all) are applied; the applied total is clipped to bounds(vol_ratio) and the applied
    fractions are scaled so they add up to the real change."""
    feats = feats or FEATS
    mask = np.ones(len(feats), bool) if mask is None else mask
    raw, contrib = {}, {}
    tot = 0.0
    for j, f in enumerate(feats):
        xv = x.get(f) if isinstance(x, dict) else x[j]
        if xv is None or (isinstance(xv, float) and np.isnan(xv)):
            xv = mu[j]
        c = float(shrink[j]) * float(beta[j]) * (float(xv) - float(mu[j])) / max(float(sd[j]), 1e-9)
        raw[f] = c
        contrib[f] = c if mask[j] else 0.0
        tot += contrib[f]
    lo, hi = bounds(vol_ratio, stat)
    m = float(np.clip(1.0 + tot, lo, hi))
    if tot and abs((m - 1.0) - tot) > 1e-12:
        k = (m - 1.0) / tot
        contrib = {f: v * k for f, v in contrib.items()}
    return m, contrib, raw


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



def _fill_live_referee(x, state, row, ctx, game=None):
    """If ref features are fail-closed zeros, try a known assignment + historical priors (pre-kickoff, fail-soft)."""
    if not x:
        return
    if float(x.get("ref_pen") or 0) != 0.0 or float(x.get("ref_plays") or 0) != 0.0:
        return
    if (ctx or {}).get("ref_pen") is not None and (ctx or {}).get("ref_plays") is not None:
        x["ref_pen"], x["ref_plays"] = float(ctx["ref_pen"]), float(ctx["ref_plays"])
        return
    try:
        import referee_assignments as RA
    except Exception:  # noqa: BLE001
        return
    name = RA.normalize_name((ctx or {}).get("referee"))
    season, week = (state or {}).get("season"), (state or {}).get("week")
    team, opp = (row or {}).get("team"), (row or {}).get("opp")
    if not name and season and week and team and opp:
        for away, home in ((team, opp), (opp, team)):
            got = RA.resolve(season, week, away, home,
                             espn=(ctx or {}).get("espn"),
                             zebras_html=(ctx or {}).get("zebras_html"),
                             offline=(ctx or {}).get("offline", False),
                             live=(ctx or {}).get("live", True),
                             timeout=(ctx or {}).get("timeout"),
                             tries=(ctx or {}).get("tries"))
            if got:
                name = got["referee"]
                break
    if not name:
        return
    priors = (state or {}).get("referee_priors") or {}
    prior = priors.get(name) or priors.get(RA.normalize_name(name))
    if prior and ("ref_pen" in prior and "ref_plays" in prior):
        x["ref_pen"], x["ref_plays"] = float(prior["ref_pen"]), float(prior["ref_plays"])
        return
    hist_path = (ctx or {}).get("history_path")
    hist = RA.load_history(hist_path) if hist_path else RA.load_history(RA.default_history_path())
    asof = int(season) * 100 + int(week) if season and week else None
    feat = RA.tendencies_asof(hist, name, asof) if asof else None
    if feat:
        x["ref_pen"], x["ref_plays"] = feat["ref_pen"], feat["ref_plays"]


FEED_LABEL = {"unavailable": "this season's feed is not published, so it stays at its earlier-season value",
              "stale": "this season's feed is more than a week behind, so it uses the newest week that is published",
              "prior only": "this season's play-by-play participation is published after the season, so it uses last season's rates and the live stand-ins"}


def load_feed_status(state=None, paths=None):
    """P2 item 7 (Dec 18 2026): {metric_id: {"status": available | stale | unavailable | prior only, ...}} from the weekly refit's
    feed check (metric_state.json "feeds"), else a FEEDS json written by tools/feed_check.py. Empty when neither exists
    (then nothing is relabeled). Display only: it never changes a weight, an input or a number."""
    fs = (state or {}).get("feeds")
    if isinstance(fs, dict) and fs:
        return fs
    for p in paths or [os.environ.get("FIQ_FEEDS_JSON", ""), "FEEDS.json", "config/FEEDS.json"]:
        if p and os.path.exists(p):
            try:
                return (json.load(open(p)) or {}).get("metrics") or {}
            except Exception as e:  # noqa: BLE001
                print("metric_layer: feed status read failed", p, e)
    return {}


def registry(feeds=None):
    """The registry as written to METRICS_APPLIED.json, with this season's feed status and, for control-only features, the
    volume / game-model rule that already carries the effect (so a control is never mistaken for an unwired metric)."""
    out = []
    for m in METRICS:
        r = {k: m[k] for k in ("id", "audit", "label", "feats", "status", "source")}
        f = (feeds or {}).get(m["id"])
        if f:
            r["feed"] = f.get("status")
            if f.get("status") in FEED_LABEL:
                r["feed_note"] = FEED_LABEL[f["status"]]
        ctl = {x: OVERLAP[x] for x in m["feats"] if x in OVERLAP}
        tctl = {x: TEAM_OVERLAP[x] for x in m["feats"] if x in TEAM_OVERLAP}
        if ctl:
            r["carried_by"] = ctl
        if tctl:
            r["carried_by_team_points"] = tctl
        out.append(r)
    return out


class Live:
    """Applies the fitted weights and per-player bands from metric_state.json to a live published number."""

    def __init__(self, state, season=None, week=None):
        self.state = state or {}
        self.feeds = load_feed_status(self.state)
        self.ok = bool(state) and state.get("version") == 1
        self.why = []
        self.reason = None if self.ok else "metric_state.json not found (weekly refit has not run)"
        if self.ok and (season is None or week is None):  # fail closed: no week.json -> layer off
            self.ok = False
            self.reason = "build season/week unknown (week.json missing), so the state cannot be checked for staleness"
        if self.ok:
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
        _fill_live_referee(x, self.state, r, ctx, game)
        feats = list(self.state.get("feats") or FEATS)
        if len(W["beta"]) != len(feats):
            return None  # fail-soft: do not apply a weight vector aligned to a different feature list
        windy = 1.0 if ctx.get("windy") else 0.0
        x["wind_split"] = windy * float(r.get("wind_split_raw") or 0.0)   # display only (overlap: 8.1)
        x["precip"] = 1.0 if (ctx.get("precip") and not ctx.get("indoor")) else 0.0   # display only (overlap: 8.1)
        vr = ctx.get("vol_ratio")
        mult, contrib, raw = combine(x, W["beta"], W["mu"], W["sd"], W["shrink"], feats=feats, mask=applied_mask(stat, feats), vol_ratio=vr, stat=stat)
        # FIX G (Dec 5 2026): rows outside the population the weights are fit on (core False) and display-only lines get the full
        # factor record, but the multiplier is NOT applied: the walk-forward backtest on those rows showed no gain
        # (backtest/FIX_G_FACTOR_LAYER_20261205.md). Old states without the 'core' map count every row as core.
        info_only = bool(ctx.get("info_only")) or not bool((r.get("core") or {}).get(stat, True))
        mult_info = mult
        if info_only:
            mult = 1.0
        pred = float(value) * mult
        # MODEL RANGE (James t236u): floor / ceiling = the model's own 10th / 90th percentile around this prediction (whole band
        # scaled by the multiplier). No model range for the line -> None (caller fails closed to a blank, never a tuned floor).
        bnd = MR.band(stat, pred, ctx.get("range"), scale=mult)
        if bnd is None:
            return None
        pr = int(rnd(pred, stat))
        fl, ce = min(int(bnd[0]), pr), max(int(bnd[1]), pr)
        if stat in COUNT_POIS and ctx.get("old_floor") is not None:  # CTO PR #56: a TD/INT floor is never raised above the unadjusted model floor
            fl = min(fl, int(ctx["old_floor"]))
        mets = []
        for j, f in enumerate(feats):
            m = METRIC_BY_ID[FEAT_METRIC[f]]
            ov = overlap_reason(stat, f)
            fd = (self.feeds.get(m["id"]) or {}).get("status")
            mets.append(dict(metric=m["label"], metric_id=m["id"], feature=f, input=None if x.get(f) is None else round(float(x[f]), 4),
                             weight=round(float(W["beta"][j]), 5), shrink=float(W["shrink"][j]), applied=ov is None, covered_by=ov,
                             delta=round(float(value) * contrib[f], 2), fitted_delta=round(float(value) * raw[f], 2),
                             oos=(W.get("oos") or {}).get(f), status=fd if fd in FEED_LABEL else m["status"],
                             **({"feed": fd, "feed_note": FEED_LABEL[fd]} if fd in FEED_LABEL else {})))
        lo_b, hi_b = bounds(vr, stat)
        # mult_raw (Dec 18 2026): the exact multiplier behind floor / ceiling. The publish must use it, not the 4-decimal mult, or a
        # band edge that lands on .5 can round the other way (Week 15 Shedeur Sanders pass yds: 162.497 vs 162.503 -> floor 160 vs 165).
        out = dict(game=game, team=team, name=name, stat=stat, pred_in=float(value), mult=round(mult, 4), mult_raw=float(mult), pred=pr, floor=fl, ceiling=ce,
                   cap=dict(layer=CAP, shared=SHARED_CAP, vol_ratio=vr, no_vol_ratio=(stat in VOL_STATS and _valid_ratio(vr) is None), lo=round(lo_b, 4), hi=round(hi_b, 4)),
                   range=dict(method=MR.METHOD, floor_q=FLOOR_Q, ceil_q=CEIL_Q, kind=(ctx.get("range") or {}).get("kind")),
                   metrics=mets, asof=self.state.get("built"), weights_through=self.state.get("fit_through"))
        if info_only:
            out["info_only"] = True
            out["mult_info"] = round(mult_info, 4)
        self.why.append(out)
        return out

    def dump(self, path):
        json.dump(dict(rule="Football metrics only. No betting, line, odds or Kalshi data.", ok=self.ok, reason=self.reason,
                       built=self.state.get("built"), fit_through=self.state.get("fit_through"), lines=self.why,
                       registry=registry(self.feeds), feeds=self.feeds or None),
                  open(path, "w"), indent=1)
