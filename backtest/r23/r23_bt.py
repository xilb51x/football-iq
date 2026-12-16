"""ROUND 23 (Dec 16 2026, James: "A. Full send"): can a model that learns COMBINATIONS of football inputs beat plain averages?
Walk-forward, GitHub Actions only. Public nflverse data (pbp, snap counts, players, schedules for roof/wind/temp, NGS receiving), football
metrics only (BAN regex asserted; no betting/line column is read). Every feature for a game uses only games strictly before it (shift),
except pre-kickoff facts (home/away, roof, forecast wind/temp from schedules). The model is refit per season on all earlier seasons +
earlier weeks of the same season (refit every 4 weeks). Scored on prediction error only (MAE) + over/under balance (share of actuals
above the prediction, ideal 50%): floors/ceilings are NOT the benchmark (James Dec 16). Baselines: season-to-date mean, last-8 mean.
Model: sklearn HistGradientBoostingRegressor(loss='absolute_error') = learns interactions; predicts the median."""
import os, re, sys, io, json, time, urllib.request
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'; os.makedirs(OUT, exist_ok=True)
YEARS = list(range(2019, 2027)); EVAL = [2022, 2023, 2024, 2025, 2026]
REL = 'https://github.com/nflverse/nflverse-data/releases/download'
BAN = re.compile(r'spread|total_line|odds|moneyline|vegas|_line$|over_under|implied', re.I)
PC = ['season', 'week', 'season_type', 'game_id', 'posteam', 'defteam', 'home_team', 'pass_attempt', 'sack', 'complete_pass', 'passing_yards',
      'receiving_yards', 'receiver_player_id', 'passer_player_id', 'rush_attempt', 'rusher_player_id', 'rushing_yards', 'air_yards', 'yards_after_catch',
      'two_point_attempt', 'interception', 'epa', 'pass_touchdown', 'rush_touchdown', 'yardline_100', 'qb_scramble', 'score_differential', 'wp']
assert not [c for c in PC if BAN.search(c)]
t0 = time.time()
def get(u):
    e = None
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'football-iq-backtest'}), timeout=180).read()
        except Exception as x: e = x; time.sleep(5 * (i + 1))
    raise e
def pq(path, cols=None):
    return pd.read_parquet(io.BytesIO(get(f'{REL}/{path}')), columns=cols)
P = pd.concat([pq(f'pbp/play_by_play_{y}.parquet', PC) for y in YEARS]); P = P[(P.season_type == 'REG') & (P.two_point_attempt != 1)]
S = pd.concat([pq(f'snap_counts/snap_counts_{y}.parquet') for y in YEARS]); S = S[S.game_type == 'REG']
S = S[['game_id', 'season', 'week', 'pfr_player_id', 'position', 'team', 'opponent', 'offense_snaps', 'offense_pct']]
PL = pd.read_csv(io.BytesIO(get(f'{REL}/players/players.csv')), usecols=['gsis_id', 'pfr_id'], low_memory=False).dropna()
SCH = pd.read_csv(io.BytesIO(get('https://github.com/nflverse/nfldata/raw/master/data/games.csv')), usecols=['game_id', 'roof', 'temp', 'wind', 'home_team'], low_memory=False)
for d in (P, S, SCH): assert not [c for c in d.columns if BAN.search(c)]
NORM = {'LAR': 'LA', 'JAC': 'JAX', 'SD': 'LAC', 'OAK': 'LV', 'WSH': 'WAS', 'GNB': 'GB', 'KAN': 'KC', 'NWE': 'NE', 'NOR': 'NO', 'SFO': 'SF', 'TAM': 'TB', 'LVR': 'LV'}
S['team'] = S.team.replace(NORM); S['opponent'] = S.opponent.replace(NORM)
print('data', len(P), len(S), f'{time.time()-t0:.0f}s', flush=True)
A = S[S.offense_snaps >= 8].copy(); A['gsis'] = A.pfr_player_id.map(dict(zip(PL.pfr_id, PL.gsis_id))); A = A.dropna(subset=['gsis'])
pa = P[(P.pass_attempt == 1) & (P.sack != 1)]
qb = pa.groupby(['game_id', 'passer_player_id']).agg(pass_att=('pass_attempt', 'sum'), completions=('complete_pass', 'sum'), pass_yds=('passing_yards', 'sum'),
                                                     ints=('interception', 'sum'), qb_epa=('epa', 'mean'))
ru = P[P.rush_attempt == 1].groupby(['game_id', 'rusher_player_id']).agg(rush_att=('rush_attempt', 'sum'), rush_yds=('rushing_yards', 'sum'),
                                                                        rz_car=('yardline_100', lambda x: (x <= 20).sum()))
