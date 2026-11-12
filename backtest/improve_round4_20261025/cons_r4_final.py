"""Round 4 before/after: walk-forward hit (all rows, OOS) for round-3 live config vs round-4 chosen config; count_floor_1 applied."""
import pandas as pd,numpy as np,sys,pickle
sys.path.insert(0,'/workspace/fb_improve/backtest')
import cons3,cons4
from cons3 import R,STAT,YD
x=cons3.rows('LIVE3')
T3={'completions':.9,'pass att':.9,'pass yds':.85,'rush att':.9,'rush yds':.75,'receptions':.85,'rec yds':.8,'rush+rec yds':.75,'team points':.85,'team sacks':.75,'team total yards':.9}
T4=dict(T3,**{'pass att':.92,'pass yds':.92,'rush att':.92,'team points':.90,'team total yards':.92})
T90={c:max(.9,T4[c]) for c in STAT}
def run(T,mr):
    out=[]
    for c in STAT:
        y,K=cons4.fit(x[x.cat==c],'mult',T[c],minrows=mr);y=y[y.cat==c]
        if c not in YD: y['pub1']=np.where((y.pub0>=1)&(y.pub1<1),1,y.pub1)
        out.append(y)
    return pd.concat(out)
OOS=cons4.OOS
res={}
for nm,T,mr in (('r3_live',T3,30),('r4_live',T4,20),('all90',T90,20)):
    y=run(T,mr);res[nm]=y
def tab(y):
    g=y.groupby('cat');h=y[y.SET.isin(OOS)].groupby('cat')
    return pd.DataFrame({'hit_all':g.apply(lambda d:(d.act>=d.pub1).mean()),'hit_oos':h.apply(lambda d:(d.act>=d.pub1).mean()),
        'hit_w7e':y[y.SET=='W7E'].groupby('cat').apply(lambda d:(d.act>=d.pub1).mean()),
        'pub/med_oos':h.apply(lambda d:d.pub1.mean()/d.med.mean()),'zero_oos':h.apply(lambda d:(d.pub1<=0).mean())})
pd.set_option('display.width',200)
base=x.groupby('cat').apply(lambda d:(d.act>=d.pub0).mean());baseo=x[x.SET.isin(OOS)].groupby('cat').apply(lambda d:(d.act>=d.pub0).mean())
print('median publishing (no conservative): all / OOS');print(pd.DataFrame({'all':base,'oos':baseo}).round(3).to_string())
for nm,y in res.items():
    print('===',nm);t=tab(y);print(t.round(3).to_string())
    a=y;o=y[y.SET.isin(OOS)];print('pooled all',round((a.act>=a.pub1).mean(),3),'OOS',round((o.act>=o.pub1).mean(),3))
pickle.dump(res,open('/workspace/fb_improve/backtest/r4/cons_r4_final.pkl','wb'))
