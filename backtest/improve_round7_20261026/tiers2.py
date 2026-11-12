# tiers with count floor>=1 constraint (receptions, team sacks) and per-set breakdown
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
d=pd.read_csv('../triplet_backtest_lines_20261026.csv')
ORD=['W2','W3','W4','W5','W6','W7 TNF','W7 PIT@NO','W7 1PM','W7 4PM','W7 SNF'];d['o']=d.wk.map({w:i for i,w in enumerate(ORD)})
d['m']=d.lam_or_rawmed.astype(float).fillna(d.pred)
CNT={'receptions','team sacks'}
res=[]
for cat in ['receptions','rec yds','rush yds','rush+rec yds','team sacks','team total yards']:
  z=d[d.cat==cat]
  for nt,tau in [(1,.90),(2,.90),(3,.90),(3,.92)]:
    rows=[]
    for o in range(3,10):
        tr=z[z.o<o];te=z[z.o==o]
        if not len(te) or len(tr)<40: continue
        qs=np.quantile(tr.m,np.linspace(0,1,nt+1)[1:-1]) if nt>1 else [];ttr=np.digitize(tr.m,qs);tte=np.digitize(te.m,qs)
        for t in range(nt):
            a=tr[ttr==t];b=te[tte==t]
            if not len(b): continue
            fl=lambda q,s: np.maximum(np.floor(q.floor*s), np.where(q.floor>=1,1,0)) if cat in CNT else np.floor(q.floor*s)
            s_best=0.0
            for s in np.arange(1.0,-0.001,-0.02):
                if (a.act>=fl(a,s)).mean()>=tau: s_best=s;break
            f=fl(b,s_best);bb=b.assign(f=f,h=(b.act>=f).astype(int),live=b.floor_hit);rows.append(bb)
    R=pd.concat(rows)
    per=R.groupby('wk').agg(live=('live','mean'),new=('h','mean'),n=('h','size')).round(3)
    res.append((cat,nt,tau,round(R.live.mean(),3),round(R.h.mean(),3),round((R.f/R.m.clip(lower=.1)).mean(),3),round((R.floor/R.m.clip(lower=.1)).mean(),3),(R.f==0).mean().round(3),len(R),dict(zip(per.index,per.new))))
for r in res: print(r)
