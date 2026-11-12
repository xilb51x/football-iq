"""R16 test 4: calibrated anytime-TD probabilities. Base = R11 walk-forward 'full' logit p (td_oot_logit.pkl, the live td_live.py model).
Calibrators fit only on seasons < test season (OOT p from earlier seasons): isotonic (all / by position), Platt on logit(p) (all / by position).
KEEP: Brier and log-loss <= base on every season 2022-25 and every 2026 test week (W5, W6, W7), better pooled; also the p>=.50 label hit rate."""
import numpy as np,pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
T=pd.read_pickle('../improve_round11_20261026/td_oot_logit.pkl')[['game_id','pid','season','week','position','display_name','y','p']].dropna(subset=['y','p'])
T['pos']=T.position.where(T.position.isin(['RB','WR','TE','QB']),'OTH')
eps=1e-4
def ll(y,p): p=np.clip(p,eps,1-eps);return float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p)))
def br(y,p): return float(np.mean((y-p)**2))
lg=lambda p:np.log(np.clip(p,eps,1-eps)/(1-np.clip(p,eps,1-eps)))
def fit_apply(tr,te,kind,bypos):
    out=np.full(len(te),np.nan);groups=[None] if not bypos else te.pos.unique()
    for g in groups:
        a=tr if g is None else tr[tr.pos==g];b=np.ones(len(te),bool) if g is None else (te.pos==g).values
        if len(a)<300: a=tr
        if kind=='iso': m=IsotonicRegression(out_of_bounds='clip',y_min=.001,y_max=.999).fit(a.p,a.y);out[b]=m.predict(te.p[b])
        else: m=LogisticRegression(C=1e6).fit(lg(a.p.values)[:,None],a.y);out[b]=m.predict_proba(lg(te.p[b].values)[:,None])[:,1]
    return out
rows=[];C=[('iso',False),('iso',True),('platt',False),('platt',True)]
for s in (2022,2023,2024,2025,2026):
    tr=T[(T.season<s)&(T.season>=2015)];te=T[T.season==s].copy()
    for kind,bp in C: te[f'{kind}{"_pos" if bp else ""}']=fit_apply(tr,te,kind,bp)
    sets={str(s):te} if s<2026 else {f'2026 W{w}':te[te.week==w] for w in (5,6,7)}|{'2026 W1-7':te}
    for nm,x in sets.items():
        r=dict(set=nm,n=len(x),base_br=br(x.y,x.p),base_ll=ll(x.y,x.p),mean_p=x.p.mean(),rate=x.y.mean(),
               base_50=f'{int(x.y[x.p>=.5].sum())}/{int((x.p>=.5).sum())}')
        for kind,bp in C:
            k=f'{kind}{"_pos" if bp else ""}';q=x[k]
            r[k+'_br']=br(x.y,q);r[k+'_ll']=ll(x.y,q);r[k+'_50']=f'{int(x.y[q>=.5].sum())}/{int((q>=.5).sum())}'
        rows.append(r)
R=pd.DataFrame(rows);pd.set_option('display.width',250)
print(R[['set','n','rate','mean_p','base_br','iso_br','iso_pos_br','platt_br','platt_pos_br','base_ll','iso_ll','iso_pos_ll','platt_ll','platt_pos_ll']].round(4).to_string(index=False))
print(R[['set','base_50','iso_50','iso_pos_50','platt_50','platt_pos_50']].to_string(index=False))
ev=R[R.set!='2026 W1-7']
for kind,bp in C:
    k=f'{kind}{"_pos" if bp else ""}'
    ok=bool(((ev[k+'_br']<=ev.base_br+1e-12)&(ev[k+'_ll']<=ev.base_ll+1e-12)).all() and (ev[k+'_br']<ev.base_br).any())
    print(f'R16-06 TD calibration {k}: PASS={ok}  sets better Brier {int((ev[k+"_br"]<ev.base_br).sum())}/{len(ev)}, log-loss {int((ev[k+"_ll"]<ev.base_ll).sum())}/{len(ev)}')
R.to_pickle('t4.pkl')
