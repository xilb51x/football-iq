"""ROUND 20 (Nov 26 2026, James OK t222u): walk-forward backtests, run on GitHub Actions only (never the box).
  A  per-player floors/ceilings from the player's own distribution vs the live formula (floor = k x prediction / Poisson; ceiling = prediction + z*sqrt(prediction*s)).
  B  opponent-defense adjustments R15-06 (receiver depth/location vs opponent allowed), R15-07 (RB run direction vs opponent YPC by gap),
     R15-12 (defensive starters out, position-weighted).
Data: nflverse play-by-play + snap counts + players (2021 warm-up only, evaluated 2022-2026 REG). Football metrics only: an explicit column list is read and
no betting/line column is ever loaded (asserted). Pre-kickoff only: every prediction, spread, share and opponent profile uses games strictly before the
graded game; every tuned parameter is chosen on rows from earlier weeks only (weekly walk-forward). Prediction proxy (same as R13/R14 history checks):
trailing mean of the player's last 8 active games (8+ offensive snaps), at least 3. Trial counts (R-01) are written to the results.
Outputs (OUT dir): r20_results.json, R20_RESULTS.md."""
import os, re, json, sys, time, urllib.request, io
import numpy as np, pandas as pd
from scipy.stats import poisson
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'; os.makedirs(OUT, exist_ok=True)
YEARS = [2021, 2022, 2023, 2024, 2025, 2026]; EVAL = [2022, 2023, 2024, 2025, 2026]; HELD = [2023, 2024, 2025, 2026]
REL = 'https://github.com/nflverse/nflverse-data/releases/download'
BAN = re.compile(r'spread|total_line|odds|moneyline|vegas|_line$|over_under|implied', re.I)
PC = ['season', 'week', 'season_type', 'game_id', 'posteam', 'defteam', 'pass_attempt', 'sack', 'complete_pass', 'passing_yards', 'receiving_yards',
      'receiver_player_id', 'passer_player_id', 'rush_attempt', 'rusher_player_id', 'rushing_yards', 'qb_scramble', 'air_yards', 'pass_location',
      'run_location', 'run_gap', 'two_point_attempt']
