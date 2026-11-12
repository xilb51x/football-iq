#!/usr/bin/env python3
"""Floor hit-rate backtest hook (scripts only, no Grok). Re-runs the live per-category floor hit-rate table
(hit = actual >= published floor) with the Round 13/14 harness logic, walk-forward by slate.

Source of model medians + actuals (football metrics only, NO betting/line data):
  --db PATH [--table backtest_lines]   DuckDB table (CTO store, /workspace/football/db/...) with columns
                                       wk, cat, pred, act, floor  (+ optional SET, game, who, tm, pos)
  --csv                                the harness files directly (backtest/triplet_backtest_lines_20261026.csv
                                       + backtest/w7_mnf/lines.csv pub rows), same as data13.py
  --export-duckdb PATH                 write the harness rows to PATH as table backtest_lines (for loading the CTO DB)
Filters: --cat "receptions" (repeatable; default all), --weeks W5:W7MNF (slate range by ORD, default W5:W7MNF).
Check:   with the default range the result is compared to IMPROVE_ROUND14_20261027.md live rates (exit 1 on mismatch).
Rules (read from model_flags.json, read-only): k-multiplier walk-forward per category at tau; receptions Poisson
(receptions_poisson_tau, production form, never above median, count floor 1); team sacks Poisson (sack_poisson_tau,
R13-02); INT / pass TD / team FGs use the published floor column (Poisson, poisson_tau).
The DB is opened read_only and the no-market guard runs first; any betting column aborts the run."""
import sys,os,json,argparse
import numpy as np,pandas as pd
from scipy.stats import poisson
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from no_market_guard import scan,banned
B='/workspace/football/backtest/'
ORD=['W2','W3','W4','W5','W6','W7 TNF','W7 PIT@NO','W7 1PM','W7 4PM','W7 SNF','W7 MNF']
TS={'W5':['W5'],'W6':['W6'],'W7early':['W7 TNF','W7 PIT@NO','W7 1PM'],'W7late':['W7 4PM','W7 SNF'],'W7MNF':['W7 MNF']}
CATS=['pass att','completions','pass yds','pass TD','INT','rush att','rush yds','receptions','rec yds','rush+rec yds',
      'team points','team FGs','team sacks','team total yards']
# IMPROVE_ROUND14_20261027.md live rates (2026 walk-forward W5-W7 MNF), receptions after R14-01, sacks after R13-02
REF14={'receptions':.881,'rec yds':.809,'rush yds':.774,'rush+rec yds':.750,'team sacks':.826,'team FGs':.870,
       'completions':.917,'pass att':.917,'pass yds':.903,'rush att':.923,'team points':.907,'team total yards':.977,
       'INT':.952,'pass TD':.936}
FL=json.load(open('/workspace/football/model_flags.json'))['publish_conservative'];TAU=FL['tau']
YD={'pass yds','rush yds','rec yds','rush+rec yds','team total yards'}
GRID=np.round(np.arange(1.0,0.049,-0.01),2)
def R(c,v): return 5*np.round(np.asarray(v,float)/5) if c in YD else np.round(np.asarray(v,float))
def pub(c,k,p):
    v=R(c,k*np.asarray(p,float))
    if c not in YD: v=np.maximum(v,np.where(np.asarray(p)>=1,1,v))
    return v
def bestk(g,c,tau):
    if len(g)<20: return 1.0
    for k in GRID:
        if np.mean(g.act.values>=pub(c,k,g.pred.values))>=tau: return float(k)
    return 0.05
def pf_rec(lam,tau):                       # r14b.py production form
    lam=max(lam,0.05);n=0
    while n<lam and poisson.sf(n,lam)>=tau: n+=1
    return max(n,1) if lam>=1 else n
def pf_sack(lam,tau):                      # r13.py R13-02
    lam=max(lam,0.1);n=0
    while poisson.sf(n,lam)>=tau: n+=1
    return max(n,1)
def load_csv():
    d=pd.read_csv(B+'triplet_backtest_lines_20261026.csv')
    m=pd.read_csv(B+'w7_mnf/lines.csv');m=m[(m.kind=='pub')&m.cat.isin(CATS)].copy()
    M=pd.DataFrame(dict(wk='W7 MNF',SET='MNF',game=m.game,who=m.line_floor,tm=m.team,cat=m.cat,floor=m.pred_floor.astype(float),
                        pred=m.pred_pred.astype(float),act=m.act.astype(float),src='w7_mnf/lines.csv'))
    d['src']='triplet_backtest_lines_20261026.csv'
    return pd.concat([d[['wk','SET','game','who','tm','cat','floor','pred','act','src']],M],ignore_index=True)
