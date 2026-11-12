import sys;sys.path.insert(0,'/workspace/fb_improve/backtest')
import r3lib,pandas as pd,numpy as np
from r3lib import load,sets,summary,cmp
K=('TUNE','HOLD','W6','W7','PNO','W7E')
B0=pd.read_pickle(f'{r3lib.D3}/D_r7L3chk.pkl');B1=pd.read_pickle(f'{r3lib.D3}/D_LIVE3r5.pkl')
print('r7L3chk reproduces:',B0.drop(columns=[c for c in B0.columns if B0[c].dtype==object and c not in('cat',)],errors='ignore').pred.equals(B1.pred))
def gm(D):
    t=D[D.cat=='team points'];o={}
    for k,v in sets(t).items():
        g=v.groupby(['S','ga','gh'])
        rows=[]
        for (s,a,h),z in g:
            p=dict(zip(z.tm,z.pred));A=dict(zip(z.tm,z.act))
            rows.append((abs((p[h]-p[a])-(A[h]-A[a])),abs((p[h]+p[a])-(A[h]+A[a]))))
        r=np.array(rows);o[k]=(r[:,0].mean(),r[:,1].mean())
    return o
for c in (True,False):
    B=load('r7L3chk',c);print('== calibrated' if c else '== uncalibrated')
    for l in sys.argv[1:]:
        C=load(l,c);sb,sc,_=cmp(B,C,K);keep=all(sc[k]['nmae']<sb[k]['nmae']-1e-9 for k in K) and all(sc[k]['win']>=sb[k]['win'] for k in sb)
        jb,jc=r3lib.jtab(B).loc['ALLCATS'],r3lib.jtab(C).loc['ALLCATS']
        print(f"{l:8s}"+' '.join(f"{k}:{sc[k]['nmae']-sb[k]['nmae']:+.4f}" for k in sc)+f" win {'/'.join(str(sc[k]['win']) for k in sc)} (base {'/'.join(str(sb[k]['win']) for k in sb)}) jhitALL {jb['ALL']:.3f}->{jc['ALL']:.3f} {'KEEP' if keep else 'reject'}")
        if c:
            gb,gc=gm(B),gm(C);print('         margin/total MAE delta '+' '.join(f"{k}:{gc[k][0]-gb[k][0]:+.2f}/{gc[k][1]-gb[k][1]:+.2f}" for k in gc))
