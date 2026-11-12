"""R14 lib (copied from R13): floor-rule candidates from the Week 7 MNF self-analysis. Walk-forward per slate (k / params fit only on prior slates), OOS sets W5,W6,W7early,W7late,W7MNF.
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
