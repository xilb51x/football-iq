"""Usefulness test: publish a conservative line only where the model number p >= m (blank below); k fitted walk-forward (minrows 20) on the published rows only."""
import sys,pickle,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3,cons4
lab=sys.argv[1] if len(sys.argv)>1 else 'LIVE3'
x=cons4.add_cv(cons3.rows(lab))
OOS=cons4.OOS
M={'receptions':[0,2,3,4,5],'rec yds':[0,20,30,40,50,60],'rush yds':[0,20,30,40,50,60],'rush att':[0,5,8,10,12],'rush+rec yds':[0,40,60,80],'team sacks':[0,2,3]}
for c,ms in M.items():
    for tau in (0.90,):
        for m in ms:
            z=x[(x.cat!=c)|(x.pub0>=m)]
            y,K=cons4.fit(z,'mult',tau,minrows=20);h=y[(y.cat==c)&y.SET.isin(OOS)];a=x[(x.cat==c)&x.SET.isin(OOS)]
            print(f'{c:13s} tau {tau} p>={m:3d}: OOS hit {(h.act>=h.pub1).mean():.3f} n {len(h)}/{len(a)} cov {len(h)/len(a):.2f} pub {h.pub1.mean():.1f} vs med {h.med.mean():.1f} ratio {h.pub1.mean()/h.med.mean():.2f} zeros {(h.pub1<=0).mean():.2f} k7 {K.get((7,c))}')
