"""Audit of the game-winner backtest (James: "I think that's Sus"), v1.0, Dec 26 2026.
Checks: (1) leakage, (2) Elo picks vs the betting market's moneyline odds on the same games (EVALUATION ONLY: market numbers
never feed a projection), (3) calibration, (4) slip hit rates and EV at market parlay prices for 3-8 legs.
Usage: python3 -I backtest/game_winners_audit.py GAMES_CSV GRADES_DIR OUT_JSON"""
import sys, os, json, math, importlib.util
import pandas as pd, numpy as np
GAMES, GD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
REPO = os.environ.get("FIQ_REPO", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
spec = importlib.util.spec_from_file_location("elo_pick", os.path.join(REPO, "football/elo_pick.py")); EP = importlib.util.module_from_spec(spec); spec.loader.exec_module(EP)
SD = 13.5; P = lambda m: 0.5 * (1 + math.erf(abs(m) / SD / math.sqrt(2)))
imp = lambda ml: np.where(ml < 0, -ml / (100 - np.minimum(ml, 0)), 100 / (np.maximum(ml, 0) + 100))
G = pd.read_csv(GAMES, low_memory=False); G = G[G.game_type == "REG"]
T = EP.elo_table(GAMES).merge(G[["game_id", "away_moneyline", "home_moneyline"]], on="game_id", how="inner")
T = T[(T.season >= 2012) & T.home_score.notna() & (T.home_score != T.away_score)].copy()
T["home_won"] = T.home_score > T.away_score
T["pick_home"] = T.pm > 0; T["p"] = T.pm.map(P); T["right"] = T.pick_home == T.home_won
out = {"version": "1.0"}
# ---- (1) leakage: rating used for game g must not change if g's own score is hidden. Re-run with each season's last
# 2 weeks of scores removed and check the pre-kickoff margins of those games are identical.
G2 = pd.read_csv(GAMES, low_memory=False)
mask = (G2.season == 2025) & (G2.week >= 17) & (G2.game_type == "REG")
G2.loc[mask, ["home_score", "away_score"]] = np.nan
tmp = "/tmp/_games_hidden.csv"; G2.to_csv(tmp, index=False)
T2 = EP.elo_table(tmp); a = EP.elo_table(GAMES)
ids = G2.loc[mask, "game_id"]
d = (a.set_index("game_id").pm.reindex(ids) - T2.set_index("game_id").pm.reindex(ids)).abs()
first_week = T2.set_index("game_id").pm.reindex(G2.loc[mask & (G2.week == 17), "game_id"])
out["leakage"] = dict(test="hid 2025 weeks 17-18 scores; week-17 pre-kickoff margins must be unchanged",
                      week17_games=int(len(first_week)), max_change_week17=float(d.reindex(first_week.index).max()),
                      note="week-18 margins change (they lose week 17 results), as they should")
# early season: hit rate by week (2012+)
out["by_week_1_4"] = {int(w): dict(n=int(len(s)), hit=round(float(s.right.mean()), 3)) for w, s in T[T.week <= 4].groupby("week")}
# ---- (2) market comparison (evaluation only)
M = T.dropna(subset=["home_moneyline", "away_moneyline"]).copy()
ih, ia = imp(M.home_moneyline.values), imp(M.away_moneyline.values)
M["mkt_home"] = ih / (ih + ia); M["vig"] = ih + ia - 1
M["mkt_pick_p"] = np.where(M.pick_home, M.mkt_home, 1 - M.mkt_home)          # market's chance for OUR pick (no vig)
M["mkt_pick_p_vig"] = np.where(M.pick_home, ih, ia)                          # price incl. vig
M["mkt_right"] = (M.mkt_home > 0.5) == M.home_won
M["agree"] = (M.mkt_home > 0.5) == M.pick_home
out["market"] = dict(games=int(len(M)), elo_hit=round(float(M.right.mean()), 3), market_fav_hit=round(float(M.mkt_right.mean()), 3),
                     agree=round(float(M.agree.mean()), 3),
                     when_disagree=dict(n=int((~M.agree).sum()), elo_hit=round(float(M[~M.agree].right.mean()), 3)),
                     brier_elo=round(float(((np.where(M.pick_home, M.p, 1 - M.p)) - M.home_won).pow(2).mean()), 4),
                     brier_market=round(float((M.mkt_home - M.home_won).pow(2).mean()), 4))
def flat_roi(s):  # $1 on each pick at the market price incl. vig
    return round(float((s.right / s.mkt_pick_p_vig).mean() - 1), 3)
out["market"]["by_season_60plus"] = {int(y): dict(n=int(len(s)), elo_hit=round(float(s.right.mean()), 3), market_said=round(float(s.mkt_pick_p.mean()), 3),
    elo_said=round(float(s.p.mean()), 3), roi_single=flat_roi(s)) for y, s in M[M.p >= 0.60].groupby("season")}
s6 = M[M.p >= 0.60]
out["market"]["all_60plus"] = dict(n=int(len(s6)), hit=round(float(s6.right.mean()), 3), elo_said=round(float(s6.p.mean()), 3),
    market_said=round(float(s6.mkt_pick_p.mean()), 3), roi_single=flat_roi(s6))
# ---- (3) calibration
def cal(df, edges):
    r = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = df[(df.p >= lo) & (df.p < hi)]
        if len(s): r.append(dict(bucket=f"{round(lo*100)}-{min(round(hi*100),100)}%", n=int(len(s)), hit=round(float(s.right.mean()), 3),
                                elo_said=round(float(s.p.mean()), 3), market_said=round(float(s.mkt_pick_p.mean()), 3) if "mkt_pick_p" in s else None,
                                roi_single=flat_roi(s) if "mkt_pick_p_vig" in s else None))
    return r
out["calibration_5pt"] = cal(M, [0.5, .55, .6, .65, .7, .75, .8, .85, .9, 1.01])
out["calibration_3"] = cal(M, [0.60, 0.65, 0.70, 1.01])
# ---- (4) slips: each week the k highest-chance 60%+ picks; hit vs product; EV at market parlay price (product of vig prices)
wk = [s.sort_values("p", ascending=False) for _, s in M[M.p >= 0.60].groupby(["season", "week"])]
sl = []
for k in (3, 4, 5, 6, 7, 8, "all60"):
    ws = [w if k == "all60" else w.head(k) for w in wk if (k == "all60" or len(w) >= k)]
    won = np.array([w.right.all() for w in ws]); price = np.array([w.mkt_pick_p_vig.prod() for w in ws]); fair = np.array([w.mkt_pick_p.prod() for w in ws])
    sl.append(dict(legs=k, weeks=len(ws), avg_legs=round(float(np.mean([len(w) for w in ws])), 1), won=int(won.sum()), won_pct=round(float(won.mean()), 3),
                   elo_said=round(float(np.mean([w.p.prod() for w in ws])), 3), market_said=round(float(fair.mean()), 3),
                   roi_market_price=round(float((won / price).mean() - 1), 3)))
out["slips"] = sl
# ---- published Football IQ picks vs market (58 games)
P_ = pd.concat([pd.read_csv(os.path.join(GD, f)) for f in sorted(os.listdir(GD)) if f.startswith("g") and f.endswith(".csv")])
P_ = P_[P_.actual_home_margin != 0].merge(G[["game_id", "home_moneyline", "away_moneyline"]], on="game_id")
ih, ia = imp(P_.home_moneyline.values), imp(P_.away_moneyline.values); mh = ih / (ih + ia)
P_["right"] = P_.winner_right.astype(str) == "True"
out["published"] = dict(games=int(len(P_)), model_hit=round(float(P_.right.mean()), 3),
                        market_fav_hit=round(float(((mh > 0.5) == (P_.actual_home_margin > 0)).mean()), 3),
                        agree=round(float(((mh > 0.5) == (P_.pred_home_margin > 0)).mean()), 3))
json.dump(out, open(OUT, "w"), indent=1); print(json.dumps(out, indent=1))
