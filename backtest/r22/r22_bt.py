"""ROUND 22 (Dec 16 2026, James OK: "A. Rule-safe fix"): small-sample correction for player volume ranges, walk-forward, GitHub Actions only.
Question: the live floor/ceiling is median -/+ 1.2816 x SD, where SD comes from the player's own game log this season (n games). That
treats the sample SD and sample mean as if they were exact. The textbook predictive interval for one new game from n past games is
median -/+ t(0.90, n-1) x SD x sqrt(1 + 1/n). Nothing is fitted: t and n are fixed by the data count, so it is not a hit-rate gate.
Test: replay every player-game 2022-2026 REG that the live model would publish, using ONLY that player's earlier games this season
(no look-ahead), with the live volume.py SD floors (counts: max(sd, sqrt(mean)); yards: max(sd, 0.25 x mean)). Rows with n<3 are
already widened live (SD >= 0.35 x mean) and are left unchanged. Score = pinball (quantile) loss at 0.10 / 0.90 on the rounded published
floor / ceiling (proper score: cannot be gamed by widening) plus coverage. Keep rule per stat: loss lower on EVERY evaluated season.
Football metrics only; an explicit column list is read and no betting/line column is ever loaded (asserted). Output: OUT/r22_results.json."""
import os, re, json, sys, time, io, urllib.request, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from football import model_range as MR
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'; os.makedirs(OUT, exist_ok=True)
YEARS = [2022, 2023, 2024, 2025, 2026]
REL = 'https://github.com/nflverse/nflverse-data/releases/download'
BAN = re.compile(r'spread|total_line|odds|moneyline|vegas|_line$|over_under|implied', re.I)
PC = ['season', 'week', 'season_type', 'game_id', 'posteam', 'pass_attempt', 'sack', 'complete_pass', 'passing_yards', 'receiving_yards',
      'receiver_player_id', 'passer_player_id', 'rush_attempt', 'rusher_player_id', 'rushing_yards', 'two_point_attempt']
assert not [c for c in PC if BAN.search(c)], 'betting column requested'
t0 = time.time()
def get(url):
    err = None
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'football-iq-backtest'}), timeout=120).read()
        except Exception as e: err = e; time.sleep(5 * (i + 1))
    raise err
