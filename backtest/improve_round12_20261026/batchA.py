# Batch A: player floor tiers — combinatorial feature groups x model, history-trained (<=2022 fit, 2023-25 threshold), OOT on 2026 graded lines by set.
import pandas as pd,numpy as np,itertools,warnings,sys,json;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from joblib import Parallel,delayed
R11='../improve_round11_20261026/'
P=pd.read_pickle(R11+'P11.pkl');ENV=pd.read_pickle(R11+'ENV.pkl')[['game_id','cr_pen','cr_vfs']]
P=P.merge(ENV,on='game_id',how='left')
CAT={'receptions':'receptions','rec yds':'receiving_yards','rush yds':'rushing_yards','rush+rec yds':'ryds'}
L=pd.read_csv('../triplet_backtest_lines_20261026.csv');L=L[L.cat.isin(CAT)].copy();L['week']=L.wk.str.extract(r'(\d+)')[0].astype(int)
L['S']=np.where(L.SET.str.startswith('W7 '),'PUB',L.SET);SETS=['TUNE','HOLD','W6','W7','PNO','W7E','LATE','PUB']
B=lambda D,c,d=0: D[c].astype(float).fillna(d).values if c in D else np.zeros(len(D))
def G(D,s,fl,E):
    r=fl/E
    core={'r':r,'r2':r**2,'logE':np.log(E),'cv':(D['SD_'+s]/E).fillna(.5).values,'z':B(D,'Z_'+s),'q1r':(D['Q1_'+s]/E).values-r,'mnr':(D['MN_'+s]/E).values-r,'ng':B(D,'ng8',8)}
    g={'U':{'tsd':B(D,'tsh_sd',.1),'rz':B(D,'sh_rz_tgt'),'rzc':B(D,'sh_rz_car'),'mate':B(D,'mate_out'),'sameqb':np.log1p(B(D,'sameqb').clip(0,16))},
       'S':{'snap':B(D,'L_snap',.6),'snapsd':B(D,'L_snap_sd',.1),'snaptr':B(D,'L_snap_trend'),'snapna':D.L_snap.isna().astype(float).values},
       'I':{'r1':B(D,'ret1'),'r2p':(B(D,'missed')>=2).astype(float),'q':B(D,'inj_q'),'dnp':B(D,'dnp_any'),'g2':B(D,'g2back')},
       'O':{'oppct':B(D,'oppct_'+s,1),'dvp':B(D,'dvp'),'dypc':B(D,'L_d_ypc',4.3),'dpress':B(D,'L_d_press',.3)},
       'G':{'tpm':B(D,'tpm')/7,'home':B(D,'home'),'fav7':B(D,'fav7'),'dog7':B(D,'dog7')},
       'E':{'cold':B(D,'cold'),'windy':B(D,'windy'),'dome':B(D,'dome'),'turf':B(D,'turf')},
       'C':{'proe':B(D,'L_proe'),'pace':B(D,'L_pace',28),'stub':B(D,'L_stub'),'plays':B(D,'L_plays',62)},
       'R':{'former':B(D,'former'),'rev':B(D,'revenge_first'),'fcoach':B(D,'former_coach')},
       'X':{'crpen':B(D,'cr_pen',12),'crvfs':B(D,'cr_vfs',.5)}}
    return core,g
