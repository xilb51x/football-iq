"""ROUND 11 anytime-TD model, live scorer (DISPLAY-ONLY; model_flags.json 'anytime_td_model').
Same features/model as backtest/improve_round11_20261026/td11.py + tdmodel11.py ('full' logit, C=.5), trained on seasons < current season
(the walk-forward setup whose 2026 out-of-time p>=.50 tier hit 63%, all seasons 53%). Each upcoming game gets a placeholder row per player,
so every feature is the lagged pre-game value (no look-ahead). Never reads market columns. 2026 plays come from pbp.csv.gz (data_refresh.py).
Usage: /usr/bin/python3 td_live.py (needs scikit-learn; the .venv has none) SEASON WEEK [out.csv]   -> td_model_probs.csv (game_id, posteam, defteam, pid, name, position, p)"""
import sys,os,pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
F=os.path.dirname(os.path.abspath(__file__))+'/';R='/workspace/r11data/'
C=['game_id','season','week','season_type','game_date','posteam','defteam','home_team','play_type','yardline_100','down','ydstogo','drive','qb_scramble','qb_dropback','shotgun','air_yards','pass_location','run_location','run_gap','yards_after_catch','rushing_yards','receiving_yards',
   'receiver_player_id','rusher_player_id','rush_touchdown','pass_touchdown','td_player_id','posteam_score_post','defteam_score_post','touchdown','fixed_drive','fixed_drive_result']
