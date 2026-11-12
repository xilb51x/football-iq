"""Apply the live round-3 conservative k (fit through wk6, live 2:58 PM ET) to the 11:39 AM pre-conservative 1PM numbers -> true out-of-sample test."""
import pandas as pd,json,numpy as np
CP=json.load(open('/workspace/football/model_flags.json'))['publish_conservative']
d=pd.read_csv('/workspace/football/backtest/w7_1pm/lines.csv');d=d[d.kind=='pub']
YD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
out=[]
for c,k in CP['k'].items():
    x=d[d.cat==c].copy()
    if not len(x): continue
    p=x.pred.astype(float);a=x.act.astype(float)
    q=(np.round(k*p/5)*5) if c in YD else np.round(k*p)
    if c not in YD and CP.get('count_floor_1'): q=np.where((p>=1)&(q<1),1,q)
    out.append((c,len(x),(a>=p).mean(),(a>=q).mean(),p.median(),np.median(q),(q==0).mean()))
o=pd.DataFrame(out,columns=['cat','n','hit_median','hit_cons','med_pub_median','med_pub_cons','zero_share'])
print(o.to_string(index=False));o.to_csv('/workspace/football/backtest/w7_1pm/live_k_oos.csv',index=False)
