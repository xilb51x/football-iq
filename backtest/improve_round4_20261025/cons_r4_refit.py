"""Round 4: refit conservative k (mult family, round-3 live method) including the Week 7 1PM set (W7E).
Walk-forward OOS with minrows 20 and 30; final k = fit on all weeks <= 7 (fit_through_week 7). Output r4/refit_r4.pkl"""
import pandas as pd,numpy as np,sys,pickle
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3,cons4
from cons3 import R,STAT
x=cons3.rows('LIVE3')
print('rows',len(x),x.SET.value_counts().to_dict())
res={}
for mr in (20,30):
    for tau in (0.75,0.80,0.85,0.88,0.90,0.92):
        y,K=cons4.fit(x,'mult',tau,minrows=mr);S=cons4.summ(y)
        # final k through wk7 (all rows)
        KF={}
        for c in STAT:
            g=x[x.cat==c]
            for kk in cons3.GRID:
                if (g.act>=R(c,kk*g.pub0)).mean()>=tau: KF[c]=float(kk);break
            else: KF[c]=0.05
        S['k_final']=S.index.map(KF);res[(mr,tau)]=(S,K,y,KF)
        print(f'--- minrows {mr} tau {tau}');print(S[['n_oos','hit0_oos','hit_oos','ratio_oos','z_oos','k_final']].round(3).to_string())
pickle.dump(res,open('/workspace/fb_improve/backtest/r4/refit_r4.pkl','wb'))
