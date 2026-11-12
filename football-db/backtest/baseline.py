#!/usr/bin/env python3
"""Baseline NFL game model with walk-forward backtest (football data only, no market fields).
Models: M1 Elo (MOV, carryover, adaptive HFA); M2 SRS-style weighted ridge; M3 = mean(M1,M2) + rest + injury adj
(weights fit on prior seasons only); EP = current /workspace/football/elo_pick.py elo_table (read-only import).
Run: /workspace/analysis_env/bin/python baseline.py   (about 1-2 min). Outputs in this folder."""
import os, sys, re, json, importlib.util, time
import numpy as np, pandas as pd, duckdb
from scipy.stats import norm
from scipy.optimize import minimize_scalar
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
FB = '/workspace/football'; R11 = '/workspace/r11data'
SCHED = f'{FB}/sched.csv'
# ---- market guard (reuse the football-only check's pattern) ----
spec = importlib.util.spec_from_file_location('nmg', '/workspace/football-db/no_market_guard.py')
nmg = importlib.util.module_from_spec(spec); spec.loader.exec_module(nmg)
def assert_clean(df, name):
    bad = [c for c in df.columns if nmg.banned(c)]
    assert not bad, f'{name} has banned columns {bad}'
KEEP = ['game_id', 'season', 'game_type', 'week', 'gameday', 'gametime', 'away_team', 'away_score', 'home_team',
        'home_score', 'location', 'result', 'total', 'overtime', 'away_rest', 'home_rest', 'roof', 'away_qb_id', 'home_qb_id']
raw = pd.read_csv(SCHED)
S = raw[[c for c in KEEP if c in raw.columns]].copy(); del raw          # market columns dropped on load
assert_clean(S, 'schedule')
S = S[S.season >= 2002].copy()
S['dt'] = pd.to_datetime(S.gameday + ' ' + S.gametime.fillna('13:00'))
S = S.sort_values(['dt', 'game_id']).reset_index(drop=True)
S['neu'] = S.location.eq('Neutral')
S['done'] = S.home_score.notna() & S.away_score.notna()
S['margin'] = S.home_score - S.away_score; S['tot'] = S.home_score + S.away_score
FR = {'OAK': 'LV', 'SD': 'LAC', 'STL': 'LA'}                       # franchise continuity for ratings
S['hk'] = S.home_team.replace(FR); S['ak'] = S.away_team.replace(FR)
TEAMS = sorted(set(S.hk) | set(S.ak)); TI = {t: i for i, t in enumerate(TEAMS)}; NT = len(TEAMS)
# adaptive HFA: mean home margin over prior 3 seasons (non-neutral, completed); 2.5 if none
hm = S[S.done & ~S.neu].groupby('season').margin.agg(['sum', 'count'])
def hfa_for(s):
    p = hm[(hm.index >= s - 3) & (hm.index < s)]
    return p['sum'].sum() / p['count'].sum() if len(p) else 2.5
HFA = {s: hfa_for(s) for s in S.season.unique()}
S['hfa'] = np.where(S.neu, 0.0, S.season.map(HFA))

# ---------------- M1: Elo ----------------
def elo_run(K=20, C=0.67, KP=0.05):
    r = {}; o = {}; dd = {}; last = {}; mu = 44.0; D = []; PT = []
    for g in S.itertuples(index=False):
        h, a, sn = g.hk, g.ak, g.season
        for t in (h, a):
            if last.get(t) != sn:
                r[t] = 1500 + C * (r.get(t, 1500) - 1500); o[t] = C * o.get(t, 0); dd[t] = C * dd.get(t, 0); last[t] = sn
        d = r[h] - r[a] + 25 * g.hfa; D.append(d)
        ph = mu / 2 + o[h] - dd[a] + g.hfa / 2; pa = mu / 2 + o[a] - dd[h] - g.hfa / 2; PT.append(ph + pa)
        if not g.done: continue
        m = g.margin; p = 1 / (1 + 10 ** (-d / 400)); w = 1.0 if m > 0 else (0.0 if m < 0 else 0.5)
        wd = d if m > 0 else -d
        mult = np.log(abs(m) + 1) * 2.2 / (wd * 0.001 + 2.2)
        r[h] += K * mult * (w - p); r[a] -= K * mult * (w - p)
        eh = g.home_score - ph; ea = g.away_score - pa
        o[h] += KP * eh; dd[a] -= KP * eh; o[a] += KP * ea; dd[h] -= KP * ea
        mu += 0.004 * (g.tot - mu)
    return np.array(D), np.array(PT)
