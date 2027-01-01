"""R23 learned model, LIVE refit (James Dec 16 2026: "B WIRE IT NOW"). Same features and model as backtest/r23/r23_bt.py
(walk-forward winner: MAE 1.6-4.6% better than plain averages; every-season keep on rush att, rush yds, receptions, rec yds,
rush+rec yds). Runs on GitHub Actions only (football-r23-refit.yml): trains on every completed regular-season game, builds
pre-game features for the upcoming week from earlier games only, predicts the median for each player and writes r23_state.json
(football-metrics data branch). Football data only: nflverse pbp / snap counts / players / schedules (roof, wind, temp);
no betting or line column is read (BAN asserted). Usage: python football/r23_model.py OUT_DIR [--season 2026] [--week 15]"""
from __future__ import annotations

import io, json, os, re, sys, time, urllib.request

import numpy as np
import pandas as pd

REL = "https://github.com/nflverse/nflverse-data/releases/download"
BAN = re.compile(r"spread|total_line|odds|moneyline|vegas|_line$|over_under|implied", re.I)
KEEP_STATS = ["pass att", "completions", "pass yds", "rush att", "rush yds", "receptions", "rec yds", "rush+rec yds"]
# r23-2 (Dec 22 2026, James: "are we actually looking at the football metrics"): QB pass att / completions / pass yds added.
# Walk-forward on every graded 2026 week (8, 10-15): R23 beat the published QB lines (pass yds MAE 62.38 -> 57.86, bias +12.8 -> -0.5)
# and every other stat; backtest/r23/R23_VS_PUBLISHED_20261222.md. The first five passed the every-season rule in R23 (Dec 16).
STATS = {"pass att": "pass_att", "completions": "completions", "pass yds": "pass_yds", "rush att": "rush_att", "rush yds": "rush_yds",
         "receptions": "receptions", "rec yds": "rec_yds", "rush+rec yds": "rush_rec_yds"}
PC = ["season", "week", "season_type", "game_id", "posteam", "defteam", "home_team", "pass_attempt", "sack", "complete_pass", "passing_yards",
      "receiving_yards", "receiver_player_id", "passer_player_id", "rush_attempt", "rusher_player_id", "rushing_yards", "air_yards", "yards_after_catch",
      "two_point_attempt", "interception", "epa", "pass_touchdown", "rush_touchdown", "yardline_100", "qb_scramble", "score_differential", "wp",
      "play_id", "qb_hit", "qb_dropback"]   # Dec 23 2026: the last three feed r23_extra (FTN join, pressure allowed)
NORM = {"LAR": "LA", "JAC": "JAX", "SD": "LAC", "OAK": "LV", "WSH": "WAS", "GNB": "GB", "KAN": "KC", "NWE": "NE", "NOR": "NO", "SFO": "SF", "TAM": "TB", "LVR": "LV"}
NUM = ["pass_att", "completions", "pass_yds", "ints", "rush_att", "rush_yds", "rz_car", "targets", "receptions", "rec_yds", "air", "yac", "rz_tgt"]
assert not [c for c in PC if BAN.search(c)]


def _get(u):
    e = None
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "football-iq-r23"}), timeout=180).read()
        except Exception as x:  # noqa: BLE001
            e = x; time.sleep(5 * (i + 1))
    raise e


def load(years):
    P = pd.concat([pd.read_parquet(io.BytesIO(_get(f"{REL}/pbp/play_by_play_{y}.parquet")), columns=PC) for y in years])
    P = P[(P.season_type == "REG") & (P.two_point_attempt != 1)]
    S = pd.concat([pd.read_parquet(io.BytesIO(_get(f"{REL}/snap_counts/snap_counts_{y}.parquet"))) for y in years])
    S = S[S.game_type == "REG"][["game_id", "season", "week", "pfr_player_id", "player", "position", "team", "opponent", "offense_snaps", "offense_pct"]]
    PL = pd.read_csv(io.BytesIO(_get(f"{REL}/players/players.csv")), usecols=["gsis_id", "pfr_id", "display_name"], low_memory=False)
    SCH = pd.read_csv(io.BytesIO(_get("https://github.com/nflverse/nfldata/raw/master/data/games.csv")),
                      usecols=["game_id", "season", "week", "game_type", "away_team", "home_team", "roof", "temp", "wind", "result"], low_memory=False)
    for d in (P, S, SCH):
        assert not [c for c in d.columns if BAN.search(c)], "betting column loaded"
    S["team"] = S.team.replace(NORM); S["opponent"] = S.opponent.replace(NORM)
    for c in ("away_team", "home_team"):
        SCH[c] = SCH[c].replace(NORM)
    return P, S, PL, SCH


