# R11 harness: (a) injury-return/status flags as floor tier or floor multiplier on all graded 2026 lines (wk2-7, injury report incl. wk7);
# (b) stable-role P(hit) tiers trained 2013-2025 (snap era) with simulated floors, threshold fixed from history, applied OOT to 2026 lines.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
P=pd.read_pickle('P11.pkl')
CAT={'receptions':'receptions','rec yds':'receiving_yards','rush yds':'rushing_yards','rush+rec yds':'ryds'}
L=pd.read_csv('../triplet_backtest_lines_20261026.csv');L=L[L.cat.isin(CAT)].copy();L['week']=L.wk.str.extract(r'(\d+)')[0].astype(int)
L['S']=np.where(L.SET.str.startswith('W7 '),'PUB',L.SET)
SETS=['TUNE','HOLD','W6','W7','PNO','W7E','LATE','PUB']
cols=['player_display_name','team','week','missed','ret1','ret2_3','ret4','g2back','inj_q','inj_d','dnp_any','L_snap','L_snap_sd','L_snap_trend','sameqb','sh_rz_tgt','sh_rz_car','cyear','tsh_sd','ng8','mate_out','returning','cold','windy','dome','tpm','home','dvp']+[c for c in P if c[:2] in('E_','SD','Q1','MN','Z_')]
N=P[P.season==2026][cols].drop_duplicates(['player_display_name','team','week'])
L=L.merge(N,left_on=['who','tm','week'],right_on=['player_display_name','team','week'],how='left')
print('match',L.player_display_name.notna().mean().round(3),' snap avail',L.L_snap.notna().mean().round(3))
print('\n(a) injury/return flags on 2026 lines: floor hit flagged vs rest')
for f in ['ret1','ret2_3','ret4','g2back','inj_q','dnp_any']:
    m=L[f].fillna(False).astype(bool);print(f'  {f:8s} n={m.sum():3d} hit={L[m].floor_hit.mean():.3f} rest={L[~m].floor_hit.mean():.3f}')
anyr=(L.missed.fillna(0)>=1)|L.inj_q.fillna(False).astype(bool)
print(f'  any (missed>=1 or Q) n={anyr.sum()} hit={L[anyr].floor_hit.mean():.3f} rest={L[~anyr].floor_hit.mean():.3f}')
E=pd.read_csv('features11_controlled.csv').set_index(['stat','feat'])
res=[]
for cat,s in CAT.items():
    d=L[L.cat==cat].copy();mult=np.ones(len(d))
    for f in ['ret1','ret2_3','ret4','inj_q']:
        try: r=E.loc[(s,f)]
        except KeyError: continue
        if r.verdict=='REAL': mult*=np.where(d[f].fillna(False).astype(bool),1+r.eff,1)
    f2=np.asarray(d.floor*mult); f2=np.floor(f2) if cat=="receptions" else f2
    p2=np.asarray(d.pred*mult)
    for S_ in SETS:
        x=d[d.S==S_]
        if len(x)==0: continue
        k=x.index
        res.append(dict(cat=cat,set=S_,n=len(x),flagged=int((mult[d.index.get_indexer(k)]<1).sum()),hit=x.floor_hit.mean(),hit_mult=(x.act>=f2[d.index.get_indexer(k)]).mean(),
                        mae=(x.pred-x.act).abs().mean(),mae_mult=(p2[d.index.get_indexer(k)]-x.act).abs().mean(),excl_hit=x[mult[d.index.get_indexer(k)]==1].floor_hit.mean()))