GR=['U','S','I','O','G','E','C','R','X']
combos=[()]+[(a,) for a in GR]+list(itertools.combinations(GR,2))+[tuple(x for x in GR if x!=a) for a in GR]+[tuple(GR)]
NAMES={'U':'usage/role','S':'snaps','I':'injury','O':'opponent','G':'game script','E':'environment','C':'coach tendencies','R':'former team','X':'referee/crowd'}
cols=list(set(['player_display_name','team','week','missed','ret1','ret2_3','ret4','g2back','inj_q','inj_d','dnp_any','L_snap','L_snap_sd','L_snap_trend','sameqb','sh_rz_tgt','sh_rz_car','tsh_sd','ng8','mate_out','tpm','home','dvp','fav7','dog7','cold','windy','dome','turf','L_proe','L_pace','L_stub','L_plays','former','revenge_first','former_coach','L_d_ypc','L_d_press','cr_pen','cr_vfs']+[c for c in P if c[:2] in('E_','SD','Q1','MN','Z_') or c.startswith('oppct_')]))
N=P[P.season==2026][cols].drop_duplicates(['player_display_name','team','week'])
L=L.merge(N,left_on=['who','tm','week'],right_on=['player_display_name','team','week'],how='left')
rng=np.random.default_rng(0);H0=P[P.season.between(2016,2025)]
prep={}
for cat,s in CAT.items():
    Lc=L[(L.cat==cat)&L['E_'+s].notna()&(L['E_'+s]>0)].copy();rat=(Lc.floor/Lc['E_'+s]).clip(0,1.5).values
    H=H0[H0['E_'+s].notna()&(H0['E_'+s]>=max(.5,np.percentile(Lc['E_'+s],5)))&H0.position.isin(Lc.pos.unique())]
    if len(H)>90000: H=H.sample(90000,random_state=1)
    fl=rat[rng.integers(0,len(rat),len(H))]*H['E_'+s].values
    if cat=='receptions': fl=np.floor(fl)
    yh=(H[s].values>=fl).astype(int);ch,gh=G(H,s,fl,H['E_'+s].values);cl,gl=G(Lc,s,Lc.floor.values,Lc['E_'+s].values)
    prep[cat]=(Lc,H.season.values,yh,ch,gh,cl,gl)
def run(cat,combo,mname):
    Lc,seas,yh,ch,gh,cl,gl=prep[cat]
    def mat(c,g): 
        d=dict(c);[d.update(g[k]) for k in combo];return np.column_stack(list(d.values()))
    Xh=mat(ch,gh);Xl=mat(cl,gl);tr=seas<=2022;va=~tr
    ms={'logit':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=2000)),'gbm':lambda:HistGradientBoostingClassifier(max_iter=150,learning_rate=.08,max_leaf_nodes=31)}
    if mname=='ens': 
        a=ms['logit']().fit(Xh[tr],yh[tr]);b=ms['gbm']().fit(Xh[tr],yh[tr]);pv=(a.predict_proba(Xh[va])[:,1]+b.predict_proba(Xh[va])[:,1])/2;pl=(a.predict_proba(Xl)[:,1]+b.predict_proba(Xl)[:,1])/2
    else:
        m=ms[mname]().fit(Xh[tr],yh[tr]);pv=m.predict_proba(Xh[va])[:,1];pl=m.predict_proba(Xl)[:,1]
    auc=roc_auc_score(yh[va],pv);thr=next((t for t in np.arange(.5,.995,.005) if yh[va][pv>=t].mean()>=.93),.995)
    out=[]
    for rule,hi in [('hist_thr',pl>=thr),('top30',pl>=np.quantile(pl,.7))]:
        per={S_:(Lc.floor_hit.values[(Lc.S.values==S_)&hi].mean(),int(((Lc.S.values==S_)&hi).sum())) for S_ in SETS if (Lc.S.values==S_).any()}
        ok=all(v[0]>=.90 for v in per.values() if v[1]>0);cov=hi.mean()
        out.append(dict(cat=cat,combo='+'.join(combo) or 'core',model=mname,rule=rule,auc=auc,thr=thr,cover=cov,hit=Lc.floor_hit.values[hi].mean() if hi.any() else np.nan,
                        minset=min([v[0] for v in per.values() if v[1]>0],default=np.nan),passall=ok and cov>=.30,per=json.dumps({k:[round(v[0],3) if v[1] else None,v[1]] for k,v in per.items()})))
    return out
jobs=[(c,cb,m) for c in CAT for cb in combos for m in ('logit','gbm')]+[(c,cb,'ens') for c in CAT for cb in [tuple(GR)]+[tuple(x for x in GR if x!=a) for a in GR]]
print('tests',len(jobs),flush=True)
res=Parallel(n_jobs=6,verbose=2)(delayed(run)(*j) for j in jobs)
R=pd.DataFrame([r for x in res for r in x]);R.to_csv('batchA.csv',index=False);print(R.sort_values('minset',ascending=False).head(20).to_string())
