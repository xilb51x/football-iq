"""Oracle ceilings (in-sample, Oct 20 2026): replace every published projection with the player's / team's OWN 2026 median of that stat
over all his weeks 1-6 (including the game being scored), then score both measures exactly like the model. This is a best case no
pre-game model can reach; it shows how much of each stat is pure game-to-game noise."""
import os,sys;os.environ.setdefault('BT_PBP','/workspace/football/backtest/w6data/all_w6.pkl')
sys.path.insert(0,'/workspace/football/backtest');import ev,bt,sc2,pandas as pd,numpy as np
def oracle(D):
    acts={};SCH=bt.SCH
    for W in range(1,7):
        A,_=ev.actual(W)
        for k,v in A.items(): acts.setdefault(k,[]).append(v)
    pts={}
    for r in SCH[SCH.week<=6].itertuples():
        if pd.isna(r.home_score): continue
        pts.setdefault(r.home_team,[]).append(r.home_score);pts.setdefault(r.away_team,[]).append(r.away_score)
    med={k:np.median(v) for k,v in acts.items()};pm={t:np.median(v) for t,v in pts.items()}
    O=D.copy()
    def f(r):
        if r['cat']=='team points': return pm[r.tm]
        if r['cat'] in('team sacks','team total yards'): return med.get((r.tm,r['cat']),np.nan)
        if r['cat']=='margin': return pm[r.gh]-pm[r.ga]
        if r['cat']=='total': return pm[r.gh]+pm[r.ga]
        if r['cat']=='winner': return np.sign(pm[r.gh]-pm[r.ga])
        return med.get((r.tm,r.gid,r['cat']),np.nan)
    O['pred']=O.apply(f,axis=1);O['err']=O.pred-O.act
    m=O.cat.isin(ev.TOL)&(O.cat!='winner');O.loc[m,'hit']=(O.loc[m,'err'].abs()<=O.loc[m,'cat'].map(ev.TOL)).astype(float)
    w=O.cat=='winner';O.loc[w,'hit']=np.where(O.loc[w,'act']==0,np.nan,(O.loc[w,'pred']==O.loc[w,'act']).astype(float))
    return O
if __name__=='__main__':
    D=pd.read_pickle(sys.argv[1]);O=oracle(D);O.to_pickle('/workspace/football/backtest/r2/D_oracle.pkl')
    for k,v in sc2.sets(O).items(): print(k,{a:(round(b,4) if isinstance(b,float) else b) for a,b in sc2.summary(v).items()})
