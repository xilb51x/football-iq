"""R16 test 2: pressure-based team-sack lambda (PFR pressures created by the defense, pressures allowed by the opponent offense,
sack-per-pressure conversion both sides, opponent dropbacks), all trailing-8 prior games, shrunk to league; football metrics only.
Candidate lambda = w*live_pred + (1-w)*lambda_pressure, Poisson floor at tau; w, tau picked on history 2022-25, then 2026 out-of-sample."""
import numpy as np,pandas as pd,r16_lib as L
RES=[]
T=pd.read_pickle(L.H+'TG.pkl').sort_values(['gameday','game_id']).reset_index(drop=True)
T=T[T.season>=2018].copy()
def roll(g,key,cols,n=8):
    return T.groupby(key)[cols].transform(lambda x:x.shift().rolling(n,min_periods=3).sum())
# defense D (team): pressures made, dropbacks faced, sacks made
dd=roll(T,'team',['prs','opp_db','sacks','opp_hits']);dd.columns=['d_prs','d_db','d_sk','d_hit']
# offense O (opp): pressured (pfr_adv_pass of O in game), dropbacks, sacks allowed
oo=roll(T,'opp',['prd','opp_db','sacks','opp_hits']);oo.columns=['o_prd','o_db','o_sk','o_hit']
T=pd.concat([T,dd,oo],axis=1)
T['m_sk']=T.groupby('team').sacks.transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
T['o_dbm']=T.groupby('opp').opp_db.transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
T=T.dropna(subset=['m_sk','o_dbm','d_db','o_db']).copy()
def lam_pressure(T,kp=150.,kc=60.,src='pfr'):
    if src=='pfr':
        lg_pr=(T.prs.sum()/T.opp_db.sum());lg_cv=T.sacks.sum()/T.prs.sum()
        dpr=(T.d_prs.fillna(0)+kp*lg_pr)/(T.d_db+kp);opr=(T.o_prd.fillna(0)+kp*lg_pr)/(T.o_db+kp)
        dcv=(T.d_sk+kc*lg_cv)/(T.d_prs.fillna(0)+kc);ocv=(T.o_sk+kc*lg_cv)/(T.o_prd.fillna(0)+kc)
    else:   # pbp qb hits + sacks as the pressure proxy (always available, R15-01 form)
        T=T.assign(hs=T.opp_hits+T.sacks);lg_pr=(T.hs.sum()/T.opp_db.sum());lg_cv=T.sacks.sum()/T.hs.sum()
        dpr=(T.d_hit+T.d_sk+kp*lg_pr)/(T.d_db+kp);opr=(T.o_hit+T.o_sk+kp*lg_pr)/(T.o_db+kp)
        dcv=(T.d_sk+kc*lg_cv)/(T.d_hit+T.d_sk+kc);ocv=(T.o_sk+kc*lg_cv)/(T.o_hit+T.o_sk+kc)
    pr=lg_pr*(dpr/lg_pr)*(opr/lg_pr);cv=lg_cv*np.sqrt((dcv/lg_cv)*(ocv/lg_cv))
    return (T.o_dbm*pr*cv).values
H=T[T.season.between(2019,2025)].copy();print('history rows',len(H),'pfr coverage',H.prs.notna().mean().round(3))
S=H.season.values;a=H.sacks.values.astype(float);p=np.round(H.m_sk.values)
print('corr with actual: trailing mean %.3f'%np.corrcoef(H.m_sk,a)[0,1],
      '| pfr-pressure %.3f'%np.corrcoef(lam_pressure(H),a)[0,1],'| pbp hit+sack %.3f'%np.corrcoef(lam_pressure(H,src='pbp'),a)[0,1])
sw=lambda t:L.vfloor(p,t,cap=False,f1='sack');fl_l=sw(.85)
best=None
for src in ('pfr','pbp'):
    lp=lam_pressure(H,src=src)
    for w in (0.,.25,.5,.75):
        lc=w*p+(1-w)*lp
        for tau in (.80,.82,.85,.88):
            r=L.hist_summary(f'R16-04 sacks pressure-{src} w{w} tau{tau}',p,a,S,fl_l,L.vfloor(lc,tau,cap=False,f1='sack'),sw,verbose=False)
            r.update(src=src,w=w,tau=tau);RES.append(r)
            if r['ok'] and (best is None or r['rc']-r['fr']>best['rc']-best['fr']): best=r
            if r['ok']: print('  hist pass',r['name'],r['hc'],r['rc'],r['fr'])
print('best history:',best and best['name'])
# 2026 out-of-sample: map BL team-sacks rows to T rows (team = defense)
T26=T[T.season==2026].copy();T26['lp_pfr']=lam_pressure(T26.assign(),src='pfr');T26['lp_pbp']=lam_pressure(T26,src='pbp')
# league constants from history (no 2026 look-ahead in the constants): recompute with history rates
def lam26(src):
    Hc=T[T.season<2026];x=T26.copy()
    if src=='pfr':
        lg_pr=Hc.prs.sum()/Hc.opp_db.sum();lg_cv=Hc.sacks.sum()/Hc.prs.sum()
        dpr=(x.d_prs.fillna(0)+150*lg_pr)/(x.d_db+150);opr=(x.o_prd.fillna(0)+150*lg_pr)/(x.o_db+150)
        dcv=(x.d_sk+60*lg_cv)/(x.d_prs.fillna(0)+60);ocv=(x.o_sk+60*lg_cv)/(x.o_prd.fillna(0)+60)
    else:
        hs=Hc.opp_hits+Hc.sacks;lg_pr=hs.sum()/Hc.opp_db.sum();lg_cv=Hc.sacks.sum()/hs.sum()
        dpr=(x.d_hit+x.d_sk+150*lg_pr)/(x.d_db+150);opr=(x.o_hit+x.o_sk+150*lg_pr)/(x.o_db+150)
        dcv=(x.d_sk+60*lg_cv)/(x.d_hit+x.d_sk+60);ocv=(x.o_sk+60*lg_cv)/(x.o_hit+x.o_sk+60)
    return pd.Series((x.o_dbm*lg_pr*(dpr/lg_pr)*(opr/lg_pr)*lg_cv*np.sqrt((dcv/lg_cv)*(ocv/lg_cv))).values,index=x.game_id+'|'+x.team)
D=L.D;g=D[D.cat=='team sacks'];key=g.game_id+'|'+g.tm
print('2026 rows mapped',key.isin(lam26('pfr').index).mean())
for src in ('pfr','pbp'):
    lp=key.map(lam26(src))
    for w in (0.,.25,.5,.75):
        for tau in (.80,.82,.85,.88):
            lc=(w*g.pred+(1-w)*lp.fillna(g.pred)).values
            c=pd.Series(np.nan,index=D.index);c[g.index]=L.vfloor(lc,tau,cap=False,f1='sack')
            pick=best is not None and best['src']==src and best['w']==w and best['tau']==tau
            x=L.keep26('team sacks',c,f'R16-04 sacks pressure-{src} w{w} tau{tau}'+(' (HISTORY PICK)' if pick else ''),verbose=pick);x.update(src=src,w=w,tau=tau,pick=pick);RES.append(x)
            if x['ok'] and not pick: print('  2026 pass (not history pick)',x['name'],x['hc'],x['rc'],x['fr'],x['sets'])
pd.to_pickle(RES,'t2.pkl')
