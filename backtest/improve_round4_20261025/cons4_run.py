import sys,pickle,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3,cons4
lab=sys.argv[1] if len(sys.argv)>1 else 'LIVE3'
x=cons4.add_cv(cons3.rows(lab))
res={}
for tau in (0.80,0.85,0.88,0.90,0.92,0.95):
    for nm,kw in [('mult',dict(fam='mult')),('sqrt',dict(fam='sqrt')),('cv',dict(fam='cv')),('pos',dict(fam='mult',group='posg')),('hist',dict(fam='mult',cap='hlow2'))]:
        y,K=cons4.fit(x,tau=tau,**kw);res[(nm,tau)]=(cons4.summ(y),K,y)
pickle.dump((x,res),open(f'/workspace/fb_improve/backtest/r4/cons4_{lab}.pkl','wb'))
pd.set_option('display.width',250)
for tau in (0.85,0.90,0.95):
    print('\n=== tau',tau)
    T=pd.concat({nm:res[(nm,tau)][0][['hit_oos','ratio_oos','z_oos','mae_oos']] for nm in ('mult','sqrt','cv','pos','hist')},axis=1)
    print(T.round(3).to_string())
