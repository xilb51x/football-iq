"""R19 line dataset: backtest_lines W2-W7 (one row per line) + graded frozen lines W8 (pre-inactives Sunday + TNF live) + W10 TNF live.
Columns: w, set, game, opp, team, who, pos, cat, floor, pred, act. Football-only."""
import numpy as np,pandas as pd
from r19_lib import *
def lines(c):
    bl=c.execute("select * from backtest_lines").df();bl['w']=bl.wk.str.extract(r'W(\d+)').astype(int)
    bl=bl.drop_duplicates(['wk','game','who','tm','cat'])
    a=bl.game.str.split('@').str[0];h=bl.game.str.split('@').str[1];bl['opp']=np.where(bl.tm==a,h,a)
    bl=bl.rename(columns={'tm':'team'})[['w','game','opp','team','who','cat','floor','pred','act']]
    g=graded_lines(c);g=g[(g.week>=8)&g.model_version.isin(['live-wk8-pre-inactives','live-4f3e31725750'])]
    t=g.game_id.str.split('_');a=t.str[2];h=t.str[3];g['opp']=np.where(g.team==a,h,a);g['game']=a+'@'+h
    g=g.rename(columns={'week':'w','player':'who','stat':'cat','prediction':'pred','actual':'act'})[['w','game','opp','team','who','cat','floor','pred','act']]
    L=pd.concat([bl,g],ignore_index=True);L=L[L.act.notna()&L.pred.notna()]
    L['set']=np.select([L.w<=4,L.w<=6,L.w==7,L.w==8,L.w==10],['TUNE','W5-6','W7','W8','W10TNF'],'other')
    r=c.execute("select distinct full_name,team,position from rosters_weekly where season=2026").df();r['k']=r.full_name.map(norm)
    pm=dict(zip(zip(r.team,r.k),r.position));pk=r.drop_duplicates('k').set_index('k').position.to_dict()
    L['pos']=[pm.get((t,norm(w)),pk.get(norm(w))) if isinstance(w,str) else None for t,w in zip(L.team,L.who)]
    return nocols(L.reset_index(drop=True))
SETS=['TUNE','W5-6','W7','W8','W10TNF']
