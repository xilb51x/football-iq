"""Round 6: recency-weighted conservative k vs live equal-weight k. Data: triplet_backtest_lines_20261026.csv (pred = model median). Walk-forward, no look-ahead."""
import pandas as pd,numpy as np,json
d=pd.read_csv('../triplet_backtest_lines_20261026.csv')
F=json.load(open('/workspace/football/model_flags.json'))['publish_conservative']
TAU=F['tau'];STAT=list(TAU)
YD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
def R(c,v): return 5*np.round(np.asarray(v,float)/5) if c in YD else np.round(np.asarray(v,float))
ORD=['W2','W3','W4','W5','W6','W7 TNF','W7 PIT@NO','W7 1PM','W7 4PM','W7 SNF']
WK={w:(int(w[1]) ) for w in ORD}
d=d[d.cat.isin(STAT)&d.pred.notna()&d.act.notna()].copy();d['step']=d.wk.map(ORD.index);d['wn']=d.wk.map(WK)
GRID=np.round(np.arange(1.0,0.049,-0.01),2)
def pub(c,k,p):
    v=R(c,k*p)
    if F.get('count_floor_1') and c not in YD: v=np.maximum(v,np.where(p>=1,1,v))
    return v
def bestk(g,c,w):
    if len(g)<20: return 1.0
    for k in GRID:
        if np.average(g.act.values>=pub(c,k,g.pred.values),weights=w)>=TAU[c]: return float(k)
    return 0.05
def run(scheme):
    out=[]
    for s in range(1,len(ORD)):
        cur=d[d.step==s];pr=d[d.step<s];W=ORD[s];wn=WK[W]
        for c in STAT:
            g=pr[pr.cat==c];m=cur[cur.cat==c]
            if m.empty: continue
            if scheme=='eq': w=np.ones(len(g))
            elif scheme.startswith('rec'):
                f=float(scheme[3:]);w=np.where(g.wn>=wn-2,f,1.0) if wn>2 else np.ones(len(g))
                w=np.where(g.wn==wn,f,w)  # same-week earlier slates
            elif scheme.startswith('exp'):
                h=float(scheme[3:]);w=0.5**((wn-g.wn)/h)
            k=bestk(g,c,w);p=pub(c,k,m.pred.values)
            out.append(pd.DataFrame({'wk':W,'cat':c,'hit':m.act.values>=p,'ratio':np.where(m.pred>0,p/m.pred.clip(lower=1e-9),1),'k':k}))
    return pd.concat(out)
SETS={'W5':['W5'],'W6':['W6'],'W7early':['W7 TNF','W7 PIT@NO','W7 1PM'],'W7late':['W7 4PM','W7 SNF']}
res={}
for sch in ['eq','rec1.5','rec2','rec3','exp2','exp3']:
    y=run(sch);res[sch]=y
    row={}
    for sn,ws in SETS.items():
        z=y[y.wk.isin(ws)];row[sn+'_hit']=z.hit.mean();row[sn+'_ratio']=z.ratio.mean()
    z=y[y.wk.isin(sum(SETS.values(),[]))];row['ALL_hit']=z.hit.mean();row['ALL_ratio']=z.ratio.mean()
    print(sch,{k:round(v,3) for k,v in row.items()})
# per category OOS (W5+)
oo=sum(SETS.values(),[])
t=pd.DataFrame({s:res[s][res[s].wk.isin(oo)].groupby('cat').hit.mean() for s in res}).round(3)
t['n']=res['eq'][res['eq'].wk.isin(oo)].groupby('cat').size();t['tau']=pd.Series(TAU)
print(t.to_string())
r=pd.DataFrame({s:res[s][res[s].wk.isin(oo)].groupby('cat').ratio.mean() for s in res}).round(3);print(r.to_string())
pd.to_pickle(res,'rec_k.pkl')
