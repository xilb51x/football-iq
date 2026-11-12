# Batch B: anytime TD — all subsets of 7 feature groups (logit), GBM variants, interactions, regularization; walk-forward 2018-2026.
import pandas as pd,numpy as np,itertools,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import log_loss,brier_score_loss,roc_auc_score
from joblib import Parallel,delayed
U=pd.read_pickle('../improve_round11_20261026/TDU.pkl')
U=U[(U.l8_car.fillna(0)+U.l8_tgt.fillna(0)>=3)&(U.ng>=2)&(U.season>=2013)].copy()
for p in ['RB','WR','TE','QB']: U['is_'+p]=(U.position==p).astype(int)
BASE=['is_RB','is_WR','is_TE','is_QB','l8_td','l8_car','l8_tgt','td_hist']
GRP={'RZ20':['l4_sh_c20','l8_sh_c20','l4_sh_t20','l8_sh_t20','l8_sh_tez'],'GL10/5':['l4_sh_c10','l8_sh_c10','l4_sh_c5','l8_sh_c5','l4_c5','l8_c5','l8_t10','l8_sh_t10'],
 'share':['l4_sh_car','l4_sh_tgt','l8_sh_car','l8_sh_tgt'],'style':['adot','ypc','out_rate','mid_rate','deep_rate','ez_rate','gl_frac','yac_rec','l8_des'],
 'teamRZ':['L_rz_trips','L_rz_tds','L_i10_pass'],'oppD':['D_rz_trips','D_rz_tds','DA_rtd_RB','DA_ptd_WR','DA_ptd_TE','DA_ptd_RB','DA_rtd_QB','dvp'],'script':['impl','tpm','home']}
INT={'RBxDA_rtd':('is_RB','DA_rtd_RB'),'c5xDA_rtd':('l8_sh_c5','DA_rtd_RB'),'t20xDA_ptdWR':('l8_sh_t20','DA_ptd_WR'),'tezxDA_ptdTE':('l8_sh_tez','DA_ptd_TE'),
 'implxc5':('impl','l8_sh_c5'),'implxt20':('impl','l8_sh_t20'),'adotxDrz':('adot','D_rz_tds'),'glxDA_rtd':('gl_frac','DA_rtd_RB'),'homexc5':('home','l8_sh_c5'),'tpmxcar':('tpm','l8_sh_car'),
 'QBxDA_rtdQB':('is_QB','DA_rtd_QB'),'desxD_rz':('l8_des','D_rz_tds')}
for k,(a,b) in INT.items(): U['I_'+k]=U[a].fillna(U[a].median())*U[b].fillna(U[b].median())
U['wk_set']=np.select([U.week.between(2,4),U.week==5,U.week==6,U.week==7],['TUNE','HOLD','W6','W7'],'other')
YRS=range(2018,2027)
def run(name,cols,kind='logit',C=.5,iso=False):
    rows=[];P26=None
    for yr in YRS:
        tr=U[U.season<yr];te=U[U.season==yr];med=tr[cols].median()
        if kind=='logit': m=make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=3000)).fit(tr[cols].fillna(med),tr.y);p=m.predict_proba(te[cols].fillna(med))[:,1]
        else: m=HistGradientBoostingClassifier(max_iter=200,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=200,l2_regularization=1.0).fit(tr[cols],tr.y);p=m.predict_proba(te[cols])[:,1]
        if iso:
            from sklearn.isotonic import IsotonicRegression
            t2=U[U.season==yr-1];tr2=U[U.season<yr-1];med2=tr2[cols].median()
            m2=make_pipeline(StandardScaler(),LogisticRegression(C=C,max_iter=3000)).fit(tr2[cols].fillna(med2),tr2.y);ir=IsotonicRegression(out_of_bounds='clip').fit(m2.predict_proba(t2[cols].fillna(med2))[:,1],t2.y);p=np.clip(ir.predict(p),.01,.99)
        rows.append((yr,log_loss(te.y,p),brier_score_loss(te.y,p),roc_auc_score(te.y,p)))
        if yr==2026: P26=te.assign(p=p)
    R=pd.DataFrame(rows,columns=['yr','ll','brier','auc'])
    sets={s:brier_score_loss(g.y,g.p) for s,g in P26.groupby('wk_set') if s!='other'}
    hi=P26[P26.p>=.5];w67=hi[hi.week.isin([6,7])]
    return dict(name=name,kind=kind,nfeat=len(cols),ll=R.ll.mean(),auc=R.auc.mean(),ll_by=list(R.ll.round(5)),ll26=R.ll.iloc[-1],sets=sets,t50_n=len(hi),t50_hit=hi.y.mean(),t50_w67=f"{int(w67.y.sum())}/{len(w67)}",
                hist_t50=None)
G=list(GRP)
jobs=[]
for k in range(0,len(G)+1):
    for cb in itertools.combinations(G,k): jobs.append(('logit '+('+'.join(cb) or 'base'),BASE+sum([GRP[g] for g in cb],[]),'logit',.5,False))
FULL=BASE+sum(GRP.values(),[])
for cb in [(g,) for g in G]+[tuple(x for x in G if x!=g) for g in G]+[tuple(G)]: jobs.append(('gbm '+'+'.join(cb),BASE+sum([GRP[g] for g in cb],[]),'gbm',.5,False))
for k in INT: jobs.append((f'logit full + interaction {k}',FULL+['I_'+k],'logit',.5,False))
jobs.append(('logit full + all 12 interactions',FULL+['I_'+k for k in INT],'logit',.5,False))
jobs.append(('gbm full + all 12 interactions',FULL+['I_'+k for k in INT],'gbm',.5,False))
for C in (.02,.1,2,10): jobs.append((f'logit full C={C}',FULL,'logit',C,False))
jobs.append(('logit full + isotonic recalibration (prior-season)',FULL,'logit',.5,True))
print('tests',len(jobs),flush=True)
res=Parallel(n_jobs=6,verbose=2)(delayed(run)(*j) for j in jobs)
R=pd.DataFrame(res);R.to_pickle('batchB.pkl');print(R.sort_values('ll').head(15)[['name','ll','auc','ll26','t50_n','t50_hit','t50_w67']].to_string())
