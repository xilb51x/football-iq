# Round 9 sacks: per team-game sacks-taken prediction from shrunk sacks/dropback (offense allowed, defense generated, QB own persistence). Pre-game only.
import pandas as pd,numpy as np
T=pd.read_pickle('TGX.pkl');X=pd.read_pickle('/workspace/football/backtest/improve_round7_20261026/X7.pkl')[['game_id','dt']]
T=T.merge(X,on='game_id',how='left').dropna(subset=['dt']).sort_values('dt').reset_index(drop=True)
lg=T.sk.sum()/T.db.sum()
def prior(gcol,num,den,n,k):
    a=T.groupby(gcol)[num].transform(lambda x:x.shift(1).rolling(n,min_periods=1).sum()).fillna(0)
    b=T.groupby(gcol)[den].transform(lambda x:x.shift(1).rolling(n,min_periods=1).sum()).fillna(0)
    return (a+k*lg)/(b+k)
res=[]
dbp=T.groupby('posteam').db.transform(lambda x:x.shift(1).rolling(8,min_periods=1).mean()).fillna(T.db.mean())
def ev(lab,rate):
    p=rate*dbp
    for nm,m in (('2023-25',(T.season>=2023)&(T.season<=2025)),('2026',T.season==2026)):
        e=(p[m]-T.sk[m]).abs().mean();c=np.corrcoef(p[m],T.sk[m])[0,1];res.append((lab,nm,round(e,3),round(c,3)))
def l5(a,b): return a*b/lg/((a*b/lg)+(1-a)*(1-b)/(1-lg))
ev('league rate',pd.Series(lg,index=T.index))
for n,k in ((8,150),(16,150),(16,300),(32,300)):
    o=prior('posteam','sk','db',n,k);d=prior('defteam','sk','db',n,k);q=prior('qb','sk','db',n,k)
    ev(f'off allowed n{n} k{k}',o);ev(f'def gen n{n} k{k}',d);ev(f'log5 off×def n{n} k{k}',l5(o,d))
    ev(f'QB own n{n} k{k}',q);ev(f'log5 QB×def n{n} k{k}',l5(q,d));ev(f'log5 (QB+off)/2×def n{n} k{k}',l5((q+o)/2,d))
R=pd.DataFrame(res,columns=['model','set','MAE','corr']).pivot(index='model',columns='set',values=['MAE','corr'])
print(R.round(3).to_string())
