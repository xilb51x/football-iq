# Build unified player-week table 2005-2026 (REG only) from nflverse player_stats (1999-2024) + stats_player_week 2025/2026 (+ def stats).
import pandas as pd,numpy as np
D='/workspace/r10data/'
a=pd.read_parquet(D+'player_stats.parquet');a=a.rename(columns={'recent_team':'team','interceptions':'passing_interceptions'})
d=pd.read_parquet(D+'player_stats_def.parquet')[['season','week','season_type','player_id','team','def_sacks','def_qb_hits']]
a=a.merge(d,on=['season','week','season_type','player_id','team'],how='outer')
b=pd.concat([pd.read_parquet(D+f'spw_{y}.parquet') for y in (2025,2026)])
C=['player_id','player_display_name','position','season','week','season_type','team','opponent_team','attempts','completions','passing_yards','carries','rushing_yards','receptions','targets','receiving_yards','def_sacks','def_qb_hits']
P=pd.concat([a.rename(columns={'player_display_name':'player_display_name'})[[c for c in C if c in a]],b[C]])
P=P[(P.season_type=='REG')&(P.season>=2003)]
# fill names/positions for def rows
nm=P.dropna(subset=['player_display_name']).groupby('player_id')[['player_display_name','position']].last()
P=P.drop(columns=['player_display_name','position']).merge(nm,left_on='player_id',right_index=True,how='left')
G=pd.read_parquet(D+'games.parquet');G=G[G.game_type=='REG']
FIX={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['team','opponent_team']: P[c]=P[c].replace(FIX)
for c in ['home_team','away_team']: G[c]=G[c].replace(FIX)
L=pd.concat([G.assign(team=G.home_team,opp=G.away_team,home=1,rest=G.home_rest,orest=G.away_rest,pts=G.home_score,opts=G.away_score,coach=G.home_coach,ocoach=G.away_coach,qb=G.home_qb_id),
             G.assign(team=G.away_team,opp=G.home_team,home=0,rest=G.away_rest,orest=G.home_rest,pts=G.away_score,opts=G.home_score,coach=G.away_coach,ocoach=G.home_coach,qb=G.away_qb_id)])
L=L[['game_id','season','week','gameday','gametime','weekday','team','opp','home','rest','orest','pts','opts','coach','ocoach','qb','roof','surface','temp','wind','div_game','location','stadium_id','referee']]
P=P.merge(L,on=['season','week','team'],how='inner')
P['opp']=P['opp'];P=P.sort_values(['gameday','game_id']).reset_index(drop=True)
P.to_pickle('PW.pkl');L.to_pickle('TL.pkl');print(P.shape,P.season.min(),P.season.max(),P.groupby('season').size().tail(3).to_dict())
