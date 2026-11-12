"""Scoring for refinement rounds: scaled error (nMAE), tolerance hit, winners, standard-rung side-of-line accuracy (nearest rung + high-confidence)."""
import pandas as pd,numpy as np,sys,os,glob
TOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1,'team sacks':1,'team total yards':40,'team points':4,'margin':7,'total':7,'winner':0}
# standard alt rungs ("X+" = actual >= X); totals/points use .5 lines (over = actual > line)
RUNG={'rec yds':[25,40,50,60,75,100],'rush yds':[25,40,50,60,75,100],'pass yds':[150,175,200,225,250,275,300],'receptions':[2,3,4,5,6,7],
      'rush att':[10,15,20],'pass att':[25,30,35,40],'completions':[15,18,20,22,25],'team sacks':[1,2,3,4],'team total yards':[250,300,350,400],
      'team points':[13.5,17.5,20.5,24.5,27.5,30.5],'total':[38.5,41.5,44.5,47.5,50.5],'margin':[1.5,3.5,6.5,9.5]}
CATS=[c for c in TOL if c!='winner']
def sets(D):
    return {'TUNE':D[D.W.isin([2,3,4])],'HOLD':D[(D.W==5)|((D.W==6)&(D.ga=='SEA'))],'W6':D[(D.W==6)&(D.ga!='SEA')],'ALL':D}
def pub(D): return D[(D.cat.isin(CATS))&(D.blank=='')]
def nmae(D):
    x=pub(D);m=x.groupby('cat').err.apply(lambda e:e.abs().mean());return float((m/pd.Series(TOL)).dropna().mean())
def side_rows(D):
    """one row per published prop: nearest-rung side call + high-confidence calls (median clears rung by >= max(20% of rung, 1 tolerance))."""
    x=pub(D).copy();out=[]
    for r in x.itertuples():
        R=RUNG.get(r.cat)
        if R is None: continue
        m,a=r.pred,r.act
        if r.cat=='margin':  # favourite (by our margin) covering a spread rung
            if m==0: continue
            m,a=abs(m),(a if r.pred>0 else -a)
        half=isinstance(R[0],float)
        yes=(lambda v,k:v>k) if half else (lambda v,k:v>=k)
        k=min(R,key=lambda k:abs(k-m));out.append(dict(W=r.W,ga=r.ga,cat=r.cat,kind='nearest',rung=k,pick=yes(m,k),ok=yes(m,k)==yes(a,k)))
        mg=lambda k:max(0.2*abs(k),TOL[r.cat])
        ov=[k for k in R if m>=k+mg(k)]
        if ov: k=max(ov);out.append(dict(W=r.W,ga=r.ga,cat=r.cat,kind='hc_over',rung=k,pick=True,ok=yes(a,k)))
        un=[k for k in R if m<=k-mg(k)]
        if un: k=min(un);out.append(dict(W=r.W,ga=r.ga,cat=r.cat,kind='hc_under',rung=k,pick=False,ok=not yes(a,k)))
    return pd.DataFrame(out)
def summary(D):
    w=D[D.cat=='winner'].dropna(subset=['hit']);x=pub(D);S=side_rows(D)
    f=lambda k:S[S.kind==k].ok.mean() if len(S) and (S.kind==k).any() else np.nan
    hc=S[S.kind.isin(['hc_over','hc_under'])] if len(S) else S
    return dict(win=int(w.hit.sum()),ng=len(w),lines=len(x),hit=x.hit.mean(),nmae=nmae(D),side=f('nearest'),side_n=int((S.kind=='nearest').sum()) if len(S) else 0,
                hc_over=f('hc_over'),hc_over_n=int((S.kind=='hc_over').sum()) if len(S) else 0,hc=hc.ok.mean() if len(hc) else np.nan,hc_n=len(hc))
def compare(lab,base='base',d='/workspace/football/backtest/r2'):
    B=pd.read_pickle(f'{d}/D_{base}.pkl');C=pd.read_pickle(f'{d}/D_{lab}.pkl')
    sb,sc={k:summary(v) for k,v in sets(B).items()},{k:summary(v) for k,v in sets(C).items()}
    keep=all(sc[k]['nmae']<sb[k]['nmae']-1e-9 for k in ('TUNE','HOLD','W6')) and sc['ALL']['win']>=sb['ALL']['win']
    return sb,sc,keep
if __name__=='__main__':
    base=sys.argv[1];labs=sys.argv[2:]
    for l in labs:
        try: sb,sc,keep=compare(l,base)
        except FileNotFoundError: print(l,'missing');continue
        print(f"{l:24s} "+' '.join(f"{k}:{sc[k]['nmae']:.4f}({sc[k]['nmae']-sb[k]['nmae']:+.4f})" for k in ('TUNE','HOLD','W6','ALL'))+f" win {sb['ALL']['win']}->{sc['ALL']['win']} hit {sb['ALL']['hit']:.3f}->{sc['ALL']['hit']:.3f} side {sb['ALL']['side']:.3f}->{sc['ALL']['side']:.3f} hc {sb['ALL']['hc']:.3f}->{sc['ALL']['hc']:.3f} "+('KEEP' if keep else 'reject'))
