"""Round 4 (Oct 25 2026): conservative-publishing fits beyond one k per category. Walk-forward only (week W fitted on weeks < W).
Families (theta fitted per category = least-conservative value whose prior-week hit rate >= tau):
  mult : pub = k*p                       (round 3 live)
  sqrt : pub = p - z*sqrt(p*s_c)          (variance grows with the mean; s_c = 1 for counts, 10 for yards)
  cv   : pub = p*(1 - z*cv_i)             (cv_i = player's own 2026 game-to-game CV of the stat before week W, shrunk to the category CV with 4 pseudo-games)
  pos  : mult with k per (category, position group) when the group has >= 30 prior rows, else the category k
  hist : pub = min(k*p, player's 2nd-lowest prior 2026 game) ... k fitted after the cap
Usage: imported by cons4_run.py."""
import pandas as pd,numpy as np,sys
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3
from cons3 import R,STAT,YD
P=pd.read_pickle('/workspace/fb_improve/backtest/w7data/all_w7.pkl')
def weekly():
    p=P[(P.two_point_attempt!=1)]
    rec=p[p.pass_attempt.eq(1)&p.sack.ne(1)&p.receiver_player_id.notna()].groupby(['receiver_player_id','week']).agg(receptions=('complete_pass','sum'),rec_yds=('receiving_yards',lambda s:s.fillna(0).sum()))
    ru=p[p.rush_attempt.eq(1)&p.rusher_player_id.notna()].groupby(['rusher_player_id','week']).agg(rush_att=('rush_attempt','size'),rush_yds=('rushing_yards',lambda s:s.fillna(0).sum()))
    pa=p[p.pass_attempt.eq(1)&p.sack.ne(1)&p.passer_player_id.notna()].groupby(['passer_player_id','week']).agg(pass_att=('pass_attempt','size'),completions=('complete_pass','sum'),pass_yds=('passing_yards',lambda s:s.fillna(0).sum()))
    for d in (rec,ru,pa): d.index.names=['gid','week']
    W=rec.join(ru,how='outer').join(pa,how='outer')
    # receivers who were targeted 0 times in a game they played are missing (zeros) -> treated as unknown, a mild upward bias in floors
    W['rush+rec_yds']=W.rush_yds.fillna(0)+W.rec_yds.fillna(0)
    W.columns=[c.replace('_',' ') for c in W.columns];return W
WK=weekly()
def hist_feats(x):
    """per row: player's prior-week (week < W) game values of the row's stat -> n, mean, sd, 2nd-lowest."""
    out=np.full((len(x),4),np.nan)
    for i,(g,W,c) in enumerate(zip(x.gid,x.W,x.cat)):
        if not isinstance(g,str) or c not in WK.columns: continue
        try: v=WK.loc[g][c]
        except KeyError: continue
        v=v[(v.index<W)].dropna().values
        if len(v): out[i]=[len(v),v.mean(),v.std(ddof=0),np.sort(v)[1] if len(v)>=3 else np.nan]
    return pd.DataFrame(out,columns=['hn','hmean','hsd','hlow2'],index=x.index)
POSG=lambda p:{'QB':'QB','RB':'RB','FB':'RB','WR':'WR','TE':'TE'}.get(p,'X')
def family(x,fam,th,cvc=None):
    p=x.pub0.values.astype(float)
    if fam=='mult': return R(None,0)*0+np.array([R(c,v) for c,v in zip(x.cat,th*p)]) if False else _r(x,th*p)
    if fam=='sqrt':
        s=np.where(x.cat.isin(list(YD)).values,10.0,1.0);return _r(x,np.maximum(0,p-th*np.sqrt(np.maximum(p,0)*s)))
    if fam=='cv':
        return _r(x,np.maximum(0,p*(1-th*x.cvi.values)))
    raise ValueError(fam)
def _r(x,v): return np.array([float(R(c,a)) for c,a in zip(x.cat.values,v)])
GR={'mult':np.round(np.arange(1.0,0.049,-0.01),2),'sqrt':np.round(np.arange(0,6.01,0.05),2),'cv':np.round(np.arange(0,4.01,0.02),2)}
def add_cv(x,n0=4):
    x=x.copy();H=hist_feats(x);x=x.join(H)
    cv=(x.hsd/x.hmean.replace(0,np.nan))
    catcv=x.assign(cv=cv).groupby('cat').cv.median()
    c0=x.cat.map(catcv).fillna(0.5)
    x['cvi']=np.where(x.hn>0,(x.hn.fillna(0)*cv.fillna(c0)+n0*c0)/(x.hn.fillna(0)+n0),c0)
    x['posg']=x.pos.map(POSG).fillna('T')
    return x
def fit(x,fam,tau,group=None,minrows=30,cap=None):
    """walk-forward; group=None -> per category; group='posg' -> per (cat,posg) with fallback to category."""
    x=x.copy();base=x.pub0.values.copy()
    if cap is not None: x['pub0']=np.minimum(x.pub0,np.where(x[cap].notna(),x[cap],np.inf))
    x['pub1']=x.pub0;K={}
    def best(y):
        if len(y)<minrows: return None
        for t in GR[fam]:
            if (y.act.values>=family(y,fam,t)).mean()>=tau: return float(t)
        return float(GR[fam][-1])
    for W in sorted(x.W.unique()):
        pr=x[x.W<W]
        for c in STAT:
            m=(x.W==W)&(x.cat==c)
            if not m.any(): continue
            tc=best(pr[pr.cat==c]);tc=(1.0 if fam=='mult' else 0.0) if tc is None else tc;K[(W,c)]=tc
            if group is None: x.loc[m,'pub1']=family(x[m],fam,tc);continue
            for gv in x.loc[m,group].unique():
                mg=m&(x[group]==gv);tg=best(pr[(pr.cat==c)&(pr[group]==gv)]);tg=tc if tg is None else tg;K[(W,c,gv)]=tg
                x.loc[mg,'pub1']=family(x[mg],fam,tg)
    x['pub0']=base
    return x,K
OOS=['HOLD','W6','W7','PNO','W7E']
def summ(y):
    o=[]
    for c,g in y.groupby('cat'):
        h=g[g.SET.isin(OOS)]
        o.append(dict(cat=c,n=len(g),n_oos=len(h),hit_all=(g.act>=g.pub1).mean(),hit_oos=(h.act>=h.pub1).mean(),hit0_oos=(h.act>=h.pub0).mean(),
            ratio=g.pub1.mean()/g.med.mean(),ratio_oos=h.pub1.mean()/h.med.mean(),pub_oos=h.pub1.mean(),med_oos=h.med.mean(),z=(g.pub1<=0).mean(),z_oos=(h.pub1<=0).mean(),mae_oos=(h.act-h.pub1).abs().mean()))
    return pd.DataFrame(o).set_index('cat')
