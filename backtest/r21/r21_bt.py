"""ROUND 21 (Nov 30 2026, James t233u "wire all metrics thats the whole point"): walk-forward fit + backtest of EVERY metric in
docs/METRIC-AUDIT.md that was not wired / partial, plus per-player floors and ceilings for every stat. GitHub Actions only (never the box).

Data: public nflverse play-by-play, schedules (nfldata games.csv), snap counts, players, NGS passing, FTN charting, PFR advstats, and depth charts (when published; fail-soft if a week lags). Football only:
an explicit column list is read and the BAN regex is asserted on every frame (no betting/line/odds/Kalshi data).
Pre-kickoff only: every feature uses games strictly before the graded game (shift / merge_asof allow_exact_matches=False); weights,
shrink decisions for week w are fit on weeks < w only. Floors/ceilings are FIXED quantiles (10th/90th) of the model's own range,
never fit to a hit rate (James t236u, Nov 30 2026); floor/ceiling coverage is reported for information only.
Prediction proxy (same as R13/R14/R20): player's trailing mean of his last 8 active games (8+ offensive snaps), at least 3.
Outputs (OUT dir): r21_results.json, R21_RESULTS.md, metric_state.json (weights + upcoming-week feature rows + bands for live use).
Usage: python backtest/r21/r21_bt.py OUT [--years 2021-2026]"""
import io, json, os, re, sys, time, urllib.request
import numpy as np, pandas as pd
from scipy.stats import poisson
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'football'))
import metric_layer as ML  # noqa: E402
import model_range as MR  # noqa: E402
import feed_features as FF  # noqa: E402
import coaches as CO  # noqa: E402
import personnel_h2h as H2Hmod  # noqa: E402
import free_sources as FS  # noqa: E402  (Stage 3 free football-only sources; fail-soft)

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else 'out'; os.makedirs(OUT, exist_ok=True)
_yr = next((a.split('=', 1)[1] if '=' in a else sys.argv[sys.argv.index(a) + 1] for a in sys.argv if a.startswith('--years')), '2021-2026')
Y0, Y1 = [int(x) for x in _yr.split('-')]
YEARS = list(range(Y0, Y1 + 1)); EVAL = YEARS[1:]; HELD = [y for y in YEARS if y >= Y0 + 2]
REL = 'https://github.com/nflverse/nflverse-data/releases/download'
BAN = ML.BAN
PC = ['play_id', 'season', 'week', 'season_type', 'game_id', 'posteam', 'defteam', 'play_type', 'pass_attempt', 'sack', 'qb_hit', 'qb_dropback',
      'complete_pass', 'passing_yards', 'receiving_yards', 'rushing_yards', 'yards_gained', 'receiver_player_id', 'passer_player_id', 'rusher_player_id',
      'rush_attempt', 'qb_scramble', 'cp', 'epa', 'pass_oe', 'penalty', 'penalty_team', 'penalty_yards', 'special_teams_play', 'field_goal_attempt',
      'field_goal_result', 'kick_distance', 'game_seconds_remaining', 'score_differential', 'yardline_100', 'pass_touchdown', 'interception',
      'two_point_attempt', 'qb_hit_1_player_id', 'sack_player_id', 'half_sack_1_player_id', 'weather', 'qtr', 'fixed_drive', 'shotgun', 'no_huddle']
SC = ['game_id', 'season', 'game_type', 'week', 'gameday', 'gametime', 'away_team', 'home_team', 'away_score', 'home_score', 'div_game', 'roof', 'stadium_id',
      'wind', 'away_coach', 'home_coach', 'referee', 'away_qb_id', 'home_qb_id']
assert not [c for c in PC + SC if BAN.search(c)], 'betting column requested'
t0 = time.time()
SOURCES = {}


def get(url, tries=4):
    err = None
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'football-iq-backtest'}), timeout=120).read()
        except Exception as e:  # noqa: BLE001
            err = e
            if '404' in str(e): break
            time.sleep(5 * (i + 1))
    raise err


def probe(name, url):
    try:
        b = get(url, tries=2); SOURCES[name] = dict(url=url, ok=True, bytes=len(b)); return b
    except Exception as e:  # noqa: BLE001
        SOURCES[name] = dict(url=url, ok=False, error=str(e)[:120]); return None


def pbp(y):
    try: return pd.read_parquet(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.parquet')), columns=PC)
    except Exception: return pd.read_csv(io.BytesIO(get(f'{REL}/pbp/play_by_play_{y}.csv.gz')), compression='gzip', usecols=PC, low_memory=False)


def snaps(y):
    try: d = pd.read_parquet(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.parquet')))
    except Exception: d = pd.read_csv(io.BytesIO(get(f'{REL}/snap_counts/snap_counts_{y}.csv')), low_memory=False)
    return d[['game_id', 'season', 'week', 'game_type', 'player', 'pfr_player_id', 'position', 'team', 'opponent', 'offense_snaps', 'offense_pct']]


NORM = {'LAR': 'LA', 'JAC': 'JAX', 'STL': 'LA', 'SD': 'LAC', 'OAK': 'LV', 'WSH': 'WAS', 'GNB': 'GB', 'KAN': 'KC', 'NWE': 'NE', 'NOR': 'NO', 'SFO': 'SF', 'TAM': 'TB', 'LVR': 'LV'}
P = pd.concat([pbp(y) for y in YEARS]); P = P[(P.season_type == 'REG') & (P.two_point_attempt != 1)].copy()
SCH_ALL = pd.read_csv(io.BytesIO(get('https://github.com/nflverse/nfldata/raw/master/data/games.csv')), usecols=SC, low_memory=False)
SCH_ALL = SCH_ALL[SCH_ALL.game_type == 'REG'].copy()
for c in ('away_team', 'home_team'): SCH_ALL[c] = SCH_ALL[c].replace(NORM)
SN = pd.concat([snaps(y) for y in YEARS]); SN = SN[SN.game_type == 'REG'].copy()
SN['team'] = SN.team.replace(NORM); SN['opponent'] = SN.opponent.replace(NORM)
PL = pd.read_csv(io.BytesIO(get(f'{REL}/players/players.csv')), usecols=['gsis_id', 'pfr_id', 'display_name', 'position', 'espn_id'], low_memory=False)
# source probes (stage 2 inputs; recorded, never required)
NGSB = probe('ngs_passing', FF.feed_urls(Y1, 'ngs'))
for y in YEARS:
    probe(f'pbp_participation_{y}', f'{REL}/pbp_participation/pbp_participation_{y}.parquet')
    probe(f'pfr_advstats_rush_{y}', FF.feed_urls(y, 'pfr_rush'))  # optional; recorded even when 404


def _load_years(label, kind, loader):
    """Fetch one nflverse release per year and parse it. Fail-soft on 404 / parse errors."""
    parts = []
    for y in YEARS:
        b = probe(f'{label}_{y}', FF.feed_urls(y, kind))
        if not b:
            continue
        try:
            d = loader(b)
            if d is not None and len(d):
                parts.append(d)
        except Exception as e:  # noqa: BLE001
            SOURCES[f'{label}_{y}']['parse_error'] = str(e)[:120]
    if not parts:
        return None
    out = pd.concat(parts, ignore_index=True)
    assert not [c for c in out.columns if BAN.search(c)], f'betting column loaded in {label}'
    return out


FTN = _load_years('ftn_charting', 'ftn', FF.load_ftn)
PFRP = _load_years('pfr_advstats_pass', 'pfr_pass', FF.load_pfr_pass)
PFRD = _load_years('pfr_advstats_def', 'pfr_def', FF.load_pfr_def)
DC = _load_years('depth_charts', 'depth', FF.load_depth_charts)
NGS = None
if NGSB:
    try:
        NGS = FF.load_ngs(NGSB)
        if NGS is None:  # older shape: fall back to ttt-only
            NGS = pd.read_parquet(io.BytesIO(NGSB), columns=['season', 'season_type', 'week', 'player_gsis_id', 'avg_time_to_throw'])
            NGS = NGS[(NGS.season_type == 'REG') & (NGS.week > 0)]
        SOURCES['ngs_passing']['seasons'] = sorted(int(s) for s in NGS.season.unique())[-4:]
    except Exception as e:  # noqa: BLE001
        SOURCES['ngs_passing']['parse_error'] = str(e)[:120]; NGS = None
_loaded = (P, SCH_ALL, SN, PL) + tuple(x for x in (NGS, FTN, PFRP, PFRD, DC) if x is not None)
for fr in _loaded:
    assert not [c for c in fr.columns if BAN.search(c)], 'betting column loaded'
print('data', len(P), 'plays', len(SN), 'snap rows', f'{time.time()-t0:.0f}s', flush=True)

# ================= team-game frame (2 rows per scheduled game, upcoming games included)
SCH = SCH_ALL[SCH_ALL.season.isin(YEARS)].copy()
def _tg(side):
    o = 'home' if side == 'away' else 'away'
    d = SCH[[c for c in ('game_id', 'season', 'week', 'gameday', 'gametime', 'div_game', 'roof', 'stadium_id', 'wind', 'referee') if c in SCH.columns]].copy()
    d['team'] = SCH[f'{side}_team']; d['opp'] = SCH[f'{o}_team']; d['home'] = int(side == 'home')
    d['pts'] = SCH[f'{side}_score']; d['pts_allowed'] = SCH[f'{o}_score']; d['coach'] = SCH[f'{side}_coach']; d['opp_coach'] = SCH[f'{o}_coach']
    d['qb_id'] = SCH[f'{side}_qb_id']; return d
TG = pd.concat([_tg('away'), _tg('home')], ignore_index=True)
_la = TG.sort_values(['season', 'week'], kind='stable').copy(); _la['nxt_div'] = _la.groupby(['team', 'season']).div_game.shift(-1)
LOOKAHEAD = dict(zip(zip(_la.game_id, _la.team), (_la.nxt_div == 1).astype(float)))
TG['gkey'] = TG.season * 100 + TG.week
done = TG.pts.notna()
NEXT = None
cur = TG[(TG.season == Y1) & ~done]
if len(cur): NEXT = (int(Y1), int(cur.week.min()))
TG = TG[done | ((TG.season == Y1) & (TG.week == (NEXT[1] if NEXT else -1)))].copy()
TG = TG.sort_values(['gkey', 'game_id', 'home'], kind='stable').reset_index(drop=True)
print('next week', NEXT, flush=True)

# ================= Stage 3 free sources (football/free_sources.py): collected once, every failure is recorded and the feature stays 0.
_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
_LAST_GOOD = next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--last-good' and i + 1 < len(sys.argv)), None)
_WAYBACK = next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == '--wayback' and i + 1 < len(sys.argv)), None)
try:
    FSD = FS.collect(YEARS, NEXT, last_good_dir=_LAST_GOOD, seed_path=os.path.join(_ROOT, 'football', 'data', 'espn_trench_2026.json'), wayback_path=_WAYBACK)