TUNE = (S.season >= 2005) & (S.season <= 2011) & S.done      # tuning window, before any evaluated season
best = None
for K in (10, 15, 20, 25, 30, 40):
    for C in (0.5, 0.6, 0.67, 0.75, 0.85):
        D, _ = elo_run(K, C)
        e = ((D[TUNE] / 25 - S.margin[TUNE]) ** 2).mean()
        if best is None or e < best[0]: best = (e, K, C)
K1, C1 = best[1], best[2]
bestp = None
for KP in (0.02, 0.03, 0.05, 0.08):
    _, PT = elo_run(K1, C1, KP); e = ((PT[TUNE] - S.tot[TUNE]) ** 2).mean()
    if bestp is None or e < bestp[0]: bestp = (e, KP)
KP1 = bestp[1]
S['m1_d'], S['m1_tot'] = elo_run(K1, C1, KP1)

# ---------------- M2: SRS-style weighted ridge ----------------
def ridge_run(hl=120, lam=5, lam_t=5, window=700, seasons=None):
    dates = S.dt.dt.normalize(); out_m = np.full(len(S), np.nan); out_t = np.full(len(S), np.nan)
    done = S[S.done]; dn = done.dt.dt.normalize().values.astype('datetime64[us]')
    hi = done.hk.map(TI).values; ai = done.ak.map(TI).values; mg = done.margin.values
    hs = done.home_score.values; as_ = done.away_score.values; hf = (~done.neu).values.astype(float)
    hfa_s = done.hfa.values
    idx_all = np.arange(len(S)) if seasons is None else np.where(S.season.isin(seasons))[0]
    for day, grp in pd.Series(idx_all).groupby(dates.values[idx_all]):
        day = np.datetime64(day, "us")
        sel = (dn < day) & (dn >= day - np.timedelta64(window, 'D'))
        n = sel.sum()
        if n < 40: continue
        age = (day - dn[sel]) / np.timedelta64(1, 'D'); w = 0.5 ** (age / hl)
        X = np.zeros((n, NT + 1)); rr = np.arange(n)
        X[rr, hi[sel]] = 1; X[rr, ai[sel]] -= 1; X[:, NT] = hf[sel]
        P = np.eye(NT + 1) * lam; P[NT, NT] = 0
        b = np.linalg.solve(X.T @ (X * w[:, None]) + P, X.T @ (w * mg[sel]))
        # totals: 2n rows, cols intercept, home, off(NT), def(NT)
        Z = np.zeros((2 * n, 2 + 2 * NT)); Z[:, 0] = 1
        Z[rr, 1] = hf[sel]; Z[rr, 2 + hi[sel]] = 1; Z[rr, 2 + NT + ai[sel]] = 1
        Z[n + rr, 2 + ai[sel]] = 1; Z[n + rr, 2 + NT + hi[sel]] = 1
        y = np.r_[hs[sel], as_[sel]]; ww = np.r_[w, w]
        Q = np.eye(2 + 2 * NT) * lam_t; Q[0, 0] = Q[1, 1] = 0
        c = np.linalg.solve(Z.T @ (Z * ww[:, None]) + Q, Z.T @ (ww * y))
        for j in grp.values:
            g = S.iloc[j]; h, a = TI[g.hk], TI[g.ak]; isn = 0.0 if g.neu else 1.0
            out_m[j] = b[h] - b[a] + b[NT] * isn
            out_t[j] = 2 * c[0] + c[1] * isn + c[2 + h] + c[2 + NT + a] + c[2 + a] + c[2 + NT + h]
    return out_m, out_t
tm = S.season.between(2005, 2011)
best2 = None
for hl in (60, 120, 200, 365):
    for lam in (1, 3, 10, 30):
        m, t = ridge_run(hl, lam, lam, seasons=range(2005, 2012))
        ok = TUNE & ~np.isnan(m)
        e = ((m[ok] - S.margin[ok]) ** 2).mean(); et = ((t[ok] - S.tot[ok]) ** 2).mean()
        if best2 is None or e < best2[0]: best2 = (e, hl, lam)
