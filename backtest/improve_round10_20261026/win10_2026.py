import pandas as pd,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
G=pd.read_pickle('GT.pkl');H=G[(G.season.between(2005,2025))&G.mar.notna()&(G.mar!=0)]
lr=LogisticRegression().fit(H[['pm']].values,(H.mar>0).astype(int))
J=pd.read_pickle('../improve_round7_20261026/J.pkl') if __import__('os').path.exists('../improve_round7_20261026/J.pkl') else None
print(J.columns.tolist() if J is not None else 'no J', len(J))
J['b15']=.85*J.pred+.15*J.pm
# fit margin->prob map on history using pm (Elo margin scale); b15 is on the same points scale
J['p']=lr.predict_proba(J[['b15']].values)[:,1];J['pf']=np.maximum(J.p,1-J.p)
J['ok']=np.sign(J.b15)==np.sign(J.act)
def S(r):
    w=str(r.wk);g=str(r.game)
    if w in('W2','W3','W4'):return 'TUNE'
    if w=='W5' or 'SEA@DEN' in g:return 'HOLD'
    if w=='W6':return 'W6'
    return w
J['set']=J.apply(S,axis=1)
print('all',J.ok.mean().round(3),J.ok.sum(),'/',len(J))
for t in (.6,.65,.7,.75):
    hi=J[J.pf>=t];print(f'p>={t}: n={len(hi)} cover={len(hi)/len(J):.2f} hit={hi.ok.mean():.3f} rest={J[J.pf<t].ok.mean():.3f}',hi.groupby('set').ok.agg(['size','mean']).round(2).to_dict('index'))
# history calibration check of same map: p>=.75 tier on 2015-2025
Hh=G[(G.season.between(2015,2025))&G.mar.notna()&(G.mar!=0)];ph=lr.predict_proba(Hh[['pm']].values)[:,1];pf=np.maximum(ph,1-ph);ok=np.sign(Hh.pm)==np.sign(Hh.mar)
for t in (.65,.7,.75): print('hist',t,'cover',round((pf>=t).mean(),3),'hit',round(ok[pf>=t].mean(),3))
J[['wk','game','b15','act','p','pf','ok','set']].to_csv('win10_2026_tier.csv',index=False)
