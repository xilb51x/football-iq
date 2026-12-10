"""Fix A walk-forward backtest: current TD share formula vs refit share weights. Pre-kickoff data only (season-to-date through the prior week)."""
import pandas as pd,numpy as np,json,sys
from scipy.optimize import nnls
pl=pd.read_csv('/workspace/fiq-model-fixes/data/players.csv',low_memory=False)[['gsis_id','position']].dropna().drop_duplicates('gsis_id');POS=dict(pl.values)
C=['game_id','season','week','season_type','posteam','play_type','yardline_100','rusher_player_id','receiver_player_id','rushing_yards','receiving_yards','rush_touchdown','pass_touchdown','td_player_id','td_team','yards_gained']
def season(y,maxwk=99):
  B=pd.read_parquet(f'/workspace/fiq-model-fixes/data/pbp_{y}.parquet',columns=C);B=B[(B.season_type=='REG')&B.posteam.notna()&(B.week<=maxwk)]
  fix={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'};B['posteam']=B.posteam.replace(fix)
  r=B[(B.play_type=='run')&B.rusher_player_id.notna()].assign(i10=lambda d:d.yardline_100<=10,i5=lambda d:d.yardline_100<=5)
  p=B[(B.play_type=='pass')&B.receiver_player_id.notna()].assign(t20=lambda d:d.yardline_100<=20,t10=lambda d:d.yardline_100<=10)
  a=r.groupby(['game_id','week','posteam','rusher_player_id']).agg(car=('play_type','size'),ryd=('rushing_yards','sum'),c10=('i10','sum'),c5=('i5','sum')).reset_index().rename(columns={'rusher_player_id':'pid'})
  b=p.groupby(['game_id','week','posteam','receiver_player_id']).agg(tgt=('play_type','size'),cyd=('receiving_yards','sum'),t20=('t20','sum'),t10=('t10','sum')).reset_index().rename(columns={'receiver_player_id':'pid'})
  U=a.merge(b,how='outer',on=['game_id','week','posteam','pid']).fillna(0)
  B['td_team']=B.td_team.replace(fix)
  td=B[B.td_player_id.notna()&((B.rush_touchdown==1)|(B.pass_touchdown==1))&(B.td_team==B.posteam)]
  U=U.merge(td.groupby(['game_id','td_player_id']).size().rename('td').reset_index().rename(columns={'td_player_id':'pid'}),how='left',on=['game_id','pid']).fillna({'td':0})
  # team per game
  B['td_team']=B.td_team.replace(fix);own=B.td_team.eq(B.posteam)
  B=B.assign(ptd_=((B.pass_touchdown==1)&own).astype(int),rtd_=((B.rush_touchdown==1)&own).astype(int),pyd_=np.where(B.play_type=='pass',B.yards_gained,0),ryd_=np.where(B.play_type=='run',B.yards_gained,0))
  T=B.groupby(['game_id','week','posteam']).agg(ptd=('ptd_','sum'),rtd=('rtd_','sum'),pyd=('pyd_','sum'),ryd=('ryd_','sum')).reset_index()
  T=T.sort_values('week');gt=T.groupby('posteam')
  for c in ['ptd','rtd','pyd','ryd']: T['T'+c+'_c']=gt[c].transform(lambda x:x.shift().cumsum())
  T=T.rename(columns={'ptd':'Tptd','rtd':'Trtd'})
  T['gp']=gt.cumcount()
  U=U.sort_values('week');g=U.groupby(['pid','posteam'])
  for c in ['car','ryd','c10','c5','tgt','cyd','t20','t10','td']: U[c+'_c']=g[c].transform(lambda x:x.shift().cumsum())
  U['pg']=g.cumcount()
  # team cumulative usage totals (all players), prior weeks only
  tw=U.groupby(['posteam','week'])[['car','c10','c5','tgt','t20','t10']].sum().sort_index()
  tc=tw.groupby(level=0).transform(lambda x:x.shift().cumsum()).add_suffix('_T').reset_index()
  U=U.merge(tc,on=['posteam','week'],how='left').merge(T[['game_id','posteam','Tptd','Trtd','Tptd_c','Trtd_c','Tpyd_c','Tryd_c','gp']],on=['game_id','posteam'])
  U['season']=y;U['pos']=U.pid.map(POS);return U
def feats(U,lg_td):
  U=U[(U.gp>=3)&(U.pg>=2)].copy()
  n=U.pg.clip(lower=1)
  U['p_ryd']=(U.ryd_c/n).clip(lower=0);U['p_cyd']=(U.cyd_c/n).clip(lower=0);U['p_car']=U.car_c/n;U['p_tgt']=U.tgt_c/n
  ttd=(U.Tptd_c+U.Trtd_c+4*lg_td)/(U.gp+4)  # team TDs/g shrunk to league, prior weeks only
  shp=(U.Tptd_c+1)/(U.Tptd_c+U.Trtd_c+2);pys=U.Tpyd_c/(U.Tpyd_c+U.Tryd_c).replace(0,np.nan)
  ps=0.5*shp+0.5*pys;U['passTD']=ttd*ps;U['rushTD']=(ttd-U.passTD).clip(lower=0.1)
  gg=U.groupby(['game_id','posteam'])
  def sh(col):
    s=gg[col].transform('sum');return (U[col]/s.replace(0,np.nan)).fillna(0)
  U['ry_s']=sh('p_ryd');U['cy_s']=sh('p_cyd');U['car_s']=sh('p_car');U['tgt_s']=sh('p_tgt')
  for c in ['c10','c5','t20','t10']: U[c+'_s']=sh(c+'_c')
  U['isqb']=U.pos.eq('QB')
  rz=np.where(U.c10_s.groupby([U.game_id,U.posteam]).transform('sum')>0,U.c10_s,U.ry_s)
  rzt=np.where(U.t20_s.groupby([U.game_id,U.posteam]).transform('sum')>0,U.t20_s,U.cy_s)
  U['ry_s']=U.ry_s.clip(0,1);U['cy_s']=U.cy_s.clip(0,1)
  U['etd_old']=U.rushTD*(0.5*U.ry_s+0.5*rz)+np.where(U.isqb,0,U.passTD*(0.5*U.cy_s+0.5*rzt))
  return U
RF=['ry_s','car_s','c10_s','c5_s'];PF=['cy_s','tgt_s','t20_s','t10_s']
def X(U):
  R=np.column_stack([U.rushTD*U[f] for f in RF]);Pm=np.column_stack([np.where(U.isqb,0,U.passTD*U[f]) for f in PF])
  return np.hstack([R,Pm])
def fit(U):
  w,_=nnls(X(U),U.td.values.astype(float));return w
from sklearn.linear_model import LogisticRegression
POSL=['RB','WR','TE','QB']
def _Z(D,c):
  e=np.clip(D[c].values,0.005,None);z=np.log(e);return np.column_stack([z,e]+[(D.pos==p).values.astype(float)*1 for p in POSL])
def cal_fit(D,c):
  return LogisticRegression(C=100,max_iter=500).fit(_Z(D,c),(D.td>0).astype(int))
def cal_pred(lr,D,c): return lr.predict_proba(_Z(D,c))[:,1]
def ll(y,p):
  p=np.clip(p,1e-4,1-1e-4);return float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p)))
