"""R23 extra metrics walk-forward (Dec 23 2026). Same model and selection as football/r23_model.py; compares base features with
base + football/r23_extra.py groups. 2026: refit every week 4-15; 2025: 4-week blocks. Each block is predicted by a model fit
only on earlier games. Usage: python backtest/r23/r23_extra_wf.py OUT_DIR SEASON base|extra [--local DIR]
(--local: read nflverse files already downloaded to DIR by name; anything missing is downloaded)."""
import os, sys, pickle
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "football"))
import numpy as np  # noqa: E402
import r23_model as R, r23_extra as E  # noqa: E402

out_dir, season, cfg = sys.argv[1], int(sys.argv[2]), sys.argv[3]
local = sys.argv[sys.argv.index("--local") + 1] if "--local" in sys.argv else None
_g = R._get


def get(u):
    f = os.path.join(local, os.path.basename(u)) if local else None
    if f and os.path.exists(f):
        return open(f, "rb").read()
    return _g(u)


R._get = get
os.makedirs(out_dir, exist_ok=True)
cache = os.path.join(out_dir, "X.pkl")
if not os.path.exists(cache):
    yrs = list(range(2019, 2027))
    P, S, PL, SCH = R.load(yrs)
    X, feats = R.build(P, S, PL, SCH)
    X, add = E.add_features(X, P, PL, E.load_sources(yrs, get, R.REL), R.NORM)
    pickle.dump((X, feats, add), open(cache, "wb"))
X, feats, add = pickle.load(open(cache, "rb"))
extra = sum(add.values(), [])
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
wks = sorted(int(w) for w in X[X.season == season].week.unique())
blocks = [[w] for w in wks if w >= 4] if season == 2026 else [wks[i:i + 4] for i in range(0, len(wks), 4)]
rows = []
for b in blocks:
    keys = [season * 100 + w for w in b]
    for st, c in R.STATS.items():
        F = feats + extra if cfg == "extra" else feats
        m = R.selection(X, st) & X["y_" + c].notna()
        tr = X[m & (X.gkey < keys[0])]; te = X[m & X.gkey.isin(keys)]
        if te.empty:
            continue
        mdl = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, random_state=0)
        mdl.fit(tr[F], tr["y_" + c]); p = np.clip(mdl.predict(te[F]), 0, None)
        rows += [dict(season=season, week=int(w), gsis=g, stat=st, pred=float(v), actual=float(a)) for w, g, v, a in zip(te.week, te.gsis, p, te["y_" + c])]
pickle.dump(rows, open(os.path.join(out_dir, f"wf_{cfg}_{season}.pkl"), "wb"))
print(cfg, season, len(rows))
