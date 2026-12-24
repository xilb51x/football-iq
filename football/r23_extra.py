"""R23 extra football metrics (v1.0, Dec 23 2026).

James asked (Dec 23): "What data is missing and what other football metrics are we missing? ... go and find this data or more
data to analyze". R23 already learns from play-by-play volume, shares, air yards, red zone, EPA, snaps, team pace and the
opponent's overall defense. This adds six groups from nflverse, each value known before kickoff:

  oppoff  the opponent's offense (plays, EPA/play, pass rate): game script
  defpos  the opponent's defense by position: targets and receiving yards allowed to WRs, TEs and RBs, yards per carry,
          QB hit and sack rates
  out     the injury report: target, carry and air-yard shares of teammates listed Out/Doubtful, whether the team's main QB
          is out, and the player's own Questionable / practice status (DNP, limited)
  ftn     FTN charting (2022+): the player's catchable, contested, drop, created-reception and screen rates; the team's
          play-action, motion, screen, no-huddle, out-of-pocket and RPO rates; the opponent's blitzers, pass rushers and box count
  ngs     NFL Next Gen Stats: separation, cushion, YAC over expected, share of intended air yards, catch rate (receivers);
          time to throw, CPOE, aggressiveness, intended air yards, air yards to sticks (QBs); rush yards over expected,
          8+ box rate, time to line, efficiency (runners)
  pfr     PFR advanced: yards before/after contact, broken tackles, drop rate, QB pressure and bad-throw rates, the team's
          yards before contact (line), the opponent's pressures, blitzes and missed tackles

Every rolling value is the mean of the 8 games (or NGS weeks) before the one predicted: a merge "as of" the game key that
excludes that game, so it works the same for past games and for the upcoming week. No betting columns are read.
Walk-forward test: backtest/r23/R23_EXTRA_20261223.md.
"""
import io
import numpy as np
import pandas as pd

EXTRA_VERSION = "r23-extra-1.0"
GROUPS = ("oppoff", "defpos", "out", "ftn", "ngs", "pfr")
# Better in both the 2025 and 2026 walk-forward tests only for runner stats (2026: 12 of 12 weeks, -3.0% MAE; 2025: -1.1%).
# Receivers were flat (+-0.4%) and QB stats mixed once the test was leak-free, so they keep the base features.
EXTRA_STATS = {"rush att", "rush yds", "rush+rec yds"}
PBP_COLS = ["play_id", "qb_hit", "qb_dropback"]
N = 8


def _read(get, url, kind="parquet"):
    try:
        b = get(url)
    except Exception:  # noqa: BLE001  - a season not published yet (FTN before 2022, PFR before 2018)
        return None
    return pd.read_parquet(io.BytesIO(b)) if kind == "parquet" else pd.read_csv(io.BytesIO(b), low_memory=False)


def load_sources(years, get, rel):
    """Download every extra source for `years`. Returns a dict of DataFrames (missing seasons are skipped)."""
    def many(fmt):
        d = [x for x in (_read(get, fmt.format(rel=rel, y=y)) for y in years) if x is not None]
        return pd.concat(d, ignore_index=True) if d else pd.DataFrame()
    src = {"injuries": many("{rel}/injuries/injuries_{y}.parquet"),
           "ftn": many("{rel}/ftn_charting/ftn_charting_{y}.parquet")}
    for k in ("rush", "rec", "pass", "def"):
        src["pfr_" + k] = many("{rel}/pfr_advstats/advstats_week_%s_{y}.parquet" % k)
    for k in ("receiving", "passing", "rushing"):
        src["ngs_" + k] = _read(get, f"{rel}/nextgen_stats/ngs_{k}.parquet")
    pos = _read(get, f"{rel}/players/players.csv", "csv")
    src["pos"] = pos[["gsis_id", "pfr_id", "position"]] if pos is not None else pd.DataFrame(columns=["gsis_id", "pfr_id", "position"])
    return src


