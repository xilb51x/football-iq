"""Improvement round 2026-10-24 scoring: sc2 nMAE/winners + James-rule hit (actual >= published, rounded as published) per category per set.
Keep rule: nMAE improves on TUNE, HOLD, W6 AND W7; ALL7 winners not lower."""
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/workspace/fb_improve/backtest')
from sc2 import sets,summary,nmae,pub,CATS
D3='/workspace/fb_improve/backtest/r3'
YDS={'pass yds','rush yds','rec yds','team total yards'}
def rnd(cat,v):
    if cat in YDS: return 5*np.round(v/5)
    if cat=='margin': return np.round(v,1)
    return np.round(v)
def jhit(D):
    x=pub(D).copy()
    def f(r):
        if r.cat=='margin':
            if r.pred==0: return np.nan
            return float((r.act if r.pred>0 else -r.act)>=rnd('margin',abs(r.pred)))
        return float(r.act>=rnd(r.cat,r.pred))
    x['jh']=[f(r) for r in x.itertuples()];return x
def jtab(D):
    out={}
    for k,v in sets(D).items():
        x=jhit(v);out[k]=x.groupby('cat').jh.mean()
        out[k]['ALLCATS']=x.jh.mean()
    return pd.DataFrame(out)
def compare(lab,base):
    B=pd.read_pickle(f'{D3}/D_{base}.pkl');C=pd.read_pickle(f'{D3}/D_{lab}.pkl')
    sb,sc={k:summary(v) for k,v in sets(B).items()},{k:summary(v) for k,v in sets(C).items()}
    keep=all(sc[k]['nmae']<sb[k]['nmae']-1e-9 for k in ('TUNE','HOLD','W6','W7')) and sc['ALL7']['win']>=sb['ALL7']['win']
    return sb,sc,keep,B,C
if __name__=='__main__':
    base=sys.argv[1];labs=sys.argv[2:]
    for l in labs:
        try: sb,sc,keep,B,C=compare(l,base)
        except FileNotFoundError: print(l,'missing');continue
        jb,jc=jtab(B).loc['ALLCATS'],jtab(C).loc['ALLCATS']
        print(f"{l:22s} "+' '.join(f"{k}:{sc[k]['nmae']:.4f}({sc[k]['nmae']-sb[k]['nmae']:+.4f})" for k in ('TUNE','HOLD','W6','W7','ALL7'))+
              f" win "+'/'.join(f"{sc[k]['win']}" for k in ('TUNE','HOLD','W6','W7'))+f" ({sb['ALL7']['win']}->{sc['ALL7']['win']}) jhit7 {jb['ALL7']:.3f}->{jc['ALL7']:.3f} "+('KEEP' if keep else 'reject'))