except Exception as e:  # noqa: BLE001
    print('free_sources: collect failed ->', str(e)[:160], flush=True)
    FSD = dict(status=FS.Status())
    FSD['status'].fail('collect', e)
for _i in FSD['status'].as_list():  # one dict per source (the report below expects ok / error / seasons / bytes keys)
    SOURCES[f"free:{_i['name']}"] = dict(ok=bool(_i['ok']), error=None if _i['ok'] else _i.get('reason'),
                                          seasons=_i.get('seasons'), bytes=_i.get('fallback') or _i.get('skipped'))
FS_COV = {}
ESPN2G = {str(int(e)): g for e, g in zip(PL.espn_id, PL.gsis_id) if e == e and g == g}
G2ESPN = {g: e for e, g in ESPN2G.items()}

pl = P[P.play_type.isin(['pass', 'run']) & P.posteam.notna()].copy()
pl['db'] = (pl.qb_dropback == 1).astype(float)
pl['press'] = (((pl.sack == 1) | (pl.qb_hit == 1)) & (pl.qb_dropback == 1)).astype(float)
pl['expl'] = (pl.yards_gained >= 20).astype(float)
pl['is_run'] = ((pl.play_type == 'run') & (pl.qb_scramble != 1)).astype(float)
pl['ryds'] = np.where(pl.is_run == 1, pl.yards_gained, np.nan); pl['repa'] = np.where(pl.is_run == 1, pl.epa, np.nan)
pl['dbyds'] = np.where(pl.db == 1, pl.yards_gained, np.nan)
pl['cpoe_i'] = np.where((pl.pass_attempt == 1) & (pl.sack != 1) & pl.cp.notna(), pl.complete_pass - pl.cp, np.nan)
POS = dict(zip(PL.gsis_id, PL.position))
DBP = {'CB', 'S', 'SS', 'FS', 'DB', 'SAF'}
pid = pl.sack_player_id.fillna(pl.half_sack_1_player_id).fillna(pl.qb_hit_1_player_id)
pl['db_press'] = np.where(pl.press == 1, pid.map(lambda x: 1.0 if POS.get(x) in DBP else 0.0), np.nan)
def agg(by):
    g = pl.groupby(['game_id', by])
    a = g.agg(plays=('play_type', 'size'), db=('db', 'sum'), press=('press', 'sum'), epa=('epa', 'mean'), expl=('expl', 'mean'), proe=('pass_oe', 'mean'),
              rushes=('is_run', 'sum'), ryds=('ryds', 'sum'), repa=('repa', 'mean'), dbyds=('dbyds', 'sum'), cpoe=('cpoe_i', 'mean'), db_press=('db_press', 'mean'))
    a['ypa'] = a.dbyds / a.db.replace(0, np.nan); a['ypc'] = a.ryds / a.rushes.replace(0, np.nan); a['press_rate'] = a.press / a.db.replace(0, np.nan)
    a.index.names = ['game_id', 'team']; return a
OFF = agg('posteam'); DEF = agg('defteam').add_suffix('_allowed')
# seconds per play (neutral, same drive)
sp = pl.sort_values(['game_id', 'play_id'])
sp['gap'] = sp.groupby(['game_id', 'posteam', 'fixed_drive']).game_seconds_remaining.shift() - sp.game_seconds_remaining
sp = sp[(sp.gap > 0) & (sp.gap <= 60) & (sp.score_differential.abs() <= 8) & (sp.qtr <= 3)]
SPP = sp.groupby(['game_id', 'posteam']).gap.mean().rename('spp'); SPP.index.names = ['game_id', 'team']
STP = P[(P.special_teams_play == 1) & (P.penalty == 1)].groupby(['game_id', 'penalty_team']).penalty_yards.sum().rename('st_pen'); STP.index.names = ['game_id', 'team']
TG = TG.join(OFF[['plays', 'epa', 'expl', 'proe', 'repa', 'ypa', 'press_rate']], on=['game_id', 'team'])
TG = TG.join(DEF[['epa_allowed', 'expl_allowed', 'repa_allowed', 'ypa_allowed', 'ypc_allowed', 'press_rate_allowed', 'cpoe_allowed', 'db_press_allowed']], on=['game_id', 'team'])
TG = TG.join(SPP, on=['game_id', 'team']).join(STP, on=['game_id', 'team'])
TG.loc[TG.pts.notna(), 'st_pen'] = TG.loc[TG.pts.notna(), 'st_pen'].fillna(0)
TG['pdiff'] = TG.pts - TG.pts_allowed
GW = P.groupby('game_id').agg(weather=('weather', 'first'), pens=('penalty', 'sum'))
GW['plays_g'] = pl.groupby('game_id').size()
TG = TG.join(GW, on='game_id')
outdoor = TG.roof.isin(['outdoors', 'open'])
TG['precip'] = (outdoor & TG.weather.fillna('').str.contains(ML.WX_PRECIP)).astype(float)
TG['windy'] = (outdoor & (TG.wind.fillna(0) >= 15)).astype(float)

# Stage 2.3 feeds (fail-soft): FTN / PFR / PBP scheme rates for completed games only.
# Lagged weeks (e.g. FTN missing most of 2026 week 12) stay NaN; prior_dev uses earlier games.
try:
    _pbp_join = P[['game_id', 'play_id', 'posteam', 'defteam', 'play_type', 'season', 'week']
                  + [c for c in ('shotgun', 'no_huddle') if c in P.columns]]
except Exception:  # noqa: BLE001
    _pbp_join = None
FTN_TG = FF.ftn_team_games(FTN, _pbp_join) if FTN is not None and _pbp_join is not None else None
PFR_TG = FF.pfr_team_games(PFRP, PFRD) if PFRP is not None else None
SCH_TG = FF.pbp_scheme_rates(_pbp_join) if _pbp_join is not None else None
if FTN_TG is not None and len(FTN_TG):
    _off = FTN_TG[FTN_TG.role == 'offense'].set_index(['game_id', 'team'])
    _deff = FTN_TG[FTN_TG.role == 'defense'].set_index(['game_id', 'team'])
    for c in ('ftn_box', 'ftn_back', 'ftn_pa', 'ftn_rpo', 'ftn_screen', 'ftn_intw'):
        TG[c] = [(_off[c].get((g, t)) if (g, t) in _off.index else np.nan) for g, t in zip(TG.game_id, TG.team)]
    TG['ftn_blitz'] = [(_deff['ftn_blitz'].get((g, t)) if (g, t) in _deff.index else np.nan) for g, t in zip(TG.game_id, TG.team)]
else:
    for c in ('ftn_box', 'ftn_back', 'ftn_pa', 'ftn_rpo', 'ftn_screen', 'ftn_intw', 'ftn_blitz'):
        TG[c] = np.nan
if PFR_TG is not None and len(PFR_TG):
    _pfr = PFR_TG.set_index(['game_id', 'team'])
    for c in ('pfr_blitz', 'pfr_press', 'pfr_hurry', 'pfr_cov_comp', 'pfr_cov_ypc'):
        TG[c] = [(_pfr[c].get((g, t)) if c in _pfr.columns and (g, t) in _pfr.index else np.nan) for g, t in zip(TG.game_id, TG.team)]
else:
    for c in ('pfr_blitz', 'pfr_press', 'pfr_hurry', 'pfr_cov_comp', 'pfr_cov_ypc'):
        TG[c] = np.nan
if SCH_TG is not None and len(SCH_TG):
    _sch = SCH_TG.set_index(['game_id', 'team'])
    for c in ('shotgun', 'no_huddle'):
        TG[c] = [(_sch[c].get((g, t)) if c in _sch.columns and (g, t) in _sch.index else np.nan) for g, t in zip(TG.game_id, TG.team)]
else:
    TG['shotgun'] = np.nan; TG['no_huddle'] = np.nan
# Prefer FTN, then PFR, then the PBP proxy for blitz / pressure / coverage raw rates (NaN stays NaN — never zero-fill a lag).
TG['blitz_raw'] = TG['ftn_blitz'].combine_first(TG['pfr_blitz']).combine_first(TG['db_press_allowed'])
TG['press_raw'] = TG['pfr_press'].combine_first(TG['press_rate_allowed'])
TG['cov_raw'] = TG['pfr_cov_comp'].combine_first(TG['cpoe_allowed'])


def league_prior(df, col):
    g = df.groupby('gkey')[col].agg(['sum', 'count']).sort_index()
    cs = g.cumsum().shift().fillna(0)
    return df.gkey.map(cs['sum'] / cs['count'].replace(0, np.nan)).fillna(df[col].mean())


def prior_dev(df, key, col, win=10, k=3.0):
    """shrunk mean of `col` over the key's last `win` earlier rows minus the league mean of all earlier weeks (df sorted by gkey)."""
    lg = league_prior(df, col)
    gb = df.groupby(key, sort=False)[col]
    s = gb.transform(lambda x: x.shift().rolling(win, min_periods=1).sum()).fillna(0)
    n = gb.transform(lambda x: x.shift().rolling(win, min_periods=1).count()).fillna(0)
    return (s + k * lg) / (n + k) - lg