def _asof(X, d, key, cols, xkey=None):
    """For each X row, the rolling mean of `cols` over the N `d` rows of the same key strictly before X's game key."""
    xkey = xkey or key
    d = d.dropna(subset=[key]).copy()
    d["gkey"] = (d.season.astype(int) * 100 + d.week.astype(int)).astype("int64")
    d = d.sort_values([key, "gkey"], kind="stable").drop_duplicates([key, "gkey"], keep="last")
    g = d.groupby(key)
    out = d[[key, "gkey"]].copy()
    for c in cols:
        out[c + "_r"] = g[c].transform(lambda x: pd.to_numeric(x, errors="coerce").rolling(N, min_periods=1).mean())
    out = out.rename(columns={key: xkey, "gkey": "_k"}).sort_values("_k")
    X = X.assign(_k=X.gkey.astype("int64"), _i=np.arange(len(X))).sort_values("_k")
    X = pd.merge_asof(X, out, on="_k", by=xkey, direction="backward", allow_exact_matches=False)
    return X.sort_values("_i").drop(columns=["_k", "_i"]).reset_index(drop=True), [c + "_r" for c in cols]


def _gw(P):
    return P[["game_id", "season", "week"]].drop_duplicates("game_id")


def g_oppoff(X, P):
    t = P.groupby(["game_id", "posteam"]).agg(o_plays=("epa", "size"), o_epa=("epa", "mean"), o_db=("pass_attempt", "sum")).reset_index()
    t["o_pr"] = t.o_db / t.o_plays.clip(lower=1)
    t = t.merge(_gw(P), on="game_id").rename(columns={"posteam": "opponent"})
    return _asof(X, t, "opponent", ["o_plays", "o_epa", "o_pr"])


def g_defpos(X, P, POS):
    pos = dict(zip(POS.gsis_id, POS.position))
    pa = P[(P.pass_attempt == 1) & (P.sack != 1) & P.receiver_player_id.notna()].copy()
    pa["rp"] = pa.receiver_player_id.map(pos).replace({"FB": "RB"})
    parts = [pa[pa.rp == p].groupby(["game_id", "defteam"]).agg(**{f"dv_{p}_tgt": ("pass_attempt", "sum"), f"dv_{p}_yds": ("receiving_yards", "sum")})
             for p in ("WR", "TE", "RB")]
    D = pd.concat(parts, axis=1).fillna(0).reset_index()
    ru = P[P.rush_attempt == 1].groupby(["game_id", "defteam"]).agg(car=("rush_attempt", "sum"), ry=("rushing_yards", "sum")).reset_index()
    db = P[P.qb_dropback == 1].groupby(["game_id", "defteam"]).agg(dv_hit=("qb_hit", "mean"), dv_sack=("sack", "mean")).reset_index()
    D = D.merge(ru, on=["game_id", "defteam"], how="outer").merge(db, on=["game_id", "defteam"], how="outer")
    D["dv_ypc"] = D.ry / D.car.clip(lower=1)
    D = D.merge(_gw(P), on="game_id").rename(columns={"defteam": "opponent"})
    cols = [c for c in D.columns if c.startswith("dv_")]
    X, rc = _asof(X, D, "opponent", cols)
    X["dv_pos_tgt_r"] = np.select([X.pos == 2, X.pos == 3, X.pos == 1], [X.dv_WR_tgt_r, X.dv_TE_tgt_r, X.dv_RB_tgt_r], np.nan)
    X["dv_pos_yds_r"] = np.select([X.pos == 2, X.pos == 3, X.pos == 1], [X.dv_WR_yds_r, X.dv_TE_yds_r, X.dv_RB_yds_r], np.nan)
    return X, rc + ["dv_pos_tgt_r", "dv_pos_yds_r"]


