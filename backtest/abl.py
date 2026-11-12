import sys,json,pandas as pd,numpy as np
sys.path.insert(0,'/workspace/football/backtest');import bt,ev
OUT='/workspace/football/backtest/abl'
R16=dict(pick='b',ypa_lgf=1.0,shrink=0.3,team_k=2,home=2.0,ypa_w=0.25)
label=sys.argv[1];adj=json.loads(sys.argv[2])  # null -> legacy R16
p=dict(bt.DEF);p.update(R16);p['adj']=None if adj is None else set(adj)
if len(sys.argv)>3: p.update(json.loads(sys.argv[3]))
res={}
for nm,wk in (('TUNE',[2,3,4]),('HOLD',[5,6])):
    D=ev.evaluate(wk,p);D.to_pickle(f'{OUT}/D_{label}_{nm}.pkl');res[nm]=ev.summary(D).to_dict(orient='index')
json.dump(dict(label=label,adj=adj,res=res),open(f'{OUT}/{label}.json','w'),default=float)
print('done',label)
