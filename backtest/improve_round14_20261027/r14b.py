import sys,pickle;sys.path.insert(0,'.')
from r14_lib import *
from scipy.stats import poisson
def pf(lam,tau):
    lam=max(lam,0.05);n=0
    while n<lam and poisson.sf(n,lam)>=tau: n+=1   # production: never above the median
    return max(n,1) if lam>=1 else n
c='receptions';idx=D.index[D.cat==c];base=score(LIVE,idx)
for tau in (0.88,0.91,0.92,0.94):
    fl=pd.Series(np.nan,index=D.index)
    for i in idx: fl[i]=pf(D.at[i,'pred'],tau)
    fl[D.step<3]=np.nan
    report(f'R14-01c receptions poisson tau{tau} (production form)',c,idx,fl,base)
    x=D.loc[idx];x=x[x.step>=3];print('   zero-floor share',round(float((fl[x.index]==0).mean()),3),'median-1 rows',int((x.pred==1).sum()))
pickle.dump(RES,open('r14b_results.pkl','wb'))