def g_out(X, I, norm):
    cols = ["vac_t", "vac_c", "vac_a", "qb_out", "self_q", "self_dnp", "self_lim"]
    if I is None or I.empty:
        return X.assign(**{c: 0.0 for c in cols}), cols
    I = I[I.game_type == "REG"].copy(); I["team"] = I.team.replace(norm)
    I = I.astype({"season": int, "week": int})
    A = X[["gsis", "season", "week", "tshare_s", "cshare_s", "ashare_s", "pass_att_s", "n_season"]].dropna(subset=["n_season"])
    A = A.astype({"season": int, "week": int}).sort_values("week")
    o = I[I.report_status.isin(["Out", "Doubtful"])][["season", "week", "team", "gsis_id"]].rename(columns={"gsis_id": "gsis"}).dropna()
    o = o.drop_duplicates().sort_values("week")
    m = pd.merge_asof(o, A, on="week", by=["gsis", "season"], direction="backward", allow_exact_matches=False)
    m = m.fillna({"tshare_s": 0, "cshare_s": 0, "ashare_s": 0, "pass_att_s": 0})
    agg = m.groupby(["season", "week", "team"]).agg(vac_t=("tshare_s", "sum"), vac_c=("cshare_s", "sum"), vac_a=("ashare_s", "sum"),
                                                    qb_out=("pass_att_s", lambda x: float((x >= 15).any()))).reset_index()
    X = X.merge(agg, on=["season", "week", "team"], how="left")
    q = I[I.report_status == "Questionable"][["season", "week", "gsis_id"]].drop_duplicates().rename(columns={"gsis_id": "gsis"}).assign(self_q=1.0)
    X = X.merge(q, on=["season", "week", "gsis"], how="left")
    lp = I[["season", "week", "gsis_id", "practice_status"]].dropna().drop_duplicates(["season", "week", "gsis_id"]).rename(columns={"gsis_id": "gsis"})
    lp["self_dnp"] = lp.practice_status.str.contains("Did Not", na=False).astype(float)
    lp["self_lim"] = lp.practice_status.str.contains("Limited", na=False).astype(float)
    X = X.merge(lp[["season", "week", "gsis", "self_dnp", "self_lim"]], on=["season", "week", "gsis"], how="left")
    X[cols] = X[cols].fillna(0.0)
    return X, cols


def g_ftn(X, P, F):
    if F is None or F.empty:
        return X, []
    F = F.rename(columns={"nflverse_game_id": "game_id", "nflverse_play_id": "play_id"}).drop(columns=["season", "week"], errors="ignore")
    F["play_id"] = pd.to_numeric(F.play_id, errors="coerce")
    J = P.merge(F, on=["game_id", "play_id"], how="inner")
    for c in ("is_catchable_ball", "is_contested_ball", "is_drop", "is_created_reception", "is_play_action", "is_motion", "is_screen_pass",
              "is_no_huddle", "is_qb_out_of_pocket", "is_rpo"):
        J[c] = J[c].astype(float)
    for c in ("n_blitzers", "n_pass_rushers", "n_defense_box"):
        J[c] = pd.to_numeric(J[c], errors="coerce")
    pa = J[(J.pass_attempt == 1) & (J.sack != 1) & J.receiver_player_id.notna()]
    pr = pa.groupby(["game_id", "receiver_player_id", "season", "week"]).agg(
        fp_catch=("is_catchable_ball", "mean"), fp_cont=("is_contested_ball", "mean"), fp_drop=("is_drop", "mean"),
        fp_created=("is_created_reception", "mean"), fp_screen=("is_screen_pass", "mean")).reset_index().rename(columns={"receiver_player_id": "gsis"})
    X, c1 = _asof(X, pr, "gsis", ["fp_catch", "fp_cont", "fp_drop", "fp_created", "fp_screen"])
    tm = J.groupby(["game_id", "posteam", "season", "week"]).agg(ft_pa=("is_play_action", "mean"), ft_mot=("is_motion", "mean"),
                                                                 ft_scr=("is_screen_pass", "mean"), ft_nh=("is_no_huddle", "mean"),
                                                                 ft_oop=("is_qb_out_of_pocket", "mean"), ft_rpo=("is_rpo", "mean")).reset_index()
    X, c2 = _asof(X, tm.rename(columns={"posteam": "team"}), "team", ["ft_pa", "ft_mot", "ft_scr", "ft_nh", "ft_oop", "ft_rpo"])
    dm = J[J.qb_dropback == 1].groupby(["game_id", "defteam", "season", "week"]).agg(fd_blitz=("n_blitzers", "mean"), fd_rush=("n_pass_rushers", "mean")).reset_index()
    bx = J[J.rush_attempt == 1].groupby(["game_id", "defteam", "season", "week"]).agg(fd_box=("n_defense_box", "mean")).reset_index()
    dm = dm.merge(bx, on=["game_id", "defteam", "season", "week"], how="outer")
    X, c3 = _asof(X, dm.rename(columns={"defteam": "opponent"}), "opponent", ["fd_blitz", "fd_rush", "fd_box"])
    return X, c1 + c2 + c3