HL2, LAM2 = best2[1], best2[2]
best2t = None
for lt in (1, 3, 10, 30, 100):
    _, t = ridge_run(HL2, LAM2, lt, seasons=range(2005, 2012)); ok = TUNE & ~np.isnan(t)
    e = ((t[ok] - S.tot[ok]) ** 2).mean()
    if best2t is None or e < best2t[0]: best2t = (e, lt)
LT2 = best2t[1]
S['m2_margin'], S['m2_tot'] = ridge_run(HL2, LAM2, LT2)

# ---------------- EP: current elo_pick.py (read-only import) ----------------
spec = importlib.util.spec_from_file_location('elo_pick_ro', f'{FB}/elo_pick.py')
ep = importlib.util.module_from_spec(spec); spec.loader.exec_module(ep)
E = ep.elo_table(path=SCHED)[['game_id', 'pm', 'pt']].rename(columns={'pm': 'ep_margin', 'pt': 'ep_tot'})
S = S.merge(E, on='game_id', how='left')

# ---------------- injury + rest features (pre-kickoff) ----------------
inj = []
for s in range(2009, 2027):
    f = f'{R11}/inj_{s}.parquet'
    if os.path.exists(f):
        d = pd.read_parquet(f); d['season'] = s; inj.append(d)
I = pd.concat(inj, ignore_index=True); assert_clean(I, 'injuries')
I = I[I.report_status.isin(['Out', 'Doubtful', 'Questionable'])].copy()
I['week'] = I.week.astype(int); I['season'] = I.season.astype(int)
# team-game rows with kickoff and previous-game starting QB (from that team's PRIOR game only)
tg = pd.concat([S[['game_id', 'season', 'week', 'dt', 'home_team', 'hk', 'home_qb_id']].rename(columns={'home_team': 'team', 'hk': 'fk', 'home_qb_id': 'qb'}).assign(home=1),
                S[['game_id', 'season', 'week', 'dt', 'away_team', 'ak', 'away_qb_id']].rename(columns={'away_team': 'team', 'ak': 'fk', 'away_qb_id': 'qb'}).assign(home=0)])
tg = tg.sort_values(['fk', 'dt']).reset_index(drop=True)
tg['prev_qb'] = tg.groupby('fk').qb.shift(1)                     # starter of previous game (known pre-kickoff)
kick_utc = tg.dt.dt.tz_localize('America/New_York', ambiguous='NaT', nonexistent='shift_forward').dt.tz_convert('UTC')
tg['kick_utc'] = kick_utc
J = I.merge(tg[['season', 'week', 'team', 'game_id', 'prev_qb', 'kick_utc', 'home']], on=['season', 'week', 'team'], how='inner')
n_match = len(J); n_inj = len(I)
if 'date_modified' in J:
    dm = pd.to_datetime(J.date_modified, utc=True)
    late = dm.notna() & (dm > J.kick_utc)
    n_late = int(late.sum()); n_dated = int(dm.notna().sum()); J = J[~late]
else:
    n_late = 0; n_dated = 0
OD = J.report_status.isin(['Out', 'Doubtful'])
GRP = {'OL': ['T', 'G', 'C', 'OT', 'OG', 'OL'], 'WRTE': ['WR', 'TE'], 'RB': ['RB', 'FB'],
       'DL': ['DE', 'DT', 'NT', 'DL'], 'LB': ['LB', 'ILB', 'OLB', 'MLB'], 'DB': ['CB', 'S', 'SS', 'FS', 'DB', 'SAF']}
J['qb_out'] = (OD & (J.gsis_id == J.prev_qb)).astype(int)
J['qb_q'] = ((J.report_status == 'Questionable') & (J.gsis_id == J.prev_qb)).astype(int)
for k, v in GRP.items(): J[k] = (OD & J.position.isin(v)).astype(int)
FE = ['qb_out', 'qb_q'] + list(GRP)
F = J.groupby(['game_id', 'home'])[FE].sum().clip(upper=None).reset_index()
F['qb_out'] = F.qb_out.clip(upper=1); F['qb_q'] = F.qb_q.clip(upper=1)
Fh = F[F.home == 1].drop(columns='home').add_prefix('h_').rename(columns={'h_game_id': 'game_id'})
Fa = F[F.home == 0].drop(columns='home').add_prefix('a_').rename(columns={'a_game_id': 'game_id'})
S = S.merge(Fh, on='game_id', how='left').merge(Fa, on='game_id', how='left')
for c in FE: S['h_' + c] = S['h_' + c].fillna(0); S['a_' + c] = S['a_' + c].fillna(0)
has_rep = S.game_id.isin(J.game_id.unique())
S['inj_covered'] = has_rep
S['rest_d'] = (S.home_rest - S.away_rest).clip(-7, 7).fillna(0)

