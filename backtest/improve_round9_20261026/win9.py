# Round 9 winners: new pre-game signals on top of walk-forward Elo (residual OLS, walk-forward by season). No market columns used.
import pandas as pd,numpy as np,json
R7='/workspace/football/backtest/improve_round7_20261026/'
X=pd.read_pickle(R7+'X7.pkl').sort_values(['dt','game_id']).reset_index(drop=True)
X=X[X.game_type=='REG'].reset_index(drop=True)
TZ=dict(ATL=-5,BAL=-5,BUF=-5,CAR=-5,CHI=-6,CIN=-5,CLE=-5,DAL=-6,DEN=-7,DET=-5,GB=-6,HOU=-6,IND=-5,JAX=-5,KC=-6,LA=-8,LAC=-8,LV=-8,MIA=-5,MIN=-6,NE=-5,NO=-6,NYG=-5,NYJ=-5,OAK=-8,PHI=-5,PIT=-5,SD=-8,SEA=-8,SF=-8,STL=-6,TB=-5,TEN=-6,WAS=-5,ARI=-7)
# QB starter-share flag (round 7 best) 
last={};cnt={};pf={};pa={};gp={};opp={}
F={k:[] for k in 'nq rd bye short tzd west pd pyth sos'.split()}
for i,g in X.iterrows():
    h,a,s=g.home_team,g.away_team,g.season;vals={}
    def st(t):
        k=(t,s);n=gp.get(k,0);P=pf.get(k,0);A=pa.get(k,0)
        pdv=(P-A)/(n+4)
        py=(P**2.37/(P**2.37+A**2.37) if n else .5);py=.5+(py-.5)*n/(n+4)
        so=np.mean(opp[k]) if opp.get(k) else 0.0
        c=cnt.get(k,{});q=g.home_qb_id if t==h else g.away_qb_id
        sh=c.get(q,0)/max(1,sum(c.values()));nq=float(sh<.25 and n>0)
        return pdv,py,so,nq
    ph,pa_=st(h),st(a)
    F['pd'].append(ph[0]-pa_[0]);F['pyth'].append(ph[1]-pa_[1]);F['sos'].append(ph[2]-pa_[2]);F['nq'].append(ph[3]-pa_[3])
    hr,ar=g.home_rest if pd.notna(g.home_rest) else 7,g.away_rest if pd.notna(g.away_rest) else 7
    F['rd'].append(np.clip(hr-ar,-7,7));F['bye'].append(float(hr>=10)-float(ar>=10));F['short'].append(float(hr<=5)-float(ar<=5))
    if g.neu: F['tzd'].append(0.);F['west'].append(0.)
    else:
        F['tzd'].append(abs(TZ.get(a,-5)-TZ.get(h,-5)))
        hrk=int(str(g.gametime or '13:00')[:2]) if isinstance(g.gametime,str) else 13
        F['west'].append(float(TZ.get(a,-5)==-8 and TZ.get(h,-5)==-5 and hrk<=13))
    # update after game
    for t,o,P,A,ro in ((h,a,g.home_score,g.away_score,g.ra),(a,h,g.away_score,g.home_score,g.rh)):
        k=(t,s);gp[k]=gp.get(k,0)+1;pf[k]=pf.get(k,0)+P;pa[k]=pa.get(k,0)+A;opp.setdefault(k,[]).append(ro)
    for t,q in ((h,g.home_qb_id),(a,g.away_qb_id)):
        c=cnt.setdefault((t,s),{});c[q]=c.get(q,0)+1
for k,v in F.items(): X[k]=v
X['div_pm']=X.pm*X.div_game;X['early_pm']=X.pm*(X.week<=3);X['late_pm']=X.pm*(X.week>=15);X['big_pm']=X.pm*(X.pm.abs()>7);X['one']=1.0
# pbp-era features (2021+): rolling last-10 team-games across seasons, pre-game only
T=pd.read_pickle('TGX.pkl');T=T.merge(pd.read_pickle(R7+'X7.pkl')[['game_id','dt']],on='game_id',how='left').sort_values('dt')
D=T[['game_id','defteam','epa','plays','to','sk','db']].rename(columns={'defteam':'team','epa':'epa_a','plays':'plays_a','to':'to_f','sk':'sk_m','db':'db_a'})
T=T.rename(columns={'posteam':'team'}).merge(D,on=['game_id','team'],how='left').sort_values('dt')
def roll(col,n=10): return T.groupby('team')[col].transform(lambda x:x.rolling(n,min_periods=1).sum())
for c in ['epa','plays','epa_a','plays_a','to','to_f','sk','db','sk_m','db_a']: T['r_'+c]=roll(c)
T['ng']=(T.groupby('team').cumcount()+1).clip(upper=10)
T['nepa']=(T.r_epa/T.r_plays-T.r_epa_a/T.r_plays_a)*T.ng/(T.ng+3)
T['tom']=(T.r_to_f-T.r_to)/(T.ng+3)
T['pace']=T.r_plays/T.ng
T['skr']=(T.r_sk/T.r_db-T.r_sk_m/T.r_db_a)
POST=T[['dt','team','nepa','tom','pace','skr']].dropna(subset=['dt']).sort_values('dt')
# QB EPA per dropback, last 16 games of that passer (any team), shrunk k=150 to 0
Q=T[['game_id','dt','team','qb','qbn','qbe']].dropna(subset=['qb']).sort_values('dt')
Q['cn']=Q.groupby('qb').qbn.transform(lambda x:x.shift(1).rolling(16,min_periods=1).sum());Q['ce']=Q.groupby('qb').qbe.transform(lambda x:x.shift(1).rolling(16,min_periods=1).sum())
Q['qbq']=(Q.ce/(Q.cn+150)).fillna(0)
qmap={(r.game_id,r.team):r.qbq for r in Q.itertuples()}
# pre-game starter EPA quality uses games.csv starter id; map passer ids == gsis ids
QB_hist=Q.sort_values('dt')
def qbq_for(qid,dt):
    h=QB_hist[(QB_hist.qb==qid)&(QB_hist.dt<dt)].tail(16)
    return float(h.qbe.sum()/(h.qbn.sum()+150)) if len(h) else -0.05
for side,tm in (('h','home_team'),('a','away_team')):
    L=X[['game_id','dt',tm]].rename(columns={tm:'team'}).sort_values('dt')
    M=pd.merge_asof(L,POST,on='dt',by='team',allow_exact_matches=False).set_index('game_id')
    for c in ['nepa','tom','pace','skr']: X[c+'_'+side]=X.game_id.map(M[c])
for c in ['nepa','tom','pace','skr']: X[c]=X[c+'_h']-X[c+'_a']
X.loc[X.season<2021,['nepa','tom','pace','skr']]=np.nan
m=X.season>=2021
X.loc[m,'qbq']=[qbq_for(hq,d)-qbq_for(aq,d) for hq,aq,d in zip(X.loc[m,'home_qb_id'],X.loc[m,'away_qb_id'],X.loc[m,'dt'])]
X.to_pickle('X9.pkl');print('built',X.shape)
