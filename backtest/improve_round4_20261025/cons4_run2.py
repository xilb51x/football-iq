import sys,pickle,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3,cons4
lab=sys.argv[1] if len(sys.argv)>1 else 'LIVE3'
x=cons4.add_cv(cons3.rows(lab))
pd.set_option('display.width',250)
out={}
for mr in (30,20,15,10):
    for tau in (0.90,0.92,0.95):
        y,K=cons4.fit(x,'mult',tau,minrows=mr);S=cons4.summ(y);out[(mr,tau)]=(S,K,y)
for tau in (0.90,0.92,0.95):
    print('\n=== mult tau',tau,' hit_oos/ratio_oos by minrows')
    print(pd.concat({mr:out[(mr,tau)][0][['hit_oos','ratio_oos','z_oos']] for mr in (30,20,15,10)},axis=1).round(3).to_string())
# OOS restricted to weeks >= 6 (fit always has >= 30 rows)
for tau in (0.90,0.95):
    y=out[(30,tau)][2];h=y[y.SET.isin(['W6','W7','PNO','W7E'])|((y.SET=='HOLD')&(y.W==6))]
    print('\nW6+ only, mult tau',tau,h.groupby('cat').apply(lambda g:f'{(g.act>=g.pub1).mean():.3f} n{len(g)} r{g.pub1.mean()/g.med.mean():.2f}').to_dict())
pickle.dump(out,open(f'r4/cons4mr_{lab}.pkl','wb'))
