"""Round 3 cand 4: quarter/half leader calls. Walk-forward projected period margin = harness full-game margin x period share of drives
(thresholds.py dq: share of drives starting in each quarter, 2026 pbp weeks < W; the drive Monte Carlo's mean period margin is ~ this).
Rule 'even' when |period margin| < cut (live cut 0.5; candidate 0.05; 0 = always pick a side). Graded right/wrong (even = Tie pick)."""
import sys,glob,os,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/fb_improve/backtest');import r3lib,bt,ev3
sys.path.insert(0,'/workspace/football/backtest');import full_review_w6 as fr,final_review_w6 as fw
lab=sys.argv[1] if len(sys.argv)>1 else 'LIVE3'
D=r3lib.load(lab);PB=bt.PB
G=D[D.cat=='margin'][['SET','W','ga','gh','pred']]
LS={}
P7=pd.read_csv('/tmp/pbp26.csv.gz',low_memory=False);P7=P7[P7.week==7]
for gid,x in pd.concat([PB[PB.season_type=='REG'],P7[P7.season_type=='REG']]).groupby('game_id'):
    a,h=x.away_team.iat[0],x.home_team.iat[0];w=x.week.iat[0];q=[]
    for k in (1,2,3,4):
        y=x[x.qtr<=k];q.append((y.total_away_score.max(),y.total_home_score.max()))
    ls={a:[q[0][0]]+[q[i][0]-q[i-1][0] for i in (1,2,3)],h:[q[0][1]]+[q[i][1]-q[i-1][1] for i in (1,2,3)]}
    LS[(w,a,h)]=ls
for d in ('/workspace/football/backtest/w7pitno/espn','/workspace/football/backtest/w7r3/espn'):
    fr.W=d
    for f in glob.glob(d+'/*.json'):
        bx=fw.box(os.path.basename(f)[:-5]);LS[(7,bx['a'],bx['h'])]={t:bx['ls'][t][:4] for t in (bx['a'],bx['h'])}
DQ={}
for W in range(2,8):
    P=PB[PB.week<W];DQ[W]=P[P.drive.notna()&P.posteam.notna()&P.qtr.le(4)].groupby(['game_id','posteam','fixed_drive']).qtr.first().value_counts(normalize=True).sort_index().values
PER={'Q1':[0],'Q2':[1],'Q3':[2],'Q4':[3],'H1':[0,1],'H2':[2,3]}
rows=[]
for r in G.itertuples():
    ls=LS.get((r.W,r.ga,r.gh))
    if ls is None: continue
    for pn,ix in PER.items():
        pm=r.pred*sum(DQ[r.W][i] for i in ix)  # home-positive
        x,y=sum(ls[r.ga][i] for i in ix),sum(ls[r.gh][i] for i in ix);act=np.sign(y-x)
        for cut in (0.5,0.25,0.05,0.0):
            pick=0 if abs(pm)<cut or pm==0 else np.sign(pm)
            rows.append(dict(SET=r.SET,game=f"{r.ga}@{r.gh}",per=pn,cut=cut,pm=pm,pick=pick,act=act,hit=float(pick==act)))
R=pd.DataFrame(rows);R.to_pickle(f'/workspace/fb_improve/backtest/r3b/q3_{lab}.pkl')
pd.set_option('display.width',250)
t=R.groupby(['cut','SET']).hit.mean().unstack();t['ALL']=R.groupby('cut').hit.mean();print(t.round(3).to_string())
print('even calls by cut:',R.groupby('cut').pick.apply(lambda s:(s==0).mean()).round(3).to_dict(),' actual tie rate by period:',R[R.cut==0.5].groupby('per').act.apply(lambda s:(s==0).mean()).round(3).to_dict())
print(R[(R.cut==0.5)].groupby('per').hit.mean().round(3).to_dict(),R[(R.cut==0.05)].groupby('per').hit.mean().round(3).to_dict())
print('n games',R.game.nunique()//1,R[R.cut==0.5].groupby('SET').game.nunique().to_dict())
