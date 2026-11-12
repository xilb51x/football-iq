"""R13 floor-rule candidates from the Week 7 MNF self-analysis. Walk-forward per slate (k / params fit only on prior slates), OOS sets W5,W6,W7early,W7late,W7MNF.
KEEP: hit >= live on every set (and >0 better somewhere), not just by lowering: must beat matched-hit live baseline (live k at raised tau) on published/actual ratio."""
import sys;sys.path.insert(0,'.')
from data13 import *
from scipy.stats import poisson
D=D.copy()
# team projected margin (same build) for script rules
tp=D[D.cat=='team points'].groupby(['wk','game','tm']).pred.first()
def margin(r):
    try:
        g=tp.loc[(r.wk,r.game)];o=[t for t in g.index if t!=r.tm]
        return g[r.tm]-g[o[0]] if o and r.tm in g.index else np.nan
    except KeyError: return np.nan
D['mg']=D.apply(margin,axis=1)
def live_floor(cats=None,tau_over=None):
    """walk-forward live floor per row; tau_over dict cat->tau."""
    out=pd.Series(np.nan,index=D.index)
    for s in range(3,len(ORD)):
        cur=D[D.step==s]
        for c,g in cur.groupby('cat'):
            if cats and c not in cats: continue
            tau=(tau_over or {}).get(c,TAU.get(c))
            if tau is None: continue
            pr=D[(D.step<s)&(D.cat==c)]
            k=bestk(pr,c,tau)
            out[g.index]=pub(c,k,g.pred.values)
    return out
def score(fl,idx):
    r={}
    for nm,wks in TS.items():
        x=D.loc[idx];x=x[x.wk.isin(wks)];f=fl[x.index]
        ok=f.notna();x=x[ok];f=f[ok]
        if len(x)==0: continue
        r[nm]=(len(x),round(float(np.mean(x.act>=f)),3),round(float(f.sum()/max(x.act.sum(),1e-9)),3))
    x=D.loc[idx];x=x[x.step>=3];f=fl[x.index];ok=f.notna()
    r['ALL']=(int(ok.sum()),round(float(np.mean(x.act[ok]>=f[ok])),3),round(float(f[ok].sum()/x.act[ok].sum()),3))
    return r
def matched(c,idx,target_hit):
    """live baseline with raised tau achieving >= target overall hit; return its score."""
    for t in np.round(np.arange(TAU[c],0.995,0.01),2):
        fl=live_floor([c],{c:t});s=score(fl,idx)
        if s['ALL'][1]>=target_hit: return t,s
    return None,None
def verdict(cand,base,c,idx):
    sets=[k for k in base if k!='ALL']
    notlower=all(cand[k][1]>=base[k][1] for k in sets)
    better=any(cand[k][1]>base[k][1] for k in sets)
    t,mb=matched(c,idx,cand['ALL'][1])
    beats=mb is None or cand['ALL'][2]>mb['ALL'][2]
    return notlower and better and beats,t,mb
RES=[]
def report(name,c,idx,fl,base):
    s=score(fl,idx);ok,t,mb=verdict(s,base,c,idx)
    print(f'\n{name} [{c}] PASS={ok}\n  cand {s}\n  live {base}\n  matched live tau={t}: {mb and mb["ALL"]}')
    RES.append(dict(id=name,cat=c,cand=s,live=base,matched_tau=t,matched=mb and mb['ALL'],passed=ok))
    return ok
LIVE=live_floor()
# ---------- R13-02 sacks
c='team sacks';idx=D.index[D.cat==c];base=score(LIVE,idx)
for tau in (0.80,0.85,0.90):
    fl=pd.Series(np.nan,index=D.index)
    for i in idx:
        lam=max(D.at[i,'pred'],0.1);n=0
        while poisson.sf(n,lam)>=tau: n+=1   # P(X>=n+1)>=tau
        fl[i]=max(n,1)
    fl[D.step<3]=np.nan
    report(f'R13-02 poisson-quantile tau{tau}',c,idx,fl,base)
fl=LIVE.copy();fl[idx]=np.minimum(LIVE[idx],2);report('R13-02c cap sack floor at 2',c,idx,fl,base)
# ---------- R13-03 RB receiving when own team projected to lead by >=L : segment-specific walk-forward k
def seg_k(c,mask_fn,name):
    idx=D.index[D.cat==c];base=score(LIVE,idx);fl=LIVE.copy()
    for s in range(3,len(ORD)):
        cur=D[(D.step==s)&(D.cat==c)];cm=mask_fn(cur)
        if cm.sum()==0: continue
        pr=D[(D.step<s)&(D.cat==c)];pm=mask_fn(pr)
        k=bestk(pr[pm],c) if pm.sum()>=20 else None
        if k is None: continue
        g=cur[cm];fl[g.index]=pub(c,k,g.pred.values)
    return report(name,c,idx,fl,base)
for L in (3,5):
    for c in ('receptions','rec yds'):
        seg_k(c,lambda x,L=L:(x.pos=='RB')&(x.mg>=L),f'R13-03 RB {c} own-team lead>={L} segment k')
# ---------- R13-04 low-volume receivers (pred<=3 receptions) segment k / cap 1
c='receptions';seg_k(c,lambda x:(x.pos.isin(['TE','RB','WR']))&(x.pred<=3),'R13-04a receptions pred<=3 segment k')
idx=D.index[D.cat==c];base=score(LIVE,idx);fl=LIVE.copy();m=(D.cat==c)&(D.pred<=3)&LIVE.notna();fl[m]=np.minimum(LIVE[m],1)
report('R13-04b cap receptions floor at 1 when pred<=3',c,idx,fl,base)
# ---------- R13-05 completions floor <= round(att floor * q) with q = walk-forward 15th pct comp% of prior QB games
c='completions';idx=D.index[D.cat==c];base=score(LIVE,idx);fl=LIVE.copy()
att=D[D.cat=='pass att'].set_index(['wk','who']).act;attf=pd.Series(LIVE[D.cat=='pass att'].values,index=pd.MultiIndex.from_frame(D.loc[D.cat=='pass att',['wk','who']]))
cmp=D[D.cat=='completions'].set_index(['wk','who']).act
for q in (0.10,0.20):
    fl=LIVE.copy()
    for s in range(3,len(ORD)):
        pr=[ (cmp[k]/att[k]) for k in cmp.index if k in att.index and ORD.index(k[0])<s and att[k]>0]
        qq=np.quantile(pr,q)
        for i in D.index[(D.step==s)&(D.cat==c)]:
            key=(D.at[i,'wk'],D.at[i,'who'])
            if key in attf.index and pd.notna(LIVE[i]):
                a=attf[key]; a=a.iloc[0] if hasattr(a,'iloc') else a
                fl[i]=min(LIVE[i],np.round(a*qq))
    report(f'R13-05 completions<=att_floor*q{q}',c,idx,fl,base)
pd.to_pickle(RES,'r13_floor_results.pkl')
