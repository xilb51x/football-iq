"""R13-01: game total / team points = (1-w)*live + w*Elo total (elo_pick.elo_table pt, pre-game, non-market). Per-set MAE on 2026 live harness (+MNF), history: Elo pt vs naive trailing-form total proxy 2015-2025."""
import sys;sys.path.insert(0,'.');sys.path.insert(0,'/workspace/football')
from data13 import *
import elo_pick
S=elo_pick.elo_table('/workspace/football/sched.csv')
S['game']=S.away_team+'@'+S.home_team
T=D[D.cat=='team points'].copy();T['aw']=T.game.str.split('@').str[0];T['hm']=T.game.str.split('@').str[1]
T['week']=T.wk.str[1:2].astype(int)
H=T[T.tm==T.hm].groupby(['wk','game','week']).agg(hp=('pred','first'),ha=('act','first'))
A=T[T.tm==T.aw].groupby(['wk','game','week']).agg(ap=('pred','first'),aa=('act','first'))
G=H.join(A).reset_index()
s26=S[S.season==2026][['week','game','pt','pm']]
G=G.merge(s26,on=['week','game'],how='left');print('games',len(G),'missing elo',G.pt.isna().sum())
G['ltot']=G.hp+G.ap;G['at']=G.ha+G.aa
SETS={'W2-4':['W2','W3','W4'],**TS}
rows=[]
for w in (0,.15,.25,.35,.5,.75,1):
    b=(1-w)*G.ltot+w*G.pt;e=(b-G['at']).abs()
    # team-level: split blended total by live share
    hpb=G.hp*b/G.ltot;apb=G.ap*b/G.ltot;te=pd.concat([(hpb-G.ha).abs(),(apb-G.aa).abs()])
    per={k:round(float(e[G.wk.isin(v)].mean()),2) for k,v in SETS.items()}
    rows.append(dict(w=w,**per,ALL=round(float(e.mean()),2),team_ALL=round(float(te.mean()),2),bias=round(float((b-G['at']).mean()),2)))
R=pd.DataFrame(rows);print(R.to_string())
print('n per set',{k:int(G.wk.isin(v).sum()) for k,v in SETS.items()})
# history: Elo pt vs trailing form proxy (8-game PF/PA), blend
S2=S[(S.season>=2015)&(S.season<=2025)&S.home_score.notna()&(S.game_type=='REG')].copy() if 'game_type' in S else S[(S.season>=2015)&(S.season<=2025)&S.home_score.notna()].copy()
full=S[S.home_score.notna()].copy()
lg=[]
for r in full.itertuples():
    lg.append((r.season,r.gameday,r.home_team,r.home_score,r.away_score));lg.append((r.season,r.gameday,r.away_team,r.away_score,r.home_score))
L=pd.DataFrame(lg,columns=['season','gameday','team','pf','pa']).sort_values('gameday')
L['pf8']=L.groupby('team').pf.transform(lambda x:x.shift().rolling(8,min_periods=4).mean());L['pa8']=L.groupby('team').pa.transform(lambda x:x.shift().rolling(8,min_periods=4).mean())
k=L.set_index(['gameday','team'])
def g(d,t,c):
    try: v=k.loc[(d,t),c];return float(v.iloc[0]) if hasattr(v,'iloc') else float(v)
    except KeyError: return np.nan
S2['form']=[(g(d,h,'pf8')+g(d,a,'pa8'))/2+(g(d,a,'pf8')+g(d,h,'pa8'))/2 for d,h,a in zip(S2.gameday,S2.home_team,S2.away_team)]
S2['act']=S2.home_score+S2.away_score;S2=S2.dropna(subset=['form','pt'])
hr=[]
for w in (0,.25,.5,.75,1):
    b=(1-w)*S2.form+w*S2.pt;e=(b-S2.act).abs()
    hr.append(dict(w=w,**{str(y):round(float(e[S2.season==y].mean()),2) for y in range(2015,2026)},ALL=round(float(e.mean()),2)))
print(pd.DataFrame(hr).to_string())
R.to_pickle('r13_total.pkl');pd.DataFrame(hr).to_pickle('r13_total_hist.pkl')