def build(P, S, PL, SCH, upcoming=None):
    """Player-game frame with pre-game features. upcoming=(season, week): adds one row per player who played for his team's
    latest game, for that team's game in (season, week), with no outcome (features from earlier games only)."""
    pl = PL.dropna(subset=["pfr_id", "gsis_id"])
    A = S[S.offense_snaps >= 8].copy(); A["gsis"] = A.pfr_player_id.map(dict(zip(pl.pfr_id, pl.gsis_id))); A = A.dropna(subset=["gsis"])
    pa = P[(P.pass_attempt == 1) & (P.sack != 1)]
    qb = pa.groupby(["game_id", "passer_player_id"]).agg(pass_att=("pass_attempt", "sum"), completions=("complete_pass", "sum"), pass_yds=("passing_yards", "sum"),
                                                         ints=("interception", "sum"), qb_epa=("epa", "mean"))
    ru = P[P.rush_attempt == 1].groupby(["game_id", "rusher_player_id"]).agg(rush_att=("rush_attempt", "sum"), rush_yds=("rushing_yards", "sum"),
                                                                            rz_car=("yardline_100", lambda x: (x <= 20).sum()))
    rc = pa[pa.receiver_player_id.notna()].groupby(["game_id", "receiver_player_id"]).agg(
        targets=("pass_attempt", "sum"), receptions=("complete_pass", "sum"), rec_yds=("receiving_yards", "sum"), air=("air_yards", "sum"),
        yac=("yards_after_catch", "sum"), rz_tgt=("yardline_100", lambda x: (x <= 20).sum()))
    for d in (qb, ru, rc):
        d.index.names = ["game_id", "gsis"]
    A = A.set_index(["game_id", "gsis"]).join(qb).join(ru).join(rc).reset_index()
    for c in NUM:
        A[c] = A[c].fillna(0).astype(float)
    A["qb_epa"] = A.qb_epa.astype(float)
    A["rush_rec_yds"] = A.rush_yds + A.rec_yds
    A["upcoming"] = False
    tg = P.groupby(["game_id", "posteam"]).agg(t_plays=("epa", "size"), t_db=("pass_attempt", "sum"), t_rush=("rush_attempt", "sum"), t_epa=("epa", "mean"),
                                              t_air=("air_yards", "sum"), t_wp=("wp", "mean")).reset_index().rename(columns={"posteam": "team"})
    tg["t_pr"] = tg.t_db / tg.t_plays.clip(lower=1)
    dg = P.groupby(["game_id", "defteam"]).agg(d_epa=("epa", "mean"), d_pass_yds=("passing_yards", "sum"), d_rush_yds=("rushing_yards", "sum"),
                                              d_plays=("epa", "size")).reset_index().rename(columns={"defteam": "opponent"})
    if upcoming:
        ys, wk = upcoming
        G = SCH[(SCH.season == ys) & (SCH.week == wk) & (SCH.game_type == "REG")]
        last = A.sort_values(["season", "week"]).groupby("team").tail(400)
        rows, trow, drow = [], [], []
        for _, g in G.iterrows():
            for t, o in ((g.home_team, g.away_team), (g.away_team, g.home_team)):
                lt = last[last.team == t]
                if lt.empty:
                    continue
                lw = lt[["season", "week"]].apply(tuple, axis=1).max()
                cur = lt[(lt.season == lw[0]) & (lt.week == lw[1])]
                for _, r in cur.iterrows():
                    rows.append(dict(game_id=g.game_id, gsis=r.gsis, season=ys, week=wk, player=r.player, position=r.position, team=t, opponent=o,
                                     offense_snaps=np.nan, offense_pct=np.nan, upcoming=True, **{c: np.nan for c in NUM + ["qb_epa", "rush_rec_yds"]}))
                trow.append(dict(game_id=g.game_id, team=t)); drow.append(dict(game_id=g.game_id, opponent=o))
        if rows:
            A = pd.concat([A, pd.DataFrame(rows)], ignore_index=True)
            tg = pd.concat([tg, pd.DataFrame(trow)], ignore_index=True); dg = pd.concat([dg, pd.DataFrame(drow)], ignore_index=True)
    A = A.merge(tg, on=["game_id", "team"], how="left").merge(dg, on=["game_id", "opponent"], how="left")
    A = A.merge(SCH[["game_id", "home_team", "roof", "temp", "wind"]].rename(columns={"home_team": "sch_home"}), on="game_id", how="left")
    A["home"] = (A.team == A.sch_home).astype(int)
    A["indoor"] = A.roof.isin(["dome", "closed"]).astype(int)
    A["wind"] = np.where(A.indoor == 1, 0, pd.to_numeric(A.wind, errors="coerce"))
    A["temp"] = np.where(A.indoor == 1, 70, pd.to_numeric(A.temp, errors="coerce"))
    A["tshare"] = A.targets / A.t_db.clip(lower=1); A["cshare"] = A.rush_att / A.t_rush.clip(lower=1)
    A["ashare"] = A.air / A.t_air.where(A.t_air > 0); A["adot"] = A.air / A.targets.where(A.targets > 0)
    A = A.sort_values(["gsis", "season", "week"], kind="stable").drop_duplicates(["gsis", "game_id"]).reset_index(drop=True)
    gp = A.groupby("gsis"); gs = A.groupby(["gsis", "season"])
    F = {}
    for c in NUM + ["rush_rec_yds", "offense_pct", "tshare", "cshare", "ashare", "adot", "qb_epa"]:
        F[f"{c}_s"] = gs[c].transform(lambda x: x.shift().expanding().mean())
        F[f"{c}_l3"] = gp[c].transform(lambda x: x.shift().rolling(3, min_periods=1).mean())
        F[f"{c}_l8"] = gp[c].transform(lambda x: x.shift().rolling(8, min_periods=1).mean())
        F[f"{c}_l16"] = gp[c].transform(lambda x: x.shift().rolling(16, min_periods=1).mean())
    F["n_season"] = gs.offense_pct.transform(lambda x: x.shift().expanding().count())
    F["n_all"] = gp.offense_pct.transform(lambda x: x.shift().expanding().count())
    F = pd.DataFrame(F)
    gw = A[["game_id", "season", "week"]].drop_duplicates("game_id")

    def team_roll(df, key, cols, n=8):
        df = df.merge(gw, on="game_id").sort_values(["season", "week"], kind="stable")
        g = df.groupby(key); out = df[[key, "game_id"]].copy()
        for c in cols:
            out[c + "_r"] = g[c].transform(lambda x: x.shift().rolling(n, min_periods=1).mean())
        return out
    TR = team_roll(tg, "team", ["t_plays", "t_db", "t_rush", "t_epa", "t_pr", "t_wp"])
    DR = team_roll(dg, "opponent", ["d_epa", "d_pass_yds", "d_rush_yds", "d_plays"])
    X = pd.concat([A[["gsis", "season", "week", "game_id", "team", "opponent", "position", "home", "indoor", "wind", "temp"]], F], axis=1)
    X = X.merge(TR, on=["team", "game_id"], how="left").merge(DR, on=["opponent", "game_id"], how="left")
    X["pos"] = X.position.map({"QB": 0, "RB": 1, "FB": 1, "WR": 2, "TE": 3}).fillna(4)
    feats = [c for c in X.columns if c not in ("gsis", "season", "week", "game_id", "team", "opponent", "position")]
    X["gkey"] = X.season * 100 + X.week
    X["upcoming"] = A.upcoming.values; X["player"] = A.player.values
    for c in STATS.values():
        X["y_" + c] = A[c].values
    return X, feats


