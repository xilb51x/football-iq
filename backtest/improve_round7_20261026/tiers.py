# Round 7 item 2: role/size tiers and per-line probability model for the below-90% floor categories (walk-forward by slate, no look-ahead).
import pandas as pd,numpy as np
d=pd.read_csv('../triplet_backtest_lines_20261026.csv')
ORD=['W2','W3','W4','W5','W6','W7 TNF','W7 PIT@NO','W7 1PM','W7 4PM','W7 SNF'];d['o']=d.wk.map({w:i for i,w in enumerate(ORD)})
OOS=d.o>=3
CATS=['receptions','rec yds','rush yds','rush+rec yds','team sacks','team total yards']
d['m']=d.lam_or_rawmed.astype(float).fillna(d.pred)
def tiers(z,n):  # size tiers by walk-forward quantiles of the model median within category
    return z
out=[]
for cat in CATS:
    z=d[d.cat==cat].copy()
    base_hit=z[OOS].floor_hit.mean();base_ratio=(z[OOS].floor/z[OOS].m.clip(lower=.1)).mean()
    out.append((cat,'live floor',round(base_hit,3),round(base_ratio,3),int(OOS[z.index].sum()),1.0))
    for nt in (2,3):
      for tau in (.90,.92):
        hit=[];rat=[];cov=[]
        for o in range(3,10):
            tr=z[z.o<o];te=z[z.o==o]
            if not len(te) or len(tr)<40: continue
            qs=np.quantile(tr.m,np.linspace(0,1,nt+1)[1:-1]);ttr=np.digitize(tr.m,qs);tte=np.digitize(te.m,qs)
            for t in range(nt):
                a=tr[ttr==t];b=te[tte==t]
                if not len(b): continue
                # largest scale s<=1 on the live floor with prior hit>=tau (s grid)
                s_best=0.0
                for s in np.arange(1.0,-0.001,-0.02):
                    if (a.act>=np.floor(a.floor*s)).mean()>=tau: s_best=s;break
                f=np.floor(b.floor*s_best);hit+=list(b.act>=f);rat+=list(f/b.m.clip(lower=.1))
        out.append((cat,f'tiers{nt} tau{tau}',round(np.mean(hit),3),round(np.mean(rat),3),len(hit),None))
    # probability flag: walk-forward logistic P(hit) on log median (+ pos for receptions)
    ph=[];yh=[];mm=[]
    for o in range(3,10):
        tr=z[z.o<o];te=z[z.o==o]
        if not len(te) or len(tr)<40: continue
        def X(q): return np.column_stack([np.ones(len(q)),np.log1p(q.m.clip(lower=0)),np.log1p(q.floor)])
        A=X(tr);y=tr.floor_hit.values.astype(float);b=np.zeros(3)
        for _ in range(30):
            p=1/(1+np.exp(-A@b));H=A.T@(A*(p*(1-p))[:,None])+np.eye(3)*.5;b+=np.linalg.solve(H,A.T@(y-p)-.5*np.r_[0,b[1:]])
        ph+=list(1/(1+np.exp(-X(te)@b)));yh+=list(te.floor_hit)
    ph=np.array(ph);yh=np.array(yh)
    hi=ph>=.9
    out.append((cat,'P-model: lines with p>=.90',round(yh[hi].mean(),3) if hi.any() else None,None,int(hi.sum()),round(hi.mean(),3)))
    out.append((cat,'P-model: flagged p<.90',round(yh[~hi].mean(),3) if (~hi).any() else None,round(ph[~hi].mean(),3) if (~hi).any() else None,int((~hi).sum()),None))
O=pd.DataFrame(out,columns=['cat','rule','OOS_hit','floor/median (or mean p)','n','coverage'])
print(O.to_string());O.to_csv('tiers_result.csv',index=False)
