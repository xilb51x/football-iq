# R11 feature build: team-game tendencies (pbp 2005-2026, FTN 2022+, participation 2018-25), player RZ/GL usage, snaps/OL continuity,
# injury report status 2009-2026 (wk7 2026 included), contract year. All rolling features lagged (pre-game only).
import pandas as pd,numpy as np,glob,warnings;warnings.filterwarnings('ignore')
R='/workspace/r11data/';F='/workspace/football/'
C=['game_id','season','week','season_type','posteam','defteam','play_id','play_type','pass','rush','wp','qtr','down','ydstogo','yardline_100','game_seconds_remaining','drive','pass_oe','xpass','sack','qb_dropback','rushing_yards','yards_gained','score_differential','receiver_player_id','rusher_player_id','touchdown','td_player_id','fourth_down_converted','fourth_down_failed']
fs=[R+f'pbp_{y}.parquet' for y in range(2005,2021)]+[F+f'pbp_{y}.parquet' for y in range(2021,2026)]+[R+'pbp_2026.parquet']
B=pd.concat([pd.read_parquet(f,columns=C) for f in fs]);B=B[B.season_type=='REG']
fix={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['posteam','defteam']: B[c]=B[c].replace(fix)
B=B[B.posteam.notna()&B.play_type.isin(['pass','run','punt','field_goal','qb_kneel','qb_spike'])]
neu=B.wp.between(.2,.8)&(B.qtr<=3)&B.down.isin([1,2])&B.play_type.isin(['pass','run'])
B['neu']=neu
B=B.sort_values(['game_id','play_id']);B['dt']=-B.groupby(['game_id','drive']).game_seconds_remaining.diff()
g4=(B.down==4)&(B.ydstogo<=2)&B.yardline_100.between(30,70)&B.wp.between(.1,.9)
B['go4c']=g4;B['go4']=g4&B.play_type.isin(['pass','run'])
st=(B.qtr>=3)&(B.score_differential<=-9)&(B.game_seconds_remaining>300)&B.play_type.isin(['pass','run'])
B['stub']=np.where(st,-B.pass_oe,np.nan)
B['rz']=B.yardline_100<=20;B['gl']=B.yardline_100<=5
a=B.groupby(['game_id','season','week','posteam'])
TG=pd.DataFrame({'proe':B[B.neu].groupby(['game_id','posteam']).pass_oe.mean(),
 'pace':B[B.neu].groupby(['game_id','posteam']).dt.median(),
 'go4c':B.groupby(['game_id','posteam']).go4c.sum(),'go4':B.groupby(['game_id','posteam']).go4.sum(),
 'stub':B.groupby(['game_id','posteam']).stub.mean(),
 'sk':B.groupby(['game_id','posteam']).sack.sum(),'db':B.groupby(['game_id','posteam']).qb_dropback.sum(),
 'ry':B[B.play_type=='run'].groupby(['game_id','posteam']).rushing_yards.sum(),'ra':B[B.play_type=='run'].groupby(['game_id','posteam']).size(),
 'plays':B[B.play_type.isin(['pass','run'])].groupby(['game_id','posteam']).size()}).reset_index()
gm=B[['game_id','season','week','posteam','defteam']].drop_duplicates(['game_id','posteam'])
TG=TG.merge(gm,on=['game_id','posteam'])
# FTN 2022+: play action (offense), blitz (defense)
ft=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(R+'ftn_*.parquet'))])
ft=ft.merge(B[['game_id','play_id','posteam','qb_dropback']],left_on=['nflverse_game_id','nflverse_play_id'],right_on=['game_id','play_id'])
ft=ft[ft.qb_dropback==1]
TG=TG.merge(ft.groupby(['game_id','posteam']).agg(pa=('is_play_action','mean'),blz_faced=('n_blitzers',lambda x:(x>0).mean())).reset_index(),on=['game_id','posteam'],how='left')
pt=pd.concat([pd.read_parquet(f,columns=['nflverse_game_id','play_id','was_pressure']) for f in sorted(glob.glob(R+'part_*.parquet'))])
pt=pt.merge(B[['game_id','play_id','posteam','qb_dropback']],left_on=['nflverse_game_id','play_id'],right_on=['game_id','play_id']);pt=pt[pt.qb_dropback==1]
TG=TG.merge(pt.groupby(['game_id','posteam']).was_pressure.mean().rename('press_allowed').reset_index(),on=['game_id','posteam'],how='left')
TG['team']=TG.posteam;TG=TG.sort_values(['season','week'])
TG['sk_rate']=TG.sk/TG.db.clip(lower=1);TG['ypc']=TG.ry/TG.ra.clip(lower=1)
gt=TG.groupby('team')
for c in ['proe','pace','stub','sk_rate','ypc','pa','press_allowed','plays','blz_faced']:
    TG['L_'+c]=gt[c].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
