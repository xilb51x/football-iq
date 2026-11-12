import pandas as pd,numpy as np
cols=['game_id','season','week','season_type','posteam','defteam','home_team','pass_attempt','rush_attempt','sack','interception','fumble_lost','qb_kneel','qb_spike','play_type','yards_gained']
L=[pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=cols) for y in range(2021,2026)]
P=pd.concat(L);P=P[(P.season_type=='REG')&P.posteam.notna()]
g=P.groupby(['season','game_id','posteam']).agg(home=('home_team','first'),patt=('pass_attempt','sum'),ratt=('rush_attempt','sum'),sk=('sack','sum'),to=('interception','sum'),fl=('fumble_lost','sum')).reset_index()
g['to']=g.to+g.fl;g['home']=g.home==g.posteam
lg=g.groupby('home')[['patt','ratt','sk','to']].mean();print('league home vs road per team-game\n',lg.round(2))
sp=g.groupby(['posteam','season','home'])[['patt','ratt','sk','to']].mean().unstack('home')
d=(sp.xs(True,axis=1,level=1)-sp.xs(False,axis=1,level=1)).reset_index()
out={}
for c in ('patt','ratt','sk','to'):
    a=d.pivot(index='posteam',columns='season',values=c);r=[a[y].corr(a[y+1]) for y in range(2021,2025)]
    out[c]=r;print(f'{c}: team home-minus-road split, season-to-season corr',np.round(r,2),'mean',round(np.mean(r),3),'split sd',round(d[c].std(),2))