def opp_of(col):
    m = TG.set_index(['game_id', 'team'])[col]
    return pd.Series(m.reindex(list(zip(TG.game_id, TG.opp))).values, index=TG.index)


def asof_cum(ev, key, cols, q, qkey):
    """For each query row: cumulative sums of `cols` over events with the same key and gkey strictly earlier."""
    ev = ev.dropna(subset=[key]).sort_values('gkey')
    e = ev.groupby([key, 'gkey'])[cols].sum().reset_index().sort_values('gkey')
    e[cols] = e.groupby(key)[cols].cumsum()
    qq = q[[qkey, 'gkey']].reset_index().rename(columns={qkey: key}).sort_values('gkey')
    qq[key] = qq[key].astype(str); e[key] = e[key].astype(str); qq['gkey'] = qq.gkey.astype('int64'); e['gkey'] = e.gkey.astype('int64')
    m = pd.merge_asof(qq, e, on='gkey', by=key, allow_exact_matches=False).set_index('index').reindex(q.index)
    return m[cols].fillna(0)


F = pd.DataFrame(index=TG.index)
TG['spp_dev'] = prior_dev(TG, 'team', 'spp')
F['pace'] = (TG.spp_dev + opp_of('spp_dev')) / 2
F['proe'] = prior_dev(TG, 'team', 'proe')
# referee crews (one row per game). Backfill missing 2026 (and later) assignments from Football Zebras /
# officials.csv / ESPN when games.csv referee is empty. Fail-closed: still-unknown crews stay '?' and get 0.
GR = TG.drop_duplicates('game_id')[['game_id', 'gkey', 'referee', 'pens', 'plays_g']].copy()
try:
    import referee_assignments as RA
    _off_path = None
    try:
        _offb = probe('officials_csv', 'https://github.com/nflverse/nfldata/raw/master/data/officials.csv')
        if _offb:
            _off_path = os.path.join(OUT, 'officials.csv')
            open(_off_path, 'wb').write(_offb)
    except Exception as e:  # noqa: BLE001
        print('officials.csv probe skipped:', str(e)[:120], flush=True)
    GR = RA.fill_referees(GR, officials_csv=_off_path)
except Exception as e:  # noqa: BLE001
    print('referee assignment fill skipped:', str(e)[:160], flush=True)
GR['referee'] = GR.referee.fillna('?').replace('', '?')
GR['ref_pen'] = prior_dev(GR, 'referee', 'pens', win=40, k=8); GR['ref_plays'] = prior_dev(GR, 'referee', 'plays_g', win=40, k=8)
GR.loc[GR.referee == '?', ['ref_pen', 'ref_plays']] = 0.0
F = F.join(TG[['game_id']].join(GR.set_index('game_id')[['ref_pen', 'ref_plays']], on='game_id')[['ref_pen', 'ref_plays']])
for c, src, k in (('opp_pass', 'ypa_allowed', 4), ('opp_run', 'ypc_allowed', 4), ('opp_pts', 'pts_allowed', 3), ('opp_pressure', 'press_raw', 4),
                  ('opp_cov', 'cov_raw', 4), ('opp_blitz', 'blitz_raw', 6)):
    TG[c + '_d'] = prior_dev(TG, 'team', src, k=k); F[c] = opp_of(c + '_d')
# FTN scheme + PBP shotgun/no_huddle (walk-forward; lagged week stays at the prior, other features untouched)
for c, k in (('ftn_box', 3), ('ftn_back', 3), ('ftn_pa', 3), ('ftn_rpo', 3), ('ftn_screen', 3), ('ftn_intw', 4),
             ('shotgun', 3), ('no_huddle', 3)):
    F[c] = prior_dev(TG, 'team', c, k=k)
TG['repa_d'] = prior_dev(TG, 'team', 'repa'); TG['repa_a_d'] = prior_dev(TG, 'team', 'repa_allowed'); F['rush_epa'] = TG.repa_d + opp_of('repa_a_d')
TG['expl_d'] = prior_dev(TG, 'team', 'expl'); TG['expl_a_d'] = prior_dev(TG, 'team', 'expl_allowed'); F['explosive'] = TG.expl_d + opp_of('expl_a_d')
TG['epa_d'] = prior_dev(TG, 'team', 'epa'); TG['epa_a_d'] = prior_dev(TG, 'team', 'epa_allowed'); F['matchup'] = TG.epa_d + opp_of('epa_a_d')
F['line_health'] = prior_dev(TG, 'team', 'press_rate')
F['st_pen'] = prior_dev(TG, 'team', 'st_pen', k=4)
TG['pdiff_d'] = prior_dev(TG, 'team', 'pdiff')
EXP_TRAIL = np.clip(-(TG.pdiff_d - opp_of('pdiff_d')) / 2 / 14, -1, 1)
# coach tenure from the full schedule history (1999+)
ch = pd.concat([SCH_ALL[['season', 'home_team', 'home_coach']].set_axis(['season', 'team', 'coach'], axis=1),
                SCH_ALL[['season', 'away_team', 'away_coach']].set_axis(['season', 'team', 'coach'], axis=1)])
ch = ch.dropna(subset=['coach']).groupby(['team', 'season']).coach.agg(lambda s: s.iloc[-1]).reset_index().sort_values(['team', 'season'])  # coach at season end
ten = []
for t, g in ch.groupby('team'):
    prev, n = None, 0
    for s, c in zip(g.season, g.coach):
        n = n + 1 if c == prev else 1; prev = c; ten.append((t, s, n))
# CTO PR #56: use this game's coach (games.csv, known pre-kickoff) and count only PRIOR seasons he coached the team (no season-mode leak)
LASTC = {(t, s): c for t, s, c in zip(ch.team, ch.season, ch.coach)}
def _ten(t, s, c):
    n = 1
    while LASTC.get((t, s - n)) == c: n += 1
    return n
TG['hc_ten_raw'] = [_ten(t, s, c) for t, s, c in zip(TG.team, TG.season, TG.coach)]
# F2: offensive play-caller tenure (this team) and opponent defensive play-caller tenure.
# Head-coach tenure stays on TG.hc_ten_raw for the hot-seat flag and as the fallback.
_COACH_TAB = CO.load_table()
_off, _oppdef = [], []
for t, o, s, w, hc in zip(TG.team, TG.opp, TG.season, TG.week, TG.hc_ten_raw):
    feat = CO.feature_pair(_COACH_TAB, t, o, s, week=w, hc_ten=hc, opp_hc_ten=None)
    _off.append(feat['off_pc_ten_raw'] if feat['off_pc_ten_raw'] is not None else hc)
    _oppdef.append(feat['opp_dc_ten_raw'])
