# R11-TD: per-player anytime-TD probability model from nflverse pbp 2013-2026, walk-forward (train seasons < test season; 2026 trained on 2013-2025),
# features strictly pre-game (lagged rolling usage/style, team RZ tendencies, opponent TD-allowed by position, game script).
import pandas as pd,numpy as np,glob,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import log_loss,brier_score_loss,roc_auc_score
R='/workspace/r11data/';F='/workspace/football/'
C=['game_id','season','week','season_type','game_date','posteam','defteam','home_team','play_type','yardline_100','down','ydstogo','drive','qb_scramble','qb_dropback','shotgun','air_yards','pass_location','run_location','run_gap','yards_after_catch','rushing_yards','receiving_yards',
   'receiver_player_id','rusher_player_id','rush_touchdown','pass_touchdown','td_player_id','posteam_score_post','defteam_score_post','touchdown','fixed_drive','fixed_drive_result']
fs=[R+f'pbp_{y}.parquet' for y in range(2013,2021)]+[F+f'pbp_{y}.parquet' for y in range(2021,2026)]+[R+'pbp_2026.parquet']
B=pd.concat([pd.read_parquet(f,columns=C) for f in fs]);B=B[(B.season_type=='REG')&B.posteam.notna()]
fix={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['posteam','defteam','home_team']: B[c]=B[c].replace(fix)
B['date']=pd.to_datetime(B.game_date)
run=B[(B.play_type=='run')&B.rusher_player_id.notna()].copy();ps=B[(B.play_type=='pass')&B.receiver_player_id.notna()].copy()
run['i20']=run.yardline_100<=20;run['i10']=run.yardline_100<=10;run['i5']=run.yardline_100<=5;run['des']=run.qb_scramble!=1
run['outside']=run.run_location.isin(['left','right'])&run.run_gap.eq('end')
ps['i20']=ps.yardline_100<=20;ps['i10']=ps.yardline_100<=10;ps['ez']=ps.air_yards>=ps.yardline_100;ps['mid']=ps.pass_location.eq('middle');ps['deep']=ps.air_yards>=20
kr=['game_id','rusher_player_id'];kp=['game_id','receiver_player_id']
a=run.groupby(kr).agg(car=('play_type','size'),c20=('i20','sum'),c10=('i10','sum'),c5=('i5','sum'),rtd=('rush_touchdown','sum'),ryd=('rushing_yards','sum'),cout=('outside','sum'),des=('des','sum')).reset_index().rename(columns={'rusher_player_id':'pid'})
b=ps.groupby(kp).agg(tgt=('play_type','size'),t20=('i20','sum'),t10=('i10','sum'),tez=('ez','sum'),tmid=('mid','sum'),tdeep=('deep','sum'),ay=('air_yards','sum'),ptd=('pass_touchdown','sum'),yac=('yards_after_catch','sum')).reset_index().rename(columns={'receiver_player_id':'pid'})
G=B.groupby(['game_id','posteam']).agg(season=('season','first'),week=('week','first'),date=('date','first'),defteam=('defteam','first'),home_team=('home_team','first')).reset_index()
# team RZ: trips (drives reaching <=20), TDs, inside-10 pass rate, QB run share inside 5
dr=B.groupby(['game_id','posteam','fixed_drive']).agg(minyl=('yardline_100','min'),td=('touchdown','max')).reset_index()
dr['rz']=dr.minyl<=20;tr=dr.groupby(['game_id','posteam']).agg(rz_trips=('rz','sum'),rz_td=('td',lambda x:0)).reset_index()
tdr=dr[dr.rz].groupby(['game_id','posteam']).td.sum().rename('rz_tds').reset_index();tr=tr.drop(columns='rz_td').merge(tdr,how='left',on=['game_id','posteam']).fillna({'rz_tds':0})
i10=B[(B.yardline_100<=10)&B.play_type.isin(['pass','run'])];t10=i10.groupby(['game_id','posteam']).agg(i10_plays=('play_type','size'),i10_pass=('play_type',lambda x:(x=='pass').mean())).reset_index()
pts=B.groupby(['game_id','posteam']).agg(pf=('posteam_score_post','max')).reset_index()
G=G.merge(tr,how='left',on=['game_id','posteam']).merge(t10,how='left',on=['game_id','posteam']).merge(pts,how='left',on=['game_id','posteam'])
op=G[['game_id','posteam','pf']].rename(columns={'posteam':'defteam','pf':'pa'});G=G.merge(op,on=['game_id','defteam'],how='left')
# team totals per game for shares
tt=pd.concat([run.groupby(['game_id','posteam']).agg(T_car=('play_type','size'),T_c20=('i20','sum'),T_c10=('i10','sum'),T_c5=('i5','sum')),
              ps.groupby(['game_id','posteam']).agg(T_tgt=('play_type','size'),T_t20=('i20','sum'),T_t10=('i10','sum'),T_tez=('ez','sum'))],axis=1).reset_index()
G=G.merge(tt,how='left',on=['game_id','posteam']).fillna(0)
# player-game: population = players with a touch (pbp) ; position from players file
U=a.merge(b,how='outer',on=['game_id','pid']).fillna(0)
tm=pd.concat([run[['game_id','rusher_player_id','posteam']].rename(columns={'rusher_player_id':'pid'}),ps[['game_id','receiver_player_id','posteam']].rename(columns={'receiver_player_id':'pid'})]).drop_duplicates(['game_id','pid'])
U=U.merge(tm,on=['game_id','pid']).merge(G,on=['game_id','posteam'])
pl=pd.read_csv(F+'players.csv',low_memory=False);pc=[c for c in pl.columns if c in('gsis_id','position','display_name','football_name')]
pl=pl[['gsis_id','position','display_name']].dropna(subset=['gsis_id']).drop_duplicates('gsis_id')
U=U.merge(pl.rename(columns={'gsis_id':'pid'}),on='pid',how='left');U=U[U.position.isin(['RB','WR','TE','QB','FB'])].copy();U.loc[U.position=='FB','position']='RB'
U['td']=U.rtd+U.ptd;U['y']=(U.td>0).astype(int)
for c in ['car','c20','c10','c5','tgt','t20','t10','tez']: U['sh_'+c]=U[c]/U['T_'+c].replace(0,np.nan)
U=U.sort_values(['date','game_id']).reset_index(drop=True);g=U.groupby('pid')
roll=['car','c20','c10','c5','tgt','t20','t10','tez','tmid','tdeep','ay','td','ryd','cout','des','yac']+['sh_'+c for c in ['car','c20','c10','c5','tgt','t20','t10','tez']]
for c in roll:
    sh=g[c].shift(1);gg=sh.groupby(U.pid)
    U['l4_'+c]=gg.transform(lambda x:x.rolling(4,min_periods=1).mean());U['l8_'+c]=gg.transform(lambda x:x.rolling(8,min_periods=2).mean())
U['ng']=g.cumcount()
U['adot']=U.l8_ay/U.l8_tgt.replace(0,np.nan);U['ypc']=U.l8_ryd/U.l8_car.replace(0,np.nan);U['out_rate']=U.l8_cout/U.l8_car.replace(0,np.nan)
U['mid_rate']=U.l8_tmid/U.l8_tgt.replace(0,np.nan);U['deep_rate']=U.l8_tdeep/U.l8_tgt.replace(0,np.nan);U['ez_rate']=U.l8_tez/U.l8_tgt.replace(0,np.nan)
U['gl_frac']=U.l8_c5/U.l8_car.replace(0,np.nan);U['yac_rec']=U.l8_yac/U.l8_tgt.replace(0,np.nan)
U['td_hist']=g.td.transform(lambda x:x.shift(1).expanding().mean())  # career TD/game prior
# team rolling (pre-game)
G=G.sort_values(['date']);gt=G.groupby('posteam')
for c in ['rz_trips','rz_tds','i10_pass','pf']: G['L_'+c]=gt[c].transform(lambda x:x.shift(1).rolling(8,min_periods=2).mean())
gd=G.groupby('defteam')
for c in ['rz_trips','rz_tds','pf']: G['D_'+c]=gd[c].transform(lambda x:x.shift(1).rolling(8,min_periods=2).mean())
# defense TD allowed by position (rush TD to RB, rec TD to WR, TE, RB), rolling 16 games, shrunk
pos_td=U.groupby(['game_id','defteam','position']).agg(rtd=('rtd','sum'),ptd=('ptd','sum')).reset_index()
pv=pos_td.pivot_table(index=['game_id','defteam'],columns='position',values=['rtd','ptd'],fill_value=0);pv.columns=[f'{a}_{b}' for a,b in pv.columns];pv=pv.reset_index()
pv=pv.merge(G[['game_id','defteam','date']].drop_duplicates(),on=['game_id','defteam']).sort_values('date')
for c in ['rtd_RB','ptd_WR','ptd_TE','ptd_RB','rtd_QB']:
    if c not in pv: pv[c]=0
    lg=pv[c].mean();s=pv.groupby('defteam')[c].transform(lambda x:x.shift(1).rolling(16,min_periods=1).sum());n=pv.groupby('defteam')[c].transform(lambda x:x.shift(1).rolling(16,min_periods=1).count())
    pv['DA_'+c]=((s+8*lg)/(n+8))/lg
G=G.merge(pv[['game_id','defteam']+[c for c in pv if c.startswith('DA_')]],on=['game_id','defteam'],how='left')
U=U.merge(G[['game_id','posteam']+[c for c in G if c.startswith(('L_','D_','DA_'))]],on=['game_id','posteam'],how='left')
U['home']=(U.posteam==U.home_team).astype(int)
# Elo margin
X9=pd.read_pickle('../improve_round9_20261026/X9i.pkl')[['game_id','pm']] ;U=U.merge(X9,on='game_id',how='left');U['tpm']=np.where(U.home==1,U.pm,-U.pm)
U['impl']=(U.L_pf+U.D_pf)/2+U.tpm.fillna(0)/2  # implied team points proxy
U['dvp']=np.select([U.position=='RB',U.position=='WR',U.position=='TE',U.position=='QB'],[U.DA_rtd_RB*U.l8_sh_c10.fillna(0)+U.DA_ptd_RB*U.l8_sh_t10.fillna(0),U.DA_ptd_WR,U.DA_ptd_TE,U.DA_rtd_QB],1)
U.to_pickle('TDU.pkl');print(U.shape,U.groupby('season').y.mean().round(3).to_dict())