def pbp(y):
    try: return pd.read_parquet(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.parquet')), columns=PC)
    except Exception: return pd.read_csv(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.csv.gz')), compression='gzip', usecols=PC, low_memory=False)
def snaps(y):
    try: d = pd.read_parquet(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.parquet')))
    except Exception: d = pd.read_csv(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.csv')), low_memory=False)
    return d[['game_id', 'season', 'week', 'game_type', 'pfr_player_id', 'position', 'team', 'offense_snaps']]
P = pd.concat([pbp(y) for y in YEARS]); P = P[(P.season_type == 'REG') & (P.two_point_attempt != 1)]
S = pd.concat([snaps(y) for y in YEARS]); S = S[S.game_type == 'REG'].copy()
PL = pd.read_csv(io.BytesIO(get(f'{REL}/players/players.csv')), usecols=['gsis_id', 'pfr_id'], low_memory=False).dropna()
assert not [c for c in list(P.columns) + list(S.columns) if BAN.search(c)]
print('data', len(P), 'plays', len(S), 'snap rows', f'{time.time()-t0:.0f}s', flush=True)
A = S[S.offense_snaps >= 8].copy(); A['gsis'] = A.pfr_player_id.map(dict(zip(PL.pfr_id, PL.gsis_id))); A = A.dropna(subset=['gsis'])
pa = P[(P.pass_attempt == 1) & (P.sack != 1)]
qb = pa.groupby(['game_id', 'passer_player_id']).agg(pass_att=('pass_attempt', 'sum'), completions=('complete_pass', 'sum'), pass_yds=('passing_yards', 'sum'))
ru = P[P.rush_attempt == 1].groupby(['game_id', 'rusher_player_id']).agg(rush_att=('rush_attempt', 'sum'), rush_yds=('rushing_yards', 'sum'))
rc = pa[pa.receiver_player_id.notna()].groupby(['game_id', 'receiver_player_id']).agg(targets=('pass_attempt', 'sum'), receptions=('complete_pass', 'sum'), rec_yds=('receiving_yards', 'sum'))
for d in (qb, ru, rc): d.index.names = ['game_id', 'gsis']
A = A.set_index(['game_id', 'gsis']).join(qb).join(ru).join(rc).reset_index()
COLS = ['pass_att', 'completions', 'pass_yds', 'rush_att', 'rush_yds', 'targets', 'receptions', 'rec_yds']
for c in COLS: A[c] = A[c].fillna(0)
A['rush_rec_yds'] = A.rush_yds + A.rec_yds
A = A.sort_values(['gsis', 'season', 'week'], kind='stable').drop_duplicates(['gsis', 'game_id']).reset_index(drop=True)
STATS = {'pass att': 'pass_att', 'completions': 'completions', 'pass yds': 'pass_yds', 'rush att': 'rush_att', 'rush yds': 'rush_yds',
         'receptions': 'receptions', 'rec yds': 'rec_yds', 'rush+rec yds': 'rush_rec_yds'}
YD = {'pass yds', 'rush yds', 'rec yds', 'rush+rec yds'}
g = A.groupby(['gsis', 'season'])   # live volume.py uses this season's game log only
for c in list(STATS.values()) + ['targets']:
    A['m_' + c] = g[c].transform(lambda x: x.shift().expanding().mean())
    A['n_' + c] = g[c].transform(lambda x: x.shift().expanding().count())
    A['s_' + c] = g[c].transform(lambda x: x.shift().expanding().std(ddof=1))
sel = {'pass att': (A.position == 'QB') & (A.m_pass_att >= 20), 'completions': (A.position == 'QB') & (A.m_pass_att >= 20), 'pass yds': (A.position == 'QB') & (A.m_pass_att >= 20),
       'rush att': A.position.isin(['RB', 'FB']) & (A.m_rush_att >= 5), 'rush yds': A.position.isin(['RB', 'FB']) & (A.m_rush_att >= 5),
       'receptions': A.position.isin(['WR', 'TE', 'RB']) & (A.m_targets >= 2), 'rec yds': A.position.isin(['WR', 'TE', 'RB']) & (A.m_targets >= 2),
       'rush+rec yds': A.position.isin(['RB']) & (A.m_rush_att >= 5)}
def pinball(y, q, tau): return np.where(y < q, (1 - tau) * (q - y), tau * (y - q))
RES = {'meta': dict(built=time.strftime('%Y-%m-%d %H:%M %Z'), seasons=YEARS, rule='keep a stat only if total 10/90 pinball loss is lower on every season',
                    control='median -/+ 1.2816 x SD', candidate='median -/+ t(0.90, n-1) x SD x sqrt(1+1/n), n>=3 only (n<3 unchanged)'), 'stats': {}}
for st, c in STATS.items():
    D = A[sel[st] & (A['n_' + c] >= 3)]
    m = D['m_' + c].values; n = D['n_' + c].values.astype(int); s = np.nan_to_num(D['s_' + c].values); y = D[c].values.astype(float)
    sd = np.maximum(s, np.sqrt(np.maximum(m, .01))) if st not in YD else np.maximum(s, m * 0.25)
    out = {}
    for yr in YEARS + ['all']:
        k = (D.season.values == yr) if yr != 'all' else np.ones(len(D), bool)
        if not k.any(): continue
        r = {}
        for lab, nn in (('control', None), ('t_corr', n)):
            fl = np.empty(k.sum()); ce = np.empty(k.sum())
            for j, i in enumerate(np.where(k)[0]):
                b = MR.normal_band(st, m[i], m[i] - MR.Z_BAND * sd[i], m[i] + MR.Z_BAND * sd[i], p50=m[i], n=None if nn is None else int(nn[i]), small_n=nn is not None)
                fl[j], ce[j] = b
            yy = y[k]
            r[lab] = dict(n=int(k.sum()), loss=float((pinball(yy, fl, .1) + pinball(yy, ce, .9)).mean()), floor_reached=float((yy >= fl).mean()),
                          over_ceiling=float((yy > ce).mean()), avg_width=float((ce - fl).mean()))
        out[str(yr)] = r
    seasons = [str(yr) for yr in YEARS if str(yr) in out]
    keep = all(out[yv]['t_corr']['loss'] < out[yv]['control']['loss'] for yv in seasons)
    RES['stats'][st] = dict(by_season=out, keep=keep, median_n=float(np.median(n)) if len(n) else None)
    a_ = out['all']; print(f"{st:13s} rows {a_['control']['n']:6d} loss {a_['control']['loss']:.3f} -> {a_['t_corr']['loss']:.3f} "
                           f"floor {a_['control']['floor_reached']:.3f}->{a_['t_corr']['floor_reached']:.3f} over-ceil {a_['control']['over_ceiling']:.3f}->{a_['t_corr']['over_ceiling']:.3f} KEEP={keep}", flush=True)
RES['keep_stats'] = sorted(k for k, v in RES['stats'].items() if v['keep'])
json.dump(RES, open(os.path.join(OUT, 'r22_results.json'), 'w'), indent=1)
print('keep:', RES['keep_stats'], f'{time.time()-t0:.0f}s')
