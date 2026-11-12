"""Round 5: walk-forward historical test of home/venue/H2H signals on nflverse schedules (no market columns used).
Baseline = Elo-style margin/points ratings updated game by game (only results before kickoff), season carryover; params tuned on 2005-2014 only."""
import pandas as pd,numpy as np,sys,json
S=pd.read_csv('/workspace/fb_improve/sched.csv')
S=S[S.home_score.notna()&(S.season>=2002)].copy()
S['dt']=pd.to_datetime(S.gameday+' '+S.gametime.fillna('13:00'))
S=S.sort_values(['dt','game_id']).reset_index(drop=True)
S['neu']=S.location.eq('Neutral')
S['margin']=S.home_score-S.away_score;S['tot']=S.home_score+S.away_score
def run(K=0.06,KP=0.05,C=0.67,hwin=3):
    r={};o={};d={};last={};mu=44.0;out=[]
    hfa_hist=[]  # (season, residual-free home margin estimate)
    for i,g in S.iterrows():
        h,a,sn=g.home_team,g.away_team,g.season
        for t in (h,a):
            if last.get(t)!=sn:
                r[t]=r.get(t,0)*C;o[t]=o.get(t,0)*C;d[t]=d.get(t,0)*C;last[t]=sn
        prior=[x for x in hfa_hist if sn-hwin<=x[0]<sn]
        hfa=np.mean([x[1] for x in prior]) if prior else 2.5
        hf=0 if g.neu else hfa
        pm=r[h]-r[a]+hf
        ph=mu/2+o[h]-d[a]+hf/2;pa=mu/2+o[a]-d[h]-hf/2
        out.append((pm,ph+pa,hf,r[h],r[a]))
        e=g.margin-pm;r[h]+=K*e;r[a]-=K*e
        eh=g.home_score-ph;ea=g.away_score-pa
        o[h]+=KP*eh;d[a]-=KP*eh;o[a]+=KP*ea;d[h]-=KP*ea
        mu+=0.004*(g.tot-mu)
        if not g.neu: hfa_hist.append((sn,g.margin-(r[h]-r[a]-K*e*2)))  # approx rating-free home margin
    X=S.copy();X[['pm','pt','hf','rh','ra']]=pd.DataFrame(out,index=S.index);X['em']=X.margin-X.pm;X['et']=X.tot-X.pt
    return X
if __name__=='__main__':
    best=None
    for K in (0.04,0.06,0.08,0.1):
        for KP in (0.03,0.05,0.08):
            X=run(K,KP);t=X[(X.season>=2005)&(X.season<=2014)]
            v=(t.em.abs().mean(),t.et.abs().mean());print(K,KP,round(v[0],3),round(v[1],3))
            if best is None or v[0]+v[1]<best[0]: best=(v[0]+v[1],K,KP)
    print('best',best);X=run(best[1],best[2]);X.to_pickle('X.pkl')
    e=X[X.season>=2015];print('eval 2015-2026 MAE margin',e.em.abs().mean(),'total',e.et.abs().mean(),'n',len(e))
    print(e.groupby('season')[['em','et']].agg(lambda z:z.abs().mean()).round(2))
