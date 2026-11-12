"""Round 7 (Oct 26 2026): per-game scenario probabilities + stat-line shifts. NOT LIVE (not wired into gen.py / week7/).
Scenario probabilities = logistic fits on nflverse history (schedules 2005..S-1, walk-forward), features known pre-kickoff:
  |projected margin|, projected total, outdoor wind>=15, dome/closed roof, |rest difference|.  Market lines are NOT used (rule).
History features come from the walk-forward Elo baseline (X7.pkl, results before kickoff only); for our games pass the model's own margin/total.
Stat shifts per scenario: nflverse pbp team-games 2021-2026 wk6 (TG.pkl), favourite/underdog role, mean and p10 ratio vs the role's overall mean.
Usage:
  python3 scenarios.py backtest            -> walk-forward Brier/reliability on 2015-2026 history and on our 2026 W2-W7 games
  python3 scenarios.py games.json          -> markdown block per game  (json list: {"away","home","margin_home","total","wind","dome","rest_diff"})
"""
import sys,json,numpy as np,pandas as pd,os
D=os.path.dirname(os.path.abspath(__file__))
SC=[('fav_blowout','Favourite wins by 14+'),('fav_win_1_13','Favourite wins by 1-13'),('upset','Underdog wins'),('close','Final margin 7 or less'),
    ('shootout','Shootout: 55+ total points'),('grind','Defensive grind: 33 or fewer total points'),('to_swing','Turnover swing: one side +3 or more in turnovers'),
    ('qb_change','A starting QB leaves / is replaced (backup throws 8+ passes)')]
def label(X):
    fav=np.where(X.f_m>=0,1,-1);fm=X.margin*fav
    L=pd.DataFrame(index=X.index)
    L['fav_blowout']=fm>=14;L['fav_win_1_13']=(fm>=1)&(fm<=13);L['upset']=fm<0;L['close']=X.margin.abs()<=7
    L['shootout']=X.tot>=55;L['grind']=X.tot<=33
    if 'todiff' in X: L['to_swing']=np.where(X.todiff.isna(),np.nan,X.todiff.abs()>=3)
    if 'qbc' in X: L['qb_change']=np.where(X.qbc.isna(),np.nan,X.qbc)
    return L.astype(float)
def feats(X):
    return np.column_stack([np.ones(len(X)),X.f_m.abs().clip(0,20),X.f_t.clip(30,65)-44,X.f_w15,X.f_dome,X.f_rest.abs().clip(0,7)])
BASE_ONLY={'to_swing','qb_change'}  # no walk-forward skill (history Brier worse than base rate) -> publish base rate
def fit(F,y,lam=1.0,k=None):
    if k in BASE_ONLY: F=F[:,:1]
    b=np.zeros(F.shape[1])
    for _ in range(50):
        p=1/(1+np.exp(-F@b));W=p*(1-p);H=F.T@(F*W[:,None])+lam*np.eye(F.shape[1]);H[0,0]-=lam
        g=F.T@(y-p)-lam*np.r_[0,b[1:]];st=np.linalg.solve(H,g);b+=st
        if np.abs(st).max()<1e-8: break
    return b
def pr(F,b): b=np.asarray(b);return 1/(1+np.exp(-F[:,:len(b)]@b))
def hist():
    X=pd.read_pickle(f'{D}/X7.pkl');S=pd.read_csv(f'{D}/games.csv')[['game_id','roof','wind','home_rest','away_rest']]
    X=X.drop(columns=[c for c in ('roof','wind','home_rest','away_rest') if c in X],errors='ignore').merge(S,on='game_id',how='left')
    X=X[(X.game_type=='REG') if 'game_type' in X else slice(None)]
    X['f_m']=X.pm;X['f_t']=X.pt;X['f_dome']=X.roof.isin(['dome','closed']).astype(float)
    X['f_w15']=((~X.roof.isin(['dome','closed']))&(X.wind.fillna(0)>=15)).astype(float);X['f_rest']=(X.home_rest-X.away_rest).fillna(0)
    T=pd.read_pickle(f'{D}/TG.pkl')
    to=T.pivot_table(index='game_id',columns='posteam',values='to');
    td={};qc={}
    for gid,h,a in zip(X.game_id,X.home_team,X.away_team):
        if gid in to.index:
            r=to.loc[gid];td[gid]=r.get(h,np.nan)-r.get(a,np.nan)
    q=T.groupby('game_id').qbchg.any();X['todiff']=X.game_id.map(td);X['qbc']=X.game_id.map(q).astype(float)
    return X