def selection(X, st):
    sel = {"pass att": X.pos == 0, "completions": X.pos == 0, "pass yds": X.pos == 0, "rush att": X.pos == 1, "rush yds": X.pos == 1,
           "receptions": X.pos.isin([1, 2, 3]), "rec yds": X.pos.isin([1, 2, 3]), "rush+rec yds": X.pos == 1}[st]
    vol = {"pass att": X.pass_att_l8 >= 20, "completions": X.pass_att_l8 >= 20, "pass yds": X.pass_att_l8 >= 20, "rush att": X.rush_att_l8 >= 5,
           "rush yds": X.rush_att_l8 >= 5, "receptions": X.targets_l8 >= 2.5, "rec yds": X.targets_l8 >= 2.5, "rush+rec yds": X.rush_att_l8 >= 5}[st]
    return sel & vol & (X.n_season >= 3)


def feats_for(st, feats, extra=None):
    """Dec 23 2026: receiver and rusher stats also learn from r23_extra (better in the 2025 and 2026 walk-forward tests);
    QB stats keep the base features (the extra groups were mixed for them)."""
    if extra:
        from r23_extra import EXTRA_STATS
        if st in EXTRA_STATS:
            return list(feats) + [f for f in extra if f not in feats]
    return list(feats)


# Form blend (Jan 1 2027, James: "deep analysis on football metrics ... find patterns"). Walk-forward on our graded 2026 lines, weeks 12-17
# (backtest/form_study/FORM_STUDY_20270101.md): when a player's recent games sit far from our projection, the actual follows the recent
# games. Blending the median toward recent form cut error on these four stats in held-out weeks (rush att MAE 4.21 -> 3.68; side calls at the
# old projection 73 of 101). new = pred + a * (w3 * last-3 avg + (1 - w3) * season avg - pred). (a, w3) refit each week by
# backtest/form_study/run.py. Receptions and yardage lines did not improve, so they are left alone. Off switch: env FIQ_FORM_BLEND=0.
FORM_BLEND_VERSION = "1.0"
FORM_BLEND = {"rush att": (0.8, 0.25), "rush yds": (0.7, 0.25), "completions": (0.8, 0.75), "pass att": (0.4, 0.75)}