rc = pa[pa.receiver_player_id.notna()].groupby(['game_id', 'receiver_player_id']).agg(targets=('pass_attempt', 'sum'), receptions=('complete_pass', 'sum'),
     rec_yds=('receiving_yards', 'sum'), air=('air_yards', 'sum'), yac=('yards_after_catch', 'sum'), rz_tgt=('yardline_100', lambda x: (x <= 20).sum()))
for d in (qb, ru, rc): d.index.names = ['game_id', 'gsis']
A = A.set_index(['game_id', 'gsis']).join(qb).join(ru).join(rc).reset_index()
NUM = ['pass_att', 'completions', 'pass_yds', 'ints', 'rush_att', 'rush_yds', 'rz_car', 'targets', 'receptions', 'rec_yds', 'air', 'yac', 'rz_tgt']
for c in NUM: A[c] = A[c].fillna(0)
A['qb_epa'] = A.qb_epa.astype(float)
A['rush_rec_yds'] = A.rush_yds + A.rec_yds
# team context per game
tg = P.groupby(['game_id', 'posteam']).agg(t_plays=('epa', 'size'), t_db=('pass_attempt', 'sum'), t_rush=('rush_attempt', 'sum'), t_epa=('epa', 'mean'),
                                          t_air=('air_yards', 'sum'), t_wp=('wp', 'mean')).reset_index().rename(columns={'posteam': 'team'})
tg['t_pr'] = tg.t_db / tg.t_plays.clip(lower=1)
dg = P.groupby(['game_id', 'defteam']).agg(d_epa=('epa', 'mean'), d_pass_yds=('passing_yards', 'sum'), d_rush_yds=('rushing_yards', 'sum'),
                                          d_plays=('epa', 'size')).reset_index().rename(columns={'defteam': 'opponent'})
A = A.merge(tg, on=['game_id', 'team'], how='left').merge(dg, on=['game_id', 'opponent'], how='left')
A = A.merge(SCH.rename(columns={'home_team': 'sch_home'}), on='game_id', how='left')
A['home'] = (A.team == A.sch_home.replace(NORM)).astype(int)
A['indoor'] = A.roof.isin(['dome', 'closed']).astype(int)
A['wind'] = np.where(A.indoor == 1, 0, pd.to_numeric(A.wind, errors='coerce')); A['temp'] = np.where(A.indoor == 1, 70, pd.to_numeric(A.temp, errors='coerce'))
A['tshare'] = A.targets / A.t_db.clip(lower=1); A['cshare'] = A.rush_att / A.t_rush.clip(lower=1); A['ashare'] = A.air / A.t_air.where(A.t_air > 0)
A['adot'] = A.air / A.targets.where(A.targets > 0)
A = A.sort_values(['gsis', 'season', 'week'], kind='stable').drop_duplicates(['gsis', 'game_id']).reset_index(drop=True)
STATS = {'pass att': 'pass_att', 'completions': 'completions', 'pass yds': 'pass_yds', 'rush att': 'rush_att', 'rush yds': 'rush_yds',
         'receptions': 'receptions', 'rec yds': 'rec_yds', 'rush+rec yds': 'rush_rec_yds'}
# ---- pre-game features (strictly earlier games)
gp = A.groupby('gsis'); gs = A.groupby(['gsis', 'season'])
F = {}
ROLL = NUM + ['rush_rec_yds', 'offense_pct', 'tshare', 'cshare', 'ashare', 'adot', 'qb_epa']
for c in ROLL:
    F[f'{c}_s'] = gs[c].transform(lambda x: x.shift().expanding().mean())
    F[f'{c}_l3'] = gp[c].transform(lambda x: x.shift().rolling(3, min_periods=1).mean())
    F[f'{c}_l8'] = gp[c].transform(lambda x: x.shift().rolling(8, min_periods=1).mean())
    F[f'{c}_l16'] = gp[c].transform(lambda x: x.shift().rolling(16, min_periods=1).mean())
F['n_season'] = gs.offense_pct.transform(lambda x: x.shift().expanding().count())
F['n_all'] = gp.offense_pct.transform(lambda x: x.shift().expanding().count())
F = pd.DataFrame(F)
# team / opponent form (earlier games only): team per-game frame then shift
def team_roll(df, key, cols, n=8):
    df = df.merge(A[['game_id', 'season', 'week']].drop_duplicates('game_id'), on='game_id').sort_values(['season', 'week'])
    g = df.groupby(key)
    out = df[[key, 'game_id']].copy()
    for c in cols: out[c + '_r'] = g[c].transform(lambda x: x.shift().rolling(n, min_periods=1).mean())
    return out