TG['off_pc_ten_raw'] = _off
# opponent HC tenure fallback when the opponent is not in the table
_opp_hc = opp_of('hc_ten_raw')
TG['opp_dc_ten_raw'] = [d if d is not None else h for d, h in zip(_oppdef, _opp_hc)]
F['hc_ten'] = np.log1p(TG['off_pc_ten_raw'].astype(float)); F['opp_hc_ten'] = np.log1p(TG['opp_dc_ten_raw'].astype(float))
# situational
TG = TG.sort_values(['gkey', 'game_id', 'home'], kind='stable')
gb = TG.groupby(['team', 'season'], sort=False)
F['letdown'] = (gb.pdiff.shift() >= 17).astype(float)
F['lookahead'] = [LOOKAHEAD.get((g_, t_), 0.0) for g_, t_ in zip(TG.game_id, TG.team)]
TG['win'] = (TG.pdiff > 0).astype(float).where(TG.pts.notna())
w_s = gb.win.transform(lambda x: x.shift().expanding().mean()); n_s = gb.win.transform(lambda x: x.shift().expanding().count())
F['hotseat'] = ((TG.hc_ten_raw >= 2) & (n_s >= 5) & (w_s < 0.30)).astype(float)
last_meet = TG.groupby(['team', 'opp'], sort=False).pdiff.shift(); last_gk = TG.groupby(['team', 'opp'], sort=False).gkey.shift()
F['revenge'] = ((last_meet <= -14) & (TG.gkey - last_gk <= 200)).astype(float)
# stadium kicking factor
fg = P[(P.field_goal_attempt == 1) & P.kick_distance.notna()].copy()
fg['made'] = (fg.field_goal_result == 'made').astype(float); fg['bin'] = (fg.kick_distance // 5).clip(3, 12)
fg = fg.join(SCH.set_index('game_id')['stadium_id'], on='game_id'); fg['gkey'] = fg.season * 100 + fg.week
exp_by = {}
for y in YEARS:
    base = fg[fg.season < y] if (fg.season < y).any() else fg[fg.season == y]
    exp_by[y] = base.groupby('bin').made.mean()
fg['exp'] = [exp_by[s].get(b, 0.8) for s, b in zip(fg.season, fg.bin)]; fg['res'] = fg.made - fg.exp; fg['one'] = 1.0
kc = asof_cum(fg, 'stadium_id', ['res', 'one'], TG, 'stadium_id')
F['kick_stadium'] = kc.res / (kc.one + 40)
F['precip'] = TG.precip
# QB wind split (starting QB from games.csv)
qd = pl[(pl.db == 1) & pl.passer_player_id.notna()].join(TG.drop_duplicates('game_id').set_index('game_id')[['windy', 'gkey']], on='game_id')
qd['ew'] = qd.epa.fillna(0) * qd.windy; qd['nw'] = qd.windy; qd['ec'] = qd.epa.fillna(0) * (1 - qd.windy); qd['nc'] = 1 - qd.windy
wc = asof_cum(qd, 'passer_player_id', ['ew', 'nw', 'ec', 'nc'], TG, 'qb_id')
TG['wind_split_raw'] = ((wc.ew / wc.nw.replace(0, np.nan)) - (wc.ec / wc.nc.replace(0, np.nan))).fillna(0) * wc.nw / (wc.nw + 150)
F['wind_split'] = TG.windy * TG.wind_split_raw
# NGS (starting QB, prior weeks only). League mean is earlier weeks of each row's gkey (no look-ahead).
for c in ('qb_ttt', 'qb_agg', 'qb_cpoe', 'qb_acay'):
    F[c] = 0.0
if NGS is not None and len(NGS):
    ng = NGS.rename(columns={'player_gsis_id': 'qb'}).copy(); ng['gkey'] = ng.season * 100 + ng.week; ng['one'] = 1.0
    _nmap = dict(qb_ttt='avg_time_to_throw', qb_agg='aggressiveness',
                 qb_cpoe='completion_percentage_above_expectation', qb_acay='avg_completed_air_yards')
    for feat, src in _nmap.items():
        if src not in ng.columns:
            continue
        ng['_v'] = ng[src]
        # walk-forward league mean of all earlier NGS weeks (not the full-sample mean)
        lg_map = {}
        _g = ng.groupby('gkey')['_v'].agg(['sum', 'count']).sort_index()
        _cs = _g.cumsum().shift().fillna(0)
        _lg = (_cs['sum'] / _cs['count'].replace(0, np.nan))
        nc_ = asof_cum(ng, 'qb', ['_v', 'one'], TG, 'qb_id')
        lg = TG.gkey.map(_lg).astype(float)
        # Week 1 (or any row with no earlier NGS) stays at 0 — never the full-sample mean (that would leak future weeks).
        lg = lg.fillna(0.0)
        F[feat] = ((nc_['_v'] + 4 * lg) / (nc_['one'] + 4) - lg).where(nc_['one'] > 0, 0.0)
# Stage 3 team-level free features (walk-forward, shrunk). TG is ordered by gkey here. A feature with too little history across the
# completed rows is zeroed everywhere (coverage gate) so the ridge never standardizes a handful of non-zero rows.
try:
    _fs_team = FS.team_features(TG, FSD, snap=SN)
except Exception as e:  # noqa: BLE001
    print('free_sources: team features failed ->', str(e)[:160], flush=True)
    _fs_team = pd.DataFrame(index=TG.index)
for c in FS.TEAM_FEATS:
    F[c] = _fs_team[c] if c in _fs_team else np.nan
# 5+ rusher rate from this season's FTN n_pass_rushers (walk-forward, shrunk, blended with the prior).
# Cover 3 / Cover 4 stay on the prior: FS.COVER34_PROXY_ENABLED is false (1-high / 2-high is not that split).
try:
    _r5 = FS.rush5_counts(FTN, P)
    if _r5 is not None and len(_r5):
        F['opp_rush5'] = FS.apply_ftn_rush5(F['opp_rush5'] if 'opp_rush5' in F.columns else None, TG, _r5, FSD.get('priors')).values
        SOURCES['ftn_rush5'] = dict(ok=True, rows=int(len(_r5)))
    else:
        SOURCES['ftn_rush5'] = dict(ok=False, error='no charted n_pass_rushers; opp_rush5 stays on the participation prior')
except Exception as e:  # noqa: BLE001
    print('free_sources: ftn rush5 failed ->', str(e)[:160], flush=True)
    SOURCES['ftn_rush5'] = dict(ok=False, error=str(e)[:120])
FS_COV.update(FS.coverage_gate(F, FS.TEAM_FEATS, TG.pts.notna().values, gkeys=TG.gkey.values, min_rows=FS.TEAM_MIN_ROWS))
print('free_sources team coverage', {k: v['coverage'] for k, v in FS_COV.items()}, flush=True)
# OL continuity / OL out (snap counts)
SN['gkey'] = SN.season * 100 + SN.week
ol = SN[SN.position.isin(['T', 'G', 'C', 'OL', 'OT', 'OG'])]
top5 = ol.sort_values('offense_snaps', ascending=False).groupby(['team', 'gkey']).player.apply(lambda s: frozenset(s.head(5)))
# CTO PR #56: OL starters out = the team's usual top-5 OL (snaps over its previous 4 games) listed Out or Doubtful on the official
# pre-kickoff injury report (nflverse injuries). Never the game's own snap list. Missing report file -> neutral 0 (recorded in sources).
INJ = {}
for y in YEARS:
    b = probe(f'injuries_{y}', f'{REL}/injuries/injuries_{y}.parquet')
    if not b: continue
    try:
        ij = pd.read_parquet(io.BytesIO(b), columns=['season', 'week', 'team', 'gsis_id', 'report_status'])
        assert not [c for c in ij.columns if BAN.search(c)]
        ij = ij[ij.report_status.isin(['Out', 'Doubtful'])]; ij['team'] = ij.team.replace(NORM)
        for (t_, w_), g_ in ij.groupby(['team', 'week']): INJ[(t_, int(y) * 100 + int(w_))] = set(g_.gsis_id)
    except Exception as e:  # noqa: BLE001
        SOURCES[f'injuries_{y}']['parse_error'] = str(e)[:120]
# Upcoming week: nflverse has no report yet, so ol_out was 0. Use the current Out/Doubtful report
# and suspensions. A week that already has nflverse Out/Doubtful rows keeps those (walk-forward).
LIVE_OL = {}
if NEXT:
    try:
        import injury_report as IR
        LIVE_OL = IR.upcoming_ol_out(NEXT[0], NEXT[1], PL, FS.TEAM_NAME_TO_ABBR)
        SOURCES['injury_report_live'] = dict(ok=True, teams=len(LIVE_OL))
    except Exception as e:  # noqa: BLE001
        print('injury report for upcoming ol_out skipped:', str(e)[:160], flush=True)
        SOURCES['injury_report_live'] = dict(ok=False, error=str(e)[:120])


def _out_ids(team, gk):
    ids = INJ.get((team, gk), set())
    if ids:
        return ids
    if NEXT and int(gk) == int(NEXT[0]) * 100 + int(NEXT[1]):
        return set(LIVE_OL.get(team) or ())
    return set()


olg = ol.assign(gsis=ol.pfr_player_id.map(dict(zip(PL.pfr_id, PL.gsis_id))))
out_ = {}
for t, g in TG.groupby('team'):
    ks = sorted(olg[olg.team == t].gkey.unique())
    for gk in g.gkey:
        prev = [k for k in ks if k < gk][-4:]
        if not prev: continue
        w = olg[(olg.team == t) & olg.gkey.isin(prev)].groupby('gsis').offense_snaps.sum().nlargest(5).index
        out_[(t, gk)] = float(sum(1 for p_ in w if p_ in _out_ids(t, gk)))
# continuity for game k uses the two games BEFORE k: shift the key by one game
F['ol_cont'] = np.nan; F['ol_out'] = 0.0
for t, g in TG.groupby('team'):
    ks = sorted(k for (tt, k) in top5.index if tt == t)
    for i_, gk in zip(g.index, g.gkey):
        prev = [k for k in ks if k < gk]
        F.at[i_, 'ol_cont'] = (len(top5[(t, prev[-1])] & top5[(t, prev[-2])]) / 5.0) if len(prev) >= 2 else np.nan
        F.at[i_, 'ol_out'] = out_.get((t, gk), 0.0)
# Upgrade ol_cont / ol_out from named LT/LG/C/RG/RT depth-chart starters when a pre-kickoff snapshot exists.
if DC is not None and len(DC) and 'gameday' in TG.columns:
    try:
        _games = TG[['game_id', 'team', 'gameday'] + (['gametime'] if 'gametime' in TG.columns else [])].copy()
        # Actual kickoff (gametime, Eastern, converted to UTC) when present; otherwise gameday 06:00 UTC
        # so an early international kickoff (~08:30 UTC) can never see a post-kickoff snapshot.
        _gt = _games['gametime'] if 'gametime' in _games.columns else [None] * len(_games)
        _games['asof'] = [FF.kickoff_asof(gd, gt) for gd, gt in zip(_games['gameday'], _gt)]
        _starters = FF.depth_starters_by_game(DC, _games)
        for t, g in TG.groupby('team'):
            gids = list(g.sort_values('gkey').game_id)
            for i_, gid, gk in zip(g.index, g.game_id, g.gkey):
                ov = FF.ol_cont_from_maps(_starters, t, gids, gid)
                if ov is not None:
                    F.at[i_, 'ol_cont'] = ov
                st = _starters.get((gid, t)) or []
                if st:
                    F.at[i_, 'ol_out'] = FF.ol_out_count(st, _out_ids(t, gk))
    except Exception as e:  # noqa: BLE001
        print('depth-chart OL upgrade skipped:', str(e)[:160], flush=True)
F['ol_cont'] = F.ol_cont.fillna(0.8)  # neutral fill (no full-sample centring; standardisation is walk-forward)
print('team features', F.shape, f'{time.time()-t0:.0f}s', flush=True)

# ================= player-game rows
p2g = dict(zip(PL.pfr_id, PL.gsis_id)); gname = dict(zip(PL.gsis_id, PL.display_name))
A = SN[SN.offense_snaps >= 8].copy(); A['gsis'] = A.pfr_player_id.map(p2g); A = A.dropna(subset=['gsis'])
pa = pl[(pl.pass_attempt == 1) & (pl.sack != 1)]
qb = pa.groupby(['game_id', 'passer_player_id']).agg(pass_att=('pass_attempt', 'sum'), completions=('complete_pass', 'sum'), pass_yds=('passing_yards', 'sum'),
                                                  pass_td=('pass_touchdown', 'sum'), ints=('interception', 'sum'))
ru = pl[pl.rush_attempt == 1].groupby(['game_id', 'rusher_player_id']).agg(rush_att=('rush_attempt', 'sum'), rush_yds=('rushing_yards', 'sum'))
tg = pa[pa.receiver_player_id.notna()]
rc = tg.groupby(['game_id', 'receiver_player_id']).agg(targets=('pass_attempt', 'sum'), receptions=('complete_pass', 'sum'), rec_yds=('receiving_yards', 'sum'))
for d in (qb, ru, rc): d.index.names = ['game_id', 'gsis']
A = A.set_index(['game_id', 'gsis']).join(qb).join(ru).join(rc).reset_index()
SC_ = ['pass_att', 'completions', 'pass_yds', 'pass_td', 'ints', 'rush_att', 'rush_yds', 'targets', 'receptions', 'rec_yds']
A[SC_] = A[SC_].fillna(0); A['rush_rec_yds'] = A.rush_yds + A.rec_yds
A['gkey'] = A.season * 100 + A.week
A = A[['game_id', 'gsis', 'gkey', 'season', 'week', 'team', 'position', 'offense_snaps'] + SC_ + ['rush_rec_yds']]
if NEXT:  # upcoming rows: players active in the team's last 3 played games
    nxt = TG[TG.pts.isna()]
    rows = []
    for r in nxt.itertuples():
        last3 = sorted(A[A.team == r.team].gkey.unique())[-3:]
        cand = A[(A.team == r.team) & A.gkey.isin(last3)].sort_values('gkey').drop_duplicates('gsis', keep='last')
        for c in cand.itertuples():
            rows.append(dict(game_id=r.game_id, gsis=c.gsis, gkey=r.gkey, season=r.season, week=r.week, team=r.team, position=c.position, offense_snaps=np.nan))
    if rows: A = pd.concat([A, pd.DataFrame(rows)], ignore_index=True)
A = A.sort_values(['gkey', 'gsis'], kind='stable').drop_duplicates(['gsis', 'game_id']).reset_index(drop=True)
TGi = TG.set_index(['game_id', 'team'])
A = A.join(TGi[['opp', 'qb_id', 'wind_split_raw']], on=['game_id', 'team'])
FX = F.join(TG[['game_id', 'team']]).set_index(['game_id', 'team'])
A = A.join(FX, on=['game_id', 'team'])
# Stage 3 player-level free features (NGS rushing / receiving, ESPN usage); earlier weeks only, 0.0 for ineligible positions
try:
    _fsp, _fse, _fsh = FS.player_features(A, FSD, id_map=ESPN2G, with_history=True)
except Exception as e:  # noqa: BLE001
    print('free_sources: player features failed ->', str(e)[:160], flush=True)
    _fsp, _fse, _fsh = pd.DataFrame(np.nan, index=A.index, columns=FS.PLAYER_FEATS), {}, {}
for c in FS.PLAYER_FEATS:
    A[c] = _fsp[c].values
FS_COV.update(FS.coverage_gate(A, FS.PLAYER_FEATS, A.offense_snaps.notna().values, eligible=_fse, gkeys=A.gkey.values, history=_fsh, min_cov=0.0))
A['exp_trail'] = pd.Series(EXP_TRAIL.reindex(TG.index).values, index=pd.MultiIndex.from_frame(TG[['game_id', 'team']])).reindex(list(zip(A.game_id, A.team))).values
gbA = A.groupby('gsis', sort=False)
STATS = ML.STATS
for st in STATS[:-1]:
    c = ML.COL[st]
    A['pred_' + c] = gbA[c].transform(lambda x: x.shift().rolling(8, min_periods=3).mean())
A['pred_targets'] = gbA['targets'].transform(lambda x: x.shift().rolling(8, min_periods=3).mean())
# personnel: same-position players on field (summed offense pct), last 4 team games
SN['pg'] = SN.position.map({'WR': 'WR', 'TE': 'TE', 'RB': 'RB', 'FB': 'RB'})
pp = SN[SN.pg.notna()].groupby(['team', 'gkey', 'pg']).offense_pct.sum().reset_index()
pp['offense_pct'] = pp.offense_pct.where(pp.offense_pct <= 6, pp.offense_pct / 100)  # pct may be 0-1 or 0-100
pp = pp.sort_values('gkey', kind='stable'); pp['key'] = pp.team + '|' + pp.pg
pp['dev'] = pd.concat([prior_dev(g_, 'key', 'offense_pct', win=4, k=1) for _, g_ in pp.groupby('pg')])  # per position group (WR vs WR league)
pp2 = pp.set_index(['team', 'gkey', 'pg']).dev
A['pg'] = A.position.map({'WR': 'WR', 'TE': 'TE', 'RB': 'RB', 'FB': 'RB'})
# for upcoming rows (no snap entry yet) use the team's latest value
A['personnel'] = [pp2.get((t, k, g), np.nan) if isinstance(g, str) else 0.0 for t, k, g in zip(A.team, A.gkey, A.pg)]
A['personnel'] = A.groupby(['team', 'pg'], dropna=False).personnel.transform(lambda s: s.ffill()).fillna(0)
# chemistry with this game's starting QB
ch_ev = tg[tg.cpoe_i.notna()].copy(); ch_ev['gkey'] = ch_ev.season * 100 + ch_ev.week
ch_ev['pair'] = ch_ev.receiver_player_id + '|' + ch_ev.passer_player_id; ch_ev['one'] = 1.0
A['pair'] = A.gsis.astype(str) + '|' + A.qb_id.astype(str)
cc = asof_cum(ch_ev, 'pair', ['cpoe_i', 'one'], A, 'pair')
A['chem'] = np.where(A.position.isin(['WR', 'TE', 'RB']), cc.cpoe_i / (cc.one + 30), 0.0)
# red-zone share and lead/trail split
opp_ev = pl[(pl.rush_attempt == 1) | ((pl.pass_attempt == 1) & pl.receiver_player_id.notna())].copy()
opp_ev['pid'] = opp_ev.rusher_player_id.fillna(opp_ev.receiver_player_id)
opp_ev['rz'] = (opp_ev.yardline_100 <= 20).astype(float); opp_ev['tr'] = (opp_ev.score_differential <= -8).astype(float); opp_ev['ld'] = (opp_ev.score_differential >= 8).astype(float)
opp_ev['one'] = 1.0; opp_ev['gkey'] = opp_ev.season * 100 + opp_ev.week
tt = opp_ev.groupby(['game_id', 'posteam'])[['one', 'rz', 'tr', 'ld']].sum().add_prefix('t_')
pe = opp_ev.groupby(['game_id', 'posteam', 'pid', 'gkey'])[['one', 'rz', 'tr', 'ld']].sum().reset_index().join(tt, on=['game_id', 'posteam'])
cs = asof_cum(pe, 'pid', ['one', 'rz', 'tr', 'ld', 't_one', 't_rz', 't_tr', 't_ld'], A, 'gsis')
sh_all = cs.one / cs.t_one.replace(0, np.nan); sh_rz = cs.rz / cs.t_rz.replace(0, np.nan)
A['rz_share'] = ((sh_rz - sh_all) * cs.t_rz / (cs.t_rz + 30)).fillna(0)
sp_ = ((cs.tr / cs.t_tr.replace(0, np.nan)) - (cs.ld / cs.t_ld.replace(0, np.nan))) / sh_all.clip(lower=.02)
sp_ = (sp_ * np.minimum(cs.t_tr, cs.t_ld) / (np.minimum(cs.t_tr, cs.t_ld) + 50)).fillna(0)
A['state_split'] = np.where(A.position == 'QB', A.exp_trail, sp_ * A.exp_trail)
A['wind_split'] = A.wind_split.fillna(0)
print('player rows', len(A), f'{time.time()-t0:.0f}s', flush=True)

# h2h per stat: prior residuals vs this opponent, weighted up when the same QB, coach, and OL match
# (games.csv starting QB / coach + snap-count top-5 OL). Walk-forward, shrunk n_eff/(n_eff+4).
if 'coach' not in A.columns:
    A = A.join(TGi[['coach']], on=['game_id', 'team'])
# ol_key (events) = this completed game's snap top-5; ol_key_q (queries) = previous game only
_ol_sets = {}
try:
    for (t_, k_), s_ in top5.items():
        _ol_sets[(t_, int(k_))] = frozenset(s_)
except Exception:  # noqa: BLE001
    _ol_sets = {}

# Query rows always use the previous game's OL (gkey < query) or a pre-kickoff depth-chart
# set — never this game's own snaps (those are post-kickoff). Completed historical events
# may keep the game's own snap top-5.
A['ol_key'] = [H2Hmod.ol_set_for_event(_ol_sets, t, k) for t, k in zip(A.team, A.gkey)]
A['ol_key_q'] = [H2Hmod.ol_set_for_query(_ol_sets, t, k) for t, k in zip(A.team, A.gkey)]

def h2h(c):
    ev_df = A[A['pred_' + c].notna() & A[c].notna()][['gsis', 'opp', 'gkey', c, 'pred_' + c, 'qb_id', 'coach', 'ol_key']].copy()
    ev_df['r'] = (ev_df[c] / ev_df['pred_' + c].clip(lower=.5) - 1).clip(-1, 3)
    ev = ev_df.to_dict('records')
    q = A[['gsis', 'opp', 'gkey', 'qb_id', 'coach']].copy()
    q['ol_key'] = A['ol_key_q']
    q = q.to_dict('records')
    return pd.Series(H2Hmod.h2h_weighted(ev, q, k=4.0), index=A.index)
H2H = {st: h2h(ML.COL[st]) for st in STATS[:-1]}

# team-points rows
T = TG[['game_id', 'team', 'opp', 'gkey', 'season', 'week', 'pts', 'wind_split_raw']].join(F); T['pred_pts'] = T.groupby('team', sort=False).pts.transform(lambda x: x.shift().rolling(8, min_periods=3).mean())
for f in ('personnel', 'chem', 'rz_share', 'state_split'): T[f] = 0.0
T['h2h'] = 0.0
for f in ML.FEATS:
    if f not in T: T[f] = 0.0
T['position'] = 'TEAM'; T['gsis'] = T.team

sel = {'pass att': (A.position == 'QB') & (A.pred_pass_att >= 20), 'rush att': A.position.isin(['RB', 'FB']) & (A.pred_rush_att >= 5),
       'receptions': A.position.isin(['WR', 'TE', 'RB']) & (A.pred_targets >= 2.5)}
sel.update({'completions': sel['pass att'], 'pass yds': sel['pass att'], 'pass TDs': sel['pass att'], 'INTs': sel['pass att'],
            'rush yds': sel['rush att'], 'rec yds': sel['receptions'], 'rush+rec yds': A.position.isin(['RB']) & (A.pred_rush_att >= 5)})
# FIX G (Dec 5 2026, James: "why isn't all data being used"): the selection above is the CORE population the weights are fit on.
#  * PFR snap counts label some backs 'HB' (Chase Brown, Samaje Perine in 2026), which matched none of the lists, so those players
#    got no state row and no football-factor record at all. POSF maps HB -> RB and falls back to the players.csv position.
#  * WIDE adds every player the dashboard shows (low-volume backs and receivers, QB rushing, WR/TE rush+rec). Weights are still fit
#    on the CORE rows only (same weights as before for core lines); the added rows get the same week-by-week walk-forward weights,
#    and their out-of-sample MAE is reported separately (by_season_added / by_group_added). FIQ_R21_WIDE=0 restores the old set.
POSF = A.position.replace({'HB': 'RB'})
POSF = POSF.where(POSF.isin(['QB', 'RB', 'FB', 'WR', 'TE']), A.gsis.map(POS)).fillna(A.position)
A['pos_fixed'] = POSF
WIDE = os.environ.get('FIQ_R21_WIDE', '1') != '0'
selw = {'pass att': (POSF == 'QB') & (A.pred_pass_att >= 10),
        'rush att': POSF.isin(['RB', 'FB', 'QB', 'WR']) & (A.pred_rush_att >= 1),
        'receptions': POSF.isin(['WR', 'TE', 'RB', 'FB']) & (A.pred_targets >= 0.5)}
selw.update({'completions': selw['pass att'], 'pass yds': selw['pass att'], 'pass TDs': selw['pass att'], 'INTs': selw['pass att'],
             'rush yds': selw['rush att'], 'rec yds': selw['receptions'],
             'rush+rec yds': POSF.isin(['RB', 'FB', 'WR', 'TE']) & ((A.pred_rush_att >= 1) | (A.pred_targets >= 0.5))})
for _k in selw:
    selw[_k] = selw[_k] | sel[_k]   # the core set is always inside the wide set


def added_group(st, raw_pos, pos):
    if raw_pos == 'HB':
        return 'HB label (was dropped)'
    if pos == 'QB' and st in ('rush att', 'rush yds'):
        return 'QB rushing'
    if pos in ('WR', 'TE') and st == 'rush+rec yds':
        return 'WR/TE rush+rec'
    if pos == 'QB':
        return 'low-volume QB'
    return 'low-volume ' + ('back' if pos in ('RB', 'FB') else 'receiver')

# live control parameters (model_flags.json on main, fit through week 7)
MF = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'football', 'config', 'model_flags.json')))
KL = {k: float(v) for k, v in MF['publish_conservative']['k'].items()}
ZL = {k: float(v) for k, v in ((MF.get('publish_triplet') or {}).get('z') or {}).items()}
LAM = 0.05; QG = np.round(np.arange(0.0, 0.501, 0.02), 2); QH = np.round(np.arange(0.5, 1.0001, 0.02), 2); MINR = 300
RES = dict(meta=dict(built=time.strftime('%Y-%m-%d %H:%M %Z'), years=YEARS, held_out=HELD, next=NEXT, lam=LAM, shrink=ML.SHRINK, cap=ML.CAP, n0=ML.N0,
                     floor_method=MR.METHOD, floor_q=MR.FLOOR_Q, ceil_q=MR.CEIL_Q, proxy='trailing 8-game mean, >=3 prior active games',
                     note='weights and shrink for week w use weeks < w only; floor/ceiling quantiles are fixed (0.10/0.90), never fit to a hit rate; coverage numbers are information only',
                     standins=['starting QB: games.csv *_qb_id (nflverse pre-fills projected starters)', 'OL out: official pre-kickoff injury report (Out/Doubtful), and for the upcoming week the current Out/Doubtful report plus suspensions when nflverse has no rows yet; not game snaps',
                               'MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here)',
                               'WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live'],
                     overlap={f: ML.OVERLAP[f] for f in ML.OVERLAP}, team_overlap={f: ML.TEAM_OVERLAP[f] for f in ML.TEAM_OVERLAP}), sources=SOURCES, stats={})