# ---------------- walk-forward calibration and adjustments (prior seasons only) ----------------
def probit_a(m, y):
    ok = ~np.isnan(m) & ~np.isnan(y)
    f = lambda a: -np.sum(y[ok] * norm.logcdf(a * m[ok]) + (1 - y[ok]) * norm.logcdf(-a * m[ok]))
    return minimize_scalar(f, bounds=(0.01, 0.3), method='bounded').x
S['y'] = np.where(S.margin > 0, 1.0, np.where(S.margin < 0, 0.0, np.nan))
XM = ['rest_d'] + [f'd_{c}' for c in FE]
for c in FE: S[f'd_{c}'] = S['h_' + c] - S['a_' + c]; S[f's_{c}'] = S['h_' + c] + S['a_' + c]
XT = [f's_{c}' for c in FE]
for c in ['m1_margin', 'm1_p', 'm2_p', 'ep_p', 'm3_margin', 'm3_p', 'm3_tot', 'ens_margin', 'ens_p', 'ens_tot']: S[c] = np.nan
W = {}
def ridge_fit(X, y, lam):
    X1 = np.c_[np.ones(len(X)), X]; P = np.eye(X1.shape[1]) * lam; P[0, 0] = 0
    return np.linalg.solve(X1.T @ X1 + P, X1.T @ y)
for s in range(2005, 2027):
    cur = S.season == s; prv = (S.season < s) & (S.season >= 2005) & S.done
    b = (S.m1_d[prv] * S.margin[prv]).sum() / (S.m1_d[prv] ** 2).sum() if s > 2005 else 1 / 25
    S.loc[cur, 'm1_margin'] = b * S.m1_d[cur]
    S.loc[cur, 'ens_margin'] = 0.5 * (S.m1_margin[cur] + S.m2_margin[cur])
    S.loc[cur, 'ens_tot'] = 0.5 * (S.m1_tot[cur] + S.m2_tot[cur])
    if s >= 2009:
        pv = prv & (S.season >= 2009) & S.inj_covered & S.ens_margin.notna()
        if s >= 2010 and pv.sum() > 200:
            wm = ridge_fit(S.loc[pv, XM].values, (S.margin - S.ens_margin)[pv].values, 50)
            wt = ridge_fit(S.loc[pv, XT].values, (S.tot - S.ens_tot)[pv].values, 50)
        else:
            wm = np.zeros(len(XM) + 1); wt = np.zeros(len(XT) + 1)
        W[s] = dict(margin=dict(zip(['icpt'] + XM, wm.round(3))), total=dict(zip(['icpt'] + XT, wt.round(3))), n_train=int(pv.sum()))
        # intercept is NOT applied (HFA already in base); only feature weights
        S.loc[cur, 'm3_margin'] = S.ens_margin[cur] + S.loc[cur, XM].values @ wm[1:]
        S.loc[cur, 'm3_tot'] = S.ens_tot[cur] + S.loc[cur, XT].values @ wt[1:]
for s in range(2006, 2027):
    cur = S.season == s; prv = (S.season < s) & (S.season >= 2005) & S.done
    for k, mc in [('m1_p', 'm1_margin'), ('m2_p', 'm2_margin'), ('ep_p', 'ep_margin'), ('ens_p', 'ens_margin'), ('m3_p', 'm3_margin')]:
        pv = prv & S[mc].notna()
        if pv.sum() < 200: continue
        a = probit_a(S.loc[pv, mc].values, S.loc[pv, 'y'].values)
        S.loc[cur, k] = norm.cdf(a * S.loc[cur, mc])

