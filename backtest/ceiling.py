"""Noise ceiling: 2025 season, predict each player-game with that player's OWN full-season mean/median (oracle, in-sample) -> best-case hit rate at the tolerances."""
import pandas as pd,numpy as np
P=pd.read_parquet('/workspace/football/pbp_2025.parquet');P=P[P.season_type=='REG']
TOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1}
f=[]
pa=P[(P.pass_attempt==1)&(P.sack!=1)].groupby(['passer_player_id','week']).agg(**{'pass att':('pass_attempt','size'),'completions':('complete_pass','sum'),'pass yds':('passing_yards','sum')});pa=pa[pa['pass att']>=15]
ru=P[P.rush_attempt==1].groupby(['rusher_player_id','week']).agg(**{'rush att':('rush_attempt','size'),'rush yds':('rushing_yards','sum')});ru=ru[ru['rush att']>=5]
rc=P[(P.pass_attempt==1)&P.receiver_player_id.notna()].groupby(['receiver_player_id','week']).agg(tg=('pass_attempt','size'),**{'receptions':('complete_pass','sum'),'rec yds':('receiving_yards','sum')});rc=rc[rc.tg>=3]
out={}
for df in (pa,ru,rc):
    for st in [c for c in df.columns if c in TOL]:
        x=df[st].fillna(0);m=x.groupby(level=0).transform('median');mu=x.groupby(level=0).transform('mean')
        out[st]=dict(oracle_median=((x-m).abs()<=TOL[st]).mean(),oracle_mean=((x-mu).abs()<=TOL[st]).mean(),n=len(x))
g=P[P.play_type.isin(['pass','run'])].groupby(['posteam','game_id']).yards_gained.sum();m=g.groupby(level=0).transform('mean');out['team total yards']=dict(oracle_mean=((g-m).abs()<=40).mean())
s=P.groupby(['defteam','game_id']).sack.sum();m=s.groupby(level=0).transform('mean');out['team sacks']=dict(oracle_mean=((s-m.round()).abs()<=1).mean())
sc=P.groupby(['game_id']).agg(h=('total_home_score','max'),a=('total_away_score','max'),ht=('home_team','first'),at=('away_team','first'))
pts=pd.concat([sc.set_index('ht').h,sc.set_index('at').a]);m=pts.groupby(level=0).transform('mean');out['team points']=dict(oracle_mean=((pts-m).abs()<=4).mean())
print(pd.DataFrame(out).T.round(3).to_string())