def form_blend(v, l3, season_avg, a, w3):
    """Blend a median toward the player's recent form. Returns v unchanged when either form number is missing."""
    try:
        l3 = float(l3); season_avg = float(season_avg); v = float(v)
    except (TypeError, ValueError):
        return v
    if not (np.isfinite(l3) and np.isfinite(season_avg) and np.isfinite(v)):
        return v
    return max(0.0, v + a * (w3 * l3 + (1 - w3) * season_avg - v))


def fit_predict(X, feats, stats=KEEP_STATS, extra=None, blend=False):
    from sklearn.ensemble import HistGradientBoostingRegressor
    out = {}
    for st in stats:
        c = STATS[st]; m = selection(X, st); F = feats_for(st, feats, extra)
        tr = X[m & ~X.upcoming & X["y_" + c].notna()]; te = X[m & X.upcoming]
        if len(tr) < 500 or te.empty:
            continue
        mdl = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, random_state=0)
        mdl.fit(tr[F], tr["y_" + c])
        p = mdl.predict(te[F])
        if blend and st in FORM_BLEND and os.environ.get("FIQ_FORM_BLEND", "1") != "0" and f"{c}_l3" in te and f"{c}_s" in te:
            a, w3 = FORM_BLEND[st]
            p = [form_blend(v, l3, sa, a, w3) for v, l3, sa in zip(p, te[f"{c}_l3"], te[f"{c}_s"])]
        for (i, r), v in zip(te.iterrows(), p):
            out.setdefault((r.team, r.gsis), dict(team=r.team, gsis=r.gsis, player=r.player, stats={}))["stats"][st] = round(float(max(v, 0)), 2)
    return list(out.values())


def upcoming_week(SCH, season=None):
    s = SCH[(SCH.game_type == "REG") & SCH.result.isna()]
    if season:
        s = s[s.season == season]
    if s.empty:
        return None
    s = s[s.season == s.season.max()] if not season else s
    return int(s.season.iloc[0]), int(s.week.min())


