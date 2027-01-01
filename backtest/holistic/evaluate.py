# Holistic model v1.0 evaluation: week-by-week walk-forward vs our current model.
#  1) projection error on our graded lines (football-results weeks 12-17)
#  2) Kalshi legs we actually traded (private file, optional): side hit rate, calibration, P&L per contract
#  3) SHAP: which features and feature pairs drive the model (final fit on all weeks)
import os, sys, re, glob, json, csv, argparse, collections as C, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import features as FE, model as MO
ap = argparse.ArgumentParser()
ap.add_argument('--results', default='football/results'); ap.add_argument('--legs', default='')
ap.add_argument('--first', type=int, default=6); ap.add_argument('--shap', type=int, default=600)
ap.add_argument('--stats', default='')
a = ap.parse_args()
pkl = MO.N + 'holistic_feat.pkl'
F = pd.read_pickle(pkl) if os.path.exists(pkl) else FE.build()
weeks = list(range(a.first, int(F.week.max()) + 1))
stats = [s for s in a.stats.split(',') if s] or None
print(f'# Holistic model v{MO.HOLISTIC_VERSION}: {len(F)} player-weeks, {len(MO.feats(F))} features, test weeks {weeks[0]}-{weeks[-1]}')
res, models, cols = MO.walk_forward(F, weeks, stats)
norm = FE.norm

# ---- 1) our graded lines
print('\n## 1. Projection error vs our model (graded lines, same players, walk-forward)')
ours = []
for f in sorted(glob.glob(a.results + '/week*/grades_lines.csv')):
    for x in csv.DictReader(open(f)):
        if x['status'] != 'ok' or x['stat'] not in res: continue
        try: ours.append(dict(week=int(x['game_id'].split('_')[1]), team=x['team'], name=norm(x['player']), stat=x['stat'], our=float(x['prediction'])))
        except ValueError: pass
O = pd.DataFrame(ours).drop_duplicates(['week', 'team', 'name', 'stat'])
print('stat | lines | MAE ours | MAE holistic | MAE average of both | holistic closer')
tot = C.Counter()
J_all = []
for s, R in res.items():
    J = O[O.stat == s].merge(R[['week', 'team', 'name', 'h_med', 'y_' + s]], on=['week', 'team', 'name'])
    if not len(J): continue
    y = J['y_' + s]; J['avg'] = (J.our + J.h_med) / 2
    e1, e2, e3 = (J.our - y).abs(), (J.h_med - y).abs(), (J.avg - y).abs()
    print(f'{s} | {len(J)} | {e1.mean():.2f} | {e2.mean():.2f} | {e3.mean():.2f} | {(e2 < e1).mean():.0%}')
    J_all.append(J.assign(e_our=e1 / y.std(), e_h=e2 / y.std()))
if J_all:
    J = pd.concat(J_all)
    print('by week (error in stat-sized units, lower is better): ' + ', '.join(f'w{w} ours {g.e_our.mean():.3f} holistic {g.e_h.mean():.3f}' for w, g in J.groupby('week')))

