"""Cand 5a (book 727245377: logistic win model; turnovers + yards top predictors): pre-game logistic winner model.
Features = season-to-date (weeks < W) team diffs: off EPA/play, def EPA/play allowed, yards/play off & def, turnover margin/game, plays/game (pace), rest diff, home (non-neutral).
Coefficients fit on 2021-2025 REG (weeks 3+, same season-to-date construction) = league prior; applied to 2026 with 2026-only team inputs."""
import pandas as pd,numpy as np,os,sys
from scipy.optimize import minimize
class LogisticRegression:
    def __init__(s,C=1.0,max_iter=1000): s.C=C
    def fit(s,X,y,sample_weight=None):
        X=np.asarray(X,float);y=np.asarray(y,float);s.mu=X.mean(0);s.sd=X.std(0)+1e-9;Z=(X-s.mu)/s.sd;n,k=Z.shape
        def f(b):
            z=b[0]+Z@b[1:];return np.sum(np.logaddexp(0,z)-y*z)+0.5/s.C*np.sum(b[1:]**2)
        b=minimize(f,np.zeros(k+1),method='BFGS').x;s.b=b;s.intercept_=[b[0]];s.coef_=[b[1:]];return s
    def predict_proba(s,X):
        Z=(np.asarray(X,float)-s.mu)/s.sd;p=1/(1+np.exp(-(s.b[0]+Z@s.b[1:])));return np.c_[1-p,p]
os.chdir('/workspace/fb_improve')
SCH=pd.read_csv('sched.csv')
def feats(df,season,minW=3,scored=True):
    df=df[df.season_type=='REG'];s=SCH[(SCH.season==season)&(SCH.game_type=='REG')];s=s[s.home_score.notna()] if scored else s;rows=[]
    pl=df[df.play_type.isin(['pass','run'])]
    for W in sorted(s.week.unique()):
        if W<minW: continue
        pr=pl[pl.week<W];pall=df[df.week<W]
        if not len(pr): continue
        ng=pr.groupby('posteam').game_id.nunique()
        oe=pr.groupby('posteam').epa.mean();de=pr.groupby('defteam').epa.mean();oy=pr.groupby('posteam').yards_gained.mean();dy=pr.groupby('defteam').yards_gained.mean()
        gv=pall.assign(gv=((pall.interception==1)|(pall.fumble_lost==1)).astype(int));tg=gv.groupby('posteam').gv.sum();tk=gv.groupby('defteam').gv.sum()
        to=(tk.reindex(ng.index).fillna(0)-tg.reindex(ng.index).fillna(0))/ng;pace=pr.groupby('posteam').size()/ng
        for r in s[s.week==W].itertuples():
            a,h=r.away_team,r.home_team
            if a not in ng.index or h not in ng.index: continue
            f=dict(season=season,W=W,a=a,h=h,oe=oe[h]-oe[a],de=de[h]-de[a],oy=oy[h]-oy[a],dy=dy[h]-dy[a],to=to[h]-to[a],pace=pace[h]-pace[a],
                   rest=(r.home_rest-r.away_rest),home=0 if r.location=='Neutral' else 1,y=float(r.home_score>r.away_score) if r.home_score!=r.away_score else np.nan)
            rows.append(f)
    return pd.DataFrame(rows)
X=['oe','de','oy','dy','to','pace','rest']
if __name__=='__main__':
    fn='backtest/ftd/wp_hist.pkl'
    if os.path.exists(fn): H=pd.read_pickle(fn)
    else:
        H=pd.concat([feats(pd.read_parquet(f'pbp_{y}.parquet',columns=['season_type','week','game_id','posteam','defteam','play_type','epa','yards_gained','interception','fumble_lost']),y) for y in range(2021,2026)]);H.to_pickle(fn)
    H=H.dropna(subset=['y'])
    res={}
    for nm,cols in (('full',X),('epa_to',['oe','de','to']),('book',['to','oy','dy'])):
        m=LogisticRegression(C=1.0,max_iter=1000).fit(H[cols],H.y,sample_weight=None)  # intercept = home edge
        res[nm]=(m,cols);print(nm,dict(zip(['icpt']+cols,np.round([m.intercept_[0]]+list(m.coef_[0]),3))))
    P=pd.read_pickle('backtest/w7data/all_w7.pkl');N=feats(P,2026,2,False)
    N=N[(N.W<=6)|((N.W==7)&(N.a=='NE')&(N.h=='CHI'))].copy()
    N['set']=np.where(N.W<=4,'TUNE',np.where((N.W==5)|((N.W==6)&(N.a=='SEA')),'HOLD',np.where(N.W==6,'W6','W7')))
    B=pd.read_pickle('backtest/r3/D_LIVE.pkl');Bw=B[B.cat=='winner'].copy()
    for nm,(m,cols) in res.items():
        p=m.predict_proba(N[cols])[:,1]
        N[f'p_{nm}']=p  # home win prob
    N=N.merge(Bw[['ga','gh','W','pred','act']].rename(columns={'ga':'a','gh':'h'}),on=['a','h','W'])
    M=B[B.cat=='margin'][['ga','gh','W','pred']].rename(columns={'ga':'a','gh':'h','pred':'mpred'});N=N.merge(M,on=['a','h','W'],how='left')
    N=N[N.act!=0]
    out=[]
    for nm in ['base']+list(res):
        pk=N.pred if nm=='base' else np.where(N[f'p_{nm}']>=0.5,1,-1)
        N['h_'+nm]=(pk==N.act).astype(int)
    print(N.groupby('set')[[c for c in N if c.startswith('h_')]].sum().assign(n=N.groupby('set').size()).T)
    print('ALL',N[[c for c in N if c.startswith('h_')]].sum().to_dict())
    # combo: flip our pick only when logistic disagrees strongly
    for th in (0.6,0.65,0.7):
        for nm in res:
            ph=N[f'p_{nm}'];pk=np.where((ph>=th)&(N.pred<0),1,np.where((ph<=1-th)&(N.pred>0),-1,N.pred))
            g=pd.Series((pk==N.act).astype(int)).groupby(N.set.values).sum();print('flip',nm,th,g.to_dict(),'ALL',g.sum(),'nflips',int((pk!=N.pred).sum()))
    N.to_pickle('backtest/ftd/wp_2026.pkl');print(N.groupby('set').size())
