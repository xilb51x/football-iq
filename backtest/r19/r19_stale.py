#!/usr/bin/env python3
"""R19-02 stale injury-tag flag backtest, 2026 weeks 6-10 (football-only, read-only).
Flag rule (pre-game info only): an offensive skill player tagged Out (ESPN live injury list or nflverse final report) is UNCONFIRMED when
  a) the same-week nflverse/NFL.com report shows Full or Limited practice participation, or
  b) ESPN Out but the NFL.com/nflverse game status for that week is not Out/Doubtful (Questionable or blank), or
  c) the ESPN comment says he practiced fully/limited or is expected to play.
Outcome: played = offense snaps > 0 (W6-9 snaps) or any pass att/carry/target (W10 player_week; W10 = TNF only, WAS/NYG)."""
import sys,re,json,numpy as np,pandas as pd
sys.path.insert(0,'.');from r19_lib import *
c=con();SK=('QB','RB','WR','TE','FB')
inj=c.execute("select cast(week as int) as week,team,full_name as name,position as pos,report_status as rs,practice_status as ps from injuries where season=2026 and week between 6 and 10").df()
inj['k']=inj.name.map(norm)
es=c.execute("""select week,team,name,pos,status,comment,pulled_et from injuries_espn where week between 6 and 10
                qualify row_number() over (partition by week,team,name order by pulled_et desc)=1""").df();es['k']=es.name.map(norm)
s,pw=played(c)
W10T={'WAS','NYG'}
def did_play(w,t,k):
    if w<=9: x=s[(s.week==w)&(s.team==t)&(s.k==k)];return bool((x.offense_snaps>0).any())
    x=pw[(pw.week==w)&(pw.team==t)&(pw.k==k)];return bool((x.vol>0).any())
def game_done(w,t): return w<=9 or t in W10T
rows=[]
PR=re.compile(r'full participant|limited participant|practiced (fully|in full|on a limited)|expected to play|will play|cleared',re.I)
for r in inj[(inj.rs=='Out')&inj.pos.isin(SK)].itertuples():
    if not game_done(r.week,r.team): continue
    a=isinstance(r.ps,str) and ('Full' in r.ps or 'Limited' in r.ps)
    rows.append(dict(week=r.week,team=r.team,name=r.name,pos=r.pos,src='nflverse final report Out',flag_a=a,flag_b=False,flag_c=False,played=did_play(r.week,r.team,r.k)))
for r in es[(es.status=='Out')&es.pos.isin(SK)].itertuples():
    if not game_done(r.week,r.team): continue
    m=inj[(inj.week==r.week)&(inj.team==r.team)&(inj.k==r.k)]
    rs=m.rs.dropna().iloc[0] if len(m) and m.rs.notna().any() else None;ps=m.ps.dropna().iloc[0] if len(m) and m.ps.notna().any() else None
    a=isinstance(ps,str) and ('Full' in ps or 'Limited' in ps);b=rs not in ('Out','Doubtful');cc=bool(PR.search(str(r.comment)))
    rows.append(dict(week=r.week,team=r.team,name=r.name,pos=r.pos,src='ESPN live list Out',flag_a=a,flag_b=b,flag_c=cc,played=did_play(r.week,r.team,r.k)))
D=pd.DataFrame(rows);D['flag']=D.flag_a|D.flag_b|D.flag_c
D=D.sort_values('played',ascending=False).drop_duplicates(['week','team','name','src'])
out={}
for src,d in D.groupby('src'):
    out[src]=dict(out_tags=len(d),played=int(d.played.sum()),flagged=int(d.flag.sum()),flagged_played=int((d.flag&d.played).sum()),
                  unflagged_played=int((~d.flag&d.played).sum()),by_week={int(w):f"{int(x.played.sum())}/{len(x)} played, flag {int(x.flag.sum())} (played {int((x.flag&x.played).sum())})" for w,x in d.groupby('week')})
print(json.dumps(out,indent=1))
print('\nflagged or flipped:\n',D[D.flag|D.played].to_string(index=False))
D.to_csv('r19_stale_tags.csv',index=False)
# ---- floor impact on graded frozen lines (W7 retro test, W8 live, W10 TNF live): hold lines of the flagged player's position group on his team
G=graded_lines(c)
pos_of=c.execute("select distinct full_name,team,position from rosters_weekly where season=2026").df();pos_of['k']=pos_of.full_name.map(norm)
pmap=dict(zip(zip(pos_of.team,pos_of.k),pos_of.position))
G['pos']=[pmap.get((t,norm(p))) for t,p in zip(G.team,G.player)]
GRP={'RB':'RB','FB':'RB','WR':'REC','TE':'REC','QB':'QB'}
import os
F=D[D.flag] if os.environ.get('R19_RULE')=='all' else D[(D.src=='ESPN live list Out')&D.flag_b]  # implemented rule = ESPN Out + NFL.com not Out/Doubtful
held=np.zeros(len(G),bool)
for r in F.itertuples():
    g=GRP.get(r.pos);m=(G.week==r.week)&(G.team==r.team)&G.player.notna()
    if g=='QB': m&=G.pos.isin(['QB','WR','TE'])
    elif g=='RB': m&=G.pos.isin(['RB','FB'])
    else: m&=G.pos.isin(['WR','TE'])
    held|=m.values
G['held']=held
res={}
for (w,mv),d in G.groupby(['week','model_version']):
    base=d.floor_hit.mean();kept=d[~d.held];res[f'W{w} {mv}']=dict(lines=len(d),held=int(d.held.sum()),held_floor_hits=f"{int(d[d.held].floor_hit.sum())}/{int(d.held.sum())}",
        control_hit=round(float(base),3),candidate_hit=round(float(kept.floor_hit.mean()),3),control=f"{int(d.floor_hit.sum())}/{len(d)}",candidate=f"{int(kept.floor_hit.sum())}/{len(kept)}")
print(json.dumps(res,indent=1));json.dump(dict(rule=os.environ.get('R19_RULE','implemented'),tags=out,lines=res),open(f"r19_stale_{os.environ.get('R19_RULE','implemented')}.json",'w'),indent=1)