# ---------------- metrics ----------------
MODELS = {'EP (elo_pick, current)': ('ep_margin', 'ep_p', 'ep_tot'), 'M1 Elo': ('m1_margin', 'm1_p', 'm1_tot'),
          'M2 SRS ridge': ('m2_margin', 'm2_p', 'm2_tot'), 'ENS (M1+M2)/2': ('ens_margin', 'ens_p', 'ens_tot'),
          'M3 ENS+rest+injury': ('m3_margin', 'm3_p', 'm3_tot')}
EV = S[S.done & (S.season >= 2012)].copy()
for mc, pc, tc in MODELS.values(): EV = EV[EV[mc].notna() & EV[pc].notna() & EV[tc].notna()]
def met(d, mc, pc, tc):
    nt = d[d.y.notna()]; p = nt[pc].clip(1e-6, 1 - 1e-6)
    return dict(games=len(d), non_tie=len(nt), acc=((nt[mc] > 0) == (nt.y == 1)).mean(), brier=((p - nt.y) ** 2).mean(),
                logloss=-(nt.y * np.log(p) + (1 - nt.y) * np.log(1 - p)).mean(), mae=(d[mc] - d.margin).abs().mean(),
                rmse=np.sqrt(((d[mc] - d.margin) ** 2).mean()), tot_mae=(d[tc] - d.tot).abs().mean())
SETS = {'2012-2025 pooled': EV.season.between(2012, 2025), '2026 to date': EV.season == 2026}
rows = []
for sn, m in SETS.items():
    for name, cols in MODELS.items(): rows.append(dict(set=sn, model=name, **met(EV[m], *cols)))
M = pd.DataFrame(rows)
# cluster bootstrap by season-week, paired, diff = model - EP
rng = np.random.default_rng(7); B = 2000; boot = []
for sn, m in SETS.items():
    d = EV[m].copy(); d['cl'] = d.season * 100 + d.week; cls = d.cl.unique(); gi = d.groupby('cl').indices
    nt = d.y.notna().values; yy = d.y.values
    stat = {}
    for name, (mc, pc, tc) in MODELS.items():
        acc = np.where(nt, ((d[mc].values > 0) == (yy == 1)).astype(float), np.nan)
        br = np.where(nt, (d[pc].values - yy) ** 2, np.nan); ae = np.abs(d[mc].values - d.margin.values)
        stat[name] = (acc, br, ae)
    draws = [np.concatenate([gi[c] for c in rng.choice(cls, len(cls))]) for _ in range(B)]
    for name in MODELS:
        if name.startswith('EP'): continue
        for k, lab in enumerate(['acc', 'brier', 'margin_mae']):
            diff = stat[name][k] - stat['EP (elo_pick, current)'][k]
            pt = np.nanmean(diff); bs = np.array([np.nanmean(diff[ix]) for ix in draws])
            lo, hi = np.percentile(bs, [2.5, 97.5])
            boot.append(dict(set=sn, model=name, metric=lab, diff_vs_EP=pt, ci_lo=lo, ci_hi=hi,
                             excludes_zero=bool(lo > 0 or hi < 0), clusters=len(cls)))
BT = pd.DataFrame(boot)
# calibration (pooled 2012-2025), buckets of home win prob
cal = []
d = EV[SETS['2012-2025 pooled'] & EV.y.notna()]
bins = np.linspace(0, 1, 11)
for name, (mc, pc, tc) in MODELS.items():
    b = pd.cut(d[pc], bins, include_lowest=True)
    g = d.groupby(b, observed=True).agg(n=('y', 'size'), mean_p=(pc, 'mean'), home_win=('y', 'mean')).reset_index()
    g['model'] = name; g['bucket'] = g[pc].astype(str); cal.append(g.drop(columns=pc))
