# R7 item 3 (Feeling the Pressure): do QB hits/pressure proxies + opponent sack-allowed rate predict team sacks better? walk-forward, pre-game only.
import pandas as pd,numpy as np
C=['game_id','season','week','posteam','defteam','sack','qb_hit','qb_dropback','season_type','play_type']
F=[pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=C) for y in range(2021,2026)]
F.append(pd.read_csv('/workspace/football/pbp.csv.gz',usecols=C,low_memory=False))
P=pd.concat(F,ignore_index=True);P=P[(P.season_type=='REG')&P.defteam.notna()]
g=P.groupby(['season','week','game_id','defteam','posteam'])
T=g.agg(sk=('sack','sum'),hit=('qb_hit','sum'),db=('qb_dropback','sum')).reset_index().sort_values(['season','week'])
print('team-games',len(T),'P(0 sacks)',(T.sk==0).mean().round(3),'mean',T.sk.mean().round(2))
rows=[]
for (s),S in T.groupby('season'):
    prev=T[T.season==s-1]
    for w in sorted(S.week.unique()):
        H=S[S.week<w];cur=S[S.week==w]
        if w<3: continue
        lg_sr=H.sk.sum()/H.db.sum();lg_hr=H.hit.sum()/H.db.sum()
        def rate(team,col,side,prior=150):
            h=H[H[side]==team];p=prev[prev[side]==team]
            pr=(p[col].sum()/max(p.db.sum(),1)) if len(p) else (lg_sr if col=='sk' else lg_hr)
            return (h[col].sum()+prior*pr)/(h.db.sum()+prior)
        for r in cur.itertuples():
            dsr=rate(r.defteam,'sk','defteam');dhr=rate(r.defteam,'hit','defteam');osr=rate(r.posteam,'sk','posteam');ohr=rate(r.posteam,'hit','posteam')
            hdb=H[H.posteam==r.posteam].db.mean() if (H.posteam==r.posteam).any() else H.db.mean()
            perg=H[H.defteam==r.defteam].sk.mean() if (H.defteam==r.defteam).any() else H.sk.mean()
            rows.append(dict(season=s,week=w,sk=r.sk,A=perg,
              B=hdb*dsr*osr/lg_sr,
              C=hdb*(0.5*dsr+0.5*dhr*lg_sr/lg_hr)*osr/lg_sr,
              D=hdb*(0.5*dsr+0.5*dhr*lg_sr/lg_hr)*(0.5*osr+0.5*ohr*lg_sr/lg_hr)/lg_sr,
              E=hdb*(0.3*dsr+0.7*osr)*1.0))
R=pd.DataFrame(rows)
from math import exp
print('n',len(R))
for c in 'ABCDE':
    lam=R[c].clip(lower=.3)
    ll=(R.sk*np.log(lam)-lam).mean()
    p0=np.exp(-lam)
    print(c,'MAE',round((R.sk-lam).abs().mean(),3),'PoisLL',round(ll,4),'corr',round(np.corrcoef(R.sk,lam)[0,1],3),
      '| P0 pred mean',round(p0.mean(),3),'actual',round((R.sk==0).mean(),3),'| share w/ P(>=1)>=.90',round((p0<=.10).mean(),3),'hit there',round((R.sk[p0<=.10]>=1).mean(),3))
for c in 'BD':
    lam=R[c];q=pd.qcut(lam,5);print(c,R.assign(q=q).groupby('q',observed=True).agg(n=('sk','size'),lam=(c,'mean'),act=('sk','mean'),ge1=('sk',lambda x:(x>=1).mean()),ge2=('sk',lambda x:(x>=2).mean())).round(3))
R.to_pickle('sacks_hist.pkl')