STATE = dict(version=1, built=RES['meta']['built'], season=NEXT[0] if NEXT else None, week=NEXT[1] if NEXT else None, feats=ML.FEATS, weights={}, rows={},
             rule='Football metrics only. No betting, line, odds or Kalshi data.', referee_priors={})
try:
    import referee_assignments as RA
    hist, seen = [], set()
    for rec in GR.itertuples():
        if rec.referee in {'?', ''} or rec.pens != rec.pens or rec.plays_g != rec.plays_g:
            continue
        if rec.game_id in seen:
            continue
        seen.add(rec.game_id)
        hist.append(dict(game_id=rec.game_id, season=int(rec.gkey) // 100, week=int(rec.gkey) % 100,
                         gkey=int(rec.gkey), referee=rec.referee, pens=float(rec.pens), plays_g=float(rec.plays_g)))
    if NEXT and hist:
        asof = int(NEXT[0]) * 100 + int(NEXT[1])
        for name in sorted({h['referee'] for h in hist}):
            feat = RA.tendencies_asof(hist, name, asof)
            if feat:
                STATE['referee_priors'][feat['referee']] = dict(ref_pen=feat['ref_pen'], ref_plays=feat['ref_plays'], n=feat['n'])
except Exception as e:  # noqa: BLE001
    print('referee priors skipped:', str(e)[:160], flush=True)


