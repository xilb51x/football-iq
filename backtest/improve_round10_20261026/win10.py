# Round 10 winners: walk-forward classifiers (logistic / GBM) on pre-game features, isotonic calibration, p>=.75 tier. No market columns.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.preprocessing import StandardScaler
X=pd.read_pickle('../improve_round9_20261026/X9i.pkl');X=X[X.margin!=0].copy()  # drop ties
X['y']=(X.margin>0).astype(int)
for c in ['inj','injq']: X[c]=X[c].fillna(0)
FULL=['pm','nq','rd','bye','short','tzd','west','pd','pyth','sos','div_game','inj','injq','neu','hf']
FULL=[c for c in FULL if c in X]
PBP=FULL+['nepa','tom','pace','skr','qbq']
X['neu']=X.neu.astype(float)
def wf(feats,model,start,seasons,cal=False):
    out=pd.Series(np.nan,index=X.index)
    for S in seasons:
        tr=X[(X.season<S)&(X.season>=start)].dropna(subset=feats);te=X[X.season==S].copy();te[feats]=te[feats].fillna(0)
        sc=StandardScaler().fit(tr[feats])
        m=model().fit(sc.transform(tr[feats]),tr.y);p=m.predict_proba(sc.transform(te[feats]))[:,1]
        if cal:  # isotonic on inner walk-forward OOS preds of the training seasons (last 6)
            ps=[];ys=[]
            for S2 in range(S-6,S):
                tr2=X[(X.season<S2)&(X.season>=start)].dropna(subset=feats);te2=X[X.season==S2].copy();te2[feats]=te2[feats].fillna(0)
                if len(tr2)<500: continue
                sc2=StandardScaler().fit(tr2[feats]);m2=model().fit(sc2.transform(tr2[feats]),tr2.y);ps+=list(m2.predict_proba(sc2.transform(te2[feats]))[:,1]);ys+=list(te2.y)
            # symmetric isotonic on fav prob
            ps=np.array(ps);ys=np.array(ys);fp=np.maximum(ps,1-ps);fy=np.where(ps>=.5,ys,1-ys)
            iso=IsotonicRegression(y_min=.5,y_max=1,out_of_bounds='clip').fit(fp,fy)
            f=iso.predict(np.maximum(p,1-p));p=np.where(p>=.5,f,1-f)
        out[te.index]=p
    return out
LR=lambda:LogisticRegression(C=1.0,max_iter=1000)
GB=lambda:HistGradientBoostingClassifier(max_depth=3,learning_rate=.05,max_iter=200,min_samples_leaf=40)
def rep(lab,p,mask):
    d=X[mask&p.notna()];q=p[d.index];ok=((q>=.5)==(d.y==1));fp=np.maximum(q,1-q)
    br=((q-d.y)**2).mean();t=fp>=.75
    by=d.assign(ok=ok).groupby('season').ok.mean()
    print(f"{lab:34s} n{len(d):5d} acc {ok.mean():.4f} brier {br:.4f} | tier p>=.75: cover {t.mean():.3f} hit {ok[t].mean():.3f} mean-p {fp[t].mean():.3f} | rest {ok[~t].mean():.3f} | min-season {by.min():.3f}")
    return ok,fp
H=(X.season>=2015)&(X.season<=2025);P=(X.season>=2023)&(X.season<=2025);S26=X.season==2026
elo=pd.Series(1/(1+np.exp(-X.pm/ 7.0)),index=X.index)  # Elo margin -> prob scale (logistic, s~7)
print('== history 2015-25');rep('Elo pm (base)',elo,H)
R={}
for lab,f,m,st,cal in [('LR full',FULL,LR,2005,False),('LR full+iso',FULL,LR,2005,True),('GBM full',FULL,GB,2005,False),('GBM full+iso',FULL,GB,2005,True),('LR pm only+iso',['pm'],LR,2005,True)]:
    p=wf(f,m,2005,list(range(2015,2027)),cal);R[lab]=p;rep(lab,p,H)
print('== pbp era 2023-25 (train 2021+)')
rep('Elo pm (base)',elo,P)
for lab,f,m,cal in [('LR pbp',PBP,LR,False),('LR pbp+iso',PBP,LR,True),('GBM pbp',PBP,GB,False)]:
    p=wf(f,m,2021,[2023,2024,2025,2026],cal);R[lab]=p;rep(lab,p,P)
print('== 2026 (all graded nflverse REG games through W7 Sun; trained <=2025)')
rep('Elo pm (base)',elo,S26)
for k,p in R.items(): rep(k,p,S26)
pd.to_pickle(R,'win10_preds.pkl')