R=pd.DataFrame(res);print(R.round(3).to_string())
R.round(4).to_csv('harness11_injury.csv',index=False)
# (b) stable-role tiers
def feats(D,s,floor,E):
    r=floor/E
    return pd.DataFrame({'r':r,'r2':r**2,'logE':np.log(E),'cv':(D['SD_'+s]/E).fillna(.5).values,'z':D['Z_'+s].fillna(0).values,
      'q1r':(D['Q1_'+s]/E).values-r,'mnr':(D['MN_'+s]/E).values-r,'tsd':D.tsh_sd.fillna(.1).values,'ng':D.ng8.values,
      'snap':D.L_snap.fillna(.6).values,'snapsd':D.L_snap_sd.fillna(.1).values,'snaptr':D.L_snap_trend.fillna(0).values,'snapna':D.L_snap.isna().astype(float).values,
      'sameqb':np.log1p(D.sameqb.fillna(0).clip(upper=16).values),'r1':D.ret1.fillna(False).astype(float).values,'r2p':(D.missed.fillna(0)>=2).astype(float).values,
      'q':D.inj_q.fillna(False).astype(float).values,'dnp':D.dnp_any.fillna(False).astype(float).values,'rz':D.sh_rz_tgt.fillna(0).values,'rzc':D.sh_rz_car.fillna(0).values,
      'mate':D.mate_out.fillna(False).astype(float).values,'tpm':D.tpm.fillna(0).values/7,'home':D.home.values})
rng=np.random.default_rng(0);tiers=[]
H0=P[P.season.between(2013,2025)]
for cat,s in CAT.items():
    Lc=L[(L.cat==cat)&L['E_'+s].notna()&(L['E_'+s]>0)].copy();rat=(Lc.floor/Lc['E_'+s]).clip(0,1.5).values
    H=H0[H0['E_'+s].notna()&(H0['E_'+s]>=max(.5,np.percentile(Lc['E_'+s],5)))&H0.position.isin(Lc.pos.unique())].copy()
    fl=rat[rng.integers(0,len(rat),len(H))]*H['E_'+s].values
    if cat=='receptions': fl=np.floor(fl)
    Fh=feats(H,s,fl,H['E_'+s].values);yh=(H[s].values>=fl).astype(int)
    vh=H.season.values>=2023  # history validation for threshold: fit <=2022, pick thr on 2023-25
    for mname,M in [('logit',lambda:LogisticRegression(C=1,max_iter=3000)),('gbm',lambda:HistGradientBoostingClassifier(max_iter=300,learning_rate=.05,max_leaf_nodes=31))]:
        m=M().fit(Fh.values[~vh],yh[~vh]);pv=m.predict_proba(Fh.values[vh])[:,1]
        thr=next((t for t in np.arange(.5,.995,.005) if yh[vh][pv>=t].mean()>=.93),.995);covh=(pv>=thr).mean()
        m=M().fit(Fh.values,yh)
        Fl=feats(Lc,s,Lc.floor.values,Lc['E_'+s].values);Lc['p']=m.predict_proba(Fl.values)[:,1]
        for rule,hi in [(f'hist_thr{thr:.3f}',Lc.p>=thr)]+[(f'top{int(q*100)}%',Lc.p>=Lc.p.quantile(1-q)) for q in (.3,.4,.5)]:
            per={S_:(round(Lc[(Lc.S==S_)&hi].floor_hit.mean(),3),int(((Lc.S==S_)&hi).sum()),int((Lc.S==S_).sum())) for S_ in SETS if (Lc.S==S_).any()}
            ok=all(v[0]>=.90 for v in per.values() if v[1]>0)
            tiers.append(dict(cat=cat,model=mname,rule=rule,hist_cov=round(covh,3) if 'hist' in rule else None,cover=round(hi.mean(),3),hit=round(Lc[hi].floor_hit.mean(),3),rest=round(Lc[~hi].floor_hit.mean(),3),all_sets_90=ok,per_set=per))
        Lc[['wk','S','game','who','cat','floor','pred','act','floor_hit','p']].to_csv(f'tier11_{s}_{mname}.csv',index=False)
T=pd.DataFrame(tiers);pd.set_option('display.width',400);pd.set_option('display.max_colwidth',300);print(T.to_string());T.to_csv('tiers11.csv',index=False)