def wk_prefix(wkidx, M, nw):
    s = np.zeros((nw + 1,) + M.shape[1:]); np.add.at(s, wkidx + 1, M); return np.cumsum(s, axis=0)


for st in STATS:
    c = ML.COL[st]
    if st == 'team points':
        D = T[T['pred_pts'].notna()].copy(); D['x_h2h'] = 0.0
    else:
        D = A[(selw[st] if WIDE else sel[st]) & A['pred_' + c].notna()].copy(); D['x_h2h'] = H2H[st].reindex(D.index).fillna(0)
        D['core'] = sel[st].reindex(D.index).fillna(False).values
    D = D.sort_values('gkey', kind='stable')
    core = D['core'].values.astype(bool) if 'core' in D else np.ones(len(D), bool)   # FIX G: fit on core rows only
    X = D[[f if f != 'h2h' else 'x_h2h' for f in ML.FEATS]].astype(float).fillna(0).values
    p = D['pred_' + c].values.astype(float); a = D[c].values.astype(float); yrs = D.season.values
    has = ~np.isnan(a)
    hasf = has & core   # FIX G: only core rows enter the fit, the shrink ablation and the band prior
    wk = pd.factorize(D.gkey, sort=True)[0]; nw = wk.max() + 1; Fn = X.shape[1]
    y = np.clip(np.where(has, a / np.maximum(p, .5) - 1, 0), -1, 3)
    Xh = X * hasf[:, None]
    Sx = wk_prefix(wk, Xh, nw); Sxy = wk_prefix(wk, Xh * y[:, None], nw)
    Sxx = np.zeros((nw + 1, Fn, Fn))
    for wi in range(nw):
        mw = wk == wi; Sxx[wi + 1] = Sxx[wi] + Xh[mw].T @ Xh[mw]
    Sy = wk_prefix(wk, y * hasf, nw); Nn = wk_prefix(wk, hasf.astype(float), nw)
    mult = np.ones(len(a)); CON = np.zeros((len(a), Fn)); fitted = np.zeros(len(a), bool)
    G = np.zeros(Fn); GN = 0; last = None; GAINS = np.full((len(a), Fn), np.nan)
    AM = ML.applied_mask(st).astype(float)  # overlap features: fit as controls, never applied (CTO PR #56 blocker 3)
    for wi in range(nw):
        m = wk == wi; n = Nn[wi]
        if n < MINR:
            continue
        mu = Sx[wi] / n; var = np.diag(Sxx[wi]) / n - mu ** 2; sd = np.sqrt(np.maximum(var, 0))
        ok = sd > 1e-9; sdd = np.where(ok, sd, 1.0)
        C = (Sxx[wi] - n * np.outer(mu, mu)) / np.outer(sdd, sdd); zy = (Sxy[wi] - n * mu * (Sy[wi] / n)) / sdd
        C[~ok, :] = 0; C[:, ~ok] = 0; C[~ok, ~ok] = 1; zy[~ok] = 0
        beta = np.linalg.solve(C + LAM * n * np.eye(Fn), zy); beta[~ok] = 0
        shr = np.where((GN >= MINR) & (G < 0), ML.SHRINK, 1.0)
        con = beta * (X[m] - mu) / sdd
        tot = np.clip((AM * shr * con).sum(1), -ML.CAP, ML.CAP)
        mult[m] = 1 + tot; CON[m] = AM * shr * con; fitted[m] = True
        mh = m & hasf
        if mh.any():  # out-of-sample ablation gains on this week's rows (used only for LATER weeks)
            pm, am, cm = p[mh], a[mh], (AM * shr * beta * (X[mh] - mu) / sdd)
            full = np.abs(am - pm * (1 + np.clip(cm.sum(1), -ML.CAP, ML.CAP)))
            wo = np.abs(am[:, None] - pm[:, None] * (1 + np.clip(cm.sum(1)[:, None] - cm, -ML.CAP, ML.CAP)))
            g_ = (wo - full[:, None]); G += g_.sum(0); GN += mh.sum(); GAINS[mh] = g_
        last = dict(beta=beta.tolist(), mu=mu.tolist(), sd=sdd.tolist(), shrink=shr.tolist(), n=float(n), week=int(D.gkey.values[m][0]))
    pa_ = p * mult
    # ---------- per-player bands at FIXED quantiles 0.10 / 0.90 (comparison only; no weekly refit to a hit-rate target)
    ids = D.gsis.values; prv = [None] * len(D)
    # own prior values must come from ALL his active rows (not only selected ones): build from A / T
    src = (T if st == 'team points' else A).sort_values('gkey', kind='stable')
    allv = {}
    for gid, gk, v in zip(src.gsis.values, src.gkey.values, src[c].values):
        allv.setdefault(gid, []).append((gk, v))
    for i, (gid, gk) in enumerate(zip(ids, D.gkey.values)):
        l = allv.get(gid, []); prv[i] = np.array([v for k_, v in l if k_ < gk and not np.isnan(v)][-16:], float)
    posk = (D.pos_fixed if 'pos_fixed' in D else D.position).replace({'FB': 'RB', 'HB': 'RB'}).values
    ratio = np.where(has, a / np.maximum(pa_, .5), np.nan)
    def own_q(Q):
        return np.stack([np.quantile(v, Q) / max(v.mean(), .5) if len(v) >= 3 else np.full(len(Q), np.nan) for v in prv])
    oq, oh = own_q(QG), own_q(QH); nown = np.array([len(v) if len(v) >= 3 else 0 for v in prv], float)
    pool_lo = np.zeros((len(D), len(QG))); pool_hi = np.zeros((len(D), len(QH)))
    for wi in range(nw):
        m = wk == wi
        for pk in np.unique(posk[m]):
            mm = m & (posk == pk); prior = ratio[(wk < wi) & (posk == pk) & hasf]
            if len(prior) < 50: prior = ratio[(wk < wi) & hasf]
            if len(prior) < 50: prior = np.array([0.5, 1.0, 1.5])
            pool_lo[mm] = np.quantile(prior, QG); pool_hi[mm] = np.quantile(prior, QH)
    def blend(own, pool):
        o = np.where(np.isnan(own), pool, own); w = nown[:, None]
        return (w * o + ML.N0 * pool) / (w + ML.N0)
    RL, RH = blend(oq, pool_lo), blend(oh, pool_hi)
    FL = np.stack([ML.floor_fix(pa_ * RL[:, j], pa_, st) for j in range(len(QG))], 1)
    CL = np.stack([ML.ceil_fix(pa_ * RH[:, j], pa_, st) for j in range(len(QH))], 1)
    jF = int(np.argmin(np.abs(QG - MR.FLOOR_Q))); jC = int(np.argmin(np.abs(QH - MR.CEIL_Q)))
    fl_after = FL[:, jF].astype(float); ce_after = CL[:, jC].astype(float); qsel = {wi: jF for wi in range(nw)}; qhsel = {wi: jC for wi in range(nw)}
    # ---------- MODEL RANGE (the live method): fixed 10th / 90th percentile of the model's own distribution around the adjusted prediction
    mr_fl = np.full(len(a), np.nan); mr_ce = np.full(len(a), np.nan)
    for i in range(len(a)):
        pv = float(pa_[i])
        if st in MR.POIS:
            b_ = MR.poisson_band(pv)
        else:
            v = prv[i]
            if len(v) < 3:
                continue  # fail closed: no model range -> no floor (live blanks the line)
            sd_ = float(np.std(v, ddof=1))
            sd_ = max(sd_, 0.25 * max(pv, 0)) if st in ML.YD or st == 'team points' else max(sd_, np.sqrt(max(pv, 0)))
            b_ = MR.normal_band(st, pv, None, None, sd=sd_)
        if b_:
            mr_fl[i], mr_ce[i] = b_
    # ---------- before: the live formula as it is (k fit through week 7, Poisson, A2 rec yds, sqrt ceiling)
    pr = ML.rnd(p, st)
    if st in ML.COUNT_POIS:
        fb = np.array([max([k_ for k_ in range(int(l) + 1) if poisson.sf(k_ - 1, max(l, .01)) >= 0.75] or [0]) for l in p], float)
        cb = np.array([max(int(round(l)), int(poisson.ppf(.80, max(l, .01)))) for l in p], float)
    else:
        if st == 'receptions':
            fb = np.array([max([k_ for k_ in range(int(round(l)) + 1) if poisson.sf(k_ - 1, max(round(l), .01)) >= 0.91] or [0]) for l in p], float)
        elif st == 'rec yds':
            a2 = np.array([np.quantile(v, .14) / max(v.mean(), .5) if len(v) >= 3 else np.nan for v in prv])
            fb = np.where(np.isnan(a2), KL[st] * pr, pr * np.nan_to_num(a2))
        else:
            fb = KL.get(st, 1.0) * pr
        fb = ML.floor_fix(fb, p, st)
        s_ = 10.0 if st in ML.YD else 1.0
        cb = ML.ceil_fix(pr + ZL.get(st, 1.5) * np.sqrt(np.maximum(pr, 0) * s_), p, st)
    fb = np.minimum(fb, pr)
    valid = (Nn[wk] >= MINR) & has & fitted
    out = dict(rows=int((valid & core).sum()), rows_added=int((valid & ~core).sum()), by_season={}, by_season_added={}, by_group_added={}, weights=None, oos={})
    # FIX G: added (non-core) rows, same walk-forward weights; MAE with vs without the layer, by season and by group
    rawp = D.position.values; posf_ = (D.pos_fixed if 'pos_fixed' in D else D.position).values
    grp = np.array([added_group(st, rp, pf) for rp, pf in zip(rawp, posf_)])
    for yy in EVAL:
        mm = valid & ~core & (yrs == yy)
        if mm.any():
            out['by_season_added'][int(yy)] = dict(n=int(mm.sum()), mae_before=float(np.abs(a[mm] - p[mm]).mean()), mae_after=float(np.abs(a[mm] - pa_[mm]).mean()),
                                                   mean_abs_move=float(np.abs(pa_[mm] / np.maximum(p[mm], 1e-9) - 1).mean()))
    hmA = valid & ~core & np.isin(yrs, HELD)
    for g in sorted(set(grp[hmA])):
        mm = hmA & (grp == g)
        out['by_group_added'][g] = dict(n=int(mm.sum()), mae_before=float(np.abs(a[mm] - p[mm]).mean()), mae_after=float(np.abs(a[mm] - pa_[mm]).mean()),
                                        mean_abs_move=float(np.abs(pa_[mm] / np.maximum(p[mm], 1e-9) - 1).mean()))
    for yy in EVAL:
        mm = valid & core & (yrs == yy)
        if not mm.any(): continue
        par = ML.rnd(pa_, st)
        out['by_season'][int(yy)] = dict(
            n=int(mm.sum()), mae_before=float(np.abs(a[mm] - p[mm]).mean()), mae_after=float(np.abs(a[mm] - pa_[mm]).mean()),
            floor_hit_before=float((a[mm] >= fb[mm]).mean()), floor_hit_after=float((a[mm] >= fl_after[mm]).mean()),
            floor_ratio_before=float(fb[mm].sum() / max(p[mm].sum(), 1e-9)), floor_ratio_after=float(fl_after[mm].sum() / max(p[mm].sum(), 1e-9)),
            mr_n=int((mm & ~np.isnan(mr_fl)).sum()), mr_missing=float(np.isnan(mr_fl[mm]).mean()),
            mr_floor_ratio=float(np.nansum(mr_fl[mm]) / max(pa_[mm][~np.isnan(mr_fl[mm])].sum(), 1e-9)),
            mr_ceil_ratio=float(np.nansum(mr_ce[mm]) / max(pa_[mm][~np.isnan(mr_ce[mm])].sum(), 1e-9)),
            mr_floor_zero=float((mr_fl[mm][~np.isnan(mr_fl[mm])] <= 0).mean()) if (~np.isnan(mr_fl[mm])).any() else None,
            mr_floor_med=float(np.nanmedian(mr_fl[mm])) if (~np.isnan(mr_fl[mm])).any() else None,
            mr_pred_med=float(np.median(pa_[mm])),
            mr_ceil_med=float(np.nanmedian(mr_ce[mm])) if (~np.isnan(mr_ce[mm])).any() else None,
            mr_floor_reached_info=float((a[mm][~np.isnan(mr_fl[mm])] >= mr_fl[mm][~np.isnan(mr_fl[mm])]).mean()) if (~np.isnan(mr_fl[mm])).any() else None,
            mr_ceil_cover_info=float((a[mm][~np.isnan(mr_ce[mm])] <= mr_ce[mm][~np.isnan(mr_ce[mm])]).mean()) if (~np.isnan(mr_ce[mm])).any() else None,
            floor_zero_before=float((fb[mm] <= 0).mean()), floor_zero_after=float((fl_after[mm] <= 0).mean()),
            pred_hit_before=float((a[mm] >= pr[mm]).mean()), pred_hit_after=float((a[mm] >= par[mm]).mean()),
            ceil_cov_before=float((a[mm] <= cb[mm]).mean()), ceil_cov_after=float((a[mm] <= ce_after[mm]).mean()),
            ceil_ratio_before=float(cb[mm].sum() / max(p[mm].sum(), 1e-9)), ceil_ratio_after=float(ce_after[mm].sum() / max(p[mm].sum(), 1e-9)))
    hm = valid & core & np.isin(yrs, HELD)
    for j, f in enumerate(ML.FEATS):
        gv = GAINS[hm, j]; gv = gv[~np.isnan(gv)]
        out['oos'][f] = dict(mae_gain=float(gv.mean()) if len(gv) else None, n=int(len(gv)))
    if last:
        last['oos'] = {f: out['oos'][f]['mae_gain'] for f in ML.FEATS}
        out['weights'] = {f: dict(beta=last['beta'][j], shrink=last['shrink'][j], applied=bool(AM[j]), covered_by=ML.overlap_reason(st, f)) for j, f in enumerate(ML.FEATS)}
        out['fit_week'] = last['week']
        STATE['weights'][st] = last
    jq, jh = qsel.get(nw - 1, 0), qhsel.get(nw - 1, len(QH) - 1)
    out['band'] = dict(q_last=float(QG[jq]), qh_last=float(QH[jh]), q_2026=[float(QG[qsel[w_]]) for w_ in range(nw) if w_ in qsel and D.season.values[wk == w_][0] == Y1])
    RES['stats'][st] = out
    # ---------- state rows for the upcoming week
    up = ~has & (D.season.values == (NEXT[0] if NEXT else -1)) & (D.week.values == (NEXT[1] if NEXT else -1))
    for i in np.where(up)[0]:
        r = D.iloc[i]
        key = f"{r.team}|{r.gsis}"
        row = STATE['rows'].setdefault(key, dict(team=r.team, gsis=r.gsis, name=gname.get(r.gsis, r.gsis) if st != 'team points' else r.team,
                                                 position=r.position, opp=r.opp, wind_split_raw=float(r.wind_split_raw) if not pd.isna(r.wind_split_raw) else 0.0,
                                                 x_by_stat={}, band={}, core={}))
        row['x_by_stat'][st] = {f: float(X[i, j]) for j, f in enumerate(ML.FEATS)}
        row.setdefault('core', {})[st] = bool(core[i])   # FIX G: False = added (display) row; live shows its factors but does not apply them
        row['band'][st] = dict(lo=float(RL[i, jq]), hi=float(RH[i, jh]), n=int(nown[i]), q=float(QG[jq]), qh=float(QH[jh]),
                               pos_lo=float(pool_lo[i, jq]), pos_hi=float(pool_hi[i, jh]), proxy_pred=float(p[i]), mult=float(mult[i]))
    print(st, 'rows', out['rows'], json.dumps(out['by_season'].get(Y1, {})), f'{time.time()-t0:.0f}s', flush=True)
