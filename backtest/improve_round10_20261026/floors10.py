# R10 floor tiers: P(hit) logistic trained on 2012-2025 player-weeks with simulated floors (ratio*E drawn from 2026 line ratio distribution),
# features pre-game only; applied out-of-time to 2026 graded lines with their real floors. High tier = P>=thr (thr fixed from history).
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
P=pd.read_pickle('PWF.pkl').sort_values(['gameday','game_id']).reset_index(drop=True)
X=pd.read_pickle('../improve_round9_20261026/X9i.pkl')[['game_id','pm']];P=P.merge(X,on='game_id',how='left',suffixes=('','_x'))
P['tpm']=np.where(P.home==1,P.pm,-P.pm)
CAT={'receptions':'receptions','rec yds':'receiving_yards','rush yds':'rushing_yards','rush+rec yds':'ryds','rush att':'carries','pass yds':'passing_yards','completions':'completions','pass att':'attempts'}
for c in ['completions']: P[c]=P[c].fillna(0)
import os
if os.path.exists('PWR.pkl'): P=pd.read_pickle('PWR.pkl')
else:
    g=P.groupby('player_id')
    for s in set(CAT.values()):
        sh=g[s].shift(1);gg=sh.groupby(P.player_id)
        P['E_'+s]=gg.transform(lambda x:x.rolling(8,min_periods=3).mean())
        P['SD_'+s]=gg.transform(lambda x:x.rolling(8,min_periods=3).std())
        P['Q1_'+s]=gg.transform(lambda x:x.rolling(8,min_periods=3).quantile(.1))
        P['MN_'+s]=gg.transform(lambda x:x.rolling(8,min_periods=3).min())
        P['Z_'+s]=(sh<=0).astype(float).where(sh.notna()).groupby(P.player_id).transform(lambda x:x.rolling(8,min_periods=3).mean())
    P['tsh_sd']=g.tsh.transform(lambda x:x.shift(1).rolling(6,min_periods=3).std())
    P['ng8']=g.cumcount().clip(upper=8);P.to_pickle('PWR.pkl')
L=pd.read_csv('../triplet_backtest_lines_20261026.csv');L=L[L.cat.isin(CAT)].copy();L['week']=L.wk.str.extract(r'(\d+)')[0].astype(int)
L['ratio']=L.floor/L.pred.replace(0,np.nan)
def feats(D,s,floor,E):
    r=floor/E
    return pd.DataFrame({'r':r,'r2':r**2,'logE':np.log(E),'cv':(D['SD_'+s]/E).fillna(.5).values,'z':D['Z_'+s].fillna(0).values,
      'q1r':(D['Q1_'+s]/E).values-r,'mnr':(D['MN_'+s]/E).values-r,'tsd':D.tsh_sd.fillna(.1).values,'ng':D.ng8.values,
      'ret':D.returning.astype(float).values,'mate':D.mate_out.astype(float).values,'cold':D.cold.fillna(False).astype(float).values,
      'wind':D.windy.fillna(False).astype(float).values,'dome':D.dome.astype(float).values,'tpm':D.tpm.fillna(0).values/7,'home':D.home.values})
# map lines to player rows 2026
N=P[P.season==2026][['player_display_name','team','week']+[c for c in P if c[:2] in('E_','SD','Q1','MN','Z_')]+['tsh_sd','ng8','returning','mate_out','cold','windy','dome','tpm','home']]
L=L.merge(N,left_on=['who','tm','week'],right_on=['player_display_name','team','week'],how='left')
print('line match rate',L.player_display_name.notna().mean().round(3))
out=[]
rng=np.random.default_rng(0)
for cat,s in CAT.items():
    Lc=L[(L.cat==cat)&L['E_'+s].notna()&(L['E_'+s]>0)].copy()
    rat=(Lc.floor/Lc['E_'+s]).clip(0,1.5).values
    H=P[(P.season.between(2012,2025))&P['E_'+s].notna()&(P['E_'+s]>=max(.5,np.percentile(Lc['E_'+s],5)))].copy()
    H=H[H.position.isin(Lc.pos.unique())]
    fl=rat[rng.integers(0,len(rat),len(H))]*H['E_'+s].values
    if cat in('receptions','rush att','completions','pass att'): fl=np.floor(fl)
    Fh=feats(H,s,fl,H['E_'+s].values);yh=(H[s].values>=fl).astype(int)
    m=LogisticRegression(C=1,max_iter=2000).fit(Fh.values,yh)
    ph=m.predict_proba(Fh.values)[:,1]
    # threshold from history: smallest thr with hit>=.92 in history tier
    thr=next((t for t in np.arange(.5,.99,.01) if yh[ph>=t].mean()>=.92),.99)
    Fl=feats(Lc,s,Lc.floor.values,Lc['E_'+s].values);Lc['p']=m.predict_proba(Fl.values)[:,1];Lc['hi']=Lc.p>=thr
    # empirical q10 floor blend check
    for w in (0,.5):
        bf=np.floor((1-w)*Lc.floor+w*Lc['Q1_'+s].fillna(Lc.floor)) if w else Lc.floor
        out.append(dict(cat=cat,kind=f'blend_q10_w{w}',hit=(Lc.act>=bf).mean(),ratio=(bf/Lc.pred.replace(0,np.nan)).median(),zero=(bf<=0).mean(),n=len(Lc)))
    sets=Lc.groupby('SET').apply(lambda d:pd.Series({'n':len(d),'cov':d.hi.mean(),'hit_hi':d[d.hi].floor_hit.mean(),'hit_lo':d[~d.hi].floor_hit.mean()}))
    print(f'\n== {cat}  thr={thr:.2f}  n={len(Lc)} all-hit={Lc.floor_hit.mean():.3f}  hi cover={Lc.hi.mean():.3f} hi hit={Lc[Lc.hi].floor_hit.mean():.3f} lo hit={Lc[~Lc.hi].floor_hit.mean():.3f}  AUC-ish corr={np.corrcoef(Lc.p,Lc.floor_hit)[0,1]:.3f}')
    print(sets.round(3).to_string())
    print('coef',dict(zip(Fh.columns,np.round(m.coef_[0],2))))
    Lc[['wk','SET','game','who','cat','floor','pred','act','floor_hit','p','hi']].to_csv(f'tier_{s}.csv',index=False)
print(pd.DataFrame(out).round(3).to_string())
