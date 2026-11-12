# Round 7: winner-accuracy hypotheses on nflverse history (walk-forward; eval 2015-2026 wk7). No market columns.
import pandas as pd,numpy as np,sys
sys.path.insert(0,'../improve_round5_20261025');import hist
G=pd.read_csv('games.csv');G=G[G.home_score.notna()&(G.season>=2002)].copy();G['dt']=pd.to_datetime(G.gameday+' '+G.gametime.fillna('13:00'));G=G.sort_values(['dt','game_id']).reset_index(drop=True);G['neu']=G.location.eq('Neutral');G['margin']=G.home_score-G.away_score;G['tot']=G.home_score+G.away_score;hist.S=G
X=pd.read_pickle('X7.pkl');S=pd.read_csv('games.csv')
X=X.merge(S[['game_id','home_qb_id','away_qb_id']],on='game_id',how='left',suffixes=('','_g'))
hq='home_qb_id_g' if 'home_qb_id_g' in X else 'home_qb_id';aq='away_qb_id_g' if 'away_qb_id_g' in X else 'away_qb_id'
# QB change flag: today's starter != team's starter in its previous game (same season) ; and "starter returns" handled implicitly
last={};fh=[];fa=[];sh=[];sa=[]
cnt={}
for i,g in X.iterrows():
    for t,q,f,s_ in ((g.home_team,g[hq],fh,sh),(g.away_team,g[aq],fa,sa)):
        k=(t,g.season);pv=last.get(k);f.append(0 if pv is None else int(pv!=q))
        c=cnt.setdefault(k,{});s_.append(c.get(q,0)/max(1,sum(c.values())))  # share of team's prior starts by today's starter
        last[k]=q;c[q]=c.get(q,0)+1
X['qch_h']=fh;X['qch_a']=fa;X['qsh_h']=sh;X['qsh_a']=sa
X=X[X.margin!=0]
E=X[X.season>=2015]
def acc(m,sub=E): return ((m[sub.index]*sub.margin)>0).mean()
print('base Elo acc',round(acc(X.pm),4),'n',len(E))
res=[]
def wf(cols,name):
    pm=X.pm.copy()
    for s in range(2015,2027):
        tr=X[(X.season<s)&(X.season>=2005)];te=X.season==s
        A=np.column_stack([tr[c] for c in cols]);b=np.linalg.lstsq(A,tr.em,rcond=None)[0]
        pm[te]=X.pm[te]+np.column_stack([X.loc[te,c] for c in cols])@b
    r=(name,round(acc(pm),4),round((pm[E.index]-E.margin).abs().mean(),3),round((X.pm[E.index]-E.margin).abs().mean(),3),b.round(2).tolist());res.append(r);print(r)
X['qd']=X.qch_h-X.qch_a;X['qs']=X.qsh_h-X.qsh_a;X['one']=1.0
X['newqb_h']=((X.qsh_h<0.25)&(X.week>1)).astype(float);X['newqb_a']=((X.qsh_a<0.25)&(X.week>1)).astype(float);X['nq']=X.newqb_h-X.newqb_a
X['rd']=(X.home_rest-X.away_rest).clip(-7,7) if 'home_rest' in X else 0
wf(['qd'],'H-W1 QB changed since last game (diff)')
wf(['nq'],'H-W2 starter has <25% of team prior starts (diff)')
wf(['qd','nq'],'H-W3 both QB flags')
wf(['one'],'H-W4 intercept (HFA bias fix)')
# Elo param grid (tuned on 2005-14 only, then eval) 
best=None
for K in (0.05,0.06,0.08):
  for C in (0.5,0.67,0.8):
    Y=hist.run(K,0.05,C);Y=Y[Y.margin!=0];t=Y[(Y.season>=2005)&(Y.season<=2014)];a=((t.pm*t.margin)>0).mean()
    e=Y[Y.season>=2015];ae=((e.pm*e.margin)>0).mean();print('H-W5 Elo K',K,'carry',C,'tune acc',round(a,4),'eval acc',round(ae,4))
