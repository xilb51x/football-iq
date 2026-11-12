"""R16 harness: 2026 walk-forward KEEP check on backtest_lines (W5..W7 MNF test sets) + 2022-25 history check.
KEEP (Round 14): candidate hit >= live on every test set (W5, W6, W7early, W7late, W7MNF), better somewhere or on ratio,
and published/actual ratio > live frontier ratio at the candidate's hit (frontier = live rule swept over tau); history 2022-25
hit >= live every season and ratio > history frontier. No market data anywhere."""
import sys;sys.path.insert(0,'/workspace/football-db')
import numpy as np,pandas as pd
import floor_hitrate as FH
from scipy.stats import poisson,nbinom
H='/workspace/football/backtest/improve_round16_20261029/'
BL=pd.read_pickle(H+'BL.pkl')
D,LIVE,RULE=FH.floors(BL)
TS=FH.TS;ORD=FH.ORD;TAU=FH.TAU;FL=FH.FL
def live_rule(c,t,DD=None):
    """live rule for category c at target t (frontier sweep)."""
    DD=D if DD is None else DD;fl=pd.Series(np.nan,index=DD.index);g=DD[DD.cat==c]
    if c=='receptions': fl[g.index]=[FH.pf_rec(p,t) for p in g.pred]
    elif c=='team sacks': fl[g.index]=[FH.pf_sack(p,t) for p in g.pred]
    else:
        for s in range(3,len(ORD)):
            cur=g[g.step==s]
            if len(cur): fl[cur.index]=FH.pub(c,FH.bestk(DD[(DD.step<s)&(DD.cat==c)],c,t),cur.pred.values)
    return fl
_FR={}
def frontier(c,target):
    if c not in _FR:
        pts=[]
        for t in np.round(np.arange(.50,.995,.01),2):
            f=live_rule(c,t);x=D[(D.cat==c)&(D.step>=3)&f.notna()]
            pts.append((float(np.mean(x.act>=f[x.index])),float(f[x.index].sum()/x.act.sum())))
        _FR[c]=sorted(pts)
    h=[a for a,_ in _FR[c]];r=[b for _,b in _FR[c]]
    return float(np.interp(target,h,r))
def keep26(c,cand,name,verbose=True):
    x=D[(D.cat==c)&(D.step>=3)&LIVE.notna()&cand.notna()];fl=LIVE[x.index];fc=cand[x.index];a=x.act
    sets={};ok_sets=True;better=False
    for nm,w in TS.items():
        m=x.wk.isin(w)
        if not m.any(): continue
        hl=int((a[m]>=fl[m]).sum());hc=int((a[m]>=fc[m]).sum());sets[nm]=f'{hl}->{hc}/{int(m.sum())}'
        ok_sets&=hc>=hl;better|=hc>hl
    hl=float(np.mean(a>=fl));hc=float(np.mean(a>=fc));rl=float(fl.sum()/a.sum());rc=float(fc.sum()/a.sum());fr=frontier(c,hc)
    ok=ok_sets and rc>fr and (better or rc>rl)
    if verbose: print(f'[2026] {name}: PASS={ok} hit {hl:.3f}->{hc:.3f} ratio {rl:.3f}->{rc:.3f} frontier@hit {fr:.3f} zero floors {np.mean(fl==0):.2f}->{np.mean(fc==0):.2f} sets {sets}')
    return dict(name=name,cat=c,ok=ok,hl=round(hl,3),hc=round(hc,3),rl=round(rl,3),rc=round(rc,3),fr=round(fr,3),sets=sets,n=len(x))
# ---------- history helpers (2022-25, pred = trailing-8 mean of prior games) ----------
GRID=FH.GRID
def kfit(p,a,c,tau):
    for k in GRID:
        if np.mean(a>=FH.pub(c,k,p))>=tau: return float(k)
    return .05
