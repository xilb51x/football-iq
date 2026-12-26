"""Game-winner slip backtest (James, Dec 26 2026): which model picks actually won, by football features. v1.0
Football data only: nflverse game scores, rest days, division flag. Market columns (moneylines, spreads, totals) are never read.
A) Published Football IQ picks, 2026 weeks 12-15 (football-results grades_games.csv): margin -> chance = Phi(|margin|/13.5).
B) Walk-forward Elo (football/elo_pick.elo_table, pre-kickoff ratings only) on every regular-season game 2012-2026 wk15.
Usage: python3 -I backtest/game_winners_bt.py GAMES_CSV GRADES_DIR OUT_JSON"""
import sys, os, json, math, importlib.util
import pandas as pd, numpy as np
GAMES, GD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
REPO = os.environ.get("FIQ_REPO", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
spec = importlib.util.spec_from_file_location("elo_pick", os.path.join(REPO, "football/elo_pick.py")); EP = importlib.util.module_from_spec(spec); spec.loader.exec_module(EP)
SD = 13.5
P = lambda m: 0.5 * (1 + math.erf(abs(m) / SD / math.sqrt(2)))
BK = [(0.50, 0.55), (0.55, 0.60), (0.60, 0.65), (0.65, 0.70), (0.70, 0.75), (0.75, 0.80), (0.80, 1.01)]
def bucket(df):
    out = []
    for lo, hi in BK:
        s = df[(df.p >= lo) & (df.p < hi)]
        if len(s): out.append(dict(bucket=f"{int(lo*100)}-{min(int(hi*100),100)}%", n=int(len(s)), hit=round(float(s.right.mean()), 3), model=round(float(s.p.mean()), 3)))
    return out
def split(df, col):
    return {str(k): dict(n=int(len(s)), hit=round(float(s.right.mean()), 3), model=round(float(s.p.mean()), 3)) for k, s in df.groupby(col)}
def legs(df, kmax=16):
    """per week: pick the k highest-chance games; how often were all k right (actual) vs product of chances (model)."""
    rows = []
    wk = [s.sort_values("p", ascending=False) for _, s in df.groupby(["season", "week"]) if len(s) >= 2]
    for k in range(1, kmax + 1):
        ws = [s.head(k) for s in wk if len(s) >= k]
        if len(ws) < 3: break
        rows.append(dict(legs=k, weeks=len(ws), all_right=round(float(np.mean([w.right.all() for w in ws])), 3),
                         model=round(float(np.mean([w.p.prod() for w in ws])), 3)))
    allg = [s.right.all() for s in wk]
    cut = {}
    for c in (0.55, 0.60, 0.65, 0.70):
        ws = [s[s.p >= c] for s in wk]; ws = [w for w in ws if len(w)]
        if ws: cut[f"{int(c*100)}%+ picks only"] = dict(weeks=len(ws), avg_legs=round(float(np.mean([len(w) for w in ws])), 1),
                    slip_won=round(float(np.mean([w.right.all() for w in ws])), 3), model=round(float(np.mean([w.p.prod() for w in ws])), 3),
                    leg_hit=round(float(pd.concat(ws).right.mean()), 3))
    return rows, dict(cutoff_slips=cut, weeks=len(wk), every_game_right=int(sum(allg)), avg_games=round(float(np.mean([len(s) for s in wk])), 1))
G = pd.read_csv(GAMES, low_memory=False)
G = G[(G.game_type == "REG")]
# ---- B) Elo walk-forward
T = EP.elo_table(GAMES)
T = T.merge(G[["game_id", "away_rest", "home_rest", "div_game"]], on="game_id", how="inner")   # regular season only
T = T[(T.season >= 2012) & T.home_score.notna() & (T.home_score != T.away_score)].copy()
T["right"] = np.sign(T.pm) == np.sign(T.home_score - T.away_score)
T["p"] = T.pm.map(P)
T["pick_home"] = np.where(T.pm > 0, "home pick", "road pick")
T["rest_edge"] = np.where(T.pm > 0, T.home_rest - T.away_rest, T.away_rest - T.home_rest)
T["rest"] = pd.cut(T.rest_edge, [-99, -3, -1, 0, 2, 99], labels=["pick rested 3+ fewer days", "1-2 fewer", "same rest", "1-2 more", "3+ more"])
T["div"] = np.where(T.div_game == 1, "division game", "other")
T["part"] = pd.cut(T.week, [0, 4, 9, 14, 22], labels=["weeks 1-4", "5-9", "10-14", "15+"])
T["close"] = np.where(T.p < 0.60, "under 60%", "60%+")
eloB = bucket(T)
elo = dict(games=int(len(T)), hit=round(float(T.right.mean()), 3), buckets=eloB,
           by_home=split(T, "pick_home"), by_rest=split(T, "rest"), by_div=split(T, "div"), by_part=split(T, "part"),
           home_x_close={f"{a} / {b}": v for (a, b), v in {k: dict(n=int(len(s)), hit=round(float(s.right.mean()), 3), model=round(float(s.p.mean()), 3)) for k, s in T.groupby(["pick_home", "close"])}.items()},
           div_x_close={f"{a} / {b}": dict(n=int(len(s)), hit=round(float(s.right.mean()), 3)) for (a, b), s in T.groupby(["div", "close"])})
elo["legs"], elo["all_games"] = legs(T)
# ---- A) published model picks
M = pd.concat([pd.read_csv(os.path.join(GD, f)) for f in sorted(os.listdir(GD)) if f.startswith("g") and f.endswith(".csv")])
M = M[M.actual_home_margin != 0].copy()
M["season"] = 2026; M["week"] = M.game_id.str.split("_").str[1].astype(int)
M["p"] = M.pred_home_margin.map(P); M["right"] = M.winner_right.astype(str) == "True"
M = M.merge(G[["game_id", "away_rest", "home_rest", "div_game"]], on="game_id", how="left")
M["pick_home"] = np.where(M.pred_home_margin > 0, "home pick", "road pick")
M["div"] = np.where(M.div_game == 1, "division game", "other")
mod = dict(games=int(len(M)), hit=round(float(M.right.mean()), 3), buckets=bucket(M), by_home=split(M, "pick_home"), by_div=split(M, "div"),
           by_week=split(M, "week"))
mod["legs"], mod["all_games"] = legs(M)
# Elo on the same 59 games, for comparison
E = T[T.game_id.isin(M.game_id)]
mod["elo_same_games_hit"] = round(float(E.right.mean()), 3)
json.dump(dict(version="1.0", model=mod, elo=elo), open(OUT, "w"), indent=1)
print(json.dumps(dict(model=mod, elo=elo), indent=1))