TR = team_roll(tg, 'team', ['t_plays', 't_db', 't_rush', 't_epa', 't_pr', 't_wp']); DR = team_roll(dg, 'opponent', ['d_epa', 'd_pass_yds', 'd_rush_yds', 'd_plays'])
X = pd.concat([A[['gsis', 'season', 'week', 'game_id', 'team', 'opponent', 'position', 'home', 'indoor', 'wind', 'temp']], F], axis=1)
X = X.merge(TR, on=['team', 'game_id'], how='left').merge(DR, on=['opponent', 'game_id'], how='left')
X['pos'] = X.position.map({'QB': 0, 'RB': 1, 'FB': 1, 'WR': 2, 'TE': 3}).fillna(4)
FEATS = [c for c in X.columns if c not in ('gsis', 'season', 'week', 'game_id', 'team', 'opponent', 'position')]
X['gkey'] = X.season * 100 + X.week
sel = {'pass att': X.pos == 0, 'completions': X.pos == 0, 'pass yds': X.pos == 0, 'rush att': X.pos == 1, 'rush yds': X.pos == 1,
       'receptions': X.pos.isin([1, 2, 3]), 'rec yds': X.pos.isin([1, 2, 3]), 'rush+rec yds': X.pos == 1}
volume_ok = {'pass att': X.pass_att_l8 >= 20, 'completions': X.pass_att_l8 >= 20, 'pass yds': X.pass_att_l8 >= 20, 'rush att': X.rush_att_l8 >= 5,
             'rush yds': X.rush_att_l8 >= 5, 'receptions': X.targets_l8 >= 2.5, 'rec yds': X.targets_l8 >= 2.5, 'rush+rec yds': X.rush_att_l8 >= 5}
RES = {'meta': dict(built=time.strftime('%Y-%m-%d %H:%M %Z'), feats=len(FEATS), eval=EVAL, model='HistGradientBoosting (absolute error), refit every 4 weeks on all earlier games',
                    baselines=['season-to-date mean (>=3 games)', 'last-8 mean'], keep='model MAE < both baselines on every eval season'), 'stats': {}}
for st, c in STATS.items():
    m = sel[st] & volume_ok[st] & (X.n_season >= 3)
    D = X[m].copy(); D['y'] = A.loc[D.index, c].values
    D['b_season'] = D[f'{c}_s']; D['b_l8'] = D[f'{c}_l8']
    D['pred'] = np.nan
    for yr in EVAL:
        wks = sorted(D[D.season == yr].week.unique())
        for i in range(0, len(wks), 4):
            blk = wks[i:i + 4]; cut = yr * 100 + blk[0]
            tr = D[D.gkey < cut]; te = D[(D.season == yr) & D.week.isin(blk)]
            if len(tr) < 500 or not len(te): continue
            mdl = HistGradientBoostingRegressor(loss='absolute_error', max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=40, random_state=0)
            mdl.fit(tr[FEATS], tr.y); D.loc[te.index, 'pred'] = mdl.predict(te[FEATS])
    out = {}
    for yr in EVAL + ['all']:
        k = D.pred.notna() & ((D.season == yr) if yr != 'all' else True)
        if not k.any(): continue
        r = {'n': int(k.sum())}
        for lab in ('pred', 'b_season', 'b_l8'):
            e = D.loc[k, 'y'] - D.loc[k, lab]
            r[lab] = dict(mae=float(e.abs().mean()), over_share=float((e > 0).mean()), bias=float(e.mean()))
        out[str(yr)] = r
    keep = all(out[str(y)]['pred']['mae'] < min(out[str(y)]['b_season']['mae'], out[str(y)]['b_l8']['mae']) for y in EVAL if str(y) in out)
    RES['stats'][st] = dict(by_season=out, keep=keep)
    a = out['all']
    print(f"{st:13s} n {a['n']:6d} MAE model {a['pred']['mae']:.3f} | season avg {a['b_season']['mae']:.3f} | last-8 {a['b_l8']['mae']:.3f} | "
          f"gain vs best avg {100*(1-a['pred']['mae']/min(a['b_season']['mae'],a['b_l8']['mae'])):.1f}% | over-share model {a['pred']['over_share']:.3f} "
          f"season-avg {a['b_season']['over_share']:.3f} KEEP={keep}", flush=True)
json.dump(RES, open(os.path.join(OUT, 'r23_results.json'), 'w'), indent=1)
print('done', f'{time.time()-t0:.0f}s')