def wf_hist(p,a,S,c,tau,seasons=(2022,2023,2024,2025),groups=None):
    """live-style k walk-forward by season (fit on seasons < s); groups = optional array -> separate k per group."""
    fl=np.full(len(p),np.nan)
    for s in seasons:
        tr=S<s;m=S==s
        if groups is None: fl[m]=FH.pub(c,kfit(p[tr],a[tr],c,tau),p[m])
        else:
            for gname in np.unique(groups[m]):
                tg=tr&(groups==gname);mg=m&(groups==gname)
                k=kfit(p[tg],a[tg],c,tau) if tg.sum()>=50 else kfit(p[tr],a[tr],c,tau)
                fl[mg]=FH.pub(c,k,p[mg])
    return fl
def hist_summary(name,p,a,S,fl_l,fl_c,sweep,seasons=(2022,2023,2024,2025),verbose=True):
    """sweep(t)-> live floors at tau t (for the frontier)."""
    per={};ok=True
    for s in seasons:
        m=S==s;hl=np.mean(a[m]>=fl_l[m]);hc=np.mean(a[m]>=fl_c[m]);per[s]=(round(hl,3),round(hc,3),round(fl_l[m].sum()/a[m].sum(),3),round(fl_c[m].sum()/a[m].sum(),3));ok&=hc>=hl
    m=np.isin(S,seasons);hc=np.mean(a[m]>=fl_c[m]);rc=fl_c[m].sum()/a[m].sum();hl=np.mean(a[m]>=fl_l[m]);rl=fl_l[m].sum()/a[m].sum()
    pts=[]
    for t in np.round(np.arange(.5,.995,.01),2):
        f=sweep(t);pts.append((np.mean(a[m]>=f[m]),f[m].sum()/a[m].sum()))
    pts=sorted(pts);fr=float(np.interp(hc,[x for x,_ in pts],[y for _,y in pts]))
    ok=bool(ok and rc>fr)
    if verbose: print(f'[hist] {name}: PASS={ok} hit {hl:.3f}->{hc:.3f} ratio {rl:.3f}->{rc:.3f} frontier@hit {fr:.3f} per-season(hl,hc,rl,rc) {per}')
    return dict(name=name,ok=ok,hl=round(hl,3),hc=round(hc,3),rl=round(rl,3),rc=round(rc,3),fr=round(fr,3),per=per)
def nb_floor(lam,r,tau,cap_median=True,f1=True):
    """largest n with NB P(X>=n)>=tau, mean lam, size r (var = lam + lam^2/r)."""
    lam=max(lam,.05);pr=r/(r+lam);n=0
    while (not cap_median or n<lam) and nbinom.sf(n,r,pr)>=tau: n+=1
    return max(n,1) if (f1 and lam>=1) else n
def vfloor(lam,tau,r=np.inf,cap=True,f1='rec',N=40):
    """vectorized floor: count of n>=0 with (n<lam if cap) and P(X>=n+1)>=tau; Poisson if r=inf else NB(size r).
    f1='rec': max(n,1) when lam>=1 (pf_rec); f1='sack': lam>=.1 and max(n,1) always (pf_sack)."""
    lam=np.asarray(lam,float);lam=np.maximum(lam,.1 if f1=='sack' else .05);r=np.broadcast_to(np.asarray(r,float),lam.shape)
    n=np.arange(N)[:,None]
    sfP=poisson.sf(n,lam[None,:])
    rr=np.where(np.isfinite(r),r,1.0);sfN=nbinom.sf(n,rr[None,:],(rr/(rr+lam))[None,:])
    sf=np.where(np.isfinite(r)[None,:],sfN,sfP)
    ok=sf>=tau
    if cap: ok&=n<lam[None,:]
    ok=np.cumprod(ok,axis=0)
    out=ok.sum(0).astype(float)
    if f1=='rec': out=np.where(lam>=1,np.maximum(out,1),out)
    elif f1=='sack': out=np.maximum(out,1)
    return out
