#!/usr/bin/env python3
"""ROUND 19 shadow checks (HELD changes; nothing here touches published numbers). Football metrics only, DB read-only.
  R19-03 opponent pass-defense scaling: candidate median = model median x f^gamma (f = opponent pass yds/dropback, completions/attempt,
         or rec yds|receptions per target allowed to the position, shrunk with K league-average plays; 2026 pbp before the week only).
  R19-04 next man up: when a gate-removed starter (>= .45 group share over his last 3 games) is out, flag the best-ranked remaining
         group player (depth_charts_daily) and show median x (1+alpha).
Usage: /usr/bin/python3 r19_shadow.py --week 10 [--model-version V]   -> week<N>_extras/R19_SHADOW.md (+ .csv)
Turn on for real only via model_flags.json r19_shadow (enabled=false keeps it shadow; the generators never read these factors)."""
import sys,os,json,argparse,re
sys.path.insert(0,'/workspace/football/backtest/r19')
import numpy as np,pandas as pd
from r19_lib import con,norm,nocols
ap=argparse.ArgumentParser();ap.add_argument('--week',type=int,required=True);ap.add_argument('--model-version');a=ap.parse_args()
FL=json.load(open('/workspace/football/model_flags.json')).get('r19_shadow') or {}
P3=FL.get('opp_pass_def',{}).get('params',{});ALPHA=FL.get('next_man_up',{}).get('alpha',0.1)
c=con()
q="select game_id,model_version,team,player,stat,floor,prediction,ceiling from predictions_frozen_lines where season=2026 and week=? and not is_test and player is not null"
L=c.execute(q,[a.week]).df()
if a.model_version: L=L[L.model_version==a.model_version]
t=L.game_id.str.split('_');L['opp']=np.where(L.team==t.str[2],t.str[3],t.str[2])
r=c.execute("select distinct full_name,team,position from rosters_weekly where season=2026").df();pm={(x.team,norm(x.full_name)):x.position for x in r.itertuples()}
L['pos']=[pm.get((tm,norm(p))) for tm,p in zip(L.team,L.player)]
p=c.execute("""select week,defteam,qb_dropback,pass_attempt,complete_pass,sack,yards_gained,receiver_player_id from pbp
               where season=2026 and season_type='REG' and week<? and play_type in ('pass','run','no_play') and coalesce(two_point_attempt,0)=0""",[a.week]).df()
pl=pd.read_csv('/workspace/football/players.csv',low_memory=False,usecols=['gsis_id','position']).dropna().set_index('gsis_id').position.to_dict();p['rpos']=p.receiver_player_id.map(pl)
db=p[p.qb_dropback==1];tg=p[(p.pass_attempt==1)&(p.sack!=1)&p.receiver_player_id.notna()]
lg_ypd=db.yards_gained.sum()/len(db);lg_cpa=db[db.pass_attempt==1].complete_pass.mean()
D=db.groupby('defteam').agg(n=('qb_dropback','size'),yds=('yards_gained','sum'));A_=db[db.pass_attempt==1].groupby('defteam').agg(na=('pass_attempt','size'),cmp=('complete_pass','sum'))
T=tg.groupby(['defteam','rpos']).agg(nt=('complete_pass','size'),ry=('yards_gained','sum'),rc=('complete_pass','sum'));LT=tg.groupby('rpos').agg(nt=('complete_pass','size'),ry=('yards_gained','sum'),rc=('complete_pass','sum'))
def f3(r):
    K,g=P3.get(r.stat,(None,None))
    if K is None: return np.nan
    if r.pos=='QB' and r.stat=='pass yds' and r.opp in D.index: x=D.loc[r.opp];return (((x.yds+K*lg_ypd)/(x.n+K))/lg_ypd)**g
    if r.pos=='QB' and r.stat=='completions' and r.opp in A_.index: x=A_.loc[r.opp];return (((x.cmp+K*lg_cpa)/(x.na+K))/lg_cpa)**g
    if r.pos in ('WR','TE') and r.stat in ('rec yds','receptions','rush+rec yds') and r.pos in LT.index:
        col='rc' if r.stat=='receptions' else 'ry';lr=LT.loc[r.pos,col]/LT.loc[r.pos,'nt']
        x=T.loc[(r.opp,r.pos)] if (r.opp,r.pos) in T.index else None;n=0 if x is None else x.nt;v=0 if x is None else x[col]
        return (((v+K*lr)/(n+K))/lr)**g
    return np.nan
L['r19_03_factor']=L.apply(f3,axis=1);L['r19_03_median']=(L.prediction*L.r19_03_factor).round(1)
# R19-04: removed starters from gate.json (current build)
G=json.load(open('/workspace/football/gate.json'));pw=c.execute("select week,team,player_display_name pl,position pos,coalesce(carries,0) car,coalesce(targets,0) tgt from player_week where season=2026 and season_type='REG' and week<?",[a.week]).df()
pw['grp']=pw.pos.map({'RB':'RB','FB':'RB','WR':'WR','TE':'TE'});pw=pw[pw.grp.notna()];pw['vol']=np.where(pw.grp=='RB',pw.car,pw.tgt)
pw['sh']=pw.vol/pw.groupby(['team','week','grp']).vol.transform('sum').clip(lower=1);pw['k']=pw.pl.map(norm)
out=[]
for tm,v in G['teams'].items():
    for gid,(nm,why) in v['removed'].items():
        d=pw[(pw.team==tm)&(pw.k==norm(nm))].sort_values('week').tail(3)
        if len(d) and d.sh.mean()>=.45: out.append((tm,d.grp.iat[-1],nm,round(d.sh.mean(),2),why[:80]))
L['r19_04_nextman']=False
for tm,g,nm,shr,why in out:
    m=(L.team==tm)&(L.pos.isin(['RB','FB'] if g=='RB' else [g]))
    if m.any():
        best=L[m].groupby('player').prediction.max().idxmax();L.loc[m&(L.player==best),'r19_04_nextman']=True
L['r19_04_median']=np.where(L.r19_04_nextman,(L.prediction*(1+ALPHA)).round(1),np.nan)
nocols(L);os.makedirs(f'/workspace/football/week{a.week}_extras',exist_ok=True);base=f'/workspace/football/week{a.week}_extras/R19_SHADOW'
L.to_csv(base+'.csv',index=False)
S=L[L.r19_03_factor.notna()|L.r19_04_nextman]
md=[f'# R19 shadow checks, week {a.week} (HELD; published numbers unchanged)','',f'Lines: {len(L)} frozen; R19-03 applies to {int(L.r19_03_factor.notna().sum())}; starters out in the current gate: {len(out)}; R19-04 next-man lines {int(L.r19_04_nextman.sum())}.','',
    '| game | player | stat | model median | R19-03 median | R19-04 median |','|---|---|---|---|---|---|']
md+=[f'| {r.game_id} | {r.player} | {r.stat} | {r.prediction} | {r.r19_03_median if pd.notna(r.r19_03_median) else ""} | {r.r19_04_median if pd.notna(r.r19_04_median) else ""} |' for r in S.itertuples()]
open(base+'.md','w').write('\n'.join(md));print('R19 SHADOW written',base+'.md',len(L),'lines')
