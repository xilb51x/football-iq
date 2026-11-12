# Walk-forward backtest, OLD (base) vs NEW (K1) model, every game weeks 2-6, with game ids (Oct 20 2026)
import os,sys,json,inspect
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl')
sys.path.insert(0,'/workspace/football/backtest');import bt,ev,pandas as pd
OUT='/workspace/football/backtest/newmodel'
BASE=dict(pick='b',ypa_lgf=1.0,shrink=0.3,team_k=2,home=2.0,ypa_w=0.25,adj={'pace','rest'},opp_k=3)
K1={"home":1.5,"trail_x":0.003,"recy":True}
# patch evaluate so every row carries its game (a,h) and team; logic otherwise identical
src=inspect.getsource(ev.evaluate)
src=src.replace("rows.append(dict(W=W,","rows.append(dict(ga=a,gh=h,W=W,")
src=src.replace("                rows.append(dict(ga=a,gh=h,W=W,cat='team points'","                rows.append(dict(ga=a,gh=h,tm=t,W=W,cat='team points'")
for c in ("cat=st,pred=V['out']","cat='rush yds',pred=V['qrush']","cat='DNP'","cat=st,pred=r[st][1]","cat='team sacks'","cat='team total yards'"):
    src=src.replace(f"rows.append(dict(ga=a,gh=h,W=W,{c}",f"rows.append(dict(ga=a,gh=h,tm=t,W=W,{c}")
ns=dict(ev.__dict__);exec(src,ns);evaluate=ns['evaluate']
which=sys.argv[1]
p=dict(bt.DEF);p.update(BASE)
if which=='new': p.update(K1)
D=pd.concat([evaluate([w],p) for w in (2,3,4,5,6,'6n')],ignore_index=True)
D.to_pickle(f'{OUT}/D_{which}.pkl');print('done',which,len(D))
