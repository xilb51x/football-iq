"""R16 test 1 (lost R15 tests): NB floors receptions + team sacks (walk-forward dispersion per role tier), per-position yardage k."""
import numpy as np,pandas as pd,r16_lib as L
import floor_hitrate as FH
from scipy.stats import poisson
RES=[]
PG=pd.read_pickle(L.H+'PG.pkl');TG=pd.read_pickle(L.H+'TG.pkl')
def mom_r(p,a):
    """NB size by method of moments on residuals: var(a|p) ~ p + p^2/r  -> r = sum p^2 / sum((a-p)^2 - p)."""
    ex=((a-p)**2-p).sum()
    return np.inf if ex<=0 else float((p**2).sum()/ex)
# ---------------- 1a receptions NB ----------------
R=PG[(PG.m_rec>=1)&PG.position.isin(['WR','TE','RB'])].copy();R['p']=np.round(R.m_rec)
S=R.season.values;a=R.rec.values.astype(float);p=R.p.values;pos=R.position.values
print('receptions dispersion by season/pos (MoM r, inf = Poisson or under-dispersed):')
for s in range(2021,2026):
    print(' ',s,{q:round(mom_r(p[(S==s)&(pos==q)],a[(S==s)&(pos==q)]),2) for q in ['WR','TE','RB']})
def rfit(tr):
    return {q:mom_r(p[tr&(pos==q)],a[tr&(pos==q)]) for q in ['WR','TE','RB']}
def nb_hist(tau):
    fl=np.full(len(p),np.nan)
    for s in (2022,2023,2024,2025):
        rr=rfit(S<s);m=np.where(S==s)[0]
        fl[m]=L.vfloor(p[m],tau,r=np.array([rr[q] for q in pos[m]]))
    return fl
pois=lambda t:L.vfloor(p,t)
fl_l=pois(.91)
best=None
for tau in (.80,.82,.84,.86,.88,.90,.91):
    r=L.hist_summary(f'R16-01 receptions NB tau{tau}',p,a,S,fl_l,nb_hist(tau),pois);RES.append(r)
    if r['ok'] and (best is None or r['rc']>best[1]): best=(tau,r['rc'])
# 2026: dispersion from 2021-25 history; tau chosen on history (best passer) else report the grid
rr=rfit(S<2026);print('2026 NB size from 2021-25:',rr)
D=L.D;g=D[D.cat=='receptions']
for tau in sorted({.84,.86,.88,.90,.91}|({best[0]} if best else set())):
    c=pd.Series(np.nan,index=D.index)
    c[g.index]=L.vfloor(g.pred.values,tau,r=np.array([rr.get(q,np.inf) if isinstance(q,str) else np.inf for q in g.position]))
    x=L.keep26('receptions',c,f'R16-01 receptions NB tau{tau}'+(' (history pick)' if best and tau==best[0] else ''));RES.append(x)
# ---------------- 1b team sacks NB ----------------
T=TG.sort_values(['gameday','game_id']).copy()
T['m']=T.groupby('team').sacks.transform(lambda x:x.shift().rolling(8,min_periods=3).mean());T=T.dropna(subset=['m','sacks'])
St=T.season.values;at=T.sacks.values.astype(float);pt=np.round(T.m.values)
print('sacks dispersion by season:',{s:round(mom_r(pt[St==s],at[St==s]),2) for s in range(2019,2026)})
psack=lambda t:L.vfloor(pt,t,cap=False,f1='sack');fl_ls=psack(.85)
def nbs_hist(tau):
    fl=np.full(len(pt),np.nan)
    for s in (2022,2023,2024,2025):
        r=mom_r(pt[St<s],at[St<s]);m=St==s
        fl[m]=L.vfloor(pt[m],tau,r=r,cap=False,f1='sack')
    return fl
bests=None
for tau in (.70,.75,.78,.80,.82,.85):
    r=L.hist_summary(f'R16-02a team sacks NB tau{tau}',pt,at,St,fl_ls,nbs_hist(tau),psack);RES.append(r)
    if r['ok'] and (bests is None or r['rc']>bests[1]): bests=(tau,r['rc'])
rs=mom_r(pt[St<2026],at[St<2026]);print('2026 sack NB size',rs)
g=D[D.cat=='team sacks']
for tau in sorted({.75,.80,.85}|({bests[0]} if bests else set())):
    c=pd.Series(np.nan,index=D.index);c[g.index]=L.vfloor(g.pred.values,tau,r=rs,cap=False,f1='sack')
    x=L.keep26('team sacks',c,f'R16-02a team sacks NB tau{tau}');x['zero']=float(np.mean(c[g.index]==0));RES.append(x)
# ---------------- 1c per-position yardage k ----------------
HC={'rec yds':('recyd','m_recyd',['WR','TE','RB']),'rush yds':('rushyd','m_rushyd',['RB','QB','WR']),'rush+rec yds':('rr','m_rr',['RB','WR','TE'])}
for c,(col,mc,poss) in HC.items():
    tau=L.TAU[c]
    # 2026 walk-forward: k per (cat,pos) fit on prior slates, fallback to the category k when <20 rows
    g=D[D.cat==c];cand=pd.Series(np.nan,index=D.index)
    for s in range(3,len(L.ORD)):
        cur=g[g.step==s]
        for q,cq in cur.groupby(cur.position.fillna('NA')):
            pr=D[(D.step<s)&(D.cat==c)&(D.position==q)]
            if len(pr)<20: pr=D[(D.step<s)&(D.cat==c)]
            cand[cq.index]=FH.pub(c,FH.bestk(pr,c,tau),cq.pred.values)
    RES.append(L.keep26(c,cand,f'R16-03 {c} per-position k'))
    X=PG[(PG[mc]>=(10 if c!='rush yds' else 10))&PG.position.isin(poss)].dropna(subset=[mc])
    if c=='rush yds': X=X[X.m_car>=3]
    p2=FH.R(c,X[mc].values);a2=X[col].values.astype(float);S2=X.season.values;g2=X.position.values
    sw=lambda t:L.wf_hist(p2,a2,S2,c,t)
    RES.append(L.hist_summary(f'R16-03 {c} per-position k',p2,a2,S2,sw(tau),L.wf_hist(p2,a2,S2,c,tau,groups=g2),sw))
pd.to_pickle(RES,'t1.pkl')
