"""Cand 3: walk-forward per-category multiplicative calibration of the published number (shrunk median).
k_cat(W) = argmin_k sum|act - k*pred| over published rows of weeks < W (2026 only), shrunk toward 1 with n0 rows; week 2 -> k=1."""
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/workspace/fb_improve/backtest')
import sc3
from sc2 import sets,summary,CATS
WO=[2,3,4,5,6,7]
ALLROWS=[False]
GRID=np.round(np.arange(0.70,1.151,0.01),2)
def kfit(x):
    if len(x)<10: return 1.0
    return float(GRID[np.argmin([np.abs(x.act-k*x.pred).sum() for k in GRID])])
def calibrate(D,cats,n0=0,kmin=0.7,lo_only=True):
    D=D.copy();K={}
    for W in WO:
        prior=D[(D.W<W)&((D.blank=='')|ALLROWS[0])]
        for c in cats:
            x=prior[prior.cat==c];k=kfit(x);n=len(x);k=1+(n/(n+n0) if n0 else 1)*(k-1)
            if lo_only: k=min(1.0,k)
            k=max(kmin,k);K[(W,c)]=k
            m=(D.W==W)&(D.cat==c);D.loc[m,'pred']=D.loc[m,'pred']*k
    D['err']=D.pred-D.act;tol=D.cat.map(sc3.__dict__.get('TOL',None) or __import__('sc2').TOL)
    m=D.cat.isin(CATS);D.loc[m,'hit']=(D.loc[m,'err'].abs()<=D.loc[m,'cat'].map(__import__('sc2').TOL)).astype(float)
    return D,K
if __name__=='__main__':
    base=sys.argv[1];B=pd.read_pickle(f'{sc3.D3}/D_{base}.pkl')
    cats=[c for c in CATS if c not in ('margin','total')]
    for n0 in (0,50):
        C,K=calibrate(B,cats,n0=n0)
        C.to_pickle(f'{sc3.D3}/D_{base}_cal{n0}.pkl')
        print('n0',n0,'k by week:');print(pd.Series(K).unstack().round(2).to_string())
