# position-value-weighted Out/Doubtful(/Q) starter loss per team-game, walk-forward (snap shares from earlier weeks only)
import pandas as pd,numpy as np,glob
W={'QB':0,'T':1.0,'G':.8,'C':.8,'OL':.8,'WR':.9,'TE':.6,'RB':.5,'FB':.1,'CB':.9,'S':.6,'FS':.6,'SS':.6,'DB':.6,'LB':.6,'ILB':.6,'OLB':.8,'MLB':.6,'DE':1.0,'DT':.7,'NT':.6,'DL':.8}
rows=[]
for y in range(2013,2027):
    S=pd.read_parquet(f'snaps/snap_counts_{y}.parquet');S=S[S.game_type=='REG'];S['pct']=S[['offense_pct','defense_pct']].max(axis=1)
    P=pd.read_parquet(f'snaps/snap_counts_{y-1}.parquet') if y>2013 else None
    if P is not None: P=P[P.game_type=='REG'];P['pct']=P[['offense_pct','defense_pct']].max(axis=1);prev=P.groupby(['player']).pct.mean()
    I=pd.read_parquet(f'inj/injuries_{y}.parquet');I=I[(I.game_type=='REG')&I.report_status.isin(['Out','Doubtful','Questionable'])]
    for (t,wk),g in I.groupby(['team','week']):
        wk=int(wk);h=S[(S.team==t)&(S.week<wk)]
        sh=h.groupby('player').pct.mean() if len(h) else (prev if P is not None else pd.Series(dtype=float))
        pos=h.groupby('player').position.last() if len(h) else pd.Series(dtype=object)
        lo=lq=0.0
        for _,r in g.iterrows():
            s=sh.get(r.full_name,np.nan)
            if not s==s or s<.5: continue
            w=W.get(r.position,W.get(pos.get(r.full_name,''),.5))*s
            if r.report_status=='Questionable': lq+=w
            else: lo+=w
        rows.append((y,wk,t,lo,lq))
D=pd.DataFrame(rows,columns=['season','week','team','lo','lq']);D['team']=D.team.replace({'LAR':'LA','OAK':'LV','SD':'LAC','STL':'LA'})
D.to_pickle('INJ9.pkl');print(len(D));print(D.groupby('season')[['lo','lq']].mean().round(2))
X=pd.read_pickle('X9.pkl')
for s,c in (('home','h'),('away','a')):
    X=X.merge(D.rename(columns={'team':s+'_team','lo':'lo_'+c,'lq':'lq_'+c}),on=['season','week',s+'_team'],how='left')
for c in ('lo_h','lo_a','lq_h','lq_a'): X[c]=X[c].fillna(0)
X['inj']=X.lo_a-X.lo_h;X['injq']=(X.lo_a+.3*X.lq_a)-(X.lo_h+.3*X.lq_h)
X.loc[X.season<2013,['inj','injq']]=np.nan
X.to_pickle('X9i.pkl');print(X[X.season==2026].groupby('week').inj.apply(lambda v:(v!=0).mean()).round(2).to_dict())
