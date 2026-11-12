import pandas as pd,numpy as np
from collections import defaultdict,deque
X=pd.read_pickle('X.pkl').reset_index(drop=True)
X['prime']=(X.gametime.fillna('13:00')>='19:00')|(~X.weekday.isin(['Sunday']))
X['tnf']=X.weekday.eq('Thursday')
# walk-forward features (strictly prior games; same-day games excluded via dt order + update after the whole timestamp group)
hres=defaultdict(list);rres=defaultdict(list);stad=defaultdict(list);pair={};seas_meet={}
F=defaultdict(list)
def shr(lst,sn,k,yrs=5):
    v=[e for s,e in lst if sn-yrs<=s<=sn]
    return (np.sum(v)/(len(v)+k)) if v else 0.0,len(v)
for dt,grp in X.groupby('dt',sort=True):
    for i,g in grp.iterrows():
        sn=g.season;h,a=g.home_team,g.away_team
        for k_ in (10,25,50,100):
            F[f'hres{k_}'].append((i,shr(hres[h],sn,k_)[0]));F[f'rres{k_}'].append((i,shr(rres[a],sn,k_)[0]))
            F[f'stot{k_}'].append((i,shr(stad[g.stadium_id],sn,k_)[0]))
        # H2H: last meeting in prior 2 seasons (incl. this season)
        pk=frozenset((h,a));lm=pair.get(pk)
        if lm and sn-lm['season']<=1:
            sgn=1 if lm['home']==h else -1
            same=(lm['hc']=={g.home_coach,g.away_coach}) and (lm['qb']=={g.home_qb_id,g.away_qb_id})
            F['h2h_m'].append((i,sgn*lm['em']));F['h2h_t'].append((i,lm['et']));F['h2h_m_same'].append((i,sgn*lm['em'] if same else 0));F['h2h_t_same'].append((i,lm['et'] if same else 0))
            rem=(lm['season']==sn) and g.div_game==1
            F['rematch'].append((i,1.0 if rem else 0));F['rem_m'].append((i,sgn*lm['em'] if rem else 0));F['rem_raw'].append((i,sgn*lm['margin'] if rem else 0))
        for f in ('h2h_m','h2h_t','h2h_m_same','h2h_t_same','rematch','rem_m','rem_raw'):
            if not F[f] or F[f][-1][0]!=i: F[f].append((i,0.0))
    for i,g in grp.iterrows():
        if not g.neu:
            hres[g.home_team].append((g.season,g.em));rres[g.away_team].append((g.season,g.em));stad[g.stadium_id].append((g.season,g.et))
        pair[frozenset((g.home_team,g.away_team))]=dict(season=g.season,home=g.home_team,em=g.em,et=g.et,margin=g.margin,hc={g.home_coach,g.away_coach},qb={g.home_qb_id,g.away_qb_id})
for f,v in F.items():
    s=pd.Series(dict(v));X[f]=s
X['dome']=X.roof.isin(['dome','closed']).astype(float);X['den']=(X.home_team.eq('DEN')&~X.neu).astype(float)
X['wind15']=(X.wind.fillna(0)>=15).astype(float)*(1-X.dome);X['cold']=(X.temp.fillna(60)<=32).astype(float)*(1-X.dome)
X['grass']=X.surface.str.strip().eq('grass').astype(float)
X['restd']=(X.home_rest-X.away_rest).clip(-7,7);X['hbye']=(X.home_rest>=10).astype(float);X['abye']=(X.away_rest>=10).astype(float)
X['primeH']=X.prime.astype(float)*(1-X.neu);X['tnfH']=X.tnf.astype(float)*(1-X.neu);X['divH']=X.div_game*(1-X.neu)
X.to_pickle('XF.pkl')
def test(y,feats,lab,first=2015,start=2005):
    E=X[X.season>=first];base=E[y].abs().mean();pr=[];coefs=[]
    for sn in sorted(E.season.unique()):
        T=X[(X.season>=start)&(X.season<sn)];A=np.c_[np.ones(len(T)),T[feats].values];b=np.linalg.lstsq(A,T[y].values,rcond=None)[0]
        V=X[X.season==sn];pr.append(pd.Series(V[y].values-np.c_[np.ones(len(V)),V[feats].values]@b,index=V.index));coefs.append(b)
    r=pd.concat(pr);d=r.abs().mean()-base
    ps=E.assign(r=r).groupby('season').apply(lambda z:z.r.abs().mean()-z[y].abs().mean())
    # intercept-only control
    pr0=[]
    for sn in sorted(E.season.unique()):
        T=X[(X.season>=start)&(X.season<sn)];V=X[X.season==sn];pr0.append(V[y]-T[y].mean())
    d0=pd.concat(pr0).abs().mean()-base
    c=np.corrcoef(E[feats[0]],E[y])[0,1]
    print(f"{lab:28s} {y}: dMAE {d:+.4f} (intercept-only {d0:+.4f}; net {d-d0:+.4f}) seasons better {int((ps<0).sum())}/{len(ps)} last coef {np.round(coefs[-1][1:],3)} corr {c:+.3f} n={len(E)}")
    return d-d0
if __name__=='__main__':
    print('baseline MAE 2015-26 margin',round(X[X.season>=2015].em.abs().mean(),3),'total',round(X[X.season>=2015].et.abs().mean(),3))
    print('league HFA used (mean hf) by season',X.groupby('season').hf.mean().round(2).to_dict())
    for k in (10,25,50,100): test('em',[f'hres{k}'],f'(a) home team home resid k{k}')
    for k in (10,25,50,100): test('em',[f'rres{k}'],f'(a) away team road resid k{k}')
    test('em',['hres50','rres50'],'(a) both k50')
    for k in (10,25,50,100): test('et',[f'stot{k}'],f'(b) stadium total resid k{k}')
    test('et',['dome'],'(b) dome/closed');test('et',['den'],'(b) DEN altitude');test('em',['den'],'(b) DEN altitude margin')
    test('et',['wind15'],'(b) wind>=15 outdoor');test('et',['cold'],'(b) temp<=32 outdoor');test('et',['grass'],'(b) grass')
    test('et',['dome','wind15','cold','grass','den'],'(b) all venue');
    test('em',['h2h_m'],'(c) h2h last-meeting resid');test('em',['h2h_m_same'],'(c) h2h same HC+QB');test('et',['h2h_t'],'(c) h2h total resid');test('et',['h2h_t_same'],'(c) h2h total same HC+QB')
    test('em',['rematch'],'(d) div rematch flag');test('em',['rem_m'],'(d) rematch 1st-meet resid');test('em',['rem_raw'],'(d) rematch 1st-meet margin')
    test('em',['divH'],'(d) division game (home)');test('em',['restd'],'(e) rest diff');test('em',['hbye','abye'],'(e) home/away off bye')
    test('em',['primeH'],'(e) primetime home');test('em',['tnfH'],'(e) TNF home');test('et',['primeH'],'(e) primetime total')