CAL = pd.DataFrame(pd.concat(cal))
# live-model comparison on the 89 graded 2026 games in triplet_backtest_picks_20261026.csv (home margin preds)
LV = None
fp = f'{FB}/backtest/triplet_backtest_picks_20261026.csv'
if os.path.exists(fp):
    P = pd.read_csv(fp); assert_clean(P, 'triplet picks')
    P = P[P.cat.isin(['margin', 'total'])].copy(); P['pred'] = pd.to_numeric(P.pred, errors='coerce')
    P = P.pivot_table(index=['wk', 'game'], columns='cat', values='pred', aggfunc='first').reset_index()
    P[['a', 'h']] = P.game.str.split('@', expand=True); P['a'] = P.a.replace({'LAR': 'LA'}); P['h'] = P.h.replace({'LAR': 'LA'})
    P['week'] = P.wk.str.extract(r'W(\d+)')[0].astype(int)
    x = EV[EV.season == 2026].merge(P.rename(columns={'margin': 'live_margin', 'total': 'live_tot'}),
                                     left_on=['away_team', 'home_team', 'week'], right_on=['a', 'h', 'week'], how='inner')
    x['blend_margin'] = 0.85 * x.live_margin + 0.15 * x.ep_margin
    x = x[x.y.notna()]
    r = []
    for name, mc, tc in [('LIVE model (harness)', 'live_margin', 'live_tot'), ('LIVE + .15 Elo blend (published rule)', 'blend_margin', 'live_tot'),
                         ('EP (elo_pick, current)', 'ep_margin', 'ep_tot'), ('M1 Elo', 'm1_margin', 'm1_tot'), ('M2 SRS ridge', 'm2_margin', 'm2_tot'),
                         ('ENS (M1+M2)/2', 'ens_margin', 'ens_tot'), ('M3 ENS+rest+injury', 'm3_margin', 'm3_tot')]:
        r.append(dict(model=name, games=len(x), wins=int(((x[mc] > 0) == (x.y == 1)).sum()), acc=((x[mc] > 0) == (x.y == 1)).mean(),
                      margin_mae=(x[mc] - x.margin).abs().mean(), total_mae=(x[tc] - x.tot).abs().mean()))
    LV = pd.DataFrame(r)
# ---------------- outputs ----------------
OUTC = ['game_id', 'season', 'game_type', 'week', 'gameday', 'away_team', 'home_team', 'away_score', 'home_score', 'margin', 'tot',
        'neu', 'hfa', 'rest_d', 'inj_covered'] + [f'{p}_{c}' for p in 'ha' for c in FE] + \
       ['ep_margin', 'ep_p', 'ep_tot', 'm1_margin', 'm1_p', 'm1_tot', 'm2_margin', 'm2_p', 'm2_tot', 'ens_margin', 'ens_p', 'ens_tot', 'm3_margin', 'm3_p', 'm3_tot']
PR = S[S.season >= 2012][OUTC].rename(columns={'tot': 'total_points'})
assert_clean(PR, 'predictions'); assert_clean(S, 'model input frame')
PR.to_parquet(f'{HERE}/predictions.parquet', index=False); PR.to_csv(f'{HERE}/predictions.csv', index=False)
M.to_csv(f'{HERE}/metrics.csv', index=False); BT.to_csv(f'{HERE}/bootstrap.csv', index=False); CAL.to_csv(f'{HERE}/calibration.csv', index=False)
if LV is not None: LV.to_csv(f'{HERE}/live_89.csv', index=False)
info = dict(elo=dict(K=K1, carryover=C1, KP=KP1, tune='2005-2011 MSE'), srs=dict(half_life_days=HL2, lam=LAM2, lam_tot=LT2, window_days=700),
            inj_rows_used_status=n_inj, inj_rows_matched=n_match, inj_rows_dated=n_dated, inj_rows_dropped_after_kickoff=n_late,
            games_eval=len(EV), eval_inj_covered=float(EV.inj_covered.mean()), weights_by_season=W, runtime_s=round(time.time() - T0, 1))
json.dump(info, open(f'{HERE}/run_info.json', 'w'), indent=1, default=float)
dbp = f'{HERE}/baseline.duckdb'
if os.path.exists(dbp): os.remove(dbp)
con = duckdb.connect(dbp)
for nm, df in [('predictions', PR), ('metrics', M), ('bootstrap', BT), ('calibration', CAL)] + ([('live_89', LV)] if LV is not None else []):
    con.register('t', df); con.execute(f'create table {nm} as select * from t'); con.unregister('t')
con.close()
print(json.dumps({k: v for k, v in info.items() if k != 'weights_by_season'}, default=float))
pd.set_option('display.width', 200)
print(M.round(4).to_string()); print(BT.round(4).to_string());
if LV is not None: print(LV.round(3).to_string())
