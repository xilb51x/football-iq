# Round 9: per team-game pbp features 2021-2026 (offense EPA/play, defense EPA/play allowed, turnovers, plays, dropbacks, sacks taken, starting QB id + qb EPA/dropback)
import pandas as pd,numpy as np
C=['game_id','season','week','season_type','posteam','defteam','epa','qb_dropback','passer_player_id','interception','fumble_lost','sack','play_type','qb_hit','pass_attempt','rush_attempt','air_yards','receiver_player_id','rusher_player_id']
F=[pd.read_parquet(f'/workspace/fb_improve/pbp_{y}.parquet',columns=C) for y in range(2021,2026)]
p26=pd.read_csv('/workspace/fb_improve/pbp.csv.gz',usecols=C,low_memory=False);F.append(p26)
P=pd.concat(F,ignore_index=True);P=P[P.posteam.notna()&P.play_type.isin(['pass','run','qb_kneel','qb_spike','no_play'])==False|P.play_type.isin(['pass','run'])]
P=P[P.play_type.isin(['pass','run'])]
P['to']=P.interception.fillna(0)+P.fumble_lost.fillna(0)
g=P.groupby(['game_id','season','week','posteam','defteam'])
T=g.agg(epa=('epa','sum'),plays=('epa','size'),db=('qb_dropback','sum'),sk=('sack','sum'),hit=('qb_hit','sum'),to=('to','sum')).reset_index()
q=P[P.qb_dropback==1].groupby(['game_id','posteam','passer_player_id']).agg(n=('epa','size'),e=('epa','sum')).reset_index().sort_values('n').drop_duplicates(['game_id','posteam'],keep='last')
T=T.merge(q.rename(columns={'passer_player_id':'qb','n':'qbn','e':'qbe'}),on=['game_id','posteam'],how='left')
T.to_pickle('TGX.pkl');print(T.shape,T.season.value_counts().sort_index().to_dict())
