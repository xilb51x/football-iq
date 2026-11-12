import pandas as pd,numpy as np
G=pd.read_pickle('GT.pkl');F=pd.read_pickle('FT.pkl')
T=pd.concat([G.assign(t=G.home_team,w=(G.mar>0)+.5*(G.mar==0)),G.assign(t=G.away_team,w=(G.mar<0)+.5*(G.mar==0))]).groupby(['season','t']).w.mean()
sched={}
for i,r in G.iterrows():
    sched.setdefault((r.season,r.home_team),[]).append((r.week,r.away_team));sched.setdefault((r.season,r.away_team),[]).append((r.week,r.home_team))
def la(s,t,w):
    L=sorted(x for x in sched[(s,t)] if x[0]>w)
    if not L: return 0.0
    return float(T.get((s-1,L[0][1]),.5)>=.65)
F['lookahead']=[la(r.season,r.home_team,r.week)-la(r.season,r.away_team,r.week) for r in G.itertuples()]
H=G[(G.season>=2005)&G.mar.notna()];x=F.loc[H.index,'lookahead'].values;y=H.res.values
Xm=np.column_stack([np.ones(len(x)),x]);b=np.linalg.lstsq(Xm,y,rcond=None)[0];e=y-Xm@b
XtXi=np.linalg.inv(Xm.T@Xm);sc=pd.DataFrame(Xm*e[:,None]).groupby(H.season.values).sum().values;se=np.sqrt((XtXi@(sc.T@sc)@XtXi)[1,1])
acc=base=0
for s in range(2015,2026):
    tr=H[H.season<s];te=H[H.season==s];bb=np.polyfit(F.loc[tr.index,'lookahead'],tr.res,1)[0];pr=te.pm+bb*F.loc[te.index,'lookahead'];m=te.mar!=0
    acc+=((np.sign(pr)==np.sign(te.mar))[m]).sum();base+=((np.sign(te.pm)==np.sign(te.mar))[m]).sum()
print('lookahead(leak-free) n_active',int((x!=0).sum()),'coef',round(b[1],2),'CI',round(b[1]-1.96*se,2),round(b[1]+1.96*se,2),'wf',acc,'elo',base)
F.to_pickle('FT.pkl')
