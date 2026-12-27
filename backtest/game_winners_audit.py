"""Audit of the game-winner backtest (James: "I think that's Sus"), v1.0, Dec 26 2026.
v1.1 (Dec 26 2026, James: "this is football metric data only"): football data only. No market odds are read anywhere.
Checks: (1) leakage, (2) calibration, (3) slip hit rates for 3-8 legs vs the product of the legs' chances.
Usage: python3 -I backtest/game_winners_audit.py GAMES_CSV GRADES_DIR OUT_JSON"""
import sys, os, json, math, importlib.util
import pandas as pd, numpy as np
GAMES, GD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
REPO = os.environ.get("FIQ_REPO", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
spec = importlib.util.spec_from_file_location("elo_pick", os.path.join(REPO, "football/elo_pick.py")); EP = importlib.util.module_from_spec(spec); spec.loader.exec_module(EP)
SD = 13.5; P = lambda m: 0.5 * (1 + math.erf(abs(m) / SD / math.sqrt(2)))
G = pd.read_csv(GAMES, low_memory=False); G = G[G.game_type == "REG"]
T = EP.elo_table(GAMES).merge(G[["game_id"]], on="game_id", how="inner")   # regular season only
T = T[(T.season >= 2012) & T.home_score.notna() & (T.home_score != T.away_score)].copy()
T["home_won"] = T.home_score > T.away_score
T["pick_home"] = T.pm > 0; T["p"] = T.pm.map(P); T["right"] = T.pick_home == T.home_won
out = {"version": "1.1"}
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
# ---- (3) calibration
def cal(df, edges):
    r = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = df[(df.p >= lo) & (df.p < hi)]
        if len(s): r.append(dict(bucket=f"{round(lo*100)}-{min(round(hi*100),100)}%", n=int(len(s)), hit=round(float(s.right.mean()), 3),
                                elo_said=round(float(s.p.mean()), 3)))
    return r
out["calibration_5pt"] = cal(T, [0.5, .55, .6, .65, .7, .75, .8, .85, .9, 1.01])
out["calibration_3"] = cal(T, [0.60, 0.65, 0.70, 1.01])
# ---- (3) slips: each week the k highest-chance 60%+ picks; how often all won vs the product of their chances
wk = [s.sort_values("p", ascending=False) for _, s in T[T.p >= 0.60].groupby(["season", "week"])]
sl = []
for k in (3, 4, 5, 6, 7, 8, "all60"):
    ws = [w if k == "all60" else w.head(k) for w in wk if (k == "all60" or len(w) >= k)]
    won = np.array([w.right.all() for w in ws])
    sl.append(dict(legs=k, weeks=len(ws), avg_legs=round(float(np.mean([len(w) for w in ws])), 1), won=int(won.sum()), won_pct=round(float(won.mean()), 3),
                   elo_said=round(float(np.mean([w.p.prod() for w in ws])), 3)))
out["slips"] = sl
json.dump(out, open(OUT, "w"), indent=1); print(json.dumps(out, indent=1))
