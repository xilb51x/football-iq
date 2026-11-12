import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss,roc_auc_score
TG=pd.read_pickle('TG.pkl');OL=pd.read_pickle('OLC.pkl')
TG=TG.merge(OL[['game_id','team','L_ol_cont','ol_miss']],on=['game_id','team'],how='left')
op=TG[['game_id','team','L_d_sk','L_d_press','L_d_blz','L_d_ypc']].rename(columns={'team':'defteam'})
T=TG.drop(columns=['L_d_sk','L_d_press','L_d_blz','L_d_ypc']).merge(op,on=['game_id','defteam'],how='left')
def ols(y,X,cl):
    X=np.column_stack([np.ones(len(y)),X]);b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b
    XtXi=np.linalg.pinv(X.T@X);sc=pd.DataFrame(X*e[:,None]).groupby(cl).sum().values;V=XtXi@(sc.T@sc)@XtXi;return b[1],np.sqrt(V[1,1])
rows=[]
for y,base,feats in [('sk',['L_sk_rate','L_d_sk','L_plays'],['L_ol_cont','ol_miss','L_press_allowed','L_d_press','L_d_blz','L_pa','L_proe','L_pace']),
                     ('ry',['L_ypc','L_d_ypc','L_plays'],['L_ol_cont','ol_miss','L_stub','L_proe','L_pace','L_go4r'])]:
    for f in feats:
        d=T.dropna(subset=base+[f,y]);x=(d[f]-d[f].mean())/d[f].std()
        b,se=ols(d[y].values,np.column_stack([x,d[base].values]),d.season.values)
        rows.append(dict(y={'sk':'team sacks allowed','ry':'team rush yds'}[y],feat=f,n=len(d),seasons=f'{d.season.min()}-{d.season.max()}',eff_per_SD=b,lo=b-1.96*se,hi=b+1.96*se,mean_y=d[y].mean()))
R=pd.DataFrame(rows);R['pct']=R.eff_per_SD/R.mean_y;R['verdict']=np.where(((R.lo>0)|(R.hi<0))&(R.pct.abs()>=.03),'REAL',np.where((R.lo>0)|(R.hi<0),'tiny','null'))
print(R.round(3).to_string());R.round(4).to_csv('team11.csv',index=False)
# TD / red-zone: anytime TD walk-forward 2015-2025, WR/TE/RB
P=pd.read_pickle('P11.pkl');P=P[P.pos.isin(['WR','TE','RB'])&P.E_targets.notna()]
P['y']=(P.td>0).astype(int);P['E_car']=P.groupby('player_id').carries.transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
B=['L_td','E_targets','E_car'];Xr=['sh_rz_tgt','sh_rz_car','sh_gl_car']
P=P.dropna(subset=B).copy()
for c in Xr: P[c]=P[c].fillna(0)
P['tpm']=P.tpm.fillna(0)
out=[]
for yr in range(2015,2026):
    tr=P[(P.season<yr)&(P.season>=yr-8)];te=P[P.season==yr]
    for name,cols in [('base',B+['tpm']),('base+RZ/GL share',B+['tpm']+Xr)]:
        m=LogisticRegression(max_iter=2000).fit(tr[cols],tr.y);p=m.predict_proba(te[cols])[:,1]
        out.append(dict(yr=yr,model=name,ll=log_loss(te.y,p),auc=roc_auc_score(te.y,p),top10_hit=te.y[p>=np.quantile(p,.9)].mean(),p_top10=p[p>=np.quantile(p,.9)].mean()))
O=pd.DataFrame(out);print(O.groupby('model')[['ll','auc','top10_hit','p_top10']].mean().round(4).to_string())
print('RZ improves ll in',(O[O.model!='base'].ll.values<O[O.model=='base'].ll.values).sum(),'of',O.yr.nunique(),'seasons')
# kicker vs former team (pbp FGs)
import glob
fs=sorted(glob.glob('/workspace/r11data/pbp_20*.parquet'))+[f'/workspace/football/pbp_{y}.parquet' for y in range(2021,2026)]
K=pd.concat([pd.read_parquet(f,columns=['game_id','season','season_type','game_date','posteam','defteam','play_type','kicker_player_id','kicker_player_name','kick_distance','field_goal_result']) for f in fs])
K=K[(K.season_type=='REG')&(K.play_type=='field_goal')&K.kicker_player_id.notna()].copy()
fix={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['posteam','defteam']: K[c]=K[c].replace(fix)
K['made']=(K.field_goal_result=='made').astype(int);K=K.sort_values('game_date')
lr=LogisticRegression().fit(np.column_stack([K.kick_distance,K.kick_distance**2]),K.made);K['xm']=lr.predict_proba(np.column_stack([K.kick_distance,K.kick_distance**2]))[:,1]
first={};flag=[]
teams={}
for r in K[['kicker_player_id','posteam','defteam','game_id']].itertuples():
    s=teams.setdefault(r.kicker_player_id,set());flag.append(r.defteam in s and r.defteam!=r.posteam);s.add(r.posteam)
K['former']=flag
d=K.groupby('former').apply(lambda g:pd.Series({'n':len(g),'made':g.made.mean(),'xm':g.xm.mean(),'oe':(g.made-g.xm).mean()}))
print(d.round(4));fo=K[K.former];se=np.sqrt((fo.xm*(1-fo.xm)).sum())/len(fo);print('kicker vs former team FG% over expected',round(fo.made.mean()-fo.xm.mean(),4),'CI ±',round(1.96*se,4))
