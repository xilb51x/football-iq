"""R14 candidates (Oct 27 2026 self-improvement run). Football metrics only, no market data. Walk-forward per slate."""
import sys,pickle;sys.path.insert(0,'.')
from r14_lib import *
from scipy.stats import poisson,nbinom
def pfloor(lam,tau,minone=True):
    lam=max(lam,0.05);n=0
    while poisson.sf(n,lam)>=tau: n+=1
    return max(n,1) if (minone and lam>=1) else n
# R14-01 receptions Poisson floor
c='receptions';idx=D.index[D.cat==c];base=score(LIVE,idx)
for tau in (0.85,0.88,0.90):
    fl=pd.Series(np.nan,index=D.index)
    for i in idx: fl[i]=pfloor(D.at[i,'pred'],tau)
    fl[D.step<3]=np.nan
    report(f'R14-01 receptions poisson tau{tau}',c,idx,fl,base)
# R14-01b receptions: walk-forward tau calibrated on prior slates (pick poisson tau whose prior hit>=.85)
fl=pd.Series(np.nan,index=D.index)
for s in range(3,len(ORD)):
    pr=D[(D.step<s)&(D.cat==c)];cur=D[(D.step==s)&(D.cat==c)]
    tsel=0.95
    for t in np.round(np.arange(0.70,0.96,0.01),2):
        f=np.array([pfloor(p,t) for p in pr.pred]); 
        if np.mean(pr.act.values>=f)>=TAU[c]: tsel=t;break
    for i in cur.index: fl[i]=pfloor(D.at[i,'pred'],tsel)
report('R14-01b receptions poisson wf-tau',c,idx,fl,base)
# R14-02 tiered k by prediction tercile (walk-forward cut points + k) for yardage cats
def tier_k(c,ntiers=2):
    idx=D.index[D.cat==c];base=score(LIVE,idx);fl=LIVE.copy()
    for s in range(3,len(ORD)):
        pr=D[(D.step<s)&(D.cat==c)];cur=D[(D.step==s)&(D.cat==c)]
        qs=np.quantile(pr.pred,np.linspace(0,1,ntiers+1)[1:-1])
        tp=np.digitize(pr.pred,qs);tc=np.digitize(cur.pred,qs)
        for t in range(ntiers):
            g=cur[tc==t];h=pr[tp==t]
            if len(g)==0: continue
            k=bestk(h,c) if len(h)>=20 else bestk(pr,c)
            fl[g.index]=pub(c,k,g.pred.values)
    return report(f'R14-02 {c} pred-tier k x{ntiers}',c,idx,fl,base)
for c in ('rec yds','rush yds','rush+rec yds','receptions'):
    for n in (2,3): tier_k(c,n)
# R14-03 team FGs poisson floor
c='team FGs';x=D[(D.cat==c)&(D.step>=3)]
for tau in (0.8,0.85,0.9):
    f=np.array([pfloor(p,tau,minone=False) for p in x.pred])
    print(f'R14-03 FG poisson tau{tau}: hit {np.mean(x.act>=f):.3f} ratio {f.sum()/x.act.sum():.3f} | live floor hit {np.mean(x.act>=x.floor):.3f} ratio {x.floor.sum()/x.act.sum():.3f}')
    for nm,wks in TS.items():
        y=x[x.wk.isin(wks)]
        if len(y): fy=np.array([pfloor(p,tau,minone=False) for p in y.pred]);print('   ',nm,len(y),round(np.mean(y.act>=fy),3),'live',round(np.mean(y.act>=y.floor),3))
pickle.dump(RES,open('r14_results.pkl','wb'))