FIX={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
def build(season,week):
    fs=[R+f'pbp_{y}.parquet' for y in range(2013,2021)]+[F+f'pbp_{y}.parquet' for y in range(2021,season)]
    B=pd.concat([pd.read_parquet(f,columns=C) for f in fs]+[pd.read_csv(F+'pbp.csv.gz',usecols=C,low_memory=False)])
    B=B[(B.season_type=='REG')&B.posteam.notna()]
    hide=[x for x in os.environ.get('TD_HIDE','').split(',') if x]
    if hide: B=B[~B.game_id.isin(hide)]   # validation only: treat these played games as upcoming
    for c in ['posteam','defteam','home_team']: B[c]=B[c].replace(FIX)
    S=pd.read_csv(F+'sched.csv',usecols=['game_id','season','week','game_type','gameday','away_team','home_team','home_score'])
    S=S[(S.season==season)&(S.week==week)&(S.game_type=='REG')].copy()
    for c in ['away_team','home_team']: S[c]=S[c].replace(FIX)
    S=S[~S.game_id.isin(B.game_id.unique())]           # only games with no plays yet
    ph=[]
    for g in S.itertuples():
        for t,o in ((g.home_team,g.away_team),(g.away_team,g.home_team)):
            ph.append(dict(game_id=g.game_id,season=season,week=week,season_type='REG',game_date=g.gameday,posteam=t,defteam=o,home_team=g.home_team,play_type='placeholder'))
    B=pd.concat([B,pd.DataFrame(ph)],ignore_index=True);B['date']=pd.to_datetime(B.game_date)
    run=B[(B.play_type=='run')&B.rusher_player_id.notna()].copy();ps=B[(B.play_type=='pass')&B.receiver_player_id.notna()].copy()
    run['i20']=run.yardline_100<=20;run['i10']=run.yardline_100<=10;run['i5']=run.yardline_100<=5;run['des']=run.qb_scramble!=1
    run['outside']=run.run_location.isin(['left','right'])&run.run_gap.eq('end')
    ps['i20']=ps.yardline_100<=20;ps['i10']=ps.yardline_100<=10;ps['ez']=ps.air_yards>=ps.yardline_100;ps['mid']=ps.pass_location.eq('middle');ps['deep']=ps.air_yards>=20
    kr=['game_id','rusher_player_id'];kp=['game_id','receiver_player_id']
    a=run.groupby(kr).agg(car=('play_type','size'),c20=('i20','sum'),c10=('i10','sum'),c5=('i5','sum'),rtd=('rush_touchdown','sum'),ryd=('rushing_yards','sum'),cout=('outside','sum'),des=('des','sum')).reset_index().rename(columns={'rusher_player_id':'pid'})
    b=ps.groupby(kp).agg(tgt=('play_type','size'),t20=('i20','sum'),t10=('i10','sum'),tez=('ez','sum'),tmid=('mid','sum'),tdeep=('deep','sum'),ay=('air_yards','sum'),ptd=('pass_touchdown','sum'),yac=('yards_after_catch','sum')).reset_index().rename(columns={'receiver_player_id':'pid'})
    G=B.groupby(['game_id','posteam']).agg(season=('season','first'),week=('week','first'),date=('date','first'),defteam=('defteam','first'),home_team=('home_team','first')).reset_index()
    dr=B.groupby(['game_id','posteam','fixed_drive']).agg(minyl=('yardline_100','min'),td=('touchdown','max')).reset_index()
    dr['rz']=dr.minyl<=20;tr=dr.groupby(['game_id','posteam']).agg(rz_trips=('rz','sum')).reset_index()
    tdr=dr[dr.rz].groupby(['game_id','posteam']).td.sum().rename('rz_tds').reset_index();tr=tr.merge(tdr,how='left',on=['game_id','posteam']).fillna({'rz_tds':0})
    i10=B[(B.yardline_100<=10)&B.play_type.isin(['pass','run'])];t10=i10.groupby(['game_id','posteam']).agg(i10_plays=('play_type','size'),i10_pass=('play_type',lambda x:(x=='pass').mean())).reset_index()
    pts=B.groupby(['game_id','posteam']).agg(pf=('posteam_score_post','max')).reset_index()
    G=G.merge(tr,how='left',on=['game_id','posteam']).merge(t10,how='left',on=['game_id','posteam']).merge(pts,how='left',on=['game_id','posteam'])
    op=G[['game_id','posteam','pf']].rename(columns={'posteam':'defteam','pf':'pa'});G=G.merge(op,on=['game_id','defteam'],how='left')
    tt=pd.concat([run.groupby(['game_id','posteam']).agg(T_car=('play_type','size'),T_c20=('i20','sum'),T_c10=('i10','sum'),T_c5=('i5','sum')),
                  ps.groupby(['game_id','posteam']).agg(T_tgt=('play_type','size'),T_t20=('i20','sum'),T_t10=('i10','sum'),T_tez=('ez','sum'))],axis=1).reset_index()
    G=G.merge(tt,how='left',on=['game_id','posteam']).fillna(0)
    U=a.merge(b,how='outer',on=['game_id','pid']).fillna(0)
    tm=pd.concat([run[['game_id','rusher_player_id','posteam']].rename(columns={'rusher_player_id':'pid'}),ps[['game_id','receiver_player_id','posteam']].rename(columns={'receiver_player_id':'pid'})]).drop_duplicates(['game_id','pid'])
    U=U.merge(tm,on=['game_id','pid'])
    # placeholder player rows: everyone whose latest current-season game was for a team playing in an upcoming game
    cur=U.merge(G[['game_id','posteam','date','season']],on=['game_id','posteam']);cur=cur[cur.season==season].sort_values('date').drop_duplicates('pid',keep='last')
    up=G[G.game_id.isin(S.game_id)][['game_id','posteam']]
    P=cur[['pid','posteam']].merge(up,on='posteam')
    U=pd.concat([U,P.assign(**{c:0 for c in U.columns if c not in('game_id','pid','posteam')})],ignore_index=True)
    U=U.merge(G,on=['game_id','posteam'])
    pl=pd.read_csv(F+'players.csv',low_memory=False)[['gsis_id','position','display_name']].dropna(subset=['gsis_id']).drop_duplicates('gsis_id')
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
    U['td_hist']=g.td.transform(lambda x:x.shift(1).expanding().mean())
    G=G.sort_values(['date']);gt=G.groupby('posteam')
    for c in ['rz_trips','rz_tds','i10_pass','pf']: G['L_'+c]=gt[c].transform(lambda x:x.shift(1).rolling(8,min_periods=2).mean())
    gd=G.groupby('defteam')
    for c in ['rz_trips','rz_tds','pf']: G['D_'+c]=gd[c].transform(lambda x:x.shift(1).rolling(8,min_periods=2).mean())
    pos_td=U.groupby(['game_id','defteam','position']).agg(rtd=('rtd','sum'),ptd=('ptd','sum')).reset_index()
    pv=pos_td.pivot_table(index=['game_id','defteam'],columns='position',values=['rtd','ptd'],fill_value=0);pv.columns=[f'{x}_{y}' for x,y in pv.columns];pv=pv.reset_index()
    pv=pv.merge(G[['game_id','defteam','date']].drop_duplicates(),on=['game_id','defteam']).sort_values('date')
    for c in ['rtd_RB','ptd_WR','ptd_TE','ptd_RB','rtd_QB']:
        if c not in pv: pv[c]=0
        lg=pv[c].mean();s_=pv.groupby('defteam')[c].transform(lambda x:x.shift(1).rolling(16,min_periods=1).sum());n_=pv.groupby('defteam')[c].transform(lambda x:x.shift(1).rolling(16,min_periods=1).count())
        pv['DA_'+c]=((s_+8*lg)/(n_+8))/lg
    G=G.merge(pv[['game_id','defteam']+[c for c in pv if c.startswith('DA_')]],on=['game_id','defteam'],how='left')
    U=U.merge(G[['game_id','posteam']+[c for c in G if c.startswith(('L_','D_','DA_'))]],on=['game_id','posteam'],how='left')
    U['home']=(U.posteam==U.home_team).astype(int)
    sys.path.insert(0,F);import elo_pick
    T=elo_pick.elo_table(F+'sched.csv')[['game_id','pm']];U=U.merge(T,on='game_id',how='left');U['tpm']=np.where(U.home==1,U.pm,-U.pm)
    U['impl']=(U.L_pf+U.D_pf)/2+U.tpm.fillna(0)/2
    U['dvp']=np.select([U.position=='RB',U.position=='WR',U.position=='TE',U.position=='QB'],[U.DA_rtd_RB*U.l8_sh_c10.fillna(0)+U.DA_ptd_RB*U.l8_sh_t10.fillna(0),U.DA_ptd_WR,U.DA_ptd_TE,U.DA_rtd_QB],1)
    return U,set(S.game_id)
POS=['is_RB','is_WR','is_TE','is_QB'];BASE=POS+['l8_td','l8_car','l8_tgt','td_hist']
RZ=['l4_sh_c20','l8_sh_c20','l4_sh_c10','l8_sh_c10','l4_sh_c5','l8_sh_c5','l4_sh_t20','l8_sh_t20','l8_sh_t10','l8_sh_tez','l4_c5','l8_c5','l8_t10','l4_sh_car','l4_sh_tgt','l8_sh_car','l8_sh_tgt']
STY=['adot','ypc','out_rate','mid_rate','deep_rate','ez_rate','gl_frac','yac_rec','l8_des']
CTX=['L_rz_trips','L_rz_tds','L_i10_pass','impl','tpm','home','D_rz_trips','D_rz_tds','DA_rtd_RB','DA_ptd_WR','DA_ptd_TE','DA_ptd_RB','dvp']
COLS=BASE+RZ+STY+CTX
def score(season,week):
    U,up=build(season,week)
    U=U[(U.l8_car.fillna(0)+U.l8_tgt.fillna(0)>=3)&(U.ng>=2)].copy()
    for p in ['RB','WR','TE','QB']: U['is_'+p]=(U.position==p).astype(int)
    tr=U[U.season<season];te=U[U.game_id.isin(up)].copy()
    med=tr[COLS].median();m=make_pipeline(StandardScaler(),LogisticRegression(C=.5,max_iter=3000)).fit(tr[COLS].fillna(med),tr.y)
    te['p']=m.predict_proba(te[COLS].fillna(med))[:,1]
    return te[['game_id','posteam','defteam','pid','display_name','position','p']].rename(columns={'display_name':'name'}).sort_values(['game_id','p'],ascending=[True,False])
if __name__=='__main__':
    s,w=int(sys.argv[1]),int(sys.argv[2]);out=sys.argv[3] if len(sys.argv)>3 else F+'td_model_probs.csv'
    O=score(s,w);O.round(4).to_csv(out,index=False);print(f'{len(O)} player rows, {O.game_id.nunique()} games ->',out);print(O[O.p>=.5].round(3).to_string(index=False))