# ---- 2) Kalshi legs
if a.legs and os.path.exists(a.legs):
    L = pd.DataFrame(json.load(open(a.legs)))
    L = L[L.stat.isin(res) & (L.get('paper', '0').astype(str) != '1')].copy()   # live legs only
    L['week'] = L.wk.astype(int); L['name'] = L.player.map(norm); L['thr'] = L.thr.astype(float)
    L['cur_p'] = pd.to_numeric(L.model_p, errors='coerce'); L['ask'] = pd.to_numeric(L.ask, errors='coerce')
    L = L.groupby(['week', 'team', 'name', 'stat', 'side', 'thr'], as_index=False).agg(cur_p=('cur_p', 'mean'), ask=('ask', 'mean'), n=('ask', 'size'))
    out = []
    for (s, w), g in L.groupby(['stat', 'week']):
        m = models.get((s, w))
        if m is None: continue
        R = res[s]; R = R[R.week == w]
        J = g.merge(R[['team', 'name', 'y_' + s] + [c for c in ('h_med', 'h_sp') if c in R] + cols], on=['team', 'name'])
        if not len(J): continue
        pge = MO.p_at_least_oos(res[s], s, w, J, J.thr.values)
        if pge is None: pge = m.p_at_least(J[cols], J.thr.values)
        J['h_p'] = np.where(J.side == 'over', pge, 1 - pge)
        y = J['y_' + s]; J['hit'] = np.where(J.side == 'over', y >= J.thr, y < J.thr)
        out.append(J[['week', 'team', 'name', 'stat', 'side', 'thr', 'cur_p', 'ask', 'n', 'h_p', 'hit']])
    K = pd.concat(out); K = K[K.cur_p.notna()]
    K['bl_p'] = (K.cur_p + K.h_p) / 2
    print(f'\n## 2. Kalshi legs we traded ({len(K)} unique lines, weeks {K.week.min()}-{K.week.max()}); hit = stat landed on our side')
    br = lambda p: ((K[p] - K.hit) ** 2).mean()
    print(f'Brier (lower is better): current {br("cur_p"):.4f} | holistic {br("h_p"):.4f} | average of both {br("bl_p"):.4f}')
    print('week | lines | our side hit | holistic agrees: hit | holistic disagrees: hit | holistic picks the side: hit')
    def row(lbl, g):
        ag, dg = g[g.h_p >= .5], g[g.h_p < .5]
        side_hit = np.where(g.h_p >= .5, g.hit, ~g.hit.astype(bool)).mean()
        print(f'{lbl} | {len(g)} | {g.hit.mean():.1%} | {ag.hit.sum()}/{len(ag)} {ag.hit.mean():.1%} | {dg.hit.sum()}/{len(dg)} {dg.hit.mean():.1%} | {side_hit:.1%}')
    for w, g in K.groupby('week'): row(f'w{w}', g)
    row('all', K)
    print('\nby stat | lines | our side hit | holistic agrees hit | disagrees hit')
    for s, g in K.groupby('stat'):
        ag, dg = g[g.h_p >= .5], g[g.h_p < .5]
        print(f'{s} | {len(g)} | {g.hit.mean():.1%} | {ag.hit.sum()}/{len(ag)} | {dg.hit.sum()}/{len(dg)}')
    print('\ncalibration | band | lines | current says | hit | holistic says | hit')
    for p in ('cur_p', 'h_p'):
        K['b'] = pd.cut(K[p], [0, .5, .7, .8, .9, .95, 1.01])
        for b, g in K.groupby('b', observed=True):
            print(f'{p} | {b} | {len(g)} | {g[p].mean():.1%} | {g.hit.mean():.1%}')
    print('\nP&L per $1 contract on our side (hit pays 1 - price, miss loses price), by holistic chance minus price')
    K['edge'] = K.h_p - K.ask; K['pnl'] = np.where(K.hit, 1 - K.ask, -K.ask)
    K['eb'] = pd.cut(K.edge, [-1, -.1, -.03, .03, .1, 1])
    print('edge band | lines | hit | avg price | P&L per contract | by week')
    for b, g in K.groupby('eb', observed=True):
        wk = ' '.join(f'w{w} {x.pnl.sum():+.2f}' for w, x in g.groupby('week'))
        print(f'{b} | {len(g)} | {g.hit.mean():.1%} | {g.ask.mean():.2f} | {g.pnl.mean():+.3f} | {wk}')
    for thr in (.0, .05):
        g = K[(K.h_p - K.ask > thr) & (K.cur_p - K.ask > thr)]
        print(f'both models above price by {thr:.0%}: {len(g)} lines, hit {g.hit.mean():.1%}, P&L per contract {g.pnl.mean():+.3f}, total {g.pnl.sum():+.2f}')
    g = K[(K.h_p >= .8) & (K.cur_p >= .8)]
    print(f'both models >= 80%: {len(g)} lines, hit {g.hit.mean():.1%} ({g.hit.sum()}/{len(g)}), P&L per contract {g.pnl.mean():+.3f}')
    K.drop(columns=['b', 'eb']).to_csv(os.environ.get('HOLISTIC_LEGS_OUT', '/tmp/holistic_legs.csv'), index=False)

# ---- 3) SHAP on a final fit over all weeks
if a.shap:
    try:
        import shap
    except ImportError:
        shap = None
        print('\n## 3. SHAP skipped (pip install shap to see feature combinations)')
    if shap:
        print(f'\n## 3. What drives the model (SHAP, final fit on all weeks, {a.shap} sample rows per stat)')
        keep = MO.KEEP(F)
        for s in (stats or list(keep)):
            D = F[keep[s]]
            m = MO.fit(D[cols], D['y_' + s], s, None if s in MO.POIS else .5)
            S = D[cols].sample(min(a.shap, len(D)), random_state=1)
            ex = shap.TreeExplainer(m)
            sv = np.abs(ex.shap_values(S)).mean(0)
            top = sorted(zip(sv, cols), reverse=True)[:6]
            line = ', '.join(f'{c} {v:.2f}' for v, c in top)
            try:
                iv = ex.shap_interaction_values(S.iloc[:200])
                M = np.abs(iv).mean(0); np.fill_diagonal(M, 0)
                idx = np.dstack(np.unravel_index(np.argsort(-M, axis=None), M.shape))[0]
                pairs, seen = [], set()
                for i, j in idx:
                    if (j, i) in seen: continue
                    seen.add((i, j)); pairs.append(f'{cols[i]} x {cols[j]}')
                    if len(pairs) == 3: break
                line += ' | pairs: ' + '; '.join(pairs)
            except Exception as e:
                line += f' | pairs n/a ({type(e).__name__})'
            print(f'{s}: {line}')
