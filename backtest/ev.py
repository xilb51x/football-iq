import pandas as pd,numpy as np,sys,json,os
sys.path.insert(0,'/workspace/football/backtest');import bt
from bt import PB,SCH
TOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1,'team sacks':1,'team total yards':40,'team points':4,'margin':7,'total':7}
def actual(W):
    g=PB[PB.week==W];A={}
    pa=g[(g.pass_attempt==1)&(g.sack!=1)]
    for (t,q),x in pa.groupby(['posteam','passer_player_id']): A[(t,q,'pass att')]=len(x);A[(t,q,'completions')]=x.complete_pass.sum();A[(t,q,'pass yds')]=x.passing_yards.fillna(0).sum()
    r=g[g.rush_attempt==1]
    for (t,q),x in r.groupby(['posteam','rusher_player_id']): A[(t,q,'rush att')]=len(x);A[(t,q,'rush yds')]=x.rushing_yards.fillna(0).sum()
    rc=g[(g.pass_attempt==1)&g.receiver_player_id.notna()]
    for (t,q),x in rc.groupby(['posteam','receiver_player_id']): A[(t,q,'receptions')]=x.complete_pass.sum();A[(t,q,'rec yds')]=x.receiving_yards.fillna(0).sum()
    pr=g[g.play_type.isin(['pass','run'])]
    for t,x in pr.groupby('posteam'): A[(t,'team total yards')]=x.yards_gained.fillna(0).sum()
    for t,x in g.groupby('defteam'): A[(t,'team sacks')]=x.sack.fillna(0).sum()
    played=set(zip(g.posteam,g.passer_player_id))|set(zip(g.posteam,g.rusher_player_id))|set(zip(g.posteam,g.receiver_player_id))
    return A,played
def games(W):
    s=SCH[(SCH.week==W)&SCH.home_score.notna()];return [(r.away_team,r.home_team) for r in s.itertuples()],s
def blank(st,r,lead,tag_trail):
    """same blank rules as thresholds.py"""
    n=r['_n']
    if n<3: return 'n<3'
    rel=lambda k:(r[k][1]-r[k][0])/max(r[k][1],.01)
    if st in('rush att','rush yds'):
        if r['rush att'][1]<4: return 'cop'
        if tag_trail and rel('rush yds')>0.5: return 'trail'
        if st=='rush yds' and rel('rush yds')>0.8: return 'vol'
    if st in('receptions','rec yds'):
        if r['receptions'][1]<1.5: return 'minor'
        if st=='rec yds':
            if rel('rec yds')>0.8: return 'vol'
            y=r['rec yds'][1]/max(r['receptions'][1],.01)
            if y<3 or y>17: return 'ypc'
    return ''
def evaluate(weeks,p,label=''):
    rows=[]
    for W in weeks:
        if W==6: gl=[('SEA','DEN')];s=SCH[(SCH.week==6)&(SCH.away_team=='SEA')]
        elif W=='6n':
            s=SCH[(SCH.week==6)&(SCH.away_team!='SEA')];gl=[(r.away_team,r.home_team) for r in s.itertuples()];W=6
        else: gl,s=games(W)
        A,played=actual(W);res=bt.run(W,gl,p)
        for g in res:
            a,h=g['a'],g['h'];sr=s[(s.away_team==a)&(s.home_team==h)].iloc[0];act={a:sr.away_score,h:sr.home_score}
            if pd.isna(act[a]):
                gg=PB[(PB.week==W)&(PB.away_team==a)];act={a:gg.total_away_score.max(),h:gg.total_home_score.max()}
            pm=g['margin'];am=act[h]-act[a]
            rows.append(dict(W=W,cat='winner',pred=np.sign(pm),act=np.sign(am),hit=float(np.sign(pm)==np.sign(am)) if am!=0 else np.nan,blank=''))
            rows.append(dict(W=W,cat='margin',pred=pm,act=am,blank=''));pt=sum(g['T'][t]['score'] for t in(a,h));rows.append(dict(W=W,cat='total',pred=pt,act=act[a]+act[h],blank=''))
            for t in (a,h):
                T=g['T'][t];o=T['o'];lead=(pm if t==h else -pm)>0
                rows.append(dict(W=W,cat='team points',pred=T['score'],act=act[t],blank=''))
                rows.append(dict(W=W,cat='team sacks',pred=T['sacks_def'],act=A.get((t,'team sacks'),0),blank=''))
                rows.append(dict(W=W,cat='team total yards',pred=T['tyds'],act=A.get((t,'team total yards'),0),blank=''))
                q=T['q'];V=T['V']
                for st in('pass att','completions','pass yds'):
                    rows.append(dict(W=W,cat=st,pred=V['out'][st][1],act=A.get((t,q,st),0),blank='qb n<3' if V['nq']<3 else '',who=bt.g2n.get(q,q),new=T['new']))
                if V['qrush']: rows.append(dict(W=W,cat='rush yds',pred=V['qrush'][0][1],act=A.get((t,q,'rush yds'),0),blank='qb n<3' if V['nq']<3 else '',who=bt.g2n.get(q,q),qb=True))
                for gid,r in T['rows'].items():
                    if (t,gid) not in played: rows.append(dict(W=W,cat='DNP',pred=0,act=0,blank='',who=bt.g2n.get(gid,gid)));continue
                    for st in('rush att','rush yds','receptions','rec yds'):
                        if st in r: rows.append(dict(W=W,cat=st,pred=r[st][1],act=A.get((t,gid,st),0),blank=blank(st,r,lead,not lead),who=bt.g2n.get(gid,gid),pos=r['_pos'],n=r['_n']))
    D=pd.DataFrame(rows)
    D['err']=D.pred-D.act
    m=D.cat.isin(TOL);D.loc[m,'hit']=(D.loc[m,'err'].abs()<=D.loc[m,'cat'].map(TOL)).astype(float)
    return D
def summary(D):
    out={}
    for c,x in D[D.cat!='DNP'].groupby('cat'):
        pub=x[x.blank=='']
        out[c]=dict(n=len(pub),hit=pub.hit.mean(),mae=pub.err.abs().mean() if c!='winner' else np.nan,bias=pub.err.mean() if c!='winner' else np.nan,
                    n_all=len(x),hit_all=x.hit.mean(),n_blank=int((x.blank!='').sum()),blank_miss=1-x[x.blank!=''].hit.mean() if (x.blank!='').any() else np.nan)
    return pd.DataFrame(out).T
if __name__=='__main__':
    p=dict(bt.DEF)
    for nm,wk in (('TUNE',[2,3,4]),('HOLD',[5,6])):
        D=evaluate(wk,p);print(nm);print(summary(D).round(3).to_string())
