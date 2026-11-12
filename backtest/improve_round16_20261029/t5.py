"""R16 test 5: Elo p>=.75 'strong favorite' label retest, fresh elo_pick.elo_table on sched.csv (no market columns read), all REG games.
Prob = logistic(pm/s) with s fit walk-forward (seasons < S, 2005+). Label passes if tier hit >= .75 pooled 2015-25, >= .70 in every season,
and >= .75 on 2026 (all graded games W1-7 incl. MNF, and the 89 published-set games W2-W7)."""
import sys,numpy as np,pandas as pd
sys.path.insert(0,'/workspace/football');import os;os.chdir('/workspace/football')
from elo_pick import elo_table
from sklearn.linear_model import LogisticRegression
S=elo_table();S=S[S.season>=2005]
S=S[S.home_score.notna()].copy();S['mg']=S.home_score-S.away_score;S=S[S.mg!=0];S['y']=(S.mg>0).astype(int)
S=S[S.game_id.str.contains('_')];gt=pd.read_csv('sched.csv',usecols=['game_id','game_type']);S=S.merge(gt,on='game_id');S=S[S.game_type=='REG']
S['p']=np.nan;S['s']=np.nan
for yr in range(2015,2027):
    tr=S[(S.season<yr)];m=LogisticRegression(C=1e6,fit_intercept=False).fit(tr[['pm']],tr.y);b=m.coef_[0][0]
    i=S.season==yr;S.loc[i,'p']=1/(1+np.exp(-b*S.loc[i,'pm']));S.loc[i,'s']=1/b
S=S[S.season>=2015];S['fp']=np.maximum(S.p,1-S.p);S['ok']=((S.p>=.5)==(S.y==1))
rows=[]
for th in (.70,.75,.80):
    for yr,g in S.groupby('season'):
        t=g[g.fp>=th];rows.append(dict(th=th,set=str(yr),n=len(g),cover=len(t)/len(g),hit=t.ok.mean(),k=f'{int(t.ok.sum())}/{len(t)}',mean_p=t.fp.mean()))
    H=S[S.season<=2025];t=H[H.fp>=th];rows.append(dict(th=th,set='2015-25',n=len(H),cover=len(t)/len(H),hit=t.ok.mean(),k=f'{int(t.ok.sum())}/{len(t)}',mean_p=t.fp.mean()))
R=pd.DataFrame(rows)
# 2026 published set (89 games W2-W7, from R10 file) + MNF W7
P=pd.read_csv('backtest/improve_round10_20261026/win10_2026_tier.csv');P['w']=P.wk.str.extract(r'W(\d)').astype(int)
P[['a','h']]=P.game.str.split('@',expand=True);P=P.replace({'a':{'LAR':'LA'},'h':{'LAR':'LA'}})
Z=S[S.season==2026].merge(P[['w','a','h','b15','pf','set']],left_on=['week','away_team','home_team'],right_on=['w','a','h'],how='left')
print('2026 graded REG games:',len(Z),' matched to published set:',Z.b15.notna().sum())
for th in (.70,.75,.80):
    t=Z[Z.fp>=th];tp=t[t.b15.notna()];ag=tp[np.sign(tp.b15)==np.sign(tp.pm)]
    rows.append(dict(th=th,set='2026 all W1-7',n=len(Z),cover=len(t)/len(Z),hit=t.ok.mean(),k=f'{int(t.ok.sum())}/{len(t)}',mean_p=t.fp.mean()))
    rows.append(dict(th=th,set='2026 pub-89',n=int(Z.b15.notna().sum()),cover=len(tp)/Z.b15.notna().sum(),hit=tp.ok.mean(),k=f'{int(tp.ok.sum())}/{len(tp)}',mean_p=tp.fp.mean()))
    rows.append(dict(th=th,set='2026 pub-89 & model agrees',n=int(Z.b15.notna().sum()),cover=len(ag)/Z.b15.notna().sum(),hit=ag.ok.mean(),k=f'{int(ag.ok.sum())}/{len(ag)}',mean_p=ag.fp.mean()))
R=pd.DataFrame(rows);print(R.round(3).to_string(index=False))
for th in (.70,.75,.80):
    r=R[R.th==th];h=r[r.set=='2015-25'].hit.iloc[0];mn=r[r.set.str.match(r'^20\d\d$')&(r.set!='2026')].hit.min()
    a26=r[r.set=='2026 all W1-7'].hit.iloc[0];p26=r[r.set=='2026 pub-89'].hit.iloc[0]
    print(f'R16-07 Elo p>={th}: hist {h:.3f} min-season {mn:.3f} 2026all {a26:.3f} pub89 {p26:.3f} -> PASS={bool(h>=.75 and mn>=.70 and a26>=.75 and p26>=.75)}')
print('scale s (2026):',round(S[S.season==2026].s.iloc[0],2))
R.to_pickle('backtest/improve_round16_20261029/t5.pkl')
Z[Z.fp>=.75][['week','away_team','home_team','pm','fp','mg','ok','b15']].to_csv('backtest/improve_round16_20261029/t5_2026_tier75.csv',index=False)
