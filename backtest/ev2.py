"""Refinement round 2+ harness (Oct 20 2026): walk-forward eval on all 77 games of weeks 2-6 with game ids,
standard-rung side-of-line scoring, longest-reception (Monday floor) check, and oracle ceilings."""
import os,sys,inspect,json
os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl')
sys.path.insert(0,'/workspace/football/backtest');import bt,ev,pandas as pd,numpy as np
TOL=ev.TOL
src=inspect.getsource(ev.evaluate)
src=src.replace("rows.append(dict(W=W,","rows.append(dict(ga=a,gh=h,W=W,")
for c in ("cat='team points'","cat=st,pred=V['out']","cat='rush yds',pred=V['qrush']","cat='DNP'","cat=st,pred=r[st][1]","cat='team sacks'","cat='team total yards'"):
    src=src.replace(f"rows.append(dict(ga=a,gh=h,W=W,{c}",f"rows.append(dict(ga=a,gh=h,tm=t,W=W,{c}")
src=src.replace("who=bt.g2n.get(q,q)","gid=q,who=bt.g2n.get(q,q)").replace("who=bt.g2n.get(gid,gid)","gid=gid,who=bt.g2n.get(gid,gid)")
src=src.replace("cat='team points',pred=T['score'],","cat='team points',pred=T['score'],vol=T['V']['plays'],")
src=src.replace("blank=blank(st,r,lead,not lead),","blank=blank(st,r,lead,not lead),tgt=r.get('_tgt'),")
ns=dict(ev.__dict__);exec(src,ns);_evaluate=ns['evaluate']
BASE=dict(pick='b',ypa_lgf=1.0,shrink=0.3,team_k=2,home=2.0,ypa_w=0.25,adj={'pace','rest'},opp_k=3)
K1={"home":1.5,"trail_x":0.003,"recy":True}
def params(ch):
    p=dict(bt.DEF);p.update(BASE);p.update(K1);ch=dict(ch)
    if 'adj' in ch: ch['adj']=set(ch['adj'])
    p.update(ch);return p
def longest(D):
    """Longest reception line as thresholds.py builds it (median 2026 per-game longest, n>=3 games with a catch, opponent explosive-adjusted,
    published when projected receptions >= 2.5), raw vs with the Monday floor (never below average catch, rounded up to 5)."""
    PB=bt.PB;rows=[]
    rc=D[(D.cat=='receptions')].set_index(['W','tm','gid']).pred;ry=D[(D.cat=='rec yds')].set_index(['W','tm','gid']).pred
    for W in sorted(D.W.unique()):
        P=PB[PB.week<W];c=P[(P.complete_pass==1)&P.receiver_player_id.notna()]
        lg=c.groupby(['receiver_player_id','week']).receiving_yards.max().groupby(level=0).agg(['median','size'])
        pa=P[P.pass_attempt==1];ex=(pa.yards_gained>=20).groupby(pa.defteam).mean();LGp=(pa.yards_gained>=20).mean()
        cur=PB[(PB.week==W)&(PB.complete_pass==1)].groupby('receiver_player_id').receiving_yards.max()
        for (w,t,g),r in rc[rc.index.get_level_values(0)==W].items():
            if r<2.5 or g not in lg.index or lg.loc[g,'size']<3: continue
            sub=D[(D.W==W)&(D.tm==t)].iloc[0];o=sub.gh if sub.ga==t else sub.ga
            raw=int(5*round(lg.loc[g,'median']*(1+0.5*(ex.get(o,LGp)/LGp-1))/5))
            y=ry.get((w,t,g),np.nan);avg=max(y/r, (5*round(y/5))/max(1,round(r))) if r>0 and y==y else 0
            fl=max(raw,int(5*np.ceil(avg/5-1e-9)))
            rows.append(dict(W=W,tm=t,gid=g,who=bt.g2n.get(g,g),raw=raw,floor=fl,act=float(cur.get(g,0))))
    return pd.DataFrame(rows)
def evaluate(ch,weeks=(2,3,4,5,6,'6n')):
    p=params(ch);D=pd.concat([_evaluate([w],p) for w in weeks],ignore_index=True)
    D.loc[D.blank=='minor','blank']=''  # minor-role receivers published (Week 6 review change)
    return D
if __name__=='__main__':
    lab=sys.argv[1];ch=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
    D=evaluate(ch);os.makedirs('/workspace/football/backtest/r2',exist_ok=True)
    D.to_pickle(f'/workspace/football/backtest/r2/D_{lab}.pkl');print('done',lab,len(D))
