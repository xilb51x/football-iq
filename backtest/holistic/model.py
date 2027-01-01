# Holistic model v1.0: one gradient-boosted model per stat over every football feature at once, walk-forward by week.
# Train on weeks < k, predict week k. Quantile models give a full range for each player, so the chance of landing past
# any line can be read off. Count stats with small numbers (pass TD, INT, anytime TD) use a Poisson / yes-no model.
import os, sys, warnings, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as HGR, HistGradientBoostingClassifier as HGC
from scipy.stats import poisson
warnings.filterwarnings('ignore')
HOLISTIC_VERSION = '1.0'
N = os.environ.get('FORM_NFL_DIR', '/tmp/form_nfl') + '/'
Q = [.05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95]
POIS = {'pass TD', 'INT', 'anytime TD'}
BIN = set()
KEEP = lambda F: {
    'pass yds': F.attempts_avg >= 10, 'pass att': F.attempts_avg >= 10, 'completions': F.attempts_avg >= 10,
    'pass TD': F.attempts_avg >= 10, 'INT': F.attempts_avg >= 10,
    'rush att': F.carries_avg >= 1, 'rush yds': F.carries_avg >= 1,
    'receptions': F.targets_avg >= 1, 'rec yds': F.targets_avg >= 1,
    'rush+rec yds': (F.carries_avg + F.targets_avg) >= 2, 'anytime TD': F.pos.between(1, 3)}

def feats(F):
    drop = {'key', 'player_id', 'player_display_name', 'position', 'team', 'opponent_team', 'game_id', 'pg', 'name', 'week'}
    return [c for c in F.columns if c not in drop and not c.startswith('y_') and F[c].dtype.kind in 'fiub']

def fit(X, y, stat, q=None):
    kw = dict(max_iter=250, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, random_state=7)
    if stat in BIN: return HGC(**kw).fit(X, y > 0)
    if stat in POIS: return HGR(loss='poisson', **kw).fit(X, y)
    return HGR(loss='quantile', quantile=q, **kw).fit(X, y)

class StatModel:
    def __init__(self, stat, X, y):
        self.stat = stat
        if stat in BIN or stat in POIS: self.m = [fit(X, y, stat)]
        else: self.m = [fit(X, y, stat, q) for q in Q]
    def quantiles(self, X):
        return np.sort(np.column_stack([m.predict(X) for m in self.m]), axis=1)
    def median(self, X):
        if self.stat in BIN: return self.m[0].predict_proba(X)[:, 1]
        if self.stat in POIS: return self.m[0].predict(X)
        return self.quantiles(X)[:, Q.index(.5)]
    def p_at_least(self, X, t):
        """P(stat >= t) for each row; t can be an array. Stats are whole numbers, so >= t means > t - 0.5."""
        t = np.broadcast_to(np.asarray(t, float), (len(X),))
        if self.stat in BIN:
            p1 = self.m[0].predict_proba(X)[:, 1]
            return np.where(t <= 0, 1.0, np.where(t <= 1, p1, p1 * 0.18))   # 2+ TDs: share of TD games with 2+ (2026 rate)
        if self.stat in POIS:
            lam = np.clip(self.m[0].predict(X), 1e-3, None)
            return poisson.sf(np.ceil(t) - 1, lam)
        qs = self.quantiles(X); x = t - 0.5; out = np.empty(len(X))
        for i in range(len(X)):
            cdf = np.interp(x[i], qs[i], Q, left=0.02, right=0.98)
            out[i] = 1 - cdf
        return out

def spread(q):
    """robust width of the predicted range (q10..q90 of a normal is 2.56 sd)"""
    return np.maximum((q[:, Q.index(.9)] - q[:, Q.index(.1)]) / 2.56, 1.0)

def walk_forward(F, weeks, stats=None):
    """Train on weeks < k, test week k. For quantile stats, also keep each test row's z = (actual - median) / spread:
    the chance for a later week is read from these earlier out-of-sample misses, which keeps it honest (calibrated)."""
    cols = feats(F); keep = KEEP(F); res = {}; models = {}
    for stat in stats or list(keep):
        D = F[keep[stat]]
        parts = []
        for k in weeks:
            tr, te = D[D.week < k], D[D.week == k]
            if len(te) == 0 or len(tr) < 150: continue
            m = StatModel(stat, tr[cols], tr['y_' + stat])
            models[(stat, k)] = m
            if stat in POIS or stat in BIN:
                parts.append(te.assign(h_med=m.median(te[cols])))
            else:
                q = m.quantiles(te[cols]); med = q[:, Q.index(.5)]; sp = spread(q)
                parts.append(te.assign(h_med=med, h_sp=sp, h_z=(te['y_' + stat].values - med) / sp))
        if parts: res[stat] = pd.concat(parts)
        print('  fit', stat, sum(len(p) for p in parts), 'test rows', flush=True)
    return res, models, cols

def p_at_least_oos(R, stat, week, rows, t):
    """P(stat >= t) for test rows of `week`, using out-of-sample z from weeks before `week` (needs 200+)."""
    t = np.asarray(t, float)
    if stat in POIS or stat in BIN or 'h_z' not in R: return None
    pool = R.loc[R.week < week, 'h_z'].dropna().values
    if len(pool) < 200: return None
    pool = np.sort(pool)
    x = (t - 0.5 - rows.h_med.values) / rows.h_sp.values
    return 1 - np.searchsorted(pool, x, side='right') / len(pool)
