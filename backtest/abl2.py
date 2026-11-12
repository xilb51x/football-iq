import sys,json,os
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl')
sys.path.insert(0,'/workspace/football/backtest');import bt,ev
OUT='/workspace/football/backtest/abl2';os.makedirs(OUT,exist_ok=True)
BASE=dict(pick='b',ypa_lgf=1.0,shrink=0.3,team_k=2,home=2.0,ypa_w=0.25,adj={'pace','rest'},opp_k=3)
label=sys.argv[1];p=dict(bt.DEF);p.update(BASE);ch=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
if 'adj' in ch: ch['adj']=set(ch['adj'])
p.update(ch)
for nm,wk in (('TUNE',[2,3,4]),('HOLD',[5,6]),('NEW',['6n'])):
    D=ev.evaluate(wk,p);D.to_pickle(f'{OUT}/D_{label}_{nm}.pkl')
print('done',label)