STATE['fit_through'] = max([w.get('week', 0) for w in STATE['weights'].values()] or [0])
# Stage 3 context (never fitted): free-source health, coverage gates, and Sleeper injury body part on the upcoming-week rows
try:
    _sl = FSD.get('sleeper') or {}
    _inj = {}
    for _k, _v in (_sl.get('injuries') or {}).items():
        _g = _k if not _k.startswith('espn:') else ESPN2G.get(_k[5:])
        if _g: _inj[_g] = _v
    for _row in STATE['rows'].values():
        _v = _inj.get(_row.get('gsis'))
        if _v and (_v.get('status') or _v.get('body_part')):
            _row['sleeper_injury'] = dict(status=_v.get('status'), body_part=_v.get('body_part'))
    STATE['free_sources'] = dict(
        rule='Football data only. Context and walk-forward features; Sleeper is never fitted. No betting, line, odds or Kalshi data.',
        status=[{k: v for k, v in i.items() if k != 'url'} for i in FSD['status'].as_list()], coverage=FS_COV,
        trench_snapshots={s_: sorted(int(w_) for w_ in ws_) for s_, ws_ in (FSD.get('trench_history') or {}).items()},
        participation_prior_seasons=sorted(int(y_) for y_ in (FSD.get('priors') or {})),
        sleeper_week=_sl.get('week'), sleeper_injured_with_body_part=sum(1 for v_ in _inj.values() if v_.get('body_part')))
