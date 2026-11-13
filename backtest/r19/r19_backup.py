#!/usr/bin/env python3
"""R19-04 backup / role redistribution when a starter is out (football-only, walk-forward, read-only).
Event: (week, team, group) where a STARTER - group volume share >= .45 over his last 3 games (RB: carries; WR, TE: targets), played in
one of the team's last 2 games - has no volume this week (absent / out). Affected lines = our lines for that team's group that week.
Next man up = the affected-line player with the best depth-chart rank (depth_charts_daily, latest snapshot before the game day; fallback
highest prior group share among the rest). Control = live projection (already redistributes the starter's share proportionally).
Candidates: A) next man x (1+a) on volume and yardage lines; B) next man x (1+a), the other group players x (1-a/2).
Floors scaled by the same ratio. alpha picked on TUNE+W5-6 (few events) by MAE; held-out = W7, W8, W10TNF.
KEEP = MAE <= control on each held-out set with events, lower pooled, and floor hit >= control on each held-out set."""
import sys,json,numpy as np,pandas as pd
sys.path.insert(0,'.');from r19_lib import *;from r19_data import lines
c=con();L=lines(c)
pw=c.execute("""select week,team,player_display_name as player,position as pos,coalesce(carries,0) as car,coalesce(targets,0) as tgt
                from player_week where season=2026 and season_type='REG'""").df();pw['k']=pw.player.map(norm)
pw['grp']=pw.pos.map({'RB':'RB','FB':'RB','WR':'WR','TE':'TE'});pw=pw[pw.grp.notna()]
pw['vol']=np.where(pw.grp=='RB',pw.car,pw.tgt);pw=pw[(pw.car+pw.tgt)>0]
tw=pw.groupby('team').week.apply(lambda s:sorted(set(s))).to_dict()
gv=pw.groupby(['team','week','grp']).vol.sum().rename('gv');pw=pw.join(gv,on=['team','week','grp']);pw['sh']=pw.vol/pw.gv.clip(lower=1)
dc=c.execute("select dt,team,player_name,pos_abb,pos_rank from depth_charts_daily where season=2026 and pos_abb in ('RB','WR','TE','FB')").df();dc['k']=dc.player_name.map(norm);dc['d']=dc.dt.astype(str).str[:10]
gd=c.execute("select week,home_team,away_team,gameday from games where season=2026 and game_type='REG'").df()
gday={}
for r in gd.itertuples(): gday[(r.week,r.home_team)]=str(r.gameday)[:10];gday[(r.week,r.away_team)]=str(r.gameday)[:10]
W10DONE={'WAS','NYG'}
ev=[]
for t,weeks in tw.items():
    for w in sorted(L.w.unique()):
        if w==10 and t not in W10DONE: continue
        prior=[x for x in weeks if x<w]
        if len(prior)<2: continue
        for g in ['RB','WR','TE']:
            P=pw[(pw.team==t)&(pw.grp==g)&pw.week.isin(prior)]
            for k,d in P.groupby('k'):
                d=d.sort_values('week').tail(3)
                if d.sh.mean()<.45 or not set(d.week)&set(prior[-2:]): continue
                if len(pw[(pw.team==t)&(pw.week==w)&(pw.k==k)]): continue
                if not len(pw[(pw.team==t)&(pw.week==w)]): continue   # team did not play / data missing
                ev.append(dict(w=w,team=t,grp=g,starter=d.player.iat[-1],sk=k,share=round(d.sh.mean(),2)))
E=pd.DataFrame(ev).drop_duplicates();print('starter-out events',len(E));print(E.to_string(index=False))
VOL={'RB':['rush att','rush yds','rush+rec yds','receptions','rec yds'],'WR':['receptions','rec yds','rush+rec yds'],'TE':['receptions','rec yds','rush+rec yds']}
L['k']=L.who.map(lambda x:norm(x) if isinstance(x,str) else None);L['grp']=L.pos.map({'RB':'RB','FB':'RB','WR':'WR','TE':'TE'})
rows=[]
for e in E.itertuples():
    A=L[(L.w==e.w)&(L.team==e.team)&(L.grp==e.grp)&L.cat.isin(VOL[e.grp])&(L.k!=e.sk)]
    if not len(A): continue
    day=gday.get((e.w,e.team),'9999');D=dc[(dc.team==e.team)&(dc.d<day)]
    D=D[D.d==D.d.max()] if len(D) else D
    rk={k:D[D.k==k].pos_rank.min() for k in A.k.unique()}
    prior=pw[(pw.team==e.team)&(pw.week<e.w)&(pw.grp==e.grp)].groupby('k').sh.mean()
    nm=sorted(A.k.unique(),key=lambda k:(rk.get(k) if pd.notna(rk.get(k)) else 99,-prior.get(k,0)))[0]
    for r in A.itertuples(): rows.append(dict(r._asdict(),nextman=r.k==nm,starter=e.starter))
X=pd.DataFrame(rows).drop_duplicates(['w','team','who','cat'])
print('affected lines',len(X),'next-man lines',int(X.nextman.sum()),'by set',X.groupby('set').size().to_dict())
X['hs']=np.where(X.set.isin(['TUNE','W5-6']),'FIT',X.set)
def arm(a,mode):
    m=np.where(X.nextman,1+a,(1-a/2) if mode=='B' else 1.0);return X.pred*m,X.floor*m
YD={'rush yds','rec yds','rush+rec yds'}
def rnd(f,cats): return np.where(cats.isin(YD),5*np.floor(f/5),np.floor(f))
res={}
for mode in ['A','B']:
    fit=[]
    for a in [.1,.2,.3,.5,.75]:
        p,f=arm(a,mode);s=X.hs=='FIT';fit.append(((p[s]-X.act[s]).abs().mean()-(X.pred[s]-X.act[s]).abs().mean(),a))
    d,a=min(fit);p,f=arm(a,mode);f=pd.Series(rnd(f,X.cat),index=X.index)
    row=dict(alpha=a,fit_dMAE=round(d,3));ok=True;bet=False
    for s in ['FIT','W7','W8','W10TNF']:
        m=X.hs==s
        if not m.any(): row[s]='no events';continue
        mc=(X.pred[m]-X.act[m]).abs().mean();mn=(p[m]-X.act[m]).abs().mean();hc=(X.act[m]>=X.floor[m]).mean();hn=(X.act[m]>=f[m]).mean()
        row[s]=f"n{int(m.sum())} (next-man {int((m&X.nextman).sum())}) MAE {mc:.2f}->{mn:.2f} floor hit {hc:.3f}->{hn:.3f}"
        if s!='FIT': ok&=(mn<=mc+1e-9) and (hn>=hc-1e-9);bet|=mn<mc-1e-9
    m=X.hs!='FIT';row['heldout_MAE']=f"{(X.pred[m]-X.act[m]).abs().mean():.3f}->{(p[m]-X.act[m]).abs().mean():.3f}"
    row['heldout_nextman_bias_control']=round(float((X.act-X.pred)[m&X.nextman].mean()),2)
    row['KEEP']=bool(ok and bet);res[mode]=row;print(mode,json.dumps(row))
print('next-man residual (act - pred) by set:',X[X.nextman].groupby('set').apply(lambda d:round(float((d.act-d.pred).mean()),2)).to_dict())
X.to_csv('r19_backup_lines.csv',index=False);json.dump(dict(events=len(E),affected=len(X),res=res),open('r19_backup.json','w'),indent=1)
