#!/usr/bin/env python3
"""R18-01 usage-volatility floors (football-only; no betting data). Walk-forward: snap-share CV from 2026 games
strictly before the line's week. High-CV players get floor*m. Control: same number of lines, same m, chosen at
random (500 draws) -> targeted must beat random to count as signal, and must hit more on every set."""
import sys,re,duckdb,numpy as np,pandas as pd
sys.path.insert(0,'/workspace/football-db');from no_market_guard import scan
c=duckdb.connect('/workspace/football-db/football.duckdb',read_only=True)
bl=c.execute("select * from backtest_lines").df()
assert not [x for x in bl.columns if re.search('spread|line_|odds|moneyline|over|implied',x,re.I)]
sn=c.execute("select week,player,team,offense_pct from snaps where season=2026 and game_type='REG' and offense_pct>0").df()
CATS=['receptions','rec yds','rush yds','rush+rec yds']
bl=bl[bl.cat.isin(CATS)&bl.act.notna()&bl.floor.notna()].copy()
bl['w']=bl.wk.str.extract(r'W(\d+)').astype(int)
def norm(s): return re.sub(r'[^a-z]','',re.sub(r'\b(jr|sr|ii|iii|iv)\b','',s.lower()))
sn['k']=sn.player.map(norm);bl['k']=bl.who.map(norm)
def cv(r):
    g=sn[(sn.k==r.k)&(sn.week<r.w)].offense_pct
    return np.nan if len(g)<3 else g.std()/g.mean()
bl['cv']=bl.apply(cv,axis=1)
bl['grp']=np.where(bl.SET.isin(['TUNE']),'TUNE',np.where(bl.w<=6,'W5-6','W7'))
YD={'rec yds','rush yds','rush+rec yds'}
def adj(df,mask,m):
    f=df.floor.copy();n=f[mask]*m
    n=np.where(df.cat[mask].isin(YD),5*np.floor(n/5),np.floor(n))
    f[mask]=np.minimum(n,f[mask]);return f
rng=np.random.default_rng(18);out=[]
print('coverage cv known',bl.cv.notna().mean().round(3),len(bl))
for thr in [.20,.30,.40]:
  for m in [.75,.5]:
    mask=(bl.cv>=thr).values
    f=adj(bl,mask,m);row={'thr':thr,'m':m,'n':int(mask.sum())}
    for g,d in bl.groupby('grp'):
        i=d.index;base=(d.act>=d.floor).mean();new=(d.act>=f[i]).mean()
        rnd=[]
        for _ in range(300):
            rm=np.zeros(len(bl),bool);rm[rng.choice(len(bl),mask.sum(),replace=False)]=True
            fr=adj(bl,rm,m);rnd.append((d.act>=fr[i]).mean())
        row[g]=f'{base:.3f}->{new:.3f} (rand {np.mean(rnd):.3f}, p{(np.array(rnd)>=new).mean():.2f})'
    row['floor_cut_pct']=round(100*(1-f.sum()/bl.floor.sum()),1);out.append(row)
r=pd.DataFrame(out);print(r.to_string());r.to_csv('r18_volfloor.csv',index=False)