except Exception as e:  # noqa: BLE001
    print('free_sources: state context failed ->', str(e)[:160], flush=True)
# CTO PR #56: BAN regex re-run on every derived frame and on every key/string field of the outputs
for nm_, fr in (('TG', TG), ('F', F), ('A', A), ('T', T)):
    assert not [c for c in fr.columns if BAN.search(str(c))], f'betting column in derived frame {nm_}'
def _keys(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            assert not BAN.search(str(k)), f'betting key in output: {path}/{k}'
            _keys(v, f'{path}/{k}')
    elif isinstance(o, list):
        for v in o[:50]: _keys(v, path)
_keys(RES); _keys(STATE)
json.dump(RES, open(f'{OUT}/r21_results.json', 'w'), indent=1, default=float)
try:  # P2 item 7 (Dec 18 2026): this season's feed status per metric, so live write-ups name a missing or late feed (display only)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
    import feed_check as FCK
    if NEXT:
        _fc = FCK.check(NEXT[0], NEXT[1])
        STATE['feeds'] = _fc['metrics']; STATE['feed_check'] = {k: _fc[k] for k in ('tool', 'checked_at', 'last_completed_week')}
        print('FEED CHECK:', {k: v.get('status') for k, v in _fc['feeds'].items()})
except Exception as e:  # noqa: BLE001
    print('feed check skipped:', str(e)[:120])
json.dump(STATE, open(f'{OUT}/metric_state.json', 'w'), default=float)
try:  # last-good backup of the free feeds (published to football-metrics, mirrored into NCB source_snapshots by ncb_sync)
    json.dump(FS.build_snapshot(FSD, built=RES['meta']['built'], coverage=FS_COV), open(f'{OUT}/free_sources_snapshot.json', 'w'), default=float)
except Exception as e:  # noqa: BLE001
    print('free_sources: snapshot not written ->', str(e)[:160], flush=True)
# ---------- markdown
L = ['# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)', '',
     f"Built {RES['meta']['built']}. Seasons {YEARS[0]}-{YEARS[-1]} ({YEARS[0]} warm-up). Held-out for OOS effects: {HELD}. Proxy prediction: {RES['meta']['proxy']}.",
     f"Ridge lambda {LAM} x n on standardized features; shrink x{ML.SHRINK} for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-{ML.CAP:.0%} (live: also inside the shared +-{ML.SHARED_CAP:.0%} 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).",
     'Stand-ins: ' + '; '.join(RES['meta']['standins']),
     'Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.', '',
     '## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model\'s own range; not tuned to a hit rate)', '',
     'Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.', '',
     '| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |', '|---|---|---|---|---|---|---|---|---|']
for st, d in RES['stats'].items():
    for lab, ys in ((str(Y1), [Y1]), ('held-out', HELD)):
        bs = [d['by_season'][y] for y in ys if y in d['by_season'] and d['by_season'][y].get('mr_n')]
        if not bs: continue
        n = sum(b['mr_n'] for b in bs); w = lambda k: sum((b[k] or 0) * b['mr_n'] for b in bs) / n
        L.append(f"| {st} ({lab}) | {n} | {w('mr_missing'):.1%} | {bs[-1]['mr_floor_med']:g} / {bs[-1]['mr_pred_med']:.1f} / {bs[-1]['mr_ceil_med']:g} | {w('mr_floor_ratio'):.2f} | {w('mr_floor_zero'):.1%} | {w('mr_ceil_ratio'):.2f} | {w('mr_floor_reached_info'):.3f} | {w('mr_ceil_cover_info'):.3f} |")
L += ['', '## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)', '',
      '| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |', '|---|---|---|---|---|---|---|---|---|']
for st, d in RES['stats'].items():
    for lab, ys in ((str(Y1), [Y1]), ('held-out', HELD)):
        bs = [d['by_season'][y] for y in ys if y in d['by_season']]
        if not bs: continue
        n = sum(b['n'] for b in bs); w = lambda k: sum(b[k] * b['n'] for b in bs) / n
        L.append(f"| {st} ({lab}) | {n} | {w('mae_before'):.2f} -> {w('mae_after'):.2f} | {w('floor_hit_before'):.3f} -> {w('floor_hit_after'):.3f} | {w('floor_ratio_before'):.2f} -> {w('floor_ratio_after'):.2f} | {w('floor_zero_before'):.1%} -> {w('floor_zero_after'):.1%} | {w('pred_hit_before'):.3f} -> {w('pred_hit_after'):.3f} | {w('ceil_cov_before'):.3f} -> {w('ceil_cov_after'):.3f} | {w('ceil_ratio_before'):.2f} -> {w('ceil_ratio_after'):.2f} |")
L += ['', '## Per-metric fitted weights (latest fit) and out-of-sample effect', '',
      'Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.', '',
      '| metric | feature | source status | ' + ' | '.join(RES['stats']) + ' |', '|---|---|---|' + '---|' * len(RES['stats'])]
for m in ML.METRICS:
    for f in m['feats']:
        cells = []
        for st, d in RES['stats'].items():
            w_ = (d.get('weights') or {}).get(f); o = d['oos'].get(f, {}).get('mae_gain')
            cells.append('-' if not w_ else f"{w_['beta']:+.3f}{'s' if w_['shrink'] < 1 else ''}{'' if w_.get('applied', True) else 'c'} / {o:+.3f}" if o is not None else f"{w_['beta']:+.3f}")
        L.append(f"| {m['label']} | {f} | {m['status']} | " + ' | '.join(cells) + ' |')
L += ['', '## Band quantiles (fixed, never refit)', '', f"- every stat: floor q {MR.FLOOR_Q}, ceiling q {MR.CEIL_Q}"]
L += ['', '## Source probes (stage 2 inputs)', ''] + [f"- {k}: {'available' if v.get('ok') else 'NOT available'} ({v.get('error') or v.get('seasons') or v.get('bytes')})" for k, v in SOURCES.items()]
L += ['', '## Stage 3 free sources (football only; walk-forward; 0 when unavailable)', '',
      'Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed\'s own active window (from its first',
      'data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.', '',
      '| feature | coverage in active window | rows with data | window start | active |', '|---|---|---|---|---|']
L += [f"| {k} | {v['coverage']:.0%} | {v['with_data']}/{v['rows']} (min {v['min_rows']}) | {v['window_start'] or '-'} | {'yes' if v['active'] else 'no (held at 0)'} |" for k, v in FS_COV.items()]
L += ['', 'Source health: ' + '; '.join(f"{i['name']}={'ok' if i['ok'] else 'FAILED'}" for i in FSD['status'].as_list())]
L += ['', '## FIX G: added lines (players outside the core fit set), same walk-forward weights, MAE without -> with the layer', '',
      '| stat | group | n (held-out) | MAE without layer | MAE with layer | change | mean move |', '|---|---|---|---|---|---|---|']
for _st, _o in RES['stats'].items():
    for _g, _v in sorted((_o.get('by_group_added') or {}).items()):
        L.append(f"| {_st} | {_g} | {_v['n']} | {_v['mae_before']:.3f} | {_v['mae_after']:.3f} | {(_v['mae_after'] / max(_v['mae_before'], 1e-9) - 1) * 100:+.2f}% | {_v['mean_abs_move'] * 100:.1f}% |")
L += ['', f"State rows for the upcoming week {NEXT}: {len(STATE['rows'])}"]
open(f'{OUT}/R21_RESULTS.md', 'w').write('\n'.join(L) + '\n')
print('done', f'{time.time()-t0:.0f}s')
