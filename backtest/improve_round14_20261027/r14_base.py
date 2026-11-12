import sys;sys.path.insert(0,'.')
from r14_lib import *
for c in sorted(D.cat.unique()):
    idx=D.index[D.cat==c]
    if c in TAU: print(c, TAU[c], score(LIVE,idx))
    else:
        x=D.loc[idx];x=x[x.step>=3];print(c,'(no tau) n',len(x),'floor-col hit',round(float(np.mean(x.act>=x.floor)),3))