assert not [c for c in PC if BAN.search(c)], 'betting column requested'
t0 = time.time()
def get(url):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'football-iq-backtest'}), timeout=120).read()
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    raise err
def pbp(y):
    try: return pd.read_parquet(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.parquet')), columns=PC)
    except Exception: return pd.read_csv(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.csv.gz')), compression='gzip', usecols=PC, low_memory=False)
def snaps(y):
    try: d = pd.read_parquet(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.parquet')))
    except Exception: d = pd.read_csv(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.csv')), low_memory=False)
    return d[['game_id', 'season', 'week', 'game_type', 'player', 'pfr_player_id', 'position', 'team', 'opponent', 'offense_snaps', 'defense_snaps', 'defense_pct']]
P = pd.concat([pbp(y) for y in YEARS]); P = P[(P.season_type == 'REG') & (P.two_point_attempt != 1)]
S = pd.concat([snaps(y) for y in YEARS]); S = S[S.game_type == 'REG'].copy()
NORM = {'LAR': 'LA', 'JAC': 'JAX', 'STL': 'LA', 'SD': 'LAC', 'OAK': 'LV', 'WSH': 'WAS', 'GNB': 'GB', 'KAN': 'KC', 'NWE': 'NE', 'NOR': 'NO', 'SFO': 'SF', 'TAM': 'TB', 'LVR': 'LV'}
S['team'] = S.team.replace(NORM); S['opponent'] = S.opponent.replace(NORM)
PL = pd.read_csv(io.BytesIO(get(f'{REL}/players/players.csv')), usecols=['gsis_id', 'pfr_id'], low_memory=False).dropna()
assert not [c for c in list(P.columns) + list(S.columns) if BAN.search(c)]
p2g = dict(zip(PL.pfr_id, PL.gsis_id))
print('data', len(P), 'plays', len(S), 'snap rows', f'{time.time()-t0:.0f}s', flush=True)
P['gkey'] = P.season * 100 + P.week
# ---------------- player-game stats (active = 8+ offensive snaps)
A = S[S.offense_snaps >= 8].copy(); A['gsis'] = A.pfr_player_id.map(p2g); A = A.dropna(subset=['gsis'])
A['gkey'] = A.season * 100 + A.week
pa = P[(P.pass_attempt == 1) & (P.sack != 1)]
qb = pa.groupby(['game_id', 'passer_player_id']).agg(pass_att=('pass_attempt', 'sum'), completions=('complete_pass', 'sum'), pass_yds=('passing_yards', 'sum'))
ru = P[(P.rush_attempt == 1)].groupby(['game_id', 'rusher_player_id']).agg(rush_att=('rush_attempt', 'sum'), rush_yds=('rushing_yards', 'sum'))
tg = P[(P.pass_attempt == 1) & (P.sack != 1) & P.receiver_player_id.notna()]
rc = tg.groupby(['game_id', 'receiver_player_id']).agg(targets=('pass_attempt', 'sum'), receptions=('complete_pass', 'sum'), rec_yds=('receiving_yards', 'sum'))
for d in (qb, ru, rc): d.index.names = ['game_id', 'gsis']
A = A.set_index(['game_id', 'gsis']).join(qb).join(ru).join(rc).reset_index()
for c in ['pass_att', 'completions', 'pass_yds', 'rush_att', 'rush_yds', 'targets', 'receptions', 'rec_yds']: A[c] = A[c].fillna(0)
A['rush_rec_yds'] = A.rush_yds + A.rec_yds
A = A.sort_values(['gsis', 'gkey'], kind='stable').drop_duplicates(['gsis', 'game_id']).reset_index(drop=True)
STATS = {'pass att': 'pass_att', 'completions': 'completions', 'pass yds': 'pass_yds', 'rush att': 'rush_att', 'rush yds': 'rush_yds',
         'receptions': 'receptions', 'rec yds': 'rec_yds', 'rush+rec yds': 'rush_rec_yds'}
YD = {'pass yds', 'rush yds', 'rec yds', 'rush+rec yds'}
g = A.groupby('gsis')
for st, c in list(STATS.items()) + [('targets', 'targets')]:
    A['pred_' + c] = g[c].transform(lambda x: x.shift().rolling(8, min_periods=3).mean())
    A['n_' + c] = g[c].transform(lambda x: x.shift().rolling(16, min_periods=1).count())
    A['sd_' + c] = g[c].transform(lambda x: x.shift().rolling(16, min_periods=3).std())
# prior values (last 16) for empirical quantiles
_PLC = {}
def prior_lists(col):
    if col in _PLC: return _PLC[col]
    out = [None] * len(A); vals = A[col].values; ids = A.gsis.values; buf = {}
    for i in range(len(A)):
        b = buf.setdefault(ids[i], []); out[i] = np.array(b[-16:], float); b.append(vals[i])
    _PLC[col] = out; return out
# selection (pre-game role): who would be published
sel = {'pass att': (A.position == 'QB') & (A.pred_pass_att >= 20), 'completions': (A.position == 'QB') & (A.pred_pass_att >= 20), 'pass yds': (A.position == 'QB') & (A.pred_pass_att >= 20),
       'rush att': A.position.isin(['RB', 'FB']) & (A.pred_rush_att >= 5), 'rush yds': A.position.isin(['RB', 'FB']) & (A.pred_rush_att >= 5),
       'receptions': A.position.isin(['WR', 'TE', 'RB']) & (A.pred_targets >= 2.5), 'rec yds': A.position.isin(['WR', 'TE', 'RB']) & (A.pred_targets >= 2.5),
       'rush+rec yds': A.position.isin(['RB']) & (A.pred_rush_att >= 5)}
TAU = {'completions': .9, 'pass att': .92, 'pass yds': .92, 'rush att': .92, 'rush yds': .75, 'rec yds': .8, 'rush+rec yds': .75}   # live publish_conservative.tau
TAUC = {'pass yds': .88, 'rush att': .9, 'rush yds': .88}   # live publish_triplet.tau_by_cat (default .85)
def rnd(x, st): return (5 * np.round(np.asarray(x, float) / 5)) if st in YD else np.round(np.asarray(x, float))
def floor_fix(f, p, st):
    f = rnd(np.maximum(f, 0), st)
    if st not in YD: f = np.where(p >= 1, np.maximum(f, 1), f)
    return np.minimum(f, rnd(p, st))   # never above the published prediction (live rule)
def ceil_fix(c, p, st):
    c = rnd(c, st); pr = rnd(p, st)
    if st not in YD: c = np.maximum(c, pr + 1)
    return np.maximum(c, pr)
def wk_prefix(wkidx, M, nw):
    """M rows x G -> prefix sums over weeks strictly before each week: (nw+1) x G"""
    s = np.zeros((nw + 1, M.shape[1])); np.add.at(s, wkidx + 1, M); return np.cumsum(s, axis=0)
def summarize(rows_season, hit, ratio_num, ratio_den, mask):
    out = {}
    for y in EVAL:
        m = mask & (rows_season == y)
        if m.sum() == 0: continue
        out[y] = dict(n=int(m.sum()), hit=float(hit[m].mean()), ratio=float(ratio_num[m].sum() / max(ratio_den[m].sum(), 1e-9)))
    return out
RES = {'meta': dict(proxy='trailing 8-game mean, >=3 prior active games', tune='weekly walk-forward on all earlier weeks (2021 warm-up rows included), min 300 rows',
                    held_out=HELD, keep_rule='PASS per stat if on every held-out season (2023, 2024, 2025, 2026 W1-11): hit >= control hit - 0.005 AND floor tighter (higher floor/prediction); ceilings: coverage >= control - 0.005 AND lower ceiling/prediction',
                    built=time.strftime('%Y-%m-%d %H:%M %Z')), 'A': {}, 'B': {}, 'trials': {}}
# ================= A: floors / ceilings
KG = np.round(np.arange(0.05, 1.0001, 0.01), 2); ZG = np.round(np.arange(0, 4.01, 0.05), 2); QG = np.round(np.arange(0.0, 0.501, 0.02), 2); QH = np.round(np.arange(0.5, 1.0001, 0.02), 2)
RES['trials']['A'] = dict(control_k=len(KG), A1_z=len(ZG), A2_q=len(QG), ceil_z=len(ZG), A2_qhi=len(QH))
CVPOOL = {}
for st, c in STATS.items():
    w = A[sel[st] & (A.season == 2021) & A['pred_' + c].notna()]
    CVPOOL[st] = float(np.nanmedian(w['sd_' + c] / w['pred_' + c].clip(lower=.5)))
for st, c in STATS.items():
    D = A[sel[st] & A['pred_' + c].notna()].sort_values('gkey', kind='stable'); Ai = D.index; D = D.reset_index(drop=True)
    p = D['pred_' + c].values; a = D[c].values.astype(float); yrs = D.season.values
    wk = pd.factorize(D.gkey, sort=True)[0]; nw = wk.max() + 1
    n = D['n_' + c].fillna(0).values; sd = D['sd_' + c].values
    cvp = np.where(np.isnan(sd), CVPOOL[st], (n * np.nan_to_num(sd / np.maximum(p, .5)) + 6 * CVPOOL[st]) / (n + 6))
    sdp = cvp * p
    if st not in YD: sdp = np.maximum(sdp, np.sqrt(np.maximum(p, .01)))
    full = prior_lists(c); prv = [full[i] for i in A.index.get_indexer(Ai)]   # player's last 16 prior values, aligned to D
    pr = rnd(p, st)
    # control floors (k grid; receptions = live Poisson tau .91 at rounded prediction)
    if st == 'receptions':
        lam = np.maximum(np.round(p), 0.0)
        cf = np.zeros(len(p))
        for i, l in enumerate(lam):
            k_ = 0
            while k_ < l and poisson.sf(k_, l) >= .91: k_ += 1
            cf[i] = k_
        ctrl = floor_fix(cf, p, st); ctrl_hit = (a >= ctrl).astype(float); kpick = None
    else:
        FK = np.stack([floor_fix(k * pr, p, st) for k in KG], 1)   # live: round(k x published median)
        HK = (a[:, None] >= FK).astype(float); PK = wk_prefix(wk, HK, nw); NK = wk_prefix(wk, np.ones((len(a), 1)), nw)[:, 0]
        ctrl = np.zeros(len(a)); kpick = {}
        for wi in range(nw):
            m = wk == wi; hr = PK[wi] / max(NK[wi], 1)
            ok = np.where(hr >= TAU[st])[0]; j = ok.max() if len(ok) else 0
            ctrl[m] = FK[m, j]; kpick[wi] = float(KG[j])
        ctrl_hit = (a >= ctrl).astype(float)
    CH = wk_prefix(wk, ctrl_hit[:, None], nw)[:, 0]; NN = wk_prefix(wk, np.ones((len(a), 1)), nw)[:, 0]
    target = CH / np.maximum(NN, 1)   # control's own hit rate on the tuning weeks
    # candidates
    F1 = np.stack([floor_fix(p - z * sdp, p, st) for z in ZG], 1)
    qv = np.stack([np.quantile(v, QG) / max(v.mean(), .5) if len(v) else np.full(len(QG), np.nan) for v in prv])
    F2 = np.stack([floor_fix(p * np.nan_to_num(qv[:, j], nan=0.0), p, st) for j in range(len(QG))], 1)
    def tuned(F, tight_first):
        H = (a[:, None] >= F).astype(float); PH = wk_prefix(wk, H, nw); out = np.zeros(len(a))
        for wi in range(nw):
            m = wk == wi; hr = PH[wi] / max(NN[wi], 1)
            ok = np.where(hr >= target[wi] - 1e-12)[0]
            j = (ok.min() if tight_first else ok.max()) if len(ok) else (F.shape[1] - 1 if tight_first else 0)
            out[m] = F[m, j]; JS[wi] = int(j)
        return out
    JS = {}; f1 = tuned(F1, True); JS1 = JS; JS = {}      # smallest z reaching control's tuning hit
    f2 = tuned(F2, False); JS2 = JS                        # highest quantile reaching it
    wkyear = pd.Series(yrs).groupby(wk).first()
    RES.setdefault('A_params', {})[st] = dict(
        A1_z_last=float(ZG[JS1[nw - 1]]), A2_q_last=float(QG[JS2[nw - 1]]),
        A2_q_by_week_2026=[float(QG[JS2[w_]]) for w_ in range(nw) if wkyear[w_] == 2026],
        A1_z_by_week_2026=[float(ZG[JS1[w_]]) for w_ in range(nw) if wkyear[w_] == 2026],
        target_last=float(target[wk == nw - 1][0]), cvpool=float(CVPOOL[st]))
    valid = NN[wk] >= 300
    res = {}
    for lab, f in (('control (live formula, refit)', ctrl), ('A1 own spread (method b, shrunk CV)', f1), ('A2 own game-log quantile', f2)):
        res[lab] = summarize(yrs, (a >= f).astype(float), f, p, valid)
    # ceilings
    s_ = 10.0 if st in YD else 1.0
    taucc = TAUC.get(st, .85)
    C0 = np.stack([ceil_fix(pr + z * np.sqrt(np.maximum(pr, 0) * s_), p, st) for z in ZG], 1)
    HC = (a[:, None] <= C0).astype(float); PC0 = wk_prefix(wk, HC, nw); cc = np.zeros(len(a))
    for wi in range(nw):
        m = wk == wi; hr = PC0[wi] / max(NN[wi], 1); ok = np.where(hr >= taucc)[0]; cc[m] = C0[m, ok.min() if len(ok) else len(ZG) - 1]
    ctgt = wk_prefix(wk, (a <= cc).astype(float)[:, None], nw)[:, 0] / np.maximum(NN, 1)
    C1 = np.stack([ceil_fix(p + z * sdp, p, st) for z in ZG], 1)
    qh = np.stack([np.quantile(v, QH) / max(v.mean(), .5) if len(v) else np.full(len(QH), np.nan) for v in prv])
    C2 = np.stack([ceil_fix(p * np.nan_to_num(qh[:, j], nan=3.0), p, st) for j in range(len(QH))], 1)
    def tunedc(C):
        H = (a[:, None] <= C).astype(float); PH = wk_prefix(wk, H, nw); out = np.zeros(len(a))
        for wi in range(nw):
            m = wk == wi; hr = PH[wi] / max(NN[wi], 1); ok = np.where(hr >= ctgt[wi] - 1e-12)[0]
            out[m] = C[m, ok.min() if len(ok) else C.shape[1] - 1]
        return out
    c1 = tunedc(C1); c2 = tunedc(C2)
    resc = {}
    for lab, cv in (('control (live formula, refit)', cc), ('A1 own spread', c1), ('A2 own game-log quantile', c2)):
        resc[lab] = summarize(yrs, (a <= cv).astype(float), cv, p, valid)
    RES['A'][st] = dict(floor=res, ceiling=resc, rows=int(valid.sum()), cv_pool_2021=CVPOOL[st], last_control_k=(kpick[nw - 1] if kpick else 'Poisson tau .91'))
    print('A', st, int(valid.sum()), f'{time.time()-t0:.0f}s', flush=True)
# ================= B: opponent defense
# R15-06 receiver buckets
tg = tg.copy(); tg['gkey'] = tg.season * 100 + tg.week
tg['deep'] = np.where(tg.air_yards.fillna(0) >= 15, 'deep', 'short'); tg['bk'] = tg.deep + '_' + tg.pass_location.fillna('middle')
BK = sorted(tg.bk.unique())
dd = tg.groupby(['defteam', 'gkey', 'bk']).agg(t=('pass_attempt', 'sum'), y=('receiving_yards', 'sum'), c=('complete_pass', 'sum')).unstack('bk').fillna(0)
dd.columns = [f'{a_}_{b_}' for a_, b_ in dd.columns]; dd = dd.reset_index().sort_values('gkey')
cols = [c for c in dd.columns if c not in ('defteam', 'gkey')]
dd[cols] = dd.groupby('defteam')[cols].transform(lambda x: x.shift().rolling(8, min_periods=1).sum())
lg = tg.groupby(['gkey', 'bk']).agg(t=('pass_attempt', 'sum'), y=('receiving_yards', 'sum'), c=('complete_pass', 'sum')).unstack('bk').fillna(0)
lg.columns = [f'{a_}_{b_}' for a_, b_ in lg.columns]; lg = lg.sort_index().cumsum().shift().fillna(0)
GRID = A[['gsis', 'gkey']].drop_duplicates()
rr = GRID.merge(tg.groupby(['receiver_player_id', 'gkey', 'bk']).size().unstack('bk').fillna(0).reset_index().rename(columns={'receiver_player_id': 'gsis'}), on=['gsis', 'gkey'], how='left').fillna(0).sort_values('gkey', kind='stable')
rr[BK] = rr.groupby('gsis')[BK].transform(lambda x: x.shift().rolling(16, min_periods=1).sum())   # every active game counts, targeted or not
# R15-07 rusher buckets
rus = P[(P.rush_attempt == 1) & (P.qb_scramble != 1)].copy(); rus['gkey'] = rus.season * 100 + rus.week
rus['bk'] = np.where(rus.run_location == 'middle', 'middle', rus.run_location.fillna('middle') + '_' + rus.run_gap.fillna('guard'))
RB_ = sorted(rus.bk.unique())
rd = rus.groupby(['defteam', 'gkey', 'bk']).agg(n=('rush_attempt', 'sum'), y=('rushing_yards', 'sum')).unstack('bk').fillna(0)
rd.columns = [f'{a_}_{b_}' for a_, b_ in rd.columns]; rd = rd.reset_index().sort_values('gkey'); rcols = [c for c in rd.columns if c not in ('defteam', 'gkey')]
rd[rcols] = rd.groupby('defteam')[rcols].transform(lambda x: x.shift().rolling(8, min_periods=1).sum())
rl = rus.groupby(['gkey', 'bk']).agg(n=('rush_attempt', 'sum'), y=('rushing_yards', 'sum')).unstack('bk').fillna(0)
rl.columns = [f'{a_}_{b_}' for a_, b_ in rl.columns]; rl = rl.sort_index().cumsum().shift().fillna(0)
rsh = GRID.merge(rus.groupby(['rusher_player_id', 'gkey', 'bk']).size().unstack('bk').fillna(0).reset_index().rename(columns={'rusher_player_id': 'gsis'}), on=['gsis', 'gkey'], how='left').fillna(0).sort_values('gkey', kind='stable')
rsh[RB_] = rsh.groupby('gsis')[RB_].transform(lambda x: x.shift().rolling(16, min_periods=1).sum())
# R15-12 defensive starters out
SD = S[S.defense_snaps.fillna(0) > 0][['season', 'week', 'pfr_player_id', 'team', 'position', 'defense_pct']].copy(); SD['gkey'] = SD.season * 100 + SD.week
POSW_PASS = {'CB': 1.0, 'DB': 1.0, 'S': .6, 'FS': .6, 'SS': .6, 'DE': .8, 'OLB': .8, 'EDGE': .8, 'LB': .3, 'ILB': .3, 'MLB': .3, 'DT': .3, 'NT': .3}
POSW_RUN = {'DT': 1.0, 'NT': 1.0, 'DE': .8, 'LB': .8, 'ILB': .8, 'MLB': .8, 'OLB': .6, 'S': .5, 'SS': .5, 'FS': .3, 'CB': .2, 'DB': .2}
team_games = SD.groupby(['team', 'gkey']).size().reset_index()[['team', 'gkey']].sort_values('gkey')
outw = {}
by_team = {t: d.pivot_table(index='gkey', columns='pfr_player_id', values='defense_pct', aggfunc='max') for t, d in SD.groupby('team')}
pos_of = SD.drop_duplicates('pfr_player_id', keep='last').set_index('pfr_player_id').position.to_dict()
for t, M in by_team.items():
    M = M.sort_index(); vals = M.values; keys = M.index.values
    for i in range(len(keys)):
        lo = max(0, i - 4); prev = vals[lo:i]
        if len(prev) < 2: outw[(t, keys[i])] = (0.0, 0.0); continue
        avg = np.nanmean(np.nan_to_num(prev, nan=0.0), axis=0); starters = np.where((avg >= .5) & (np.sum(~np.isnan(prev), axis=0) >= 2))[0]
        missing = [M.columns[j] for j in starters if np.isnan(vals[i, j])]
        outw[(t, keys[i])] = (sum(POSW_PASS.get(pos_of.get(x, ''), .3) for x in missing), sum(POSW_RUN.get(pos_of.get(x, ''), .3) for x in missing))
A['opp'] = A.opponent
WG = [0, .25, .5, .75, 1.0, 1.5, 2.0]; RES['trials']['B'] = dict(R15_06=len(WG), R15_07=len(WG), R15_12=len(WG))
def mult06(D, kind):
    m = D[['gsis', 'gkey', 'opp']].merge(rr, on=['gsis', 'gkey'], how='left').merge(dd.rename(columns={'defteam': 'opp'}), on=['opp', 'gkey'], how='left')
    L = lg.reindex(D.gkey.values).reset_index(drop=True)
    num = np.zeros(len(D)); den = np.zeros(len(D))
    for b in BK:
        sh = m[b].fillna(0).values
        t_ = m.get(f't_{b}', pd.Series(0, index=m.index)).fillna(0).values; lt = L.get(f't_{b}', pd.Series(0, index=L.index)).fillna(0).values
        v_ = m.get(f'{kind}_{b}', pd.Series(0, index=m.index)).fillna(0).values; lv = L.get(f'{kind}_{b}', pd.Series(0, index=L.index)).fillna(0).values
        lr = lv / np.maximum(lt, 1); orate = (v_ + 30 * lr) / (t_ + 30)
        num += sh * np.where(lr > 0, orate / np.maximum(lr, 1e-9), 1.0); den += sh
    return np.where(den > 0, num / np.maximum(den, 1e-9), 1.0)
def mult07(D):
    m = D[['gsis', 'gkey', 'opp']].merge(rsh, on=['gsis', 'gkey'], how='left').merge(rd.rename(columns={'defteam': 'opp'}), on=['opp', 'gkey'], how='left')
    L = rl.reindex(D.gkey.values).reset_index(drop=True); num = np.zeros(len(D)); den = np.zeros(len(D))
    for b in RB_:
        sh = m[b].fillna(0).values; n_ = m.get(f'n_{b}', pd.Series(0, index=m.index)).fillna(0).values; y_ = m.get(f'y_{b}', pd.Series(0, index=m.index)).fillna(0).values
        ln = L.get(f'n_{b}', pd.Series(0, index=L.index)).fillna(0).values; ly = L.get(f'y_{b}', pd.Series(0, index=L.index)).fillna(0).values
        lr = ly / np.maximum(ln, 1); orate = (y_ + 40 * lr) / (n_ + 40)
        num += sh * np.where(lr > 0, orate / np.maximum(lr, 1e-9), 1.0); den += sh
    return np.where(den > 0, num / np.maximum(den, 1e-9), 1.0)
def mult12(D, side):
    w = np.array([outw.get((o, k), (0.0, 0.0))[0 if side == 'pass' else 1] for o, k in zip(D.opp.values, D.gkey.values)])
    return 1 + 0.03 * w
TESTS = {'R15-06 receiver depth/location vs opponent allowed': {'rec yds': lambda D: mult06(D, 'y'), 'receptions': lambda D: mult06(D, 'c')},
         'R15-07 RB run direction vs opponent YPC by gap': {'rush yds': mult07},
         'R15-12 defensive starters out (position-weighted)': {'pass yds': lambda D: mult12(D, 'pass'), 'completions': lambda D: mult12(D, 'pass'),
                                                               'rec yds': lambda D: mult12(D, 'pass'), 'receptions': lambda D: mult12(D, 'pass'), 'rush yds': lambda D: mult12(D, 'run')}}
for test, stats in TESTS.items():
    RES['B'][test] = {}
    for st, fn in stats.items():
        c = STATS[st]; D = A[sel[st] & A['pred_' + c].notna()].sort_values('gkey', kind='stable').reset_index(drop=True)
        p = D['pred_' + c].values; a = D[c].values.astype(float); yrs = D.season.values
        wk = pd.factorize(D.gkey, sort=True)[0]; nw = wk.max() + 1
        mr = np.clip(fn(D), .75, 1.25)
        PG = np.stack([p * (1 + w * (mr - 1)) for w in WG], 1)
        E = np.abs(PG - a[:, None]); PE = wk_prefix(wk, E, nw); NN = wk_prefix(wk, np.ones((len(a), 1)), nw)[:, 0]
        adj = np.zeros(len(a)); wpick = []
        for wi in range(nw):
            m = wk == wi; j = int(np.argmin(PE[wi])) if NN[wi] >= 300 else 0; adj[m] = PG[m, j]; wpick.append(WG[j])
        valid = NN[wk] >= 300
        # floors with the live formula refit on each prediction set
        def ctrl_floor(pp):
            if st == 'receptions':
                out = np.zeros(len(pp))
                for i, l in enumerate(np.round(pp)):
                    k_ = 0
                    while k_ < l and poisson.sf(k_, l) >= .91: k_ += 1
                    out[i] = k_
                return floor_fix(out, pp, st)
            prr = rnd(pp, st); FK = np.stack([floor_fix(k * prr, pp, st) for k in KG], 1)
            PK = wk_prefix(wk, (a[:, None] >= FK).astype(float), nw); out = np.zeros(len(pp))
            for wi in range(nw):
                m = wk == wi; hr = PK[wi] / max(NN[wi], 1); ok = np.where(hr >= TAU[st])[0]; out[m] = FK[m, ok.max() if len(ok) else 0]
            return out
        f0 = ctrl_floor(p); f1 = ctrl_floor(adj)
        r = {}
        for y in EVAL:
            m = valid & (yrs == y)
            if not m.any(): continue
            r[y] = dict(n=int(m.sum()), mae_control=float(np.abs(p[m] - a[m]).mean()), mae_adj=float(np.abs(adj[m] - a[m]).mean()),
                        floor_hit_control=float((a[m] >= f0[m]).mean()), floor_hit_adj=float((a[m] >= f1[m]).mean()),
                        floor_ratio_control=float(f0[m].sum() / p[m].sum()), floor_ratio_adj=float(f1[m].sum() / p[m].sum()),
                        mult_sd=float(np.std(mr[m])), w_last=float(wpick[wk[m].max()]))
        RES['B'][test][st] = r
        print('B', test[:6], st, f'{time.time()-t0:.0f}s', flush=True)
# ================= verdicts
def vA(d, kind):
    ctl = d['control (live formula, refit)']; out = {}
    for lab, v in d.items():
        if lab.startswith('control'): continue
        ok = True
        for y in HELD:
            if y not in v or y not in ctl: ok = False; continue
            if kind == 'floor': ok &= (v[y]['hit'] >= ctl[y]['hit'] - .005) and (v[y]['ratio'] > ctl[y]['ratio'])
            else: ok &= (v[y]['hit'] >= ctl[y]['hit'] - .005) and (v[y]['ratio'] < ctl[y]['ratio'])
        out[lab] = 'PASS' if ok else 'FAIL'
    return out
for st, d in RES['A'].items():
    d['verdict_floor'] = vA(d['floor'], 'floor'); d['verdict_ceiling'] = vA(d['ceiling'], 'ceiling')
for test, sts in RES['B'].items():
    for st, r in sts.items():
        ok = all((y in r) and r[y]['mae_adj'] < r[y]['mae_control'] and r[y]['floor_hit_adj'] >= r[y]['floor_hit_control'] - .005 and r[y]['floor_ratio_adj'] >= r[y]['floor_ratio_control'] - .005 for y in HELD)
        r['verdict'] = 'PASS' if ok else 'FAIL'
json.dump(RES, open(f'{OUT}/r20_results.json', 'w'), indent=1, default=str)
# ---- markdown
L = ['# Round 20 backtest results (GitHub Actions)', '', f"Built {RES['meta']['built']}. Proxy prediction: {RES['meta']['proxy']}. Tuning: {RES['meta']['tune']}.", f"Keep rule: {RES['meta']['keep_rule']}. Trials: {json.dumps(RES['trials'])}.", '',
     '## A. Floors (hit = actual >= floor; ratio = sum floor / sum prediction, higher = tighter)', '']
for st, d in RES['A'].items():
    L.append(f"### {st} (rows {d['rows']}; verdict {d['verdict_floor']})"); L.append('| Method | ' + ' | '.join(str(y) for y in EVAL) + ' |'); L.append('|---|' + '---|' * len(EVAL))
    for lab, v in d['floor'].items(): L.append(f'| {lab} | ' + ' | '.join(f"{v[y]['hit']:.3f} / {v[y]['ratio']:.2f}" if y in v else '-' for y in EVAL) + ' |')
    L.append('')
L += ['## A. Ceilings (coverage = actual <= ceiling; ratio = sum ceiling / sum prediction, lower = tighter)', '']
for st, d in RES['A'].items():
    L.append(f"### {st} (verdict {d['verdict_ceiling']})"); L.append('| Method | ' + ' | '.join(str(y) for y in EVAL) + ' |'); L.append('|---|' + '---|' * len(EVAL))
    for lab, v in d['ceiling'].items(): L.append(f'| {lab} | ' + ' | '.join(f"{v[y]['hit']:.3f} / {v[y]['ratio']:.2f}" if y in v else '-' for y in EVAL) + ' |')
    L.append('')
L += ['## B. Opponent-defense adjustments (MAE control -> adjusted; floor hit control -> adjusted; floor ratio control -> adjusted)', '']
for test, sts in RES['B'].items():
    L.append(f'### {test}')
    for st, r in sts.items():
        L.append(f"- {st}: **{r['verdict']}**")
        for y in EVAL:
            if y in r: x = r[y]; L.append(f"  - {y} (n {x['n']}): MAE {x['mae_control']:.2f} -> {x['mae_adj']:.2f}; hit {x['floor_hit_control']:.3f} -> {x['floor_hit_adj']:.3f}; ratio {x['floor_ratio_control']:.2f} -> {x['floor_ratio_adj']:.2f}; mult sd {x['mult_sd']:.3f}; w {x['w_last']}")
    L.append('')
open(f'{OUT}/R20_RESULTS.md', 'w').write('\n'.join(L) + '\n')
print('done', f'{time.time()-t0:.0f}s')
