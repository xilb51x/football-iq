# Holistic model v1.0 (Jan 1 2027, Claude): one pre-game feature row per player-week, all football metrics together.
# James Jan 1 2027: "Stop looking at individual metrics you need to look at all metrics holistically".
# Free nflverse 2026 data only (pbp, player weeks, snaps, injuries, schedule). No betting-market lines (James, Dec 26 2026: football data only).
# Every feature for week w uses games before week w, plus that week's injury report, venue, rest and weather.
import os, re, csv, gzip, collections as C
import numpy as np, pandas as pd
N = os.environ.get('FORM_NFL_DIR', '/tmp/form_nfl') + '/'
def norm(s): return re.sub(r'[^a-z]', '', re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', (s or '').lower()))
TARGETS = {'receptions': 'receptions', 'rec yds': 'receiving_yards', 'rush att': 'carries', 'rush yds': 'rushing_yards',
           'pass yds': 'passing_yards', 'pass att': 'attempts', 'completions': 'completions', 'pass TD': 'passing_tds',
           'INT': 'passing_interceptions', 'rush+rec yds': None, 'anytime TD': None}
BASE = ['targets', 'receptions', 'receiving_yards', 'carries', 'rushing_yards', 'attempts', 'completions', 'passing_yards',
        'passing_tds', 'passing_interceptions', 'rushing_tds', 'receiving_tds', 'target_share', 'air_yards_share', 'wopr',
        'receiving_air_yards', 'passing_epa', 'rushing_epa', 'receiving_epa', 'sacks_suffered']

def team_week():
    T = C.defaultdict(C.Counter)
    for p in csv.DictReader(gzip.open(N + 'play_by_play_2026.csv.gz', 'rt')):
        if p['season_type'] != 'REG' or p['play_type'] not in ('pass', 'run') or not p['posteam']: continue
        w = int(p['week']); o, d = T[(p['posteam'], w)], T[(p['defteam'], w)]
        epa = float(p['epa']) if p['epa'] not in ('', 'NA') else 0.0
        succ = epa > 0; ps = p['play_type'] == 'pass'
        wp = float(p['wp']) if p['wp'] not in ('', 'NA') else .5
        o['plays'] += 1; o['epa'] += epa; o['succ'] += succ; o['pass'] += ps
        d['dplays'] += 1; d['depa'] += epa; d['dsucc'] += succ
        if ps:
            o['sacked'] += p['sack'] == '1'; d['dpass'] += 1; d['dpass_epa'] += epa; d['dsack'] += p['sack'] == '1'
            d['dhit'] += p.get('qb_hit') == '1'
        else: d['drush'] += 1; d['drush_epa'] += epa
        if .2 <= wp <= .8 and p['qtr'] in ('1', '2', '3'):
            o['n'] += 1; o['npass'] += ps
            try: o['xpass'] += float(p['xpass'])
            except ValueError: pass
        if p['qtr'] in ('1', '2', '3', '4'):
            sec = float(p['game_seconds_remaining']) if p['game_seconds_remaining'] not in ('', 'NA') else 0
            o['lead_sum'] += float(p['score_differential']) if p['score_differential'] not in ('', 'NA') else 0
    rows = []
    for (t, w), s in T.items():
        rows.append(dict(team=t, week=w, **s))
    df = pd.DataFrame(rows).fillna(0).sort_values(['team', 'week'])
    return df

def build():
    sp = pd.read_csv(N + 'stats_player_week_2026.csv', low_memory=False)
    sp = sp[sp.season_type == 'REG'].copy()
    for c in BASE: sp[c] = pd.to_numeric(sp[c], errors='coerce').fillna(0)
    sp['rush+rec yds'] = sp.rushing_yards + sp.receiving_yards
    sp['anytime TD'] = sp.rushing_tds + sp.receiving_tds   # TD count; P(1+) and P(2+) come from a Poisson model
    sp['key'] = sp.team + '|' + sp.player_display_name.map(norm)
    sn = pd.read_csv(N + 'snap_counts_2026.csv', low_memory=False)
    sn = sn[sn.game_type == 'REG']
    sn['key'] = sn.team + '|' + sn.player.map(norm)
    sp = sp.merge(sn[['key', 'week', 'offense_pct']].drop_duplicates(['key', 'week']), on=['key', 'week'], how='left')
    sp['offense_pct'] = sp.offense_pct.fillna(0)
    # team totals per week -> shares
    tt = sp.groupby(['team', 'week'])[['targets', 'carries', 'receiving_air_yards']].sum().rename(columns=lambda c: 'team_' + c).reset_index()
    sp = sp.merge(tt, on=['team', 'week'])
    sp['cshare'] = sp.carries / sp.team_carries.replace(0, np.nan)
    sp['tshare'] = sp.targets / sp.team_targets.replace(0, np.nan)
    hist = BASE + ['rush+rec yds', 'anytime TD', 'offense_pct', 'cshare', 'tshare']
    sp = sp.sort_values(['key', 'week'])
    g = sp.groupby('key')
    F = sp[['key', 'player_id', 'player_display_name', 'position', 'team', 'opponent_team', 'week', 'game_id']].copy()
    F['pgames'] = g.cumcount()
    for c in hist:
        sh = g[c].shift(1)
        F[f'{c}_avg'] = sh.groupby(sp.key).expanding().mean().reset_index(level=0, drop=True)
        F[f'{c}_l3'] = sh.groupby(sp.key).rolling(3, min_periods=1).mean().reset_index(level=0, drop=True)
        F[f'{c}_last'] = sh
        F[f'{c}_ewm'] = sh.groupby(sp.key).transform(lambda s: s.ewm(halflife=2, ignore_na=True).mean())
    for c in ['receptions', 'receiving_yards', 'rushing_yards', 'passing_yards', 'carries', 'targets']:
        F[f'{c}_sd'] = g[c].shift(1).groupby(sp.key).expanding().std().reset_index(level=0, drop=True)
    F['pos'] = F.position.map({'QB': 0, 'RB': 1, 'FB': 1, 'WR': 2, 'TE': 3}).fillna(4)
    # targets
    for name, col in TARGETS.items():
        F['y_' + name] = sp[col if col else name].values
    # team + opponent priors from pbp
    tw = team_week()
    tw['pace'] = tw.plays; tw['epa_pp'] = tw.epa / tw.plays; tw['succ_r'] = tw.succ / tw.plays; tw['pass_r'] = tw['pass'] / tw.plays
    tw['proe'] = (tw.npass - tw.xpass) / tw.n.replace(0, np.nan); tw['npass_r'] = tw.npass / tw.n.replace(0, np.nan)
    tw['sacked_r'] = tw.sacked / tw['pass'].replace(0, np.nan); tw['lead'] = tw.lead_sum / tw.plays
    tw['d_epa'] = tw.depa / tw.dplays.replace(0, np.nan); tw['d_succ'] = tw.dsucc / tw.dplays.replace(0, np.nan)
    tw['d_pass_epa'] = tw.dpass_epa / tw.dpass.replace(0, np.nan); tw['d_rush_epa'] = tw.drush_epa / tw.drush.replace(0, np.nan)
    tw['d_sack_r'] = tw.dsack / tw.dpass.replace(0, np.nan); tw['d_hit_r'] = tw.dhit / tw.dpass.replace(0, np.nan)
    tw['d_pace'] = tw.dplays; tw['d_pass_r'] = tw.dpass / tw.dplays.replace(0, np.nan)
    tcols = ['pace', 'epa_pp', 'succ_r', 'pass_r', 'proe', 'npass_r', 'sacked_r', 'lead', 'd_epa', 'd_succ', 'd_pass_epa',
             'd_rush_epa', 'd_sack_r', 'd_hit_r', 'd_pace', 'd_pass_r']
    tw = tw.sort_values(['team', 'week'])
    # priors must be keyed to the week being predicted: shift gives value for the row's own week, so a team's next game
    # week (after a bye) needs the latest row at or before it
    allw = pd.MultiIndex.from_product([sorted(tw.team.unique()), range(1, 19)], names=['team', 'week']).to_frame(index=False)
    nxt = tw.groupby('team')[tcols].apply(lambda g: g.expanding().mean()).reset_index(level=0).assign(week=tw.week.values)
    nxt['week'] = nxt.week + 1  # "through week w" -> available for w+1.. ; forward-fill over byes
    ex = allw.merge(nxt, on=['team', 'week'], how='left').sort_values(['team', 'week'])
    ex[tcols] = ex.groupby('team')[tcols].ffill()
    l3 = tw.groupby('team')[tcols].apply(lambda g: g.rolling(3, min_periods=1).mean()).reset_index(level=0).assign(week=tw.week.values)
    l3['week'] = l3.week + 1
    e3 = allw.merge(l3, on=['team', 'week'], how='left').sort_values(['team', 'week'])
    e3[tcols] = e3.groupby('team')[tcols].ffill()
    ex = ex.merge(e3, on=['team', 'week'], suffixes=('_s', '_l3'))
    F = F.merge(ex.add_prefix('t_').rename(columns={'t_team': 'team', 't_week': 'week'}), on=['team', 'week'], how='left')
    F = F.merge(ex.add_prefix('o_').rename(columns={'o_team': 'opponent_team', 'o_week': 'week'}), on=['opponent_team', 'week'], how='left')
    # opponent defense vs position: per-game stats allowed to the position group, earlier weeks
    pg = sp.assign(pg=sp.position.replace({'FB': 'RB'})).groupby(['opponent_team', 'pg', 'week'])[
        ['targets', 'receiving_yards', 'receptions', 'carries', 'rushing_yards', 'passing_yards', 'attempts']].sum().reset_index()
    pg = pg.sort_values('week')
    dvp = []
    for (o, p), g in pg.groupby(['opponent_team', 'pg']):
        g = g.drop(columns=['opponent_team', 'pg']).set_index('week').reindex(range(1, 19))
        played = g.targets.notna()
        cum = g.fillna(0).cumsum().shift(1); n = played.astype(int).cumsum().shift(1)
        d = cum.div(n.replace(0, np.nan), axis=0); d['opponent_team'] = o; d['pg'] = p; d['week'] = d.index
        dvp.append(d.reset_index(drop=True))
    dvp = pd.concat(dvp).add_prefix('dvp_').rename(columns={'dvp_opponent_team': 'opponent_team', 'dvp_pg': 'pg', 'dvp_week': 'week'})
    F['pg'] = F.position.replace({'FB': 'RB'})
    F = F.merge(dvp, on=['opponent_team', 'pg', 'week'], how='left')
    # game: home, rest, roof, wind, temp, division (no market lines)
    gm = pd.read_csv(N + 'games.csv', low_memory=False)
    gm = gm[(gm.season == 2026) & (gm.game_type == 'REG')]
    gl = pd.concat([gm.assign(team=gm.home_team, home=1, rest=gm.home_rest, orest=gm.away_rest),
                    gm.assign(team=gm.away_team, home=0, rest=gm.away_rest, orest=gm.home_rest)])
    gl['dome'] = gl.roof.isin(['dome', 'closed']).astype(int)
    F = F.merge(gl[['game_id', 'team', 'home', 'rest', 'orest', 'dome', 'wind', 'temp', 'div_game']], on=['game_id', 'team'], how='left')
    # injuries: own status this week, and usage vacated by teammates listed Out/Doubtful
    inj = pd.read_csv(N + 'injuries_2026.csv', low_memory=False)
    inj = inj[inj.game_type == 'REG']
    st = {'Questionable': 1, 'Doubtful': 2, 'Out': 3}
    pr = {'Full Participation in Practice': 0, 'Limited Participation in Practice': 1, 'Did Not Participate In Practice': 2}
    inj['inj_status'] = inj.report_status.map(st).fillna(0); inj['inj_practice'] = inj.practice_status.map(pr).fillna(0)
    own = inj.groupby(['gsis_id', 'week'])[['inj_status', 'inj_practice']].max().reset_index().rename(columns={'gsis_id': 'player_id'})
    F = F.merge(own, on=['player_id', 'week'], how='left')
    F[['inj_status', 'inj_practice']] = F[['inj_status', 'inj_practice']].fillna(0)
    out = inj[inj.inj_status >= 2][['gsis_id', 'team', 'week']].rename(columns={'gsis_id': 'player_id'})
    sh = F[['player_id', 'team', 'week', 'tshare_l3', 'cshare_l3', 'targets_l3', 'carries_l3']]
    vac = out.merge(sh, on=['player_id', 'team', 'week'], how='left')
    # a player listed Out has no row that week: use his latest shares from an earlier week (never a later one)
    hist = F[['player_id', 'week', 'tshare_l3', 'cshare_l3']].dropna(subset=['player_id']).sort_values('week')
    hist = hist.assign(week=hist.week + 1)   # shares as of week w describe games before w; usable from w+1 on too
    v = vac.drop(columns=['tshare_l3', 'cshare_l3']).dropna(subset=['player_id']).sort_values('week')
    vac = pd.merge_asof(v, hist.rename(columns={'week': 'wk_'}).sort_values('wk_'), left_on='week', right_on='wk_', by='player_id',
                        direction='backward').drop(columns=['wk_'])
    vac = vac.groupby(['team', 'week'])[['tshare_l3', 'cshare_l3']].sum().rename(columns={'tshare_l3': 'vac_tshare', 'cshare_l3': 'vac_cshare'}).reset_index()
    nout = out.groupby(['team', 'week']).size().rename('team_out').reset_index()
    F = F.merge(vac, on=['team', 'week'], how='left').merge(nout, on=['team', 'week'], how='left')
    oo = nout.rename(columns={'team': 'opponent_team', 'team_out': 'opp_out'})
    F = F.merge(oo, on=['opponent_team', 'week'], how='left')
    F[['vac_tshare', 'vac_cshare', 'team_out', 'opp_out']] = F[['vac_tshare', 'vac_cshare', 'team_out', 'opp_out']].fillna(0)
    # simple game-script interactions the trees can also find on their own
    F['matchup_off'] = F.t_epa_pp_s - F.o_d_epa_s
    F['matchup_def'] = F.o_epa_pp_s - F.t_d_epa_s
    F['script'] = F.t_epa_pp_s - F.o_epa_pp_s + F.o_d_epa_s - F.t_d_epa_s
    F['pace_sum'] = F.t_pace_s + F.o_pace_s
    F['name'] = F.player_display_name.map(norm)
    return F[F.pgames >= 1].reset_index(drop=True)

if __name__ == '__main__':
    F = build()
    F.to_pickle(N + 'holistic_feat.pkl')
    print('rows', len(F), 'features', len([c for c in F.columns if not c.startswith('y_')]), 'weeks', F.week.min(), F.week.max())
