"""R14-01 history check 2022-25: receptions Poisson-quantile floor vs live k (tau .85). Pre-game pred = trailing 8-game mean (prior games only). No market data."""
import sys;sys.path.insert(0,'../improve_round13_20261027')
import pandas as pd,numpy as np
from scipy.stats import poisson
import importlib.util
src=open('../improve_round13_20261027/r13_hist.py').read().split('RES=[]')[0]
exec(src)
C=['game_id','season','week','season_type','complete_pass','pass_attempt','receiver_player_id','game_date']
P=pd.concat([pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=C) for y in range(2021,2026)]);P=P[P.season_type=='REG']
rc=P[P.pass_attempt==1].dropna(subset=['receiver_player_id']).groupby(['season','week','game_date','game_id','receiver_player_id']).complete_pass.sum().reset_index().sort_values('game_date')
rc['pred']=rc.groupby('receiver_player_id').complete_pass.transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
rc=rc.dropna(subset=['pred']);rc=rc[rc.pred>=1].copy()
a=rc.complete_pass.values.astype(float);S=rc.season.values;seas=[2022,2023,2024,2025]
def pf(lam,tau):
    n=0
    while poisson.sf(n,lam)>=tau: n+=1
    return max(n,1)
RES=[]
for lab,p in (('raw mean',rc.pred.values),('rounded mean',np.round(rc.pred.values))):
    fl_l=wf(p,a,.85,True,seas,S)
    for tau in (.85,.88,.90):
        fl_c=np.array([pf(x,tau) for x in p])
        RES.append(summarize(f'R14-01 receptions Poisson tau{tau} ({lab})',p,a,S,fl_l,fl_c,.85,True,seas))
pd.to_pickle(RES,'r14_hist.pkl')
