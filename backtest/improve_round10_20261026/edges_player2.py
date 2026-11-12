# Controlled re-test: expectation within (player, current team) last 8 (min 3) => removes team-change role confound.
# OLS rr ~ flag + player trend (shrunk prior mean rr) + log E + experience; player-clustered SE. Placebo for familiarity: random 'former' assignment within team-changers.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('PWF.pkl');P=P.sort_values(['gameday','game_id']).reset_index(drop=True)
STATS={'receptions':('WRTERB',1.0,.52),'receiving_yards':('WRTERB',10,.37),'rushing_yards':('RB',10,.46),'ryds':('RB',25,.62),'targets':('WRTERB',2,.5),'passing_yards':('QB',120,.60),'def_sacks':('DEF',.15,None)}
g=P.groupby(['player_id','team'])
for s in STATS: P['T_'+s]=g[s].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
P['changed']=P.groupby('player_id').team.transform(lambda x:(x!=x.shift(1)).cumsum())>1  # has changed team at least once
FLAGS=['former','former_recent','revenge_first','former_coach','mate_out','returning','qb_change','home_f','turf','short_rest','long_rest','prime','cold','windy','dome','fav7','dog7','weak_def','vsopp_pos','vsopp_neg']
DEFP=['DE','DT','LB','OLB','ILB','DL','EDGE','NT','MLB']
def ols(y,X,cl):
    X=np.column_stack([np.ones(len(y)),X]);b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b
    XtXi=np.linalg.pinv(X.T@X);S=np.zeros((X.shape[1],)*2)
    df=pd.DataFrame(X*e[:,None]);sc=df.groupby(cl.values).sum().values;S=sc.T@sc
    V=XtXi@S@XtXi;return b[1],np.sqrt(V[1,1])
rows=[]
for s,(grp,emin,fr) in STATS.items():
    m=(P.pos.isin(['WR','TE','RB']) if grp=='WRTERB' else (P.pos.isin(DEFP) if grp=='DEF' else P.pos.eq(grp)))
    Z=P[m&(P['T_'+s]>=emin)&(P.season>=2005)].copy();E=Z['T_'+s];Z['rr']=(Z[s]-E)/E
    Z['weak_def']=Z.get('oppct_'+s,pd.Series(np.nan,index=Z.index))>=.8
    if fr: Z['hit']=(Z[s]>=np.floor(fr*E)) if s=='receptions' else (Z[s]>=fr*E)
    Z=Z.sort_values(['gameday','game_id'])
    cs=Z.groupby('player_id').rr.transform(lambda x:x.shift(1).cumsum()).fillna(0);cn=Z.groupby('player_id').cumcount()
    Z['ptrend']=cs/(cn+8);Z['logE']=np.log(E);Z['exp']=np.minimum(cn,50)
    Z['po']=Z.player_id+'|'+Z.opp;Z['rr_c']=Z.rr-Z.ptrend
    cs2=Z.groupby('po').rr_c.transform(lambda x:x.shift(1).cumsum());cn2=Z.groupby('po').cumcount()
    Z['vsopp']=np.where(cn2>=2,cs2/(cn2+4),np.nan);Z['vsopp_pos']=Z.vsopp>=.15;Z['vsopp_neg']=Z.vsopp<=-.15
    Z['rrw']=Z.rr.clip(-1,3)
    for f in FLAGS:
        if f not in Z: continue
        base=Z if f not in ('former','former_recent','revenge_first','former_coach') else Z[Z.changed]  # familiarity: compare within team-changers only
        fl=base[f].fillna(False).astype(float).values;n=int(fl.sum())
        if n<30: rows.append((s,f,n)+(np.nan,)*7);continue
        C=base[['ptrend','logE','exp']].values
        b,se=ols(base.rrw.values,np.column_stack([fl,C]),base.player_id)
        b1,_=ols(base[base.season<2015].rrw.values,np.column_stack([fl[base.season.values<2015],C[base.season.values<2015]]),base[base.season<2015].player_id) if (fl[base.season.values<2015].sum()>=30) else (np.nan,0)
        b2,_=ols(base[base.season>=2015].rrw.values,np.column_stack([fl[base.season.values>=2015],C[base.season.values>=2015]]),base[base.season>=2015].player_id)
        h=(base[fl==1].hit.mean()-base[fl==0].hit.mean()) if fr else np.nan
        hb=base[fl==1].hit.mean() if fr else np.nan
        units=b*E.loc[base.index].mean()
        rows.append((s,f,n,round(b,4),round(b-1.96*se,4),round(b+1.96*se,4),round(units,2),round(b1,4),round(b2,4),round(h,4) if fr else np.nan))
R=pd.DataFrame(rows,columns=['stat','edge','n_flag','eff_pct','ci_lo','ci_hi','eff_units','eff_2005_14','eff_2015_26','floor_hit_delta'])
sig=(R.ci_lo>0)|(R.ci_hi<0);stab=np.sign(R.eff_2005_14)==np.sign(R.eff_2015_26)
R['verdict']=np.where(R.n_flag<30,'n<30',np.where(sig&stab&(R.eff_pct.abs()>=.03),'REAL',np.where(sig,'sig-but-tiny/unstable','null')))
R.to_csv('edges_player_controlled.csv',index=False);pd.set_option('display.width',250);print(R.to_string())
