#!/usr/bin/env python3
"""R19-03 opponent pass-defense scaling (extends held R16-05a/05d). Walk-forward: defense factors from 2026 pbp weeks < line week only.
 QB pass yds/completions: opp (pass yds allowed per dropback, completions per attempt) / league, shrunk with K dropbacks/attempts of league prior.
 WR/TE rec yds, receptions, rush+rec yds: opp rec yds per target (receptions per target) allowed to that position / league, K targets prior.
 candidate pred = pred * f^gamma.  Ceiling (both arms) = triplet sqrt family pred + z*sqrt(pred*s) with live z.
 gamma and K picked on TUNE (W2-4) by MAE; KEEP = MAE <= control on every held-out set (W5-6, W7, W8, W10TNF) and lower pooled,
 and ceiling coverage not below control on any held-out set."""
import sys,json,itertools,numpy as np,pandas as pd
sys.path.insert(0,'.');from r19_lib import *;from r19_data import lines,SETS
c=con();L=lines(c)
Z=json.load(open('/workspace/football/model_flags.json'))['publish_triplet']['z']
p=c.execute("""select week,defteam,posteam,qb_dropback,pass_attempt,complete_pass,sack,yards_gained,receiver_player_id,pass_touchdown
               from pbp where season=2026 and season_type='REG' and play_type in ('pass','run','no_play') and coalesce(two_point_attempt,0)=0""").df()
pl=pd.read_csv('/workspace/football/players.csv',low_memory=False,usecols=['gsis_id','position']).dropna().set_index('gsis_id').position.to_dict()
p['rpos']=p.receiver_player_id.map(pl)
db=p[p.qb_dropback==1];tg=p[(p.pass_attempt==1)&(p.sack!=1)&p.receiver_player_id.notna()]
def rates(w):
    d=db[db.week<w];t=tg[tg.week<w]
    D=d.groupby('defteam').agg(n=('qb_dropback','size'),yds=('yards_gained','sum'));A=d[d.pass_attempt==1].groupby('defteam').agg(na=('pass_attempt','size'),cmp=('complete_pass','sum'))
    T=t.groupby(['defteam','rpos']).agg(nt=('complete_pass','size'),ry=('yards_gained','sum'),rc=('complete_pass','sum'))
    lg=dict(ypd=d.yards_gained.sum()/max(len(d),1),cpa=d[d.pass_attempt==1].complete_pass.mean())
    lt=t.groupby('rpos').agg(nt=('complete_pass','size'),ry=('yards_gained','sum'),rc=('complete_pass','sum'))
    return D.join(A),T,lg,lt
CACHE={w:rates(w) for w in sorted(L.w.unique())}
def factor(r,K):
    D,T,lg,lt=CACHE[r.w];cat=r['cat']
    if r.pos=='QB' and cat in ('pass yds','completions'):
        if r.opp not in D.index: return 1.0
        x=D.loc[r.opp]
        if cat=='pass yds': return ((x.yds+K*lg['ypd'])/(x.n+K))/lg['ypd']
        return ((x.cmp+K*lg['cpa'])/(x.na+K))/lg['cpa']
    if r.pos in ('WR','TE') and cat in ('rec yds','receptions','rush+rec yds'):
        if r.pos not in lt.index: return 1.0
        l=lt.loc[r.pos];col='rc' if cat=='receptions' else 'ry';lr=l[col]/l.nt
        x=T.loc[(r.opp,r.pos)] if (r.opp,r.pos) in T.index else None
        n=0 if x is None else x.nt;v=0 if x is None else x[col]
        return ((v+K*lr)/(n+K))/lr
    return np.nan
CATS=['pass yds','completions','rec yds','receptions','rush+rec yds']
L=L[L.cat.isin(CATS)].copy()
def ceil(pred,cat): s=1 if cat in ('completions','receptions') else 10;return pred+Z[cat]*np.sqrt(max(pred,0)*s)
FC={}
def evaluate(g,K):
    if K not in FC: FC[K]=L.apply(lambda r:factor(r,K),axis=1)
    f=FC[K];m=f.notna();X=L[m].copy();X['cand']=X.pred*f[m]**g
    X['cc']=[ceil(a,b) for a,b in zip(X.pred,X.cat)];X['ce']=[ceil(a,b) for a,b in zip(X.cand,X.cat)]
    return X
out=[];best={}
for cat in CATS:
    res=[]
    for K,g in itertools.product([50,150,400],[.5,1.0,1.5]):
        X=evaluate(g,K);X=X[X.cat==cat];t=X[X.set=='TUNE']
        res.append((float((t.cand-t.act).abs().mean()-(t.pred-t.act).abs().mean()),K,g))
    d,K,g=min(res);best[cat]=(K,g)
    X=evaluate(g,K);X=X[X.cat==cat];row=dict(cat=cat,K=K,gamma=g,tune_dMAE=round(d,3));ok=True;bet=False;cov_ok=True
    for s in SETS:
        x=X[X.set==s]
        if not len(x): continue
        mc=(x.pred-x.act).abs().mean();mn=(x.cand-x.act).abs().mean();cc=(x.act<=x.cc).mean();cn=(x.act<=x.ce).mean()
        row[s]=f"n{len(x)} MAE {mc:.2f}->{mn:.2f} ceilcov {cc:.3f}->{cn:.3f}"
        if s!='TUNE': ok&=mn<=mc+1e-9;bet|=mn<mc-1e-9;cov_ok&=cn>=cc-1e-9
    H=X[X.set!='TUNE'];row['heldout_MAE']=f"{(H.pred-H.act).abs().mean():.3f}->{(H.cand-H.act).abs().mean():.3f}";row['heldout_ceilcov']=f"{(H.act<=H.cc).mean():.3f}->{(H.act<=H.ce).mean():.3f}"
    row['KEEP']=bool(ok and bet and cov_ok);out.append(row);print(json.dumps(row))
X=pd.concat([evaluate(best[c][1],best[c][0]).query('cat==@c') for c in CATS]);print(X[(X.w==10)][['who','pos','opp','cat','pred','cand','cc','ce','act']].round(1).to_string(index=False))
pd.DataFrame(out).to_csv('r19_passdef.csv',index=False);json.dump(dict(best=best,rows=out),open('r19_passdef.json','w'),indent=1)
