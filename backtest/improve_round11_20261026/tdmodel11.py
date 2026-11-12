import pandas as pd,numpy as np,re,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import log_loss,brier_score_loss,roc_auc_score
U=pd.read_pickle('TDU.pkl')
U=U[(U.l8_car.fillna(0)+U.l8_tgt.fillna(0)>=3)&(U.ng>=2)].copy()
for p in ['RB','WR','TE','QB']: U['is_'+p]=(U.position==p).astype(int)
POS=['is_RB','is_WR','is_TE','is_QB']
BASE=POS+['l8_td','l8_car','l8_tgt','td_hist']
RZ=['l4_sh_c20','l8_sh_c20','l4_sh_c10','l8_sh_c10','l4_sh_c5','l8_sh_c5','l4_sh_t20','l8_sh_t20','l8_sh_t10','l8_sh_tez','l4_c5','l8_c5','l8_t10','l4_sh_car','l4_sh_tgt','l8_sh_car','l8_sh_tgt']
STY=['adot','ypc','out_rate','mid_rate','deep_rate','ez_rate','gl_frac','yac_rec','l8_des']
CTX=['L_rz_trips','L_rz_tds','L_i10_pass','impl','tpm','home','D_rz_trips','D_rz_tds','DA_rtd_RB','DA_ptd_WR','DA_ptd_TE','DA_ptd_RB','dvp']
SETS={'base':BASE,'+RZ/GL usage':BASE+RZ,'+style':BASE+RZ+STY,'full (+team RZ, opp TD-allowed by pos, script)':BASE+RZ+STY+CTX}
def fit(kind,X,y):
    if kind=='logit': return make_pipeline(StandardScaler(),LogisticRegression(C=.5,max_iter=3000)).fit(X.fillna(X.median()),y)
    return HistGradientBoostingClassifier(max_iter=250,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=200,l2_regularization=1.0).fit(X,y)
def pred(m,kind,X,med): return m.predict_proba(X.fillna(med) if kind=='logit' else X)[:,1]
rows=[];keep={}
for yr in range(2015,2027):
    tr=U[(U.season<yr)];te=U[U.season==yr]
    for nm,cols in SETS.items():
        for kind in (['logit','gbm'] if nm.startswith('full') else ['logit']):
            m=fit(kind,tr[cols],tr.y);p=pred(m,kind,te[cols],tr[cols].median())
            rows.append(dict(yr=yr,set=nm,kind=kind,n=len(te),ll=log_loss(te.y,p),brier=brier_score_loss(te.y,p),auc=roc_auc_score(te.y,p)))
            if nm.startswith('full'): keep.setdefault(kind,[]).append(te.assign(p=p))
R=pd.DataFrame(rows);pd.set_option('display.width',250)
S=R.groupby(['set','kind'])[['ll','brier','auc']].mean().round(4);print('Walk-forward 2015-2026 (mean by season):');print(S.to_string())
b=R[(R.set=='base')].set_index('yr');
for (nm,kind),d in R.groupby(['set','kind']):
    d=d.set_index('yr');print(f'  {nm}/{kind}: beats base log-loss in {(d.ll<b.ll).sum()}/{len(d)} seasons; 2026 ll {d.ll.loc[2026]:.4f} vs base {b.ll.loc[2026]:.4f}')
R.to_csv('td_walkforward.csv',index=False)
for kind,lst in keep.items():
    A=pd.concat(lst);A.to_pickle(f'td_oot_{kind}.pkl')
    A['dec']=pd.qcut(A.p,10,labels=False,duplicates='drop')
    print(f'\nReliability by decile ({kind}, OOT 2015-2026):');print(A.groupby('dec').agg(n=('y','size'),mean_p=('p','mean'),hit=('y','mean')).round(3).T.to_string())
    print('Tiers (OOT all seasons | 2026 only):')
    for t in (.3,.4,.5,.6,.65):
        h=A[A.p>=t];h6=A[(A.p>=t)&(A.season==2026)]
        print(f'  p>={t:.2f}: n={len(h)} hit={h.y.mean():.3f} mean_p={h.p.mean():.3f} | 2026 n={len(h6)} hit={h6.y.mean() if len(h6) else float("nan"):.3f}')
    print('  2026 by week, p>=.5:',A[(A.season==2026)&(A.p>=.5)].groupby('week').y.agg(['size','mean']).round(3).to_dict('index'))
# published picks W6/W7
pk=[]
for f,wk in [('../WEEK6_FINAL_REVIEW.md',6),('../../week7/THRESHOLDS.md',7),('../WEEK7_TNF_REVIEW.md',7),('../WEEK7_SNF_REVIEW.md',7),('../WEEK7_PITNO_REVIEW.md',7)]:
    for n,pc in re.findall(r"([A-Z][\w.'\- ]+?) anytime TD \((\d+)%\)",open(f).read()): pk.append((n.strip().lstrip('- |'),int(pc)/100,wk))
pk=pd.DataFrame(pk,columns=['name','pub_p','week']).drop_duplicates(['name','week'])
A=pd.concat(keep['logit']);A=A[A.season==2026]
Ag=pd.concat(keep['gbm']);Ag=Ag[Ag.season==2026][['pid','week','p']].rename(columns={'p':'p_gbm'})
M=pk.merge(A[['display_name','week','pid','p','y','td','posteam','defteam']],left_on=['name','week'],right_on=['display_name','week'],how='left').merge(Ag,on=['pid','week'],how='left')
print(f'\nPublished anytime-TD picks reconstructed W6-W7: {len(M)} (matched {M.y.notna().sum()}); hit {M.y.mean():.3f}; mean published p {M.pub_p.mean():.3f}; mean model p {M.p.mean():.3f} (gbm {M.p_gbm.mean():.3f})')
for t in (.4,.5):
    k=M[M.p>=t];print(f'  model p>={t}: kept {len(k)} hit {k.y.mean():.3f}')
M.round(3).to_csv('td_published_check.csv',index=False);print(M[['name','week','pub_p','p','p_gbm','y']].round(2).to_string())
