"""R13-01 downstream: team-points floor (walk-forward k at tau .90) using blended team points (live share of (1-w)*live total + w*Elo total)."""
exec(open('r13_total.py').read().split("SETS={")[0])
from r13 import live_floor,score,TAU as _T
T2=D[D.cat=='team points'].copy();T2['week']=T2.wk.str[1:2].astype(int)
Gi=G.set_index(['wk','game'])
def run(w):
    X=D.copy()
    for i in T2.index:
        r=Gi.loc[(T2.at[i,'wk'],T2.at[i,'game'])];b=(1-w)*r.ltot+w*r.pt
        X.at[i,'pred']=T2.at[i,'pred']*b/r.ltot
    return X
import r13
for w in (0,.25,.5,.75):
    r13.D=run(w);fl=r13.live_floor(['team points']);idx=r13.D.index[r13.D.cat=='team points']
    print(w,r13.score(fl,idx))