def main(argv):
    out = argv[1] if len(argv) > 1 else "out"; os.makedirs(out, exist_ok=True)
    season = int(argv[argv.index("--season") + 1]) if "--season" in argv else None
    week = int(argv[argv.index("--week") + 1]) if "--week" in argv else None
    t0 = time.time()
    yr_now = season or int(time.strftime("%Y")) - (1 if int(time.strftime("%m")) < 6 else 0)
    P, S, PL, SCH = load(list(range(yr_now - 7, yr_now + 1)))
    up = (season, week) if (season and week) else upcoming_week(SCH, season or yr_now)
    if not up:
        raise SystemExit("no upcoming regular-season week")
    X, feats = build(P, S, PL, SCH, upcoming=up)
    years = list(range(yr_now - 7, yr_now + 1)); src = extra = None
    if "--no-extra" not in argv:   # Dec 23 2026: r23_extra groups (injury report, defense vs position, FTN, NGS, PFR, opponent offense)
        try:
            import r23_extra
            src = r23_extra.load_sources(years, _get, REL)
            X, add = r23_extra.add_features(X, P, PL, src, NORM)
            extra = sum(add.values(), [])
            print(f"r23 extra: {r23_extra.EXTRA_VERSION} " + ", ".join(f"{k} {len(v)}" for k, v in add.items()))
        except Exception as e:  # noqa: BLE001  - a missing source must not stop the weekly refit; base features still work
            print(f"r23 extra: SKIPPED ({type(e).__name__}: {e}); base features only")
            src = extra = None
    rows = fit_predict(X, feats, extra=extra, blend=True)
    names = dict(zip(PL.gsis_id, PL.display_name))
    for r in rows:
        r["name"] = names.get(r["gsis"]) or r["player"]
    fb = os.environ.get("FIQ_FORM_BLEND", "1") != "0"
    print(f"form blend {FORM_BLEND_VERSION}: {'ON ' + str(FORM_BLEND) if fb else 'OFF (FIQ_FORM_BLEND=0)'}")
    state = dict(version=("r23-3" if extra else "r23-2") + ("-fb1" if fb else ""), form_blend=FORM_BLEND if fb else None, built=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), season=up[0], week=up[1], stats=KEEP_STATS,
                 feats=len(feats), extra_feats=len(extra or []), rows=rows, rule="median from HistGradientBoosting refit on all completed games; features use earlier games only",
                 backtest="backtest/r23/R23_RESULTS.md (run 49705926508)")
    json.dump(state, open(os.path.join(out, "r23_state.json"), "w"), indent=0)
    for st in ("rec yds", "rush att", "receptions"):
        top = sorted((r for r in rows if st in r["stats"]), key=lambda r: -r["stats"][st])[:6]
        print(f"r23 sample {st}: " + "; ".join(f"{r['name']} ({r['team']}) {r['stats'][st]}" for r in top))
    print(f"r23: season {up[0]} week {up[1]}: {len(rows)} players, {sum(len(r['stats']) for r in rows)} predictions, {time.time()-t0:.0f}s")
    if "--history" in argv:   # Dec 22 2026: every completed week of the last HIST_SEASONS seasons -> r23_history.json + r23_residuals.json
        done = SCH[(SCH.game_type == "REG") & SCH.result.notna()]
        k = int((done.season * 100 + done.week)[(done.season * 100 + done.week) < up[0] * 100 + up[1]].max())
        through = (k // 100, k % 100)   # the last completed week before the one being predicted
        Xh, fh = build(P, S, PL, SCH)
        if extra:
            import r23_extra
            Xh, _ = r23_extra.add_features(Xh, P, PL, src, NORM)
        hrows = history(Xh, fh, names, through, extra=extra)
        texts = [_get(f"{REL}/stats_player/stats_player_week_{y}.csv").decode("utf-8") for y in range(through[0] - HIST_SEASONS, through[0] + 1)]
        table = residual_table(hrows, texts)
        meta = dict(version="r23-hist-2" if extra else "r23-hist-1", built=state["built"], through=list(through), seasons=HIST_SEASONS,
                    rule="walk-forward: each week predicted by a model fit only on earlier games")
        json.dump(dict(meta, rows=hrows), open(os.path.join(out, "r23_history.json"), "w"))
        json.dump(dict(meta, table=table, n={k: len(v) for k, v in table.items()}), open(os.path.join(out, "r23_residuals.json"), "w"))
        print(f"r23 history: {len(hrows)} predictions through {through}; residual table " + ", ".join(f"{k} {len(v)}" for k, v in table.items()))


# ---------------- every-week history (Dec 22 2026, James: "Rebuild everything and backdate all data") ----------------
HIST_SEASONS = 5   # the current season and the 4 before it


def history(X, feats, names, through, seasons=HIST_SEASONS, extra=None):
    """R23 walk-forward predictions for every regular-season week of the last `seasons` seasons up to `through` (season, week)
    inclusive: each block is predicted by a model fit only on games before it (refit every week this season, every 4 weeks
    before). Rows: [season, week, game_id, team, name, stat, prediction, actual]."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    s_end, w_end = through
    out = []
    for season in range(s_end - seasons + 1, s_end + 1):
        wks = sorted(int(w) for w in X[(X.season == season) & ~X.upcoming].week.unique() if (season, int(w)) <= (s_end, w_end))
        step = 1 if season == s_end else 4
        for i in range(0, len(wks), step):
            block = wks[i:i + step]; keys = [season * 100 + w for w in block]
            for st, c in STATS.items():
                m = selection(X, st) & ~X.upcoming
                tr = X[m & (X.gkey < keys[0]) & X["y_" + c].notna()]; te = X[m & X.gkey.isin(keys) & X["y_" + c].notna()]
                if te.empty or len(tr) < 500:
                    continue
                mdl = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                                    min_samples_leaf=40, random_state=0)
                F = feats_for(st, feats, extra)
                mdl.fit(tr[F], tr["y_" + c])
                for (_, r), v in zip(te.iterrows(), mdl.predict(te[F])):
                    out.append([int(r.season), int(r.week), r.game_id, r.team, names.get(r.gsis) or r.player, st,
                                round(float(max(v, 0)), 2), float(r["y_" + c])])
    return out


def residual_table(rows, hist_csv_texts):
    """chance_v2 spread table {stat: [[u, half, center], ...]} from history() rows and nflverse weekly stats of the same seasons."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dashboard"))
    import chance_v2 as CV
    hist = CV.load_history(hist_csv_texts)
    g = [dict(season=r[0], week=r[1], player=r[4], stat=r[5], prediction=r[6], actual=r[7]) for r in rows]
    return {st: [[round(u, 5), round(h, 5), round(c, 3)] for u, h, c in v] for st, v in CV.residuals(g, hist).items()}


