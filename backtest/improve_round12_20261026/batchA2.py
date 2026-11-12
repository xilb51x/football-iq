# Batch A2: robustness of A's pass-candidates — re-seeded floor simulation/subsample (5 seeds), coverage 25/35/40%, and null false-pass rate of random 30% selections.
import numpy as np,pandas as pd,json
src=open('batchA.py').read();pre=src[:src.index('jobs=')]
PASS=[('receptions','U+X'),('receptions','R+X'),('receptions','U+S+I+O+G+E+R+X'),('rush yds','S+I+O+G+E+C+R+X')]
out=[]
from sklearn.ensemble import HistGradientBoostingClassifier
for seed in range(1,6):
    ns={};exec(pre.replace('default_rng(0)',f'default_rng({seed})').replace('random_state=1',f'random_state={seed+10}').replace("for cat,s in CAT.items():","for cat,s in [(c,CAT[c]) for c in ('receptions','rush yds')]:"),ns)
    for cat,cb in PASS:
        Lc,seas,yh,ch,gh,cl,gl=ns['prep'][cat]
        d=dict(ch);[d.update(gh[k]) for k in cb.split('+')];Xh=np.column_stack(list(d.values()))
        d=dict(cl);[d.update(gl[k]) for k in cb.split('+')];Xl=np.column_stack(list(d.values()))
        m=HistGradientBoostingClassifier(max_iter=150,learning_rate=.08,max_leaf_nodes=31,random_state=seed).fit(Xh[seas<=2022],yh[seas<=2022]);pl=m.predict_proba(Xl)[:,1]
        for q in ([.30] if seed>1 else [.20,.25,.30,.35,.40]):
            hi=pl>=np.quantile(pl,1-q);per={S_:(Lc.floor_hit.values[(Lc.S.values==S_)&hi].mean(),int(((Lc.S.values==S_)&hi).sum())) for S_ in ns['SETS'] if (Lc.S.values==S_).any()}
            ok=all(v[0]>=.90 for v in per.values() if v[1]>0)
            out.append(dict(cat=cat,combo=cb,seed=seed,q=q,cover=hi.mean(),hit=Lc.floor_hit.values[hi].mean(),minset=min(v[0] for v in per.values() if v[1]),passall=ok,per=json.dumps({k:[round(v[0],3),v[1]] for k,v in per.items() if v[1]})))
    print('seed',seed,flush=True)
# null: random 30% selection
L=ns['L'];rng=np.random.default_rng(7)
for cat in ['receptions','rec yds','rush yds','rush+rec yds']:
    Lc=L[L.cat==cat];k=0;n=4000
    for _ in range(n):
        hi=rng.random(len(Lc))<.30;ok=all(Lc.floor_hit.values[(Lc.S.values==S_)&hi].mean()>=.90 for S_ in Lc.S.unique() if ((Lc.S.values==S_)&hi).sum()>0);k+=ok
    out.append(dict(cat=cat,combo='NULL random 30%',seed=-1,q=.3,cover=.3,hit=Lc.floor_hit.mean(),minset=np.nan,passall=k/n,per=''))
R=pd.DataFrame(out);R.to_csv('batchA2.csv',index=False);print(R.to_string())
