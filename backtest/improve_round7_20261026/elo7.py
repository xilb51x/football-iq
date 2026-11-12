import sys;sys.path.insert(0,'../improve_round5_20261025')
import pandas as pd,numpy as np
import hist
S=pd.read_csv('games.csv');S=S[S.home_score.notna()&(S.season>=2002)].copy()
S['dt']=pd.to_datetime(S.gameday+' '+S.gametime.fillna('13:00'));S=S.sort_values(['dt','game_id']).reset_index(drop=True)
S['neu']=S.location.eq('Neutral');S['margin']=S.home_score-S.away_score;S['tot']=S.home_score+S.away_score
hist.S=S
X=hist.run(0.06,0.05);X.to_pickle('X7.pkl')
P=pd.read_csv('../triplet_backtest_picks_20261026.csv');m=P[P.cat=='margin'].copy();m['pred']=m.pred.astype(float);m['act']=m.act.astype(float)
m[['a','h']]=m.game.str.split('@',expand=True)
x=X[X.season==2026][['away_team','home_team','week','pm','margin','neu']]
fix={'LAR':'LA'}
m['a']=m.a.replace(fix);m['h']=m.h.replace(fix)
J=m.merge(x,left_on=['a','h'],right_on=['away_team','home_team'],how='left')
print('unmatched',J.pm.isna().sum(), J[J.pm.isna()].game.tolist())
J=J[J.pm.notna()&(J.act!=0)]
J['mod_ok']=J.pred*J.act>0;J['elo_ok']=J.pm*J.act>0
print('n',len(J),'model',J.mod_ok.mean().round(3),'elo',J.elo_ok.mean().round(3),'agree',(np.sign(J.pred)==np.sign(J.pm)).mean().round(3))
ag=np.sign(J.pred)==np.sign(J.pm);print('when agree acc',J[ag].mod_ok.mean().round(3),ag.sum(),' disagree model',J[~ag].mod_ok.mean().round(3),'elo',J[~ag].elo_ok.mean().round(3),(~ag).sum())
for w in (0,.25,.5,.75,1):
    b=w*J.pred+(1-w)*J.pm;print('blend w_model',w,((b*J.act)>0).mean().round(3),'MAE',(b-J.act).abs().mean().round(2))
print('home always',(J.act>0).mean().round(3))
print('MAE model',(J.pred-J.act).abs().mean().round(2),'elo',(J.pm-J.act).abs().mean().round(2))
J.to_pickle('J.pkl')
