import sys,json,pandas as pd,numpy as np,pickle,os
sys.path.insert(0,'/workspace/football/backtest');import bt,ev
CATS=['winner','margin','total','team points','team sacks','team total yards','pass att','completions','pass yds','rush att','rush yds','receptions','rec yds']
def go(label,over,save=True):
    p=dict(bt.DEF);p.update(over);r={}
    for nm,wk in (('TUNE',[2,3,4]),('HOLD',[5,6])):
        D=ev.evaluate(wk,p);S=ev.summary(D);r[nm]=S;D.to_pickle(f'/workspace/football/backtest/D_{label}_{nm}.pkl')
    if save:
        h=json.load(open('/workspace/football/backtest/hist.json')) if os.path.exists('/workspace/football/backtest/hist.json') else []
        h.append(dict(label=label,over=over,T={c:r['TUNE'].loc[c].to_dict() for c in CATS},H={c:r['HOLD'].loc[c].to_dict() for c in CATS}))
        json.dump(h,open('/workspace/football/backtest/hist.json','w'),default=float,indent=0)
    t=pd.DataFrame({'TUNE hit':r['TUNE'].hit,'TUNE bias':r['TUNE'].bias,'HOLD hit':r['HOLD'].hit,'HOLD bias':r['HOLD'].bias,'HOLD mae':r['HOLD'].mae}).loc[CATS]
    print(label,json.dumps(over));print(t.round(3).to_string());print('MACRO hit TUNE %.3f HOLD %.3f'%(t['TUNE hit'].mean(),t['HOLD hit'].mean()));return r
if __name__=='__main__':
    go(sys.argv[1],json.loads(sys.argv[2]))
