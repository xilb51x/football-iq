# Controlled tests of R11 features on player residual ratio (same method as R10 edges_player2): rr ~ feature + ptrend + logE + exp, player-clustered.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('P11.pkl').sort_values(['gameday','game_id']).reset_index(drop=True)
STATS={'receptions':('WRTERB',1.0),'receiving_yards':('WRTERB',10),'targets':('WRTERB',2),'rushing_yards':('RB',10),'ryds':('RB',25),'passing_yards':('QB',120)}
g=P.groupby(['player_id','team'])
for s in STATS: P['T_'+s]=g[s].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
P['newqb']=P.sameqb<2;P['lsameqb']=np.log1p(P.sameqb.clip(upper=16))
CONT=['L_proe','L_pace','L_go4r','L_stub','L_pa','L_sk_rate','L_ypc','L_plays','L_d_sk','L_d_press','L_d_blz','L_d_ypc','L_ol_cont','ol_miss','sh_rz_tgt','sh_rz_car','L_snap','L_snap_sd','L_snap_trend','lsameqb','dvp']
FL=['inj_q','inj_d','dnp_any','ret1','ret2_3','ret4','g2back','cyear','newhc','newqb']
def ols(y,X,cl):
    X=np.column_stack([np.ones(len(y)),X]);b=np.linalg.lstsq(X,y,rcond=None)[0];e=y-X@b
    XtXi=np.linalg.pinv(X.T@X);sc=pd.DataFrame(X*e[:,None]).groupby(cl).sum().values;V=XtXi@(sc.T@sc)@XtXi;return b[1],np.sqrt(V[1,1])
rows=[]
for s,(grp,emin) in STATS.items():
    m=(P.pos.isin(['WR','TE','RB']) if grp=='WRTERB' else P.pos.eq(grp))
    Z=P[m&(P['T_'+s]>=emin)].copy();E=Z['T_'+s];Z['rrw']=((Z[s]-E)/E).clip(-1,3)
    cs=Z.groupby('player_id').rrw.transform(lambda x:x.shift(1).cumsum()).fillna(0);cn=Z.groupby('player_id').cumcount()
    Z['ptrend']=cs/(cn+8);Z['logE']=np.log(E);Z['exp']=np.minimum(cn,50)
    for f in CONT+FL:
        if f not in Z: continue
        d=Z[Z[f].notna()]
        if f in FL: x=d[f].astype(float);n=int(x.sum())
        else: x=(d[f]-d[f].mean())/d[f].std();n=len(d)
        if (f in FL and n<30) or len(d)<500: continue
        C=d[['ptrend','logE','exp']].values;yrs=sorted(d.season.unique());mid=yrs[len(yrs)//2]
        b,se=ols(d.rrw.values,np.column_stack([x,C]),d.player_id.values)
        h=[ols(dd.rrw.values,np.column_stack([xx,dd[['ptrend','logE','exp']].values]),dd.player_id.values)[0] if (xx.sum()>=20 if f in FL else len(dd)>300) else np.nan for dd,xx in [(d[d.season<mid],x[d.season<mid]),(d[d.season>=mid],x[d.season>=mid])]]
        rows.append(dict(stat=s,feat=f,kind='flag' if f in FL else 'per+1SD',n=n,seasons=f'{yrs[0]}-{yrs[-1]}',eff=b,lo=b-1.96*se,hi=b+1.96*se,early=h[0],late=h[1]))
R=pd.DataFrame(rows);sig=(R.lo>0)|(R.hi<0);stab=np.sign(R.early)==np.sign(R.late)
R['verdict']=np.where(sig&stab&(R.eff.abs()>=.03),'REAL',np.where(sig,'tiny/unstable','null'))
R.round(4).to_csv('features11_controlled.csv',index=False);pd.set_option('display.width',250)
print(R[R.verdict=='REAL'].round(3).to_string());print();print(R[R.verdict!='REAL'].round(3)[['stat','feat','n','eff','lo','hi','verdict']].to_string())