def backtest():
    X=hist();L=label(X);F=feats(X);out=[];R=[]
    for S in range(2015,2027):
        tr=(X.season<S).values&(X.season>=2005).values;te=(X.season==S).values
        for k,_ in SC:
            y=L[k].values;m=tr&~np.isnan(y);mt=te&~np.isnan(y)
            if m.sum()<300 or mt.sum()==0: continue
            b=fit(F[m],y[m],k=k);p=pr(F[mt],b);base=y[m].mean()
            out.append((S,k,mt.sum(),np.mean((p-y[mt])**2),np.mean((base-y[mt])**2)))
            R+= [(k,pp,yy) for pp,yy in zip(p,y[mt])]
    O=pd.DataFrame(out,columns=['season','sc','n','brier','brier_base']);g=O.groupby('sc').apply(lambda z:pd.Series({'n':z.n.sum(),'brier':np.average(z.brier,weights=z.n),'base':np.average(z.brier_base,weights=z.n),'seasons_better':int((z.brier<z.brier_base).sum()),'seasons':len(z)}))
    g['skill']=1-g.brier/g.base;print('== history walk-forward (fit seasons<S, eval 2015-2026 wk7)');print(g.round(4).to_string())
    R=pd.DataFrame(R,columns=['sc','p','y']);R['bin']=pd.cut(R.p,[0,.1,.2,.3,.4,.5,.6,.7,.8,1])
    rel=R.groupby(['sc','bin'],observed=True).agg(n=('y','size'),pred=('p','mean'),obs=('y','mean')).round(3)
    print('== reliability (history)');print(rel.to_string())
    # 2026 W2-W7 with OUR model's margin/total as features, coefs fit on 2005-2025
    P=pd.read_csv(f'{D}/../triplet_backtest_picks_20261026.csv');m=P[P.cat=='margin'][['wk','game','pred']].rename(columns={'pred':'mm'})
    t=P[P.cat=='total'][['game','pred']].rename(columns={'pred':'mt'});M=m.merge(t,on='game');M[['away_team','home_team']]=M.game.str.split('@',expand=True)
    X26=X[X.season==2026].merge(M,on=['away_team','home_team']);print('\n== 2026 W2-W7 our games n',len(X26))
    rows=[]
    for src in ('model','elo'):
        Z=X26.copy()
        if src=='model': Z['f_m']=Z.mm.astype(float);Z['f_t']=Z.mt.astype(float)
        LZ=label(Z);FZ=feats(Z);trm=((X.season<2026)&(X.season>=2005)).values
        for k,_ in SC:
            y=L[k].values;mm_=trm&~np.isnan(y);yz=LZ[k].values;ok=~np.isnan(yz)
            if ok.sum()==0: continue
            b=fit(F[mm_],y[mm_],k=k);p=pr(FZ[ok],b);base=y[mm_].mean()
            rows.append((src,k,ok.sum(),np.mean((p-yz[ok])**2),np.mean((base-yz[ok])**2),p.mean(),yz[ok].mean()))
    Q=pd.DataFrame(rows,columns=['features','sc','n','brier','brier_base','mean_p','obs']);Q['skill']=1-Q.brier/Q.brier_base;print(Q.round(3).to_string())
    O.to_csv(f'{D}/scen_hist_by_season.csv',index=False);rel.to_csv(f'{D}/scen_reliability.csv');Q.to_csv(f'{D}/scen_2026.csv',index=False)
def shifts():
    X=hist();T=pd.read_pickle(f'{D}/TG.pkl');L=label(X);X=pd.concat([X,L],axis=1)
    T=T.merge(X[['game_id','home_team','away_team','f_m','f_w15']+[k for k,_ in SC]],on='game_id')
    T['role']=np.where((T.posteam==T.home_team)==(T.f_m>=0),'fav','dog')
    out={}
    for role in ('fav','dog'):
        R_=T[T.role==role];base={c:R_[c].mean() for c in ('patt','ratt','pyds','ryds')}
        for k,_ in SC+[('wind15',None)]:
            z=R_[R_[k]==1] if k!='wind15' else R_[R_.f_w15==1]
            if len(z)<20: continue
            out[(k,role)]={**{f'{c}_x':round(z[c].mean()/base[c],3) for c in base},**{f'{c}_p10x':round(z[c].quantile(.1)/R_[c].quantile(.1),3) if R_[c].quantile(.1)>0 else None for c in base},'n':len(z)}
    return out
def coefs():
    X=hist();L=label(X);F=feats(X);m0=(X.season>=2005).values;B={}
    for k,_ in SC:
        y=L[k].values;m=m0&~np.isnan(y);B[k]=fit(F[m],y[m],k=k).tolist()
    return B
def render(games):
    B=coefs();SH=shifts();txt=[]
    for g in games:
        Z=pd.DataFrame([dict(f_m=g['margin_home'],f_t=g['total'],f_w15=float(g.get('wind',0)>=15 and not g.get('dome')),f_dome=float(bool(g.get('dome'))),f_rest=g.get('rest_diff',0))])
        F=feats(Z);fav=g['home'] if g['margin_home']>=0 else g['away'];dog=g['away'] if fav==g['home'] else g['home']
        txt.append(f"**Scenarios — {g['away']} @ {g['home']}** (model: {fav} by {abs(g['margin_home']):.1f}, total {g['total']:.1f}; probabilities from 2005–2025 history, not market lines)")
        for k,d in SC:
            p=pr(F,np.array(B[k]))[0];sh=SH.get((k,'fav'),{});sd=SH.get((k,'dog'),{})
            s=f"pass att {fav} ×{sh.get('patt_x','-')}/{dog} ×{sd.get('patt_x','-')}, rush att {fav} ×{sh.get('ratt_x','-')}/{dog} ×{sd.get('ratt_x','-')}, pass yds {fav} ×{sh.get('pyds_x','-')}/{dog} ×{sd.get('pyds_x','-')}" if sh else ''
            txt.append(f"- {d}: {p*100:.0f}%" + (f" — volume shift: {s}" if s else ''))
        if Z.f_w15.iat[0]: txt.append(f"- Wind 15+ mph: passing suppressed (history pass yds ×{SH[('wind15','fav')]['pyds_x']}/×{SH[('wind15','dog')]['pyds_x']})")
        txt.append('')
    return '\n'.join(txt)
if __name__=='__main__':
    a=sys.argv[1] if len(sys.argv)>1 else 'backtest'
    if a=='backtest': backtest()
    elif a=='shifts':
        for k,v in shifts().items(): print(k,v)
    else: print(render(json.load(open(a))))
