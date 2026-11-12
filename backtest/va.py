"""Variance root-cause analysis (Oct 20 2026) on walk-forward predictions (r2/D_<label>.pkl). Usage: python va.py LABEL"""
import os,sys,json,pandas as pd,numpy as np
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl');sys.path.insert(0,'/workspace/football/backtest');import bt,sc2,oracle2
lab=sys.argv[1] if len(sys.argv)>1 else 'F0';R='/workspace/football/backtest/r2/'
D=pd.read_pickle(R+f'D_{lab}.pkl');TOL=sc2.TOL;CATS=sc2.CATS
PB=bt.PB
# actual volumes
pp=PB[PB.play_type.isin(['pass','run'])&(PB.qb_kneel!=1)&(PB.qb_spike!=1)]
plays_act=pp.groupby(['week','posteam']).size()
yds_act=PB[PB.play_type.isin(['pass','run'])].groupby(['week','posteam']).yards_gained.sum()
tg=PB[(PB.pass_attempt==1)&PB.receiver_player_id.notna()].groupby(['week','posteam','receiver_player_id']).size()
X=sc2.pub(D).copy();X['e']=X.err/X.cat.map(TOL)
key=lambda r:(r.W,r.tm,r.gid)
# per-player lookups
def piv(cat,col): x=D[D.cat==cat];return dict(zip(zip(x.W,x.tm,x.gid),x[col]))
att_p,att_a=piv('pass att','pred'),piv('pass att','act');ra_p,ra_a=piv('rush att','pred'),piv('rush att','act')
def vol(r):
    k=(r.W,r.tm,r.gid)
    if r['cat'] in ('pass yds','completions'): return att_p.get(k),att_a.get(k)
    if r['cat']=='rush yds' and not r.get('qb')==True: return ra_p.get(k),ra_a.get(k)
    if r['cat'] in ('rec yds','receptions'): return r.tgt,float(tg.get(k,0))
    if r['cat']=='team points': return r.vol,float(plays_act.get((r.W,r.tm),np.nan))
    if r['cat']=='team total yards':
        v=D[(D.W==r.W)&(D.tm==r.tm)&(D.cat=='team points')].vol;return (v.iat[0] if len(v) else np.nan),float(plays_act.get((r.W,r.tm),np.nan))
    return np.nan,np.nan
V=X.apply(lambda r:pd.Series(vol(r),index=['vp','va']),axis=1);X=X.join(V)
m=X.vp.notna()&X.va.notna()&(X.vp>0)
X.loc[m,'effp']=X.pred/X.vp;X.loc[m&(X.va>0),'effa']=X.act/X.va
X['vol_part']=(X.vp-X.va)*X.effp;X['eff_part']=(X.effp-X.effa)*X.va
X['pv']=np.where(m,X.va*X.effp,np.nan)          # perfect volume oracle
X['pe']=np.where(m&(X.va>0),X.vp*X.effa,np.where(m,X.pred,np.nan))  # perfect efficiency oracle (no volume -> keep pred)
def S(err_by_cat):  # sum over cats of mean |scaled error|
    return float(sum(err_by_cat.values()))
def mae(x,col): return {c:(x[x.cat==c][col]).abs().mean()/TOL[c] for c in CATS if (x.cat==c).any()}
base=mae(X,'err');Sb=S(base);out={'label':lab,'S_base':Sb,'nMAE':Sb/len(base)}
res={}
# 1 bias (in-sample: remove each stat's mean signed error) and walk-forward (prior weeks' mean error only)
X['err_bias']=X.err-X.groupby('cat').err.transform('mean')
wf=[]
for (c,w),g in X.groupby(['cat','W']):
    prev=X[(X.cat==c)&(X.W<w)].err;wf.append(pd.Series(g.err-(prev.mean() if len(prev) else 0),index=g.index))
X['err_wfbias']=pd.concat(wf)
res['bias (stat-level, in-sample)']=S(mae(X,'err_bias'))
res['bias (walk-forward, prior weeks only)']=S(mae(X,'err_wfbias'))
# 2 volume / efficiency oracles (only stats with a volume; other stats keep their error)
for col,nm in (('pv','perfect volume'),('pe','perfect efficiency')):
    X['err_'+col]=np.where(X[col].notna(),X[col]-X.act,X.err);res[nm]=S(mae(X,'err_'+col))
# 3 game script: regress scaled error on team margin error, per stat
mg=D[D.cat=='margin'].set_index(['W','ga','gh'])
def merr(r):
    g=mg.loc[(r.W,r.ga,r.gh)];s=1 if r.tm==r.gh else -1;return s*(g.act-g.pred)
X['merr']=X.apply(lambda r:merr(r) if isinstance(r.tm,str) else np.nan,axis=1)
sc={};X['err_script']=X.err
for c in CATS:
    x=X[(X.cat==c)&X.merr.notna()]
    if len(x)<10: continue
    b=np.polyfit(x.merr,x.err,1);fit=np.polyval(b,x.merr)
    sc[c]=dict(slope=b[0],r2=1-((x.err-fit)**2).sum()/((x.err-x.err.mean())**2).sum(),n=len(x));X.loc[x.index,'err_script']=x.err-(fit-x.err.mean())