NGS = {"ngs_receiving": {"avg_separation": "nr_sep", "avg_cushion": "nr_cush", "avg_yac_above_expectation": "nr_yacoe",
                         "percent_share_of_intended_air_yards": "nr_iay", "catch_percentage": "nr_cpct"},
       "ngs_passing": {"avg_time_to_throw": "np_ttt", "completion_percentage_above_expectation": "np_cpoe", "aggressiveness": "np_aggr",
                       "avg_intended_air_yards": "np_iay", "avg_air_yards_to_sticks": "np_sticks"},
       "ngs_rushing": {"rush_yards_over_expected_per_att": "nru_ryoe", "percent_attempts_gte_eight_defenders": "nru_8box",
                       "avg_time_to_los": "nru_ttl", "efficiency": "nru_eff"}}


def g_ngs(X, src):
    cols = []
    for k, mp in NGS.items():
        d = src.get(k)
        if d is None or d.empty:
            continue
        d = d[(d.season_type == "REG") & (d.week > 0)][["season", "week", "player_gsis_id"] + list(mp)].rename(columns=dict(mp, player_gsis_id="gsis"))
        X, c = _asof(X, d, "gsis", list(mp.values())); cols += c
    return X, cols


def g_pfr(X, src, PL, norm):
    pl = PL.dropna(subset=["pfr_id", "gsis_id"]); m = dict(zip(pl.pfr_id, pl.gsis_id))

    def rd(k):
        d = src.get("pfr_" + k)
        if d is None or d.empty:
            return None
        d = d[d.game_type == "REG"].copy()
        d["team"] = d.team.replace(norm); d["opponent"] = d.opponent.replace(norm); d["gsis"] = d.pfr_player_id.map(m)
        return d
    ru, rc, ps, df = rd("rush"), rd("rec"), rd("pass"), rd("def")
    cols = []
    if ru is not None:
        ru["pr_ybc"] = ru.rushing_yards_before_contact_avg; ru["pr_yac"] = ru.rushing_yards_after_contact_avg
        ru["pr_btk"] = ru.rushing_broken_tackles / ru.carries.clip(lower=1)
        X, c = _asof(X, ru, "gsis", ["pr_ybc", "pr_yac", "pr_btk"]); cols += c
        ru["ybc_tot"] = ru.rushing_yards_before_contact_avg * ru.carries
        t = ru.groupby(["team", "season", "week"]).agg(y=("ybc_tot", "sum"), n=("carries", "sum")).reset_index()
        t["tr_ybc"] = t.y / t.n.clip(lower=1)
        X, c = _asof(X, t, "team", ["tr_ybc"]); cols += c
    if rc is not None:
        rc["pr_rdrop"] = rc.receiving_drop_pct; rc["pr_rbtk"] = rc.receiving_broken_tackles
        X, c = _asof(X, rc, "gsis", ["pr_rdrop", "pr_rbtk"]); cols += c
    if ps is not None:
        ps["pr_press"] = ps.times_pressured_pct; ps["pr_bad"] = ps.passing_bad_throw_pct
        X, c = _asof(X, ps, "gsis", ["pr_press", "pr_bad"]); cols += c
    if df is not None:
        od = df.groupby(["team", "season", "week"]).agg(od_press=("def_pressures", "sum"), od_blitz=("def_times_blitzed", "sum"),
                                                        od_mtk=("def_missed_tackles", "sum")).reset_index().rename(columns={"team": "opponent"})
        X, c = _asof(X, od, "opponent", ["od_press", "od_blitz", "od_mtk"]); cols += c
    return X, cols


def add_features(X, P, PL, src, norm):
    """Adds every group to X (rows and order unchanged). Returns (X, {group: [feature names]})."""
    n0 = len(X); add = {}
    X, add["oppoff"] = g_oppoff(X, P)
    X, add["defpos"] = g_defpos(X, P, src["pos"])
    X, add["out"] = g_out(X, src.get("injuries"), norm)
    X, add["ftn"] = g_ftn(X, P, src.get("ftn"))
    X, add["ngs"] = g_ngs(X, src)
    X, add["pfr"] = g_pfr(X, src, PL, norm)
    assert len(X) == n0, (len(X), n0)
    return X, add
