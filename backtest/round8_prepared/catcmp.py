"""per-category MAE by set vs LIVE3 base (r7L3chk) for harness runs. usage: catcmp.py label..."""
import sys;sys.path.insert(0,'/workspace/fb_improve/backtest')
import r3lib,numpy as np
from r3lib import load,sets
CATS=('receptions','rec yds','rush yds','rush att','team sacks','pass att','pass yds','completions','team points','team total yards')
B=load('r7L3chk',True)
def tab(D):
    o={}
    for c in CATS:
        t=D[D.cat==c]
        for k,v in sets(t).items(): o[(c,k)]=(v.pred.astype(float)-v.act.astype(float)).abs().mean() if len(v) else np.nan
    return o
tb=tab(B)
for l in sys.argv[1:]:
    tc=tab(load(l,True));print('==',l)
    for c in CATS:
        ks=[k for (cc,k) in tb if cc==c];d=[tc[(c,k)]-tb[(c,k)] for k in ks]
        print(f"  {c:16s}"+' '.join(f"{k}:{x:+.3f}" for k,x in zip(ks,d))+('  BETTER-ALL' if all(x<=1e-9 for x in d) and any(x<-1e-9 for x in d) else ''))