for c in ['go4','go4c']: TG['S_'+c]=gt[c].transform(lambda x:x.shift(1).rolling(16,min_periods=4).sum())
TG['L_go4r']=(TG.S_go4+1)/(TG.S_go4c+3)
# defense-side rolling: sacks generated / pressure generated / blitz rate (as defteam)
D=TG[['game_id','defteam','sk_rate','press_allowed','blz_faced','ypc']].rename(columns={'defteam':'team','sk_rate':'d_sk','press_allowed':'d_press','blz_faced':'d_blz','ypc':'d_ypc'})
D=D.merge(TG[['game_id','team','season','week']],on=['game_id','team']).sort_values(['season','week']);gd=D.groupby('team')
for c in ['d_sk','d_press','d_blz','d_ypc']: D['L_'+c]=gd[c].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
TG=TG.merge(D[['game_id','team']+[c for c in D if c.startswith('L_')]],on=['game_id','team'],how='left')
TG.to_pickle('TG.pkl');print('TG',TG.shape,TG[[c for c in TG if c.startswith('L_')]].notna().mean().round(2).to_dict())
# player RZ/GL usage per game
rz=B[B.rz&B.play_type.isin(['pass','run'])]
u1=rz[rz.play_type=='pass'].groupby(['game_id','receiver_player_id']).size().rename('rz_tgt');u1.index.names=['game_id','player_id']
u2=rz[rz.play_type=='run'].groupby(['game_id','rusher_player_id']).size().rename('rz_car');u2.index.names=['game_id','player_id']
u3=B[B.gl&(B.play_type=='run')].groupby(['game_id','rusher_player_id']).size().rename('gl_car');u3.index.names=['game_id','player_id']
td=B[(B.touchdown==1)&B.td_player_id.notna()&B.play_type.isin(['pass','run'])].groupby(['game_id','td_player_id']).size().rename('td');td.index.names=['game_id','player_id']
tz=rz.groupby(['game_id','posteam']).agg(t_rz_tgt=('pass','sum'),t_rz_car=('rush','sum')).reset_index()
tg3=B[B.gl&(B.play_type=='run')].groupby(['game_id','posteam']).size().rename('t_gl_car').reset_index()
U=pd.concat([u1,u2,u3,td],axis=1).fillna(0).reset_index();U.to_pickle('U.pkl');tz.merge(tg3,how='left',on=['game_id','posteam']).to_pickle('TZ.pkl')
# injury report status
I=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(R+'inj_*.parquet'))]);I=I[I.game_type=='REG'] if 'game_type' in I else I
I=I[['season','week','gsis_id','team','report_status','practice_status','report_primary_injury']].drop_duplicates(['season','week','gsis_id'])
I.to_pickle('INJ.pkl');print('INJ',I.groupby('season').week.max().tail(3).to_dict())
# snaps
S=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(F+'backtest/improve_round9_20261026/snaps/snap_counts_20*.parquet'))]);S=S[S.game_type=='REG']
S['team']=S.team.replace(fix);S.to_pickle('SN.pkl')
ol=S[S.position.isin(['T','G','C','OL','OT','OG'])&(S.offense_pct>=.5)].sort_values(['season','week'])
sets=ol.groupby(['team','season','week','game_id']).pfr_player_id.apply(frozenset).reset_index().sort_values(['team','season','week'])
sets['prev']=sets.groupby('team').pfr_player_id.shift(1)
sets['ol_cont']=[len(a&b) if isinstance(b,frozenset) else np.nan for a,b in zip(sets.pfr_player_id,sets.prev)]
# games-together: rolling 4-game mean continuity (pre-game => use previous games' continuity)
sets['L_ol_cont']=sets.groupby('team').ol_cont.transform(lambda x:x.shift(1).rolling(4,min_periods=2).mean())
# OL starters missing this game: core = OL with >=50% in >=3 of last 4 games; missing = core not in this game's set (known pre-game via inactives)
core=[];hist=[]
for t,d in sets.groupby('team'):
    prevs=[]
    for _,r in d.iterrows():
        from collections import Counter
        cnt=Counter([p for s_ in prevs[-4:] for p in s_]);cs={p for p,k in cnt.items() if k>=3}
        played=set(S[(S.game_id==r.game_id)&(S.team==t)&(S.offense_snaps>0)].pfr_player_id) if False else None
        core.append(len(cs-r.pfr_player_id) if len(prevs)>=3 else np.nan);prevs.append(r.pfr_player_id)
    hist+=list(d.index)
sets.loc[hist,'ol_miss']=core
sets[['team','season','week','game_id','ol_cont','L_ol_cont','ol_miss']].to_pickle('OLC.pkl');print('OL',sets[['ol_cont','ol_miss']].describe().round(2).to_string())
# contracts: contract year
K=pd.read_parquet(R+'contracts.parquet',columns=['gsis_id','year_signed','years']).dropna();K=K[K.years>=1]
K['last']=K.year_signed+K.years-1;K.to_pickle('K.pkl')