# ---------------- live lookup (thresholds.py) ----------------
class Live:
    def __init__(self, state, season, week, stats=None):
        self.ok, self.reason, self._idx = False, None, {}
        self.built = (state or {}).get("built")  # P0 Dec 18 2026: shown on R23 write-ups
        if not state:
            self.reason = "r23_state.json not found"; return
        if season is None or week is None or int(state.get("season", -1)) != int(season) or int(state.get("week", -1)) != int(week):
            self.reason = f"r23_state is for {state.get('season')} week {state.get('week')}, this build is {season} week {week}"; return
        self.stats = set(stats or state.get("stats") or KEEP_STATS)
        from metric_layer import _norm_name
        self._n = _norm_name
        amb = set()
        for r in state.get("rows") or []:
            for nm in {r.get("name"), r.get("player")}:
                if not nm:
                    continue
                k = (r["team"], _norm_name(nm))
                if k in self._idx and self._idx[k] is not r:
                    amb.add(k)
                self._idx[k] = r
        for k in amb:
            self._idx.pop(k, None)
        self.ok = True

    def pred(self, team, name, stat):
        if not self.ok or stat not in self.stats:
            return None
        r = self._idx.get((team, self._n(name)))
        v = (r or {}).get("stats", {}).get(stat)
        return float(v) if v is not None and np.isfinite(v) and v >= 0 else None


def load_state(git_dir=None, timeout=30):
    p = os.environ.get("R23_STATE", "r23_state.json")
    if os.path.exists(p):
        try:
            return json.load(open(p))
        except Exception as e:  # noqa: BLE001
            print("r23: state read failed", e)
    gd = git_dir or os.environ.get("GITHUB_WORKSPACE")
    if not gd or not os.path.isdir(gd):
        return None
    import subprocess
    try:
        subprocess.run(["git", "-C", gd, "fetch", "-q", "--depth=1", "origin", "football-metrics:refs/remotes/origin/football-metrics"],
                       timeout=timeout, check=True, capture_output=True)
        o = subprocess.run(["git", "-C", gd, "show", "origin/football-metrics:r23_state.json"], timeout=timeout, check=True, capture_output=True)
        return json.loads(o.stdout)
    except Exception as e:  # noqa: BLE001
        print("r23: no r23_state on football-metrics branch:", str(e)[:160])
        return None


if __name__ == "__main__":
    main(sys.argv)
