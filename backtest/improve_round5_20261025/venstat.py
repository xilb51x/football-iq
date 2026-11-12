import pandas as pd,numpy as np
cols=['game_id','season','season_type','posteam','roof','surface','wind','temp','pass_attempt','rush_attempt','sack','yards_gained','play_type','passing_yards','rushing_yards','complete_pass','posteam_score_post']
P=pd.concat([pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=cols) for y in range(2021,2026)]);P=P[(P.season_type=='REG')&P.posteam.notna()]
g=P.groupby(['game_id','posteam']).agg(roof=('roof','first'),surf=('surface','first'),wind=('wind','first'),patt=('pass_attempt','sum'),cmp=('complete_pass','sum'),pyds=('passing_yards','sum'),ratt=('rush_attempt','sum'),ryds=('rushing_yards','sum'),sk=('sack','sum'),pts=('posteam_score_post','max')).reset_index()
g['dome']=g.roof.isin(['dome','closed']);g['grass']=g.surf.astype(str).str.strip().eq('grass')
g['ypa']=g.pyds/g.patt.clip(lower=1);g['ypc']=g.ryds/g.ratt.clip(lower=1)
print(g.groupby('dome')[['patt','cmp','pyds','ypa','ratt','ryds','ypc','sk','pts']].mean().round(2))
o=g[~g.dome];print(o.groupby('grass')[['patt','cmp','pyds','ypa','ratt','ryds','ypc','sk','pts']].mean().round(2))
print(o.assign(w15=o.wind.fillna(0)>=15).groupby('w15')[['patt','pyds','ypa','ryds','pts']].mean().round(2))
