import pandas as pd,numpy as np
X=pd.read_pickle('X9.pkl');J=pd.read_pickle('/workspace/football/backtest/improve_round7_20261026/J.pkl')
X['key']=X.away_team+'@'+X.home_team+'_'+X.week.astype(str);X26=X[X.season==2026].set_index('key')
J['key']=J.a.str.replace('LAR','LA')+'@'+J.h.str.replace('LAR','LA')+'_'+J.week.astype(int).astype(str)
for c in ['nq','div_game','qbq','nepa','pyth','rd','tzd']: J[c]=X26.loc[J.key,c].values
def rep(lab,b):
    ok=(b*J.act)>0;g=J.assign(ok=ok).groupby('wk').ok.sum()
    print(f"{lab:46s} {ok.sum()}/89 {ok.mean():.3f} MAE {(b-J.act).abs().mean():.2f} | "+' '.join(f"{k}:{v}" for k,v in g.items()))
b15=.85*J.pred+.15*J.pm;rep('R8 prepared: blend .15',b15)
pmq=J.pm-3.9*J.nq
for w in (.15,.25):rep(f'blend {w} with Elo+newQB(-3.9)',(1-w)*J.pred+w*pmq)
rep('blend .15, w .35 in div games',np.where(J.div_game==1,.65*J.pred+.35*J.pm,b15))
rep('blend .15, w .05 in div games',np.where(J.div_game==1,.95*J.pred+.05*J.pm,b15))
rep('blend .15, w .30 weeks<=3',np.where(J.week<=3,.7*J.pred+.3*J.pm,b15))
rep('blend .15, w .30 when model/Elo disagree',np.where(J.pred*J.pm<0,.7*J.pred+.3*J.pm,b15))
rep('blend .15, w .05 when model/Elo disagree',np.where(J.pred*J.pm<0,.95*J.pred+.05*J.pm,b15))
rep('blend .15, w .3 when new QB either side',np.where(J.nq!=0,.7*J.pred+.3*pmq,b15))
rep('blend .15 + 4*qbq EPA diff',b15+4*J.qbq)
rep('blend .15 + 2*pyth diff',b15+2*J.pyth)
rep('3-way: .7 model .15 Elo .15 (Elo+nq+pyth4)',.7*J.pred+.15*J.pm+.15*(J.pm-3.9*J.nq+4*J.pyth))
print('pick agreement: model&Elo agree',(J.pred*J.pm>0).sum(),'acc',((J.pred*J.act>0)[J.pred*J.pm>0]).mean().round(3),'| disagree',(J.pred*J.pm<0).sum(),'model acc',((J.pred*J.act>0)[J.pred*J.pm<0]).mean().round(3))
S={'W2':'TUNE','W3':'TUNE','W4':'TUNE','W5':'HOLD','W6':'W6','W7 TNF':'W7','W7 PIT@NO':'PNO','W7 1PM':'W7E','W7 4PM':'W7L','W7 SNF':'W7L'}
J['set']=J.wk.map(S)
for lab,b in (('b15',b15),('b15q',.85*J.pred+.15*pmq)):
    print(lab,J.assign(e=(b-J.act).abs(),ok=(b*J.act>0)).groupby('set').agg(mae=('e','mean'),w=('ok','sum')).round(2).T.to_dict())
print('nq nonzero games 2026:',int((J.nq!=0).sum()))
