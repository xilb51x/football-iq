"""R23 learned model vs the published projections vs plain player averages, walk-forward on every graded 2026 week (v1.0, Dec 22 2026).

James, Dec 22 2026: "are we actually looking at the football metrics to determine predictions ... It looks like we are just taking
the players avg and making up a number". This scores, on the same graded lines: the published prediction, R23 (football/r23_model.py,
refit for each test week on earlier games only), the player's season average and a recency-weighted average (dashboard/chance_v2.py).

Run (network for nflverse; pass a local games.csv if raw.githubusercontent is blocked):
  python backtest/r23/r23_vs_published.py --grades prediction_grades.json.gz --week15 grades_lines.csv \
      --frozen predictions_frozen_lines.json.gz --stats stats_player_week_2025.csv stats_player_week_2026.csv [--games games.csv]
"""
import argparse, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../../football", "../../dashboard", ".."):
    sys.path.insert(0, os.path.join(HERE, p))
import r23_model as R  # noqa: E402
import chance_v2 as C  # noqa: E402
import chance_v2_walkforward as W  # noqa: E402

VERSION = "1.0"


def r23_walkforward(weeks, games=None, season=2026):
    from sklearn.ensemble import HistGradientBoostingRegressor
    if games:
        g0 = R._get
        R._get = lambda u: open(games, "rb").read() if u.endswith("data/games.csv") else g0(u)
    P, S, PL, SCH = R.load(list(range(season - 6, season + 1)))
    X, feats = R.build(P, S, PL, SCH)
    names = dict(zip(PL.gsis_id, PL.display_name))
    out = {}
    for w in weeks:
        key = season * 100 + w
        for st, c in R.STATS.items():
            m = R.selection(X, st)
            tr = X[m & (X.gkey < key) & X["y_" + c].notna()]; te = X[m & (X.gkey == key) & X["y_" + c].notna()]
            if te.empty:
                continue
            mdl = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, random_state=0)
            mdl.fit(tr[feats], tr["y_" + c])
            for (_, r), v in zip(te.iterrows(), mdl.predict(te[feats])):
                for nm in {names.get(r.gsis), r.player}:
                    if nm:
                        out[(w, C.norm(nm), st)] = max(float(v), 0.0)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", required=True); ap.add_argument("--week15", required=True); ap.add_argument("--frozen")
    ap.add_argument("--stats", nargs="+", required=True); ap.add_argument("--games")
    a = ap.parse_args(argv)
    hist = C.load_history([open(p, encoding="utf-8").read() for p in a.stats])
    rows = W.load(a.grades, a.week15)
    if a.frozen:
        rows = [r for r in rows if r["week"] not in (10, 11)] + W.frozen_rows(a.frozen, hist)
    r23 = r23_walkforward(sorted({r["week"] for r in rows}), a.games)
    D = collections.defaultdict(lambda: collections.defaultdict(list)); WK = collections.defaultdict(lambda: collections.defaultdict(list))
    for g in rows:
        x = r23.get((g["week"], C.norm(g["player"]), g["stat"]))
        se = [C._val(r, g["stat"]) for s, w, r in (hist.get(C.norm(g["player"])) or []) if s == g["season"] and w < g["week"]]
        if x is None or len(se) < 3:
            continue
        sa, act = sum(se) / len(se), g["actual"]
        for k, v in (("published", g["prediction"]), ("R23", x), ("season avg", sa), ("recency", C.recent(hist, g["player"], g["stat"], g["season"], g["week"]))):
            D[g["stat"]][k].append(abs(act - v)); WK[g["week"]][k].append(abs(act - v) / max(1.0, abs(sa)))
        D[g["stat"]]["bp"].append(act - g["prediction"]); D[g["stat"]]["br"].append(act - x)
    print(f"r23_vs_published v{VERSION}")
    print("| stat | lines | MAE published | MAE R23 | MAE season avg | MAE recency avg | actual - published | actual - R23 |\n|---|---|---|---|---|---|---|---|")
    for st, d in D.items():
        n = len(d["published"])
        print(f"| {st} | {n} | {sum(d['published'])/n:.2f} | {sum(d['R23'])/n:.2f} | {sum(d['season avg'])/n:.2f} | {sum(d['recency'])/n:.2f} |"
              f" {sum(d['bp'])/n:+.2f} | {sum(d['br'])/n:+.2f} |")
    print("\n| week | lines | published | R23 | season avg | recency avg |\n|---|---|---|---|---|---|")
    for w, d in sorted(WK.items()):
        n = len(d["published"])
        print(f"| {w} | {n} | {sum(d['published'])/n:.3f} | {sum(d['R23'])/n:.3f} | {sum(d['season avg'])/n:.3f} | {sum(d['recency'])/n:.3f} |")


if __name__ == "__main__":
    main()