if __name__=='__main__':
  S={y:season(y) for y in range(2019,2026)};S[2026]=season(2026,12)
  lg=np.mean([ (S[y].groupby(['game_id','posteam'])[['Tptd','Trtd']].first().sum(axis=1)).mean() for y in range(2019,2026)])
  F={y:feats(S[y],lg) for y in S}
  rows=[];W={}
  for y in range(2020,2027):
    tr=pd.concat([F[k] for k in F if k<y]);w=fit(tr);W[y]=w.round(3).tolist()
    te=F[y].copy();te['etd_new']=X(te)@w;tr=tr.copy();tr['etd_new']=X(tr)@w
    for c in ['etd_old','etd_new']:
      lr=cal_fit(tr,c);te[c.replace('etd','pc')]=cal_pred(lr,te,c)
    rows.append(te)
  A=pd.concat(rows);A['y']=(A.td>0).astype(int)
  A['p_old']=1-np.exp(-A.etd_old.clip(upper=4.6));A['p_new']=1-np.exp(-A.etd_new.clip(upper=4.6))
  A.to_pickle('bt_td_A.pkl');json.dump({'weights_by_test_season':W,'lg_team_td':lg,'RF':RF,'PF':PF},open('bt_td_weights.json','w'),indent=1)
  print('lg team TD/g',round(lg,3));print('weights',W)
