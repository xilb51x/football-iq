"""R16 test 3: opponent tendency-card multipliers. rec yds: opponent rec yds per target allowed to the position (variant ypt) or
air yards per target allowed x the receiver's aDOT (variant ay); rush yds: opponent YPC allowed by run direction weighted by the
rusher's own trailing direction shares; rush+rec: yards-share-weighted mix. pred x m^g, then the live k walk-forward refit at live tau.
History 2022-25 with trailing-8 means; 2026 on backtest_lines. Shrink to league (prior seasons only)."""
import numpy as np,pandas as pd,r16_lib as L,floor_hitrate as FH
RES=[]
DR=pd.read_pickle('DEF_REC.pkl');DU=pd.read_pickle('DEF_RUSH.pkl');PD=pd.read_pickle('PL_DIR.pkl')
LR=pd.read_pickle('LG_REC.pkl');LU=pd.read_pickle('LG_RUSH.pkl')
PG=pd.read_pickle('PG.pkl')
_lgc=LU.groupby(level=1).car.sum();DIRS=[d for d in _lgc.index if _lgc[d]>=2000];print('dirs',DIRS)
def lg_prior(LX,season):
    x=LX[LX.index.get_level_values(0).astype(int)<season]
    x=x[x.index.get_level_values(0).astype(int)>=season-3];return x.groupby(level=1).sum()
def rec_mult(df,season,kind='ypt',K=80.):
    lg=lg_prior(LR,season);m=np.ones(len(df))
    x=df.merge(DR,left_on=['game_id','opp'],right_on=['game_id','team'],how='left',suffixes=('','_d'))
    for q in (('WR','TE','RB') if kind=='ypt' else ('WR','TE')):   # RB air yards per target ~0/negative: ratio undefined, m=1
        s=(x.position==q).values
        if kind=='ypt':
            lv=lg.loc[q,'ry']/lg.loc[q,'tgt'];v=(x[f'ry|{q}'].fillna(0)+K*lv)/(x[f'tgt|{q}'].fillna(0)+K)
        else:
            lv=lg.loc[q,'ay']/lg.loc[q,'tgt'];v=(x[f'ay|{q}'].fillna(0)+K*lv)/(x[f'tgt|{q}'].fillna(0)+K)
        m[s]=(v/lv).values[s]
    return m
def rush_mult(df,season,K=40.,KS=10.):
    lg=lg_prior(LU,season);lg=lg.loc[DIRS];lyc=(lg.yd/lg.car);lsh=lg.car/lg.car.sum()
    x=df.merge(DU,left_on=['game_id','opp'],right_on=['game_id','team'],how='left',suffixes=('','_d')).merge(PD,on=['game_id','pid'],how='left')
    tot=sum(x[d].fillna(0) for d in DIRS)
    num=0;den=0
    for d in DIRS:
        sh=(x[d].fillna(0)+KS*lsh[d])/(tot+KS)
        yc=(x[f'yd|{d}'].fillna(0)+K*lyc[d])/(x[f'car|{d}'].fillna(0)+K)
        num=num+sh*yc;den=den+sh*lyc[d]
    m=(num/den).values;return np.where(np.isfinite(m),m,1.)
def mults(df,season_col='season'):
    out={}
    for kind in ('ypt','ay'):
        out['rec_'+kind]=np.concatenate([rec_mult(df[df[season_col]==s],s,kind) for s in sorted(df[season_col].unique())])
    out['rush']=np.concatenate([rush_mult(df[df[season_col]==s],s) for s in sorted(df[season_col].unique())])
    return out
# ---------- history ----------
HC={'rec yds':('recyd','m_recyd',['WR','TE','RB']),'rush yds':('rushyd','m_rushyd',['RB','QB']),'rush+rec yds':('rr','m_rr',['RB','WR','TE'])}
PGh=PG[PG.season.between(2019,2025)].sort_values('season').copy()
M=mults(PGh)
for k,v in M.items(): PGh['M_'+k]=v
print('multiplier spread (sd):',{k:round(float(np.std(v)),3) for k,v in M.items()})
def cand_mult(X,c,var):
    if c=='rec yds': return X['M_rec_'+var].values
    if c=='rush yds': return X.M_rush.values
    w=(X.m_rushyd/(X.m_rr.replace(0,np.nan))).fillna(.5).clip(0,1).values   # rush share of yards
    return w*X.M_rush.values+(1-w)*X['M_rec_'+var].values
H_RES={}
for c,(col,mc,poss) in HC.items():
    X=PGh[(PGh[mc]>=10)&PGh.position.isin(poss)].dropna(subset=[mc])
    if c=='rush yds': X=X[X.m_car>=3]
    a=X[col].values.astype(float);S=X.season.values;tau=L.TAU[c];p0=FH.R(c,X[mc].values)
    sw=lambda t,p0=p0,a=a,S=S,c=c:L.wf_hist(p0,a,S,c,t);fl_l=sw(tau)
    print(c,'corr(act/pred, mult):',{v:round(float(np.corrcoef(a/np.maximum(X[mc].values,1),cand_mult(X,c,v))[0,1]),3) for v in ('ypt','ay')})
    for var in (('ypt','ay') if c!='rush yds' else ('dir',)):
        for g in (.5,1.,1.5):
            p1=FH.R(c,X[mc].values*cand_mult(X,c,var if var!='dir' else 'ypt')**g)
            r=L.hist_summary(f'R16-05 {c} opp-card {var} g{g}',p1,a,S,fl_l,L.wf_hist(p1,a,S,c,tau),sw,verbose=False);r.update(c=c,var=var,g=g);RES.append(r);H_RES[(c,var,g)]=r
            m22=S>=2022
            print('  hist',r['name'],'PASS' if r['ok'] else 'fail',r['hl'],'->',r['hc'],'ratio',r['rl'],'->',r['rc'],'fr',r['fr'],{s:v[:2] for s,v in r['per'].items()})
# ---------- 2026 ----------
D=L.D.copy();G=D[['game_id','away','home']].drop_duplicates()
D['opp']=np.where(D.tm==D.home,D.away,D.home);D['season']=2026
for c in HC:
    g=D[(D.cat==c)&D.pid.notna()].copy()
    Mg=mults(g)
    for k,v in Mg.items(): g['M_'+k]=v
    pr=PG[PG.season==2026][['game_id','pid','m_rushyd','m_rr']];g=g.merge(pr,on=['game_id','pid'],how='left').set_index(g.index)
    for var in (('ypt','ay') if c!='rush yds' else ('dir',)):
        for gm in (.5,1.,1.5):
            DD=D.copy();m=cand_mult(g,c,var if var!='dir' else 'ypt')**gm
            DD.loc[g.index,'pred']=g.pred.values*m
            cand=pd.Series(np.nan,index=D.index);gg=DD[DD.cat==c]
            for s in range(3,len(L.ORD)):
                cur=gg[gg.step==s]
                if len(cur): cand[cur.index]=FH.pub(c,FH.bestk(DD[(DD.step<s)&(DD.cat==c)],c,L.TAU[c]),cur.pred.values)
            x=L.keep26(c,cand,f'R16-05 {c} opp-card {var} g{gm}',verbose=False);x.update(c=c,var=var,g=gm,hist_ok=H_RES[(c,var,gm)]['ok']);RES.append(x)
            print('  2026',x['name'],'PASS' if x['ok'] else 'fail',x['hl'],'->',x['hc'],'ratio',x['rl'],'->',x['rc'],'fr',x['fr'],x['sets'],'| hist',x['hist_ok'])
pd.to_pickle(RES,'t3.pkl')
