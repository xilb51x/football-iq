import os,sys,pandas as pd,numpy as np
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl');sys.path.insert(0,'/workspace/football/backtest');import sc2,ev2
R='/workspace/football/backtest/r2/';O=pd.read_pickle('/workspace/football/backtest/newmodel/D_old.pkl')
M={'OLD':O,'NEW1':pd.read_pickle(R+'D_base.pkl'),'NEW2':pd.read_pickle(R+'D_R2.pkl'),'F0':pd.read_pickle(R+'D_F0.pkl'),'V1':pd.read_pickle(R+'D_V1.pkl'),'ORACLE':pd.read_pickle(R+'D_oracle.pkl')}
for k in ('NEW1','NEW2','F0','V1','ORACLE'): M[k].loc[M[k].blank=='minor','blank']=''
def wk(D,w): return D if w=='All' else D[D.W==w]
print('WEEK TABLE');rows=[]
for w in [2,3,4,5,6,'All']:
    r={'W':w}
    for k,D in M.items():
        s=sc2.summary(wk(D,w));r.update({f'{k}_win':f"{s['win']}/{s['ng']}",f'{k}_hit':round(s['hit']*100,1),f'{k}_err':round(s['nmae'],3),f'{k}_side':round(s['side']*100,1),f'{k}_hcO':round(s['hc_over']*100,1),f'{k}_hcOn':s['hc_over_n'],f'{k}_hc':round(s['hc']*100,1),f'{k}_n':s['lines']})
    rows.append(r)
T=pd.DataFrame(rows).set_index('W');T.to_csv(R+'week_table_v.csv');print(T.T.to_string())
print('PER STAT');rows=[]
for c in sc2.CATS:
    r={'cat':c}
    for k,D in M.items():
        x=sc2.pub(D);x=x[x.cat==c];S=sc2.side_rows(D);S=S[S.cat==c]
        r[f'{k}_hit']=round(x.hit.mean()*100,1);r[f'{k}_side']=round(S[S.kind=='nearest'].ok.mean()*100,1);r[f'{k}_hcO']=round(S[S.kind=='hc_over'].ok.mean()*100,1);r[f'{k}_hcOn']=int((S.kind=='hc_over').sum());r[f'{k}_n']=len(x)
    rows.append(r)
P=pd.DataFrame(rows).set_index('cat');P.to_csv(R+'stat_table_v.csv');print(P.to_string())
# winners as a side measure
