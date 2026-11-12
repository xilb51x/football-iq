#!/usr/bin/env python
"""R10 edge scan (DRAFT, display-only, NOT wired into the model).
Lists active *measured* edges per game for a given season/week, with the historical effect size from edges_player_controlled.csv
(player-clustered OLS vs within-team rolling-8 expectation, 2005-2026). Usage: r10venv/bin/python edges.py 2026 8 > edge_scan_wk8.md
Edges scanned (verdict REAL in R10): revenge_first, former_team(recent), former_coach, returning (missed>=2), weak opponent D (top-20% allowed),
cold/wind (Open-Meteo forecast for outdoor stadiums), dome. teammate-out needs the inactive list -> pass --out "Name,Name".
"""
import sys,json,urllib.request,pandas as pd,numpy as np
S,W=int(sys.argv[1]),int(sys.argv[2]);OUT=set(sys.argv[sys.argv.index('--out')+1].split(',')) if '--out' in sys.argv else set()
D='/workspace/football/backtest/improve_round10_20261026/'
E=pd.read_csv(D+'edges_player_controlled.csv').set_index(['stat','edge'])
def eff(stat,edge):
    try:r=E.loc[(stat,edge)]
    except KeyError:return None
    return r if r.verdict=='REAL' else None
G=pd.read_parquet('/workspace/r10data/games.parquet');FIX={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['home_team','away_team']:G[c]=G[c].replace(FIX)
WK=G[(G.season==S)&(G.week==W)]
if '--game' in sys.argv: WK=WK[(WK.away_team+'@'+WK.home_team)==sys.argv[sys.argv.index('--game')+1]]
P=pd.read_pickle(D+'PWR.pkl');P=P.sort_values('gameday')
LL={'ARI':(33.53,-112.26),'ATL':(33.76,-84.40),'BAL':(39.28,-76.62),'BUF':(42.77,-78.79),'CAR':(35.23,-80.85),'CHI':(41.86,-87.62),'CIN':(39.10,-84.52),'CLE':(41.51,-81.70),'DAL':(32.75,-97.09),'DEN':(39.74,-105.02),'DET':(42.34,-83.05),'GB':(44.50,-88.06),'HOU':(29.68,-95.41),'IND':(39.76,-86.16),'JAX':(30.32,-81.64),'KC':(39.05,-94.48),'LA':(33.95,-118.34),'LAC':(33.95,-118.34),'LV':(36.09,-115.18),'MIA':(25.96,-80.24),'MIN':(44.97,-93.26),'NE':(42.09,-71.26),'NO':(29.95,-90.08),'NYG':(40.81,-74.07),'NYJ':(40.81,-74.07),'PHI':(39.90,-75.17),'PIT':(40.45,-80.02),'SEA':(47.60,-122.33),'SF':(37.40,-121.97),'TB':(27.98,-82.50),'TEN':(36.17,-86.77),'WAS':(38.91,-76.86)}
def wx(team,day,hhmm):
    la,lo=LL[team]
    u=f'https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&hourly=temperature_2m,wind_speed_10m,precipitation&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=America%2FNew_York&start_date={day}&end_date={day}'
    try:
        j=json.load(urllib.request.urlopen(u,timeout=15))['hourly'];h=int(hhmm[:2]);i=min(range(len(j['time'])),key=lambda k:abs(int(j['time'][k][11:13])-h))
        return j['temperature_2m'][i],j['wind_speed_10m'][i],j['precipitation'][i]
    except Exception as e: return None
cur=P[P.season==S].groupby('player_id').tail(1)
cur=cur[(cur.week>=W-2)]
hist=P.groupby(['player_id','team']).agg(g=('game_id','size'),last=('gameday','max')).reset_index()
coachg=P.groupby(['player_id','coach']).size().rename('gc').reset_index()
teamweeks=P[P.season==S].groupby('team').week.apply(set).to_dict()
# opponent allowed percentile (latest)
def oppct(stat,grp):
    m=P.pos.isin(['WR','TE','RB']) if grp=='WRTERB' else P.pos.eq(grp)
    A=P[m&(P.season>=S-1)].groupby(['game_id','opp','gameday'])[stat].sum().reset_index().sort_values('gameday')
    r=A.groupby('opp')[stat].apply(lambda x:x.tail(8).mean());return r.rank(pct=True)
OPP={'receptions':oppct('receptions','WRTERB'),'rushing_yards':oppct('rushing_yards','RB')}
print(f'# Edge scan {S} week {W} (DRAFT, display-only; effects = historical 2005-2026, controlled; not applied to projections)\n')
for g in WK.itertuples():
    lines=[];roof=str(g.roof)
    if roof not in ('dome','closed'):
        w=wx(g.home_team,g.gameday,g.gametime)
        if w:
            t,ws,pr=w;lines.append(f'- PLACE: forecast {t:.0f}F, wind {ws:.0f} mph, precip {pr} mm at kickoff ({g.home_team} stadium, Open-Meteo)')
            if ws>=15: lines.append('  - windy>=15: rec yds -8.0% [-10.4,-5.7], pass yds -9.0% [-11.9,-6.1], RB rush yds +5.1% [+0.9,+9.3]')
            if t<=32: lines.append('  - cold<=32F: receptions -7.4% [-10.1,-4.7], pass yds -7.4% [-11.3,-3.5], RB rush yds +9.3% [+3.1,+15.5]')
    else: lines.append('- PLACE: dome/closed roof: receptions +3.1% [+1.8,+4.4], rec yds +3.6%')
    for side,tm,opp,oc in (('away',g.away_team,g.home_team,g.home_coach),('home',g.home_team,g.away_team,g.away_coach)):
        C=cur[cur.team==tm]
        for p in C.itertuples():
            pos='WR' if p.pos in('WR','TE') else p.pos;notes=[]
            stat='receiving_yards' if p.pos in ('WR','TE') else ('rushing_yards' if p.pos=='RB' else 'passing_yards')
            relevant=(p.pos=='QB' and (p.E_passing_yards or 0)>=150) or (p.E_receptions or 0)>=2 or (p.E_carries or 0)>=7
            if not relevant: continue
            h=hist[(hist.player_id==p.player_id)&(hist.team==opp)]
            if len(h) and h.g.sum()>=4:
                since=P[(P.player_id==p.player_id)&(P.opp==opp)&(P.gameday>h['last'].max())].shape[0]
                recent=(pd.Timestamp(g.gameday)-pd.Timestamp(h['last'].max())).days<=430
                if recent and since==0:
                    e=eff(stat,'revenge_first') if p.pos!='QB' else None
                    if e is None and p.pos in('WR','TE'): e=eff('targets','revenge_first')
                    notes.append(f'revenge (first meeting vs former team {opp}, {int(h.g.sum())} g there): '+(f'{e.name[0]} {e.eff_pct:+.1%} [{e.ci_lo:+.1%},{e.ci_hi:+.1%}]' if e is not None else 'effect NOT supported for this stat/position (CI spans 0)'))
                else: notes.append(f'former team {opp} ({int(h.g.sum())} g): small/none ({"recent" if recent else "old"} move)')
            cg=coachg[(coachg.player_id==p.player_id)&(coachg.coach==oc)].gc.sum()
            if cg>=8 and p.pos!='QB': notes.append(f'played {cg} g under opposing HC {oc}: receptions +3.1% [+1.5,+4.7]; rec yds/QB null')
            tw=sorted(w for w in teamweeks.get(tm,()) if w<W);pw=set(P[(P.player_id==p.player_id)&(P.season==S)].week)
            if len(tw)>=2 and tw[-1] not in pw and tw[-2] not in pw and pw: notes.append('RETURNING after >=2 missed games: rec yds -25% [-29,-22], rush yds -21%, pass yds -34% -> lower-probability')
            if p.player_display_name in OUT: continue
            if p.pos in ('WR','TE','RB') and OPP['receptions'].get(opp,0)>=.8 and p.pos!='RB': notes.append(f'weak pass D vs WR/TE/RB ({opp} top-20% allowed): receptions +3.2% [+1.8,+4.5]')
            if p.pos=='RB' and OPP['rushing_yards'].get(opp,0)>=.8: notes.append(f'weak run D ({opp} top-20% allowed): RB rush yds +12.3% [+9.2,+15.3]')
            if notes: lines.append(f'- {p.player_display_name} ({p.pos}, {tm}): '+'; '.join(notes))
    print(f'## {g.away_team}@{g.home_team} - {g.weekday} {g.gameday} {g.gametime} ET  (HC {g.away_coach} vs {g.home_coach})');print('\n'.join(lines) if lines else '- no measured edges active');print()
print('Not supported by data (null in R10): QB vs former team (pass yds +3.9% [-0.5,+8.3]), defenders vs former team (sacks n=79-299, null), player-vs-team career splits (null / slightly negative after controls), coach-vs-coach H2H (regresses), coach vs former team, QB vs former team at team level, travel, altitude, primetime, referee crew bias, lookahead (artifact), letdown.')
