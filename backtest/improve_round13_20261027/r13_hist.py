"""R13 history checks 2021-2025(+2026 to date) for floor-rule passers: sacks Poisson-quantile (R13-02), receptions cap-1 when pred<=3 (R13-04b), completions <= att_floor*q (R13-05).
Pre-game preds = trailing 8-game means (prior games only); k fit walk-forward on prior seasons at live tau; same KEEP: hit>=live every season + beat matched-hit live frontier on ratio."""
import pandas as pd,numpy as np
from scipy.stats import poisson
GRID=np.round(np.arange(1.0,0.049,-0.01),2)
def kfit(p,a,tau,f1=True):
    for k in GRID:
        v=np.round(k*p);v=np.maximum(v,1) if f1 else v
        if np.mean(a>=v)>=tau: return k
    return .05
def frontier(p,a,tau0,f1,target,seasons,S,cap=None):
    pts=[]
    for t in np.round(np.arange(tau0-0.1,0.995,0.01),2):
        fl=wf(p,a,t,f1,seasons,S);m=S>=seasons[0]
        pts.append((np.mean(a[m]>=fl[m]),fl[m].sum()/a[m].sum()))
    pts=sorted(pts);h=[x for x,_ in pts];r=[y for _,y in pts]
    return float(np.interp(target,h,r))
def wf(p,a,tau,f1,seasons,S):
    fl=np.full(len(p),np.nan)
    for s in seasons:
        tr=S<s;k=kfit(p[tr],a[tr],tau,f1);m=S==s;v=np.round(k*p[m]);fl[m]=np.maximum(v,1) if f1 else v
    return fl
def summarize(name,p,a,S,fl_live,fl_c,tau,f1,seasons):
    out={}
    for s in seasons:
        m=S==s;out[s]=(int(m.sum()),round(float(np.mean(a[m]>=fl_live[m])),3),round(float(np.mean(a[m]>=fl_c[m])),3),round(float(fl_live[m].sum()/a[m].sum()),3),round(float(fl_c[m].sum()/a[m].sum()),3))
    m=np.isin(S,seasons);hc=np.mean(a[m]>=fl_c[m]);rc=fl_c[m].sum()/a[m].sum();hl=np.mean(a[m]>=fl_live[m]);rl=fl_live[m].sum()/a[m].sum()
    fr=frontier(p,a,tau,f1,hc,seasons,S)
    ok=all(v[2]>=v[1] for v in out.values()) and rc>fr
    print(f'\n{name}: PASS={ok}  ALL live hit {hl:.3f} ratio {rl:.3f} | cand hit {hc:.3f} ratio {rc:.3f} | live frontier ratio at cand hit {fr:.3f}')
    for s,v in out.items(): print('  ',s,'n',v[0],'hit live/cand',v[1],v[2],'ratio live/cand',v[3],v[4])
    return dict(name=name,ok=ok,hl=hl,hc=hc,rl=rl,rc=rc,fr=fr,per=out)
RES=[]
# ---- sacks
sh=pd.read_pickle('../improve_round7_20261026/sacks_hist.pkl')
for col in ('A','D'):
    p=sh[col].values.astype(float);a=sh.sk.values.astype(float);S=sh.season.values;seas=[2022,2023,2024,2025,2026]
    fl_l=wf(p,a,.75,True,seas,S);fl_c=np.full(len(p),np.nan)
    for i in range(len(p)):
        lam=max(p[i],.1);n=0
        while poisson.sf(n,lam)>=.85: n+=1
        fl_c[i]=max(n,1)
    RES.append(summarize(f'R13-02 sacks Poisson tau.85 (mean {col})',p,a,S,fl_l,fl_c,.75,True,seas))
# ---- player-game history
C=['game_id','season','week','season_type','play_type','complete_pass','pass_attempt','sack','receiver_player_id','passer_player_id','game_date']
F=[pd.read_parquet(f'/workspace/football/pbp_{y}.parquet',columns=C) for y in range(2021,2026)]
P=pd.concat(F);P=P[(P.season_type=='REG')]
rc=P[P.pass_attempt==1].dropna(subset=['receiver_player_id']).groupby(['season','week','game_date','game_id','receiver_player_id']).complete_pass.sum().reset_index().sort_values('game_date')
rc['pred']=rc.groupby('receiver_player_id').complete_pass.transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
rc=rc.dropna(subset=['pred']);rc=rc[rc.pred>=1].copy();rc['pr']=np.round(rc.pred)
p=rc.pr.values;a=rc.complete_pass.values.astype(float);S=rc.season.values;seas=[2022,2023,2024,2025]
fl_l=wf(p,a,.85,True,seas,S);fl_c=np.where(p<=3,np.minimum(fl_l,1),fl_l)
RES.append(summarize('R13-04b receptions cap 1 when pred<=3',p,a,S,fl_l,fl_c,.85,True,seas))
qb=P[(P.pass_attempt==1)&(P.sack==0)].groupby(['season','week','game_date','game_id','passer_player_id']).agg(att=('pass_attempt','sum'),cmp=('complete_pass','sum')).reset_index().sort_values('game_date')
qb=qb[qb.att>=15].copy()
for c in ('att','cmp'): qb['p'+c]=qb.groupby('passer_player_id')[c].transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
qb=qb.dropna(subset=['patt','pcmp']);S=qb.season.values
fa=wf(qb.patt.values,qb.att.values.astype(float),.92,True,seas,S);fc=wf(qb.pcmp.values,qb.cmp.values.astype(float),.90,True,seas,S)
q=np.full(len(qb),np.nan)
for s in seas:
    tr=S<s;q[S==s]=np.quantile(qb.cmp.values[tr]/qb.att.values[tr],.10)
fcc=np.minimum(fc,np.round(fa*q))
RES.append(summarize('R13-05 completions <= att_floor*q10',qb.pcmp.values,qb.cmp.values.astype(float),S,fc,fcc,.90,True,seas))
pd.to_pickle(RES,'r13_hist.pkl')
