"""R13 data: triplet_backtest_lines_20261026.csv (W2-W7 SNF, model medians + actuals) + Week 7 MNF graded rows (w7_mnf/lines.csv pub rows).
Walk-forward order by slate; OOS test sets W5, W6, W7early (TNF+PIT@NO+1PM), W7late (4PM+SNF), W7MNF."""
import pandas as pd,numpy as np,json
B='/workspace/football/backtest/'
d=pd.read_csv(B+'triplet_backtest_lines_20261026.csv')
m=pd.read_csv(B+'w7_mnf/lines.csv');m=m[(m.kind=='pub')&m.cat.isin(['pass att','completions','pass yds','pass TD','INT','rush att','rush yds','receptions','rec yds','rush+rec yds','team points','team FGs','team sacks','team total yards'])].copy()
POS={'Dak Prescott':'QB','Javonte Williams':'RB','Tyler Goodson':'RB','Saquon Barkley':'RB','Jake Ferguson':'TE','Dallas Goedert':'TE'}
def who(r):
    s=r.line_floor
    if r['cat'].startswith('team'): return 'Dallas' if r.team=='DAL' else 'Philadelphia'
    return s.split(' ')[0]+' '+s.split(' ')[1]
m['who']=m.apply(who,axis=1);m['tm']=m.team
m['pos']=[('team' if c.startswith('team') else POS.get(w,'WR')) for w,c in zip(m.who,m.cat)]
M=pd.DataFrame(dict(wk='W7 MNF',SET='MNF',game='DAL@PHI',who=m.who,tm=m.tm,pos=m.pos,group=m.pos,cat=m.cat,floor=m.pred_floor.astype(float),pred=m.pred_pred.astype(float),ceil=m.pred_ceil.astype(float),act=m.act.astype(float),phase='fit',src='published lines (w7_mnf)'))
D=pd.concat([d,M],ignore_index=True)
ORD=['W2','W3','W4','W5','W6','W7 TNF','W7 PIT@NO','W7 1PM','W7 4PM','W7 SNF','W7 MNF']
D['step']=D.wk.map(ORD.index)
TS={'W5':['W5'],'W6':['W6'],'W7early':['W7 TNF','W7 PIT@NO','W7 1PM'],'W7late':['W7 4PM','W7 SNF'],'W7MNF':['W7 MNF']}
FL=json.load(open('/workspace/football/model_flags.json'))['publish_conservative'];TAU=FL['tau']
YD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
def R(c,v): return 5*np.round(np.asarray(v,float)/5) if c in YD else np.round(np.asarray(v,float))
GRID=np.round(np.arange(1.0,0.049,-0.01),2)
def pub(c,k,p):
    v=R(c,k*np.asarray(p,float))
    if c not in YD: v=np.maximum(v,np.where(np.asarray(p)>=1,1,v))
    return v
def bestk(g,c,tau=None,fn=None):
    tau=TAU[c] if tau is None else tau
    if len(g)<20: return 1.0
    for k in GRID:
        p=pub(c,k,g.pred.values) if fn is None else fn(g,k)
        if np.mean(g.act.values>=p)>=tau: return float(k)
    return 0.05
# projected team margin per game per slate from team-points medians (same build), for script rules
tp=D[D.cat=='team points'][['wk','game','tm','who','pred']].copy()
def tm_code(r):
    if isinstance(r.tm,str) and len(r.tm)<=3: return r.tm
    return None
