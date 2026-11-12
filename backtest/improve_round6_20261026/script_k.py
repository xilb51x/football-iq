"""Round 6 cand B: game-script-conditional conservative k (projected team margin from the same build's team points medians). Walk-forward, fallback to category k when a group has <20 prior rows."""
import pandas as pd,numpy as np
from rec_k import d,STAT,TAU,ORD,pub,bestk,SETS,GRID
tp=d[d.cat=='team points'][['wk','game','tm','pred']]
opp=tp.merge(tp,on=['wk','game']);opp=opp[opp.tm_x!=opp.tm_y]
mg=dict(zip(zip(opp.wk,opp.game,opp.tm_x),opp.pred_x-opp.pred_y))
d['mg']=[mg.get(k,np.nan) for k in zip(d.wk,d.game,d.tm)]
print('margin missing',d.mg.isna().mean().round(3))
def grp(m,cut,mode):
    if mode=='2': return np.where(m>=0,'lead','trail')
    return np.where(m>cut,'fav',np.where(m<-cut,'dog','close'))
def run(mode,cut=3,cats=None):
    out=[]
    for s in range(1,len(ORD)):
        cur=d[d.step==s];pr=d[d.step<s];W=ORD[s]
        for c in STAT:
            g=pr[pr.cat==c];m=cur[cur.cat==c]
            if m.empty: continue
            kc=bestk(g,c,np.ones(len(g)));p=pub(c,kc,m.pred.values)
            if mode!='none' and (cats is None or c in cats):
                gg=grp(g.mg.fillna(0).values,cut,mode);gm=grp(m.mg.fillna(0).values,cut,mode)
                p=p.copy()
                for gv in np.unique(gm):
                    sub=g[gg==gv];kg=bestk(sub,c,np.ones(len(sub))) if len(sub)>=20 else kc
                    p[gm==gv]=pub(c,kg,m.pred.values[gm==gv])
            out.append(pd.DataFrame({'wk':W,'cat':c,'hit':m.act.values>=p,'ratio':np.where(m.pred>0,p/m.pred.clip(lower=1e-9),1)}))
    return pd.concat(out)
oo=sum(SETS.values(),[])
for lab,mode,cut,cats in [('base','none',0,None),('lead2','2',0,None),('3way3','3',3,None),('3way5','3',5,None),('3way7','3',7,None),
                          ('rush3','3',3,['rush att','rush yds','rush+rec yds']),('pass3','3',3,['pass att','completions','pass yds']),('vol5','3',5,['rush att','rush yds','pass att','completions','pass yds'])]:
    y=run(mode,cut,cats);row={sn:(round(y[y.wk.isin(ws)].hit.mean(),3),round(y[y.wk.isin(ws)].ratio.mean(),3)) for sn,ws in SETS.items()}
    z=y[y.wk.isin(oo)];print(lab,row,'ALL',round(z.hit.mean(),3),round(z.ratio.mean(),3))
    if lab in('base','3way5','vol5'): print(z.groupby('cat').agg(hit=('hit','mean'),ratio=('ratio','mean')).round(3).T.to_string())