def load_db(path,table):
    import duckdb
    con=duckdb.connect(path,read_only=True)
    bad,_,_=scan(con)
    if bad: sys.exit('NO-MARKET GUARD FAIL, backtest aborted: '+', '.join(bad[:20]))
    have=[r[0] for r in con.execute("select table_name from information_schema.tables").fetchall()]
    if table not in have: sys.exit(f'table {table} not in {path} (tables: {", ".join(sorted(have)[:30])}). Load it with --export-duckdb or ask the CTO store to expose it.')
    D=con.execute(f'select * from "{table}"').df()
    miss={'wk','cat','pred','act','floor'}-set(D.columns)
    if miss: sys.exit(f'{table} missing columns {miss}')
    return D
def floors(D):
    D=D[D.wk.isin(ORD)].copy().reset_index(drop=True);D['step']=D.wk.map(ORD.index)
    fl=pd.Series(np.nan,index=D.index);rule={}
    rt=FL.get('receptions_poisson_tau');st=FL.get('sack_poisson_tau')
    for c,g in D.groupby('cat'):
        if c=='receptions' and rt: fl[g.index]=[pf_rec(p,rt) for p in g.pred];rule[c]=f'Poisson tau {rt}'
        elif c=='team sacks' and st: fl[g.index]=[pf_sack(p,st) for p in g.pred];rule[c]=f'Poisson tau {st}'
        elif c in TAU:
            rule[c]=f'k walk-forward tau {TAU[c]}'
            for s in range(3,len(ORD)):
                cur=g[g.step==s]
                if len(cur): fl[cur.index]=pub(c,bestk(D[(D.step<s)&(D.cat==c)],c,TAU[c]),cur.pred.values)
        else: fl[g.index]=g.floor.values;rule[c]='published floor column (Poisson)'
    fl[D.step<3]=np.nan
    return D,fl,rule
def table(D,fl,rule,cats,lo,hi):
    rows=[]
    for c in cats:
        x=D[(D.cat==c)&D.step.between(lo,hi)&fl.notna()];f=fl[x.index]
        if not len(x): continue
        r=dict(cat=c,rule=rule.get(c,''),n=len(x),hit=round(float(np.mean(x.act>=f)),3),ratio=round(float(f.sum()/max(x.act.sum(),1e-9)),3))
        for nm,wks in TS.items():
            y=x[x.wk.isin(wks)]
            if len(y): r[nm]=f'{int((y.act>=fl[y.index]).sum())}/{len(y)}'
        rows.append(r)
    return pd.DataFrame(rows)
def wk_index(s):
    s=s.replace(' ','').upper();m={w.replace(' ','').upper():i for i,w in enumerate(ORD)}
    if s not in m: sys.exit(f'unknown slate {s}; use one of {ORD}')
    return m[s]
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--db');ap.add_argument('--table',default='backtest_lines');ap.add_argument('--csv',action='store_true')
    ap.add_argument('--cat',action='append');ap.add_argument('--weeks',default='W5:W7MNF');ap.add_argument('--export-duckdb')
    ap.add_argument('--md',help='also write the table as markdown to this path');a=ap.parse_args()
    if a.export_duckdb:
        import duckdb;D=load_csv();assert not [c for c in D.columns if banned(c)]
        con=duckdb.connect(a.export_duckdb);con.execute('create or replace table backtest_lines as select * from D');con.close()
        print(f'exported {len(D)} rows to {a.export_duckdb}:backtest_lines');return 0
    if not (a.db or a.csv): ap.error('give --db PATH or --csv')
    D=load_db(a.db,a.table) if a.db else load_csv()
    lo,hi=[wk_index(x) for x in a.weeks.split(':')] if ':' in a.weeks else [wk_index(a.weeks)]*2
    lo=max(lo,3);cats=a.cat or CATS
    D,fl,rule=floors(D);T=table(D,fl,rule,cats,lo,hi)
    full=(lo,hi)==(3,len(ORD)-1)
    if full: T['round14']=T.cat.map(REF14);T['check']=np.where((T.hit-T.round14).abs()<=0.0005,'OK','DIFF')
    src=f'{a.db}:{a.table}' if a.db else 'harness CSVs'
    print(f'Floor hit rates, slates {ORD[lo]}..{ORD[hi]}, source {src}, n rows {len(D)}');print(T.to_markdown(index=False))
    if a.md: open(a.md,'w').write(f'Floor hit rates {ORD[lo]}..{ORD[hi]} ({src})\n\n'+T.to_markdown(index=False)+'\n')
    if full:
        bad=T[T.check!='OK']
        print('ROUND14 CHECK:', 'OK all %d categories match'%len(T) if bad.empty else 'DIFF in '+', '.join(bad.cat))
        return 0 if bad.empty else 1
    return 0
if __name__=='__main__': sys.exit(main())