res['game script (perfect margin, linear)']=S(mae(X,'err_script'))
# 4 role change: snap share in the game vs prior games
SN=bt.SN;SN=SN.assign(g=SN.pfr_player_id.map({v:k for k,v in bt.g2p.items() if isinstance(v,str)}))
sp=SN.groupby(['g','week']).offense_pct.max()
def role(r):
    if not isinstance(r.gid,str) or r.gid not in sp.index.get_level_values(0): return np.nan
    s=sp.loc[r.gid];prev=s[s.index<r.W];cur=s.get(r.W,np.nan)
    return cur-prev.mean() if len(prev) and cur==cur else np.nan
X['dsnap']=X.apply(role,axis=1);X['rolechg']=X.dsnap.abs()>=0.15
# 5 own-median oracle
O=oracle2.oracle(D);Ox=sc2.pub(O).copy();res['own-median oracle (irreducible floor)']=S(mae(Ox,'err'))
out['S']={k:v for k,v in res.items()};out['share_removed']={k:(Sb-v)/Sb for k,v in res.items()}
# decomposition of player/team yards error into volume vs efficiency parts (sum of squares share)
dec={}
for c in ('pass yds','rush yds','rec yds','receptions','completions','team points','team total yards'):
    x=X[(X.cat==c)&X.vol_part.notna()&X.eff_part.notna()]
    if not len(x): continue
    v2,e2=(x.vol_part**2).sum(),(x.eff_part**2).sum()
    dec[c]=dict(n=len(x),vol_share=v2/(v2+e2),mean_abs_vol=x.vol_part.abs().mean(),mean_abs_eff=x.eff_part.abs().mean(),vol_bias=x.vol_part.mean(),eff_bias=x.eff_part.mean())
out['decomp']=dec;out['script']=sc
# biases by group (mean signed scaled error)
X['home']=np.where(X.tm==X.gh,'home',np.where(X.tm==X.ga,'away',''))
pm=D[D.cat=='margin'].set_index(['W','ga','gh']).pred
X['tmarg']=X.apply(lambda r:(pm.loc[(r.W,r.ga,r.gh)]*(1 if r.tm==r.gh else -1)) if isinstance(r.tm,str) else np.nan,axis=1)
X['fav']=np.where(X.tmarg>0,'favorite',np.where(X.tmarg<0,'underdog',''))
X['mbucket']=pd.cut(X.tmarg.abs(),[-0.01,3,7,30],labels=['0-3','3-7','7+'])
grp={}
for g in ('home','fav','mbucket'):
    grp[g]=X[X[g].astype(str)!=''].pivot_table(index='cat',columns=g,values='e',aggfunc='mean',observed=True).round(3).to_dict()
grp['stat']=X.groupby('cat').agg(bias=('err','mean'),bias_scaled=('e','mean'),n=('e','size')).round(3).to_dict()
tb=X[X.tm.notna()].groupby('tm').e.mean().sort_values();grp['team_worst']=tb.head(5).round(3).to_dict();grp['team_worst_over']=tb.tail(5).round(3).to_dict()
out['bias']=grp
rc=X[X.dsnap.notna()];out['role']=dict(n=len(rc),n_chg=int(rc.rolechg.sum()),mae_chg=float(rc[rc.rolechg].e.abs().mean()),mae_same=float(rc[~rc.rolechg].e.abs().mean()),err_share=float(rc[rc.rolechg].e.abs().sum()/rc.e.abs().sum()),
                  bias_up=float(rc[rc.dsnap>=0.15].e.mean()),bias_down=float(rc[rc.dsnap<=-0.15].e.mean()))
dnp=D[D.cat=='DNP'];out['late_scratch']=dict(projected_but_dnp=len(dnp))
# unprojected players with real volume
un=[]
for (w,t),g in D[D.tm.notna()&D.gid.notna()].groupby(['W','tm']):
    proj=set(g.gid);a=tg.loc[w] if w in tg.index.get_level_values(0) else None
    if a is None or t not in a.index.get_level_values(0): continue
    at=a.loc[t];un.append(dict(W=w,tm=t,tgt_unproj=float(at[~at.index.isin(proj)].sum()),tgt_all=float(at.sum())))
U=pd.DataFrame(un);out['unprojected_target_share']=float(U.tgt_unproj.sum()/U.tgt_all.sum())
# spread of scaled error per stat
out['spread']={c:dict(sd=float(X[X.cat==c].e.std()),iqr=float(X[X.cat==c].e.quantile(.75)-X[X.cat==c].e.quantile(.25)),mae=float(X[X.cat==c].e.abs().mean())) for c in CATS}
X.to_pickle(R+f'VA_{lab}.pkl');json.dump(out,open(R+f'VA_{lab}.json','w'),indent=1,default=float)
print(json.dumps({k:out[k] for k in ('S_base','share_removed','decomp','script','role','late_scratch','unprojected_target_share')},indent=1,default=lambda v:round(float(v),3)))
print(json.dumps(out['bias'],indent=0,default=float)[:3000])
