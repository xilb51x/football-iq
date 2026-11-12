import pandas as pd,numpy as np
from scipy.stats import poisson,nbinom
B=pd.concat([pd.read_parquet(f'/workspace/r10data/spw_{y}.parquet') for y in (2025,2026)]);B=B[B.season_type=='REG']
d=B.groupby(['season','week','team','opponent_team']).agg(dsk=('def_sacks','sum'),allowed=('sacks_suffered','sum')).reset_index()
# team-game: sacks made by team = dsk ; sacks allowed by team = allowed
d['ord']=d.season*100+d.week;d=d.sort_values('ord')
lg=d.dsk.mean()
for c,new in (('dsk','rate'),('allowed','alw')):
    sh=d.groupby('team')[c].shift(1)
    s8=sh.groupby(d.team).transform(lambda x:x.rolling(10,min_periods=1).sum());n8=sh.notna().astype(int).groupby(d.team).transform(lambda x:x.rolling(10,min_periods=1).sum())
    d[new]=(s8.fillna(0)+6*lg)/(n8+6)
oa=d[['ord','team','alw']].rename(columns={'team':'opponent_team','alw':'opp_alw'})
d=d.merge(oa,on=['ord','opponent_team'],how='left');d['lam']=d.rate*d.opp_alw/lg
L=pd.read_csv('../triplet_backtest_lines_20261026.csv');L=L[L.cat=='team sacks'].copy();L['week']=L.wk.str.extract(r'(\d+)')[0].astype(int)
D=d[d.season==2026][['week','team','lam','dsk']]
L=L.merge(D,left_on=['week','tm'],right_on=['week','team'],how='left')
print('match',L.lam.notna().mean().round(3),'act==dsk',(L.act==L.dsk).mean().round(3),'all hit',L.floor_hit.mean().round(3))
for disp in (None,4,8):
    if disp is None: P=1-poisson.cdf(L.floor-1,L.lam)
    else: n=disp;p=n/(n+L.lam);P=1-nbinom.cdf(L.floor-1,n,p)
    L['P']=P
    for t in (.85,.9):
        m=L.P>=t
        print(f'disp={disp} thr={t}: publish cover={m.mean():.3f} hit={L[m].floor_hit.mean():.3f} flagged hit={L[~m].floor_hit.mean():.3f}',L[m].groupby('SET').floor_hit.agg(['size','mean']).round(2).to_dict('index'))
# alternative: floor = largest k with P(>=k)>=.9 (refit floor)
L['f90']=[max([k for k in range(0,8) if 1-poisson.cdf(k-1,l)>=.90]) if l==l else np.nan for l in L.lam]
print('refit floor P>=.90: hit',(L.act>=L.f90).mean().round(3),'mean floor',L.f90.mean().round(2),'zero share',(L.f90==0).mean().round(3),'orig mean floor',L.floor.mean().round(2))
print(L.groupby('SET').apply(lambda x:(x.act>=x.f90).mean()).round(3).to_dict())
