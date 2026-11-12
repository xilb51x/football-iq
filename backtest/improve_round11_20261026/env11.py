# Level-1 environment (referee crew penalties, crowd/false starts) + first-TD scorer from the TD model.
import pandas as pd,numpy as np,glob,warnings;warnings.filterwarnings('ignore')
R='/workspace/r11data/';F='/workspace/football/'
fs=[R+f'pbp_{y}.parquet' for y in range(2013,2021)]+[F+f'pbp_{y}.parquet' for y in range(2021,2026)]+[R+'pbp_2026.parquet']
C=['game_id','season','week','season_type','home_team','away_team','penalty','penalty_team','penalty_type','play_id','td_player_id','touchdown','total_home_score','total_away_score','posteam','play_type']
B=pd.concat([pd.read_parquet(f,columns=C) for f in fs]);B=B[B.season_type=='REG']
O=pd.read_parquet('/workspace/r10data/officials.parquet');print(O.columns.tolist()[:10])
Gm=pd.read_parquet('/workspace/r10data/games.parquet')[['game_id','old_game_id']];Gm['old_game_id']=Gm.old_game_id.astype(str)
O['game_id']=O.game_id.astype(str)
ref=O[O.position.str.fullmatch('Referee',case=False,na=False)][['game_id','official_name']].rename(columns={'game_id':'old_game_id','official_name':'ref'}).drop_duplicates('old_game_id').merge(Gm,on='old_game_id')[['game_id','ref']]
g=B.groupby('game_id').agg(season=('season','first'),home=('home_team','first'),away=('away_team','first'),pen=('penalty','sum'),
  hpen=('penalty_team',lambda x:0),plays=('play_id','size'),hs=('total_home_score','max'),as_=('total_away_score','max')).reset_index()
pt=B[B.penalty==1];g['hpen']=g.game_id.map(pt[pt.penalty_team==pt.home_team].groupby('game_id').size()).fillna(0)
fsb=pt[pt.penalty_type.isin(['False Start'])];g['vfs']=g.game_id.map(fsb[fsb.penalty_team==fsb.away_team].groupby('game_id').size()).fillna(0)
g=g.merge(ref,on='game_id',how='left');g['tot']=g.hs+g.as_;g['hshare']=g.hpen/g.pen.replace(0,np.nan);g['margin']=g.hs-g.as_
# crew stability: odd vs even seasons correlation of crew mean penalties & home share (crews with >=15 games each half)
def stab(col,key):
    a=g[g.season%2==0].groupby(key)[col].agg(['mean','size']);b=g[g.season%2==1].groupby(key)[col].agg(['mean','size'])
    j=a.join(b,lsuffix='_e',rsuffix='_o');j=j[(j.size_e>=15)&(j.size_o>=15)];return round(j.mean_e.corr(j.mean_o),3),len(j)
print('crew penalties/game split-half r, n crews',stab('pen','ref'));print('crew home-flag share r',stab('hshare','ref'));print('crew total points r',stab('tot','ref'))
print('stadium visitor false starts/game split-half r (crowd-noise proxy)',stab('vfs','home'))
# walk-forward: does crew's prior penalty rate (shrunk) predict game total / margin residual? compare vs team-only prior
g=g.sort_values(['season','game_id'])
for col in ['pen','tot','hshare','vfs']:
    g['cr_'+col]=g.groupby('ref')[col].transform(lambda x:(x.shift(1).expanding().sum()+20*x.mean())/(x.shift(1).expanding().count()+20)) if col!='vfs' else g.groupby('home')[col].transform(lambda x:x.shift(1).rolling(32,min_periods=8).mean())
from numpy.linalg import lstsq
def cl(y,x,c):
    d=pd.DataFrame({'y':y,'x':x,'c':c}).dropna();X=np.column_stack([np.ones(len(d)),(d.x-d.x.mean())/d.x.std()]);b=lstsq(X,d.y,rcond=None)[0];e=d.y-X@b
    XtXi=np.linalg.inv(X.T@X);sc=pd.DataFrame(X*e.values[:,None]).groupby(d.c.values).sum().values;V=XtXi@(sc.T@sc)@XtXi;return round(b[1],3),round(1.96*np.sqrt(V[1,1]),3),len(d)
print('per +1SD crew prior penalty rate -> penalties this game',cl(g.pen,g.cr_pen,g.season))
print('per +1SD crew prior penalty rate -> total points',cl(g.tot,g.cr_pen,g.season))
print('per +1SD crew prior total -> total points',cl(g.tot,g.cr_tot,g.season))
print('per +1SD crew prior home-flag share -> home margin',cl(g.margin,g.cr_hshare,g.season))
print('per +1SD stadium visitor false-start rate (prior 32 g) -> home margin',cl(g.margin,g.cr_vfs,g.season))
print('per +1SD stadium visitor false-start rate -> visitor false starts',cl(g.vfs,g.cr_vfs,g.season))
g.to_pickle('ENV.pkl')
# first TD scorer: pick the highest model-p player in the game (OOT); first TD from pbp
A=pd.read_pickle('td_oot_logit.pkl')
ft=B[(B.touchdown==1)&B.td_player_id.notna()].sort_values(['game_id','play_id']).drop_duplicates('game_id')[['game_id','td_player_id']]
top=A.sort_values('p',ascending=False).drop_duplicates('game_id')[['game_id','pid','p','season']]
m=top.merge(ft,on='game_id');m['hit']=m.pid==m.td_player_id
# model first-TD prob proxy: p_i/sum(p in game)*P(any non-D/ST offensive TD) ~ share
A['share']=A.p/A.groupby('game_id').p.transform('sum');tp=A.sort_values('p',ascending=False).drop_duplicates('game_id')
print('first TD scorer = top model player: hit',round(m.hit.mean(),3),'n',len(m),'| 2026',round(m[m.season==2026].hit.mean(),3),'n',(m.season==2026).sum(),'| mean share of top player',round(tp.share.mean(),3))
