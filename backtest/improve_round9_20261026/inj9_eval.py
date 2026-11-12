import pandas as pd,numpy as np,sys
X=pd.read_pickle('X9i.pkl');X['em']=X.margin-X.pm
J=pd.read_pickle('/workspace/football/backtest/improve_round7_20261026/J.pkl')
X['key']=X.away_team+'@'+X.home_team+'_'+X.week.astype(str);X26=X[X.season==2026].set_index('key')
J['key']=J.a.str.replace('LAR','LA')+'@'+J.h.str.replace('LAR','LA')+'_'+J.week.astype(int).astype(str)
assert J.key.isin(X26.index).all(),J.key[~J.key.isin(X26.index)].tolist()
Y=X[X.margin.notna()&(X.margin!=0)]
def wf(cols,lo_tr,ev0,lam=0.0):
    pm=Y.pm.copy();cf=None
    for s in range(ev0,2027):
        tr=Y[(Y.season<s)&(Y.season>=lo_tr)].dropna(subset=cols);te=(Y.season==s)
        A=tr[cols].values;b=np.linalg.solve(A.T@A+lam*np.eye(len(cols)),A.T@tr.em.values)
        pm[te]=Y.pm[te]+Y.loc[te,cols].fillna(0).values@b
        if s==2026: cf=b
    E=Y[Y.season>=ev0];a0=((E.pm*E.margin)>0).mean();a1=((pm[E.index]*E.margin)>0).mean()
    m0=(E.pm-E.margin).abs().mean();m1=(pm[E.index]-E.margin).abs().mean()
    # per-season wins delta
    ds=((pm[E.index]*E.margin>0).astype(int)-(E.pm*E.margin>0).astype(int)).groupby(E.season).sum()
    # 2026 J
    adj=X26.loc[J.key,cols].fillna(0).values@cf;pmJ=J.pm.values+adj
    wE=((pmJ*J.act)>0).sum();wB=(((.85*J.pred+.15*pmJ)*J.act)>0).sum()
    return a0,a1,m0,m1,int((ds<0).sum()),len(ds),wE,wB,cf
print(f"{'feature':24s} evalfrom acc0  acc1   MAE0   MAE1  seasons_worse  2026J EloOnly(55) Blend.15(60) coef")
for cols,ev,lam in ((['inj'],2016,0),(['injq'],2016,0),(['nq'],2016,0),(['nq','inj'],2016,5),(['nq','injq'],2016,5),(['inj'],2019,0),(['injq'],2019,0)):
    r=wf(cols,2013,ev,lam);print(f"{'+'.join(cols):24s} {ev} {r[0]:.4f} {r[1]:.4f} {r[2]:.3f} {r[3]:.3f} {r[4]}/{r[5]}  {r[6]} {r[7]} {np.round(r[8],3).tolist()}")
