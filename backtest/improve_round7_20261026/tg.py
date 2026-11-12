# team-game table from nflverse pbp 2021-2025 (+2026 pbp.csv.gz wk1-6): pass att, rush att, yards, TOs, QB change
import pandas as pd,numpy as np
C=['game_id','posteam','pass_attempt','rush_attempt','interception','fumble_lost','passer_player_id','sack','qb_scramble','passing_yards','rushing_yards','season_type','two_point_attempt','play_type']
F=[pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=C) for y in range(2021,2026)]
F.append(pd.read_csv('/workspace/football/pbp.csv.gz',usecols=C,low_memory=False))
P=pd.concat(F,ignore_index=True);P=P[P.season_type=='REG'];P=P[P.posteam.notna()&(P.two_point_attempt!=1)]
P=P[P.play_type.isin(['pass','run'])]
g=P.groupby(['game_id','posteam'])
T=pd.DataFrame({'patt':g.pass_attempt.sum()-g.sack.sum(),'ratt':g.rush_attempt.sum()-g.qb_scramble.sum(),'pyds':g.passing_yards.sum(),'ryds':g.rushing_yards.sum(),
 'to':g.interception.sum()+g.fumble_lost.sum(),'sacks':g.sack.sum()})
pc=P[P.pass_attempt==1].groupby(['game_id','posteam','passer_player_id']).size().rename('n').reset_index()
pc=pc.sort_values('n',ascending=False)
top=pc.groupby(['game_id','posteam']).n.agg(['sum','max'])
T['qbchg']=(top['max']/top['sum']<0.75)&(top['sum']-top['max']>=8)  # second passer threw 8+ and starter <75% of attempts
T=T.reset_index();T.to_pickle('TG.pkl');print(T.shape,T.qbchg.mean())
