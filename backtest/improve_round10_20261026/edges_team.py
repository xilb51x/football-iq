# Team/coach/place/context/familiarity edges for winners. Each feature f (home-minus-away or signed for home):
# result_margin - Elo pm residual ~ f (OLS, season-clustered CI over 2005-2025), then walk-forward (train <season) pick accuracy on 2015-2025 vs Elo,
# then 2026 check on J.pkl (b15 + coef*f) by set.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
G=pd.read_parquet('/workspace/r10data/games.parquet');G=G[G.game_type=='REG'].copy()
FIX={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['home_team','away_team']: G[c]=G[c].replace(FIX)
X=pd.read_pickle('../improve_round9_20261026/X9i.pkl')[['game_id','pm']];G=G.merge(X,on='game_id',how='inner')
G=G.sort_values(['gameday','gametime','game_id']).reset_index(drop=True);G['mar']=G.home_score-G.away_score;G['res']=G.mar-G.pm
LL={'ARI':(33.53,-112.26),'ATL':(33.76,-84.40),'BAL':(39.28,-76.62),'BUF':(42.77,-78.79),'CAR':(35.23,-80.85),'CHI':(41.86,-87.62),'CIN':(39.10,-84.52),'CLE':(41.51,-81.70),'DAL':(32.75,-97.09),'DEN':(39.74,-105.02),'DET':(42.34,-83.05),'GB':(44.50,-88.06),'HOU':(29.68,-95.41),'IND':(39.76,-86.16),'JAX':(30.32,-81.64),'KC':(39.05,-94.48),'LA':(33.95,-118.34),'LAC':(33.95,-118.34),'LV':(36.09,-115.18),'MIA':(25.96,-80.24),'MIN':(44.97,-93.26),'NE':(42.09,-71.26),'NO':(29.95,-90.08),'NYG':(40.81,-74.07),'NYJ':(40.81,-74.07),'PHI':(39.90,-75.17),'PIT':(40.45,-80.02),'SEA':(47.60,-122.33),'SF':(37.40,-121.97),'TB':(27.98,-82.50),'TEN':(36.17,-86.77),'WAS':(38.91,-76.86)}
def dist(a,b):
    la1,lo1=np.radians(LL[a]);la2,lo2=np.radians(LL[b]);return 3959*2*np.arcsin(np.sqrt(np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2))
F=pd.DataFrame(index=G.index)
F['travel_k']=[0 if n else dist(h,a)/1000 for h,a,n in zip(G.home_team,G.away_team,G.location.eq('Neutral'))]
F['altitude']=(G.home_team.eq('DEN')&G.location.ne('Neutral')).astype(float)
F['prime']=((G.gametime>='19:00')|G.weekday.isin(['Monday','Thursday'])).astype(float)
F['prime_x_pm']=F.prime*np.sign(G.pm)
F['cold_vs_warm']=((G.temp<=35)&G.away_team.isin(['MIA','TB','JAX','HOU','ARI','LA','LAC','LV','NO','ATL','DAL','DET','MIN','IND'])).astype(float)
F['wind15_pm']=(G.wind>=15).astype(float)*np.sign(G.pm)   # does wind compress favorites?
F['surface_mismatch']=0.0
# sequential features (pre-game only)
coach_games={};h2h={};last={};teamcoaches={};first_meet={};qb_teams={};opp_next={}
G['nextopp_h']=None
seq=[]
sched={}
for i,r in G.iterrows(): sched.setdefault((r.season,r.home_team),[]).append((r.week,r.away_team,i));sched.setdefault((r.season,r.away_team),[]).append((r.week,r.home_team,i))
# Elo strength proxy for lookahead: next opponent strong if its pm-implied rating high; approximate by next game's |pm| where team is dog
pm_by_idx=G.pm.to_dict()
def nxt(season,team,week):
    L=sorted(x for x in sched[(season,team)] if x[0]>week);return L[0] if L else None
def prv(season,team,week):
    L=sorted(x for x in sched[(season,team)] if x[0]<week);return L[-1] if L else None
rows=[]
for i,r in G.iterrows():
    h,a,s,w=r.home_team,r.away_team,r.season,r.week;hc,ac=r.home_coach,r.away_coach
    d={}
    # coach H2H (home coach vs away coach) prior margin residual, shrunk k=4
    k=tuple(sorted([hc,ac]));v=h2h.get(k,[]);sg=1 if hc<ac else -1
    d['coach_h2h']=sg*sum(v)/(len(v)+4) if v else 0.0
    # first-year HC (games coached <=17 total)
    d['first_year']=float(coach_games.get(hc,0)<17)-float(coach_games.get(ac,0)<17)
    # coach vs former team: away coach previously HC of home team (or vice versa)
    d['coach_vs_former']=float(h in teamcoaches.get(ac,set()) and h!=a)-float(a in teamcoaches.get(hc,set()))
    # QB vs former team
    hq,aq=r.home_qb_id,r.away_qb_id
    d['qb_vs_former']=float(h in qb_teams.get(aq,set()))-float(a in qb_teams.get(hq,set()))  # positive = away QB faces his former team (home)
    # revenge rematch: same-season second meeting; feature = +1 if home lost first meeting
    fm=first_meet.get((s,)+tuple(sorted([h,a])))
    d['rematch_revenge']=0.0 if fm is None else (1.0 if fm!=h else -1.0)  # fm = winner of first meeting
    # lookahead: next opponent strong (team is Elo dog by >=4 next week) ; letdown: previous game upset win as big dog
    for side,t in (('h',h),('a',a)):
        n=nxt(s,t,w);p=prv(s,t,w)
        nx=0.0
        if n is not None:
            j=n[2];pmn=pm_by_idx[j];team_is_home=G.at[j,'home_team']==t;tm=pmn if team_is_home else -pmn
            nx=float(tm<=-4)
        d['look_'+side]=nx
        lt=0.0
        if p is not None and not np.isnan(G.at[p[2],'mar']):
            j=p[2];team_is_home=G.at[j,'home_team']==t;tm=G.at[j,'pm'] if team_is_home else -G.at[j,'pm'];m=G.at[j,'mar'] if team_is_home else -G.at[j,'mar']
            lt=float(tm<=-6 and m>0)
        d['letdown_'+side]=lt
    d['lookahead']=d.pop('look_h')-d.pop('look_a');d['letdown']=d.pop('letdown_h')-d.pop('letdown_a')
    rows.append(d)
    # update after game
    if not np.isnan(r.mar):
        h2h.setdefault(k,[]).append(sg*r.res)
        if (s,)+k not in first_meet: first_meet[(s,)+k]=h if r.mar>0 else a
    coach_games[hc]=coach_games.get(hc,0)+1;coach_games[ac]=coach_games.get(ac,0)+1
    teamcoaches.setdefault(hc,set()).add(h);teamcoaches.setdefault(ac,set()).add(a)
    # qb_teams updated only when qb leaves: store all teams played for, minus current, at query (approx by adding after game)
    qb_teams.setdefault(hq,set());qb_teams.setdefault(aq,set())
    qb_teams[hq].add(h);qb_teams[aq].add(a)
F=pd.concat([F,pd.DataFrame(rows)],axis=1)
# correct QB/coach 'former' when it's their current team (handled by h!=a only for coach; QB: away QB 'former home team' means he played for home team before -> valid)
# referee crew home bias: shrunk prior mean residual of games refereed (k=30)
rb={};F['ref_bias']=0.0
for i,r in G.iterrows():
    v=rb.get(r.referee);F.at[i,'ref_bias']=(sum(v)/(len(v)+30)) if v else 0.0
    if r.referee and not np.isnan(r.res): rb.setdefault(r.referee,[]).append(r.res)
G.to_pickle('GT.pkl');F.to_pickle('FT.pkl')
FE=[c for c in F.columns]
out=[]
H=G[(G.season>=2005)&G.mar.notna()]
for f in FE:
    x=F.loc[H.index,f].fillna(0).values;y=H.res.values
    if np.abs(x).sum()==0: continue
    Xm=np.column_stack([np.ones(len(x)),x]);b=np.linalg.lstsq(Xm,y,rcond=None)[0];e=y-Xm@b
    XtXi=np.linalg.inv(Xm.T@Xm);sc=pd.DataFrame(Xm*e[:,None]).groupby(H.season.values).sum().values;V=XtXi@(sc.T@sc)@XtXi;se=np.sqrt(V[1,1])
    # walk-forward acc 2015-2025
    acc=[];base=[]
    for s in range(2015,2026):
        tr=H[H.season<s];te=H[H.season==s]
        xt=F.loc[tr.index,f].fillna(0).values;bb=np.polyfit(xt,tr.res.values,1)[0] if np.abs(xt).sum()>0 else 0
        pr=te.pm+bb*F.loc[te.index,f].fillna(0)
        m=te.mar!=0;acc.append(((np.sign(pr)==np.sign(te.mar))[m]).sum());base.append(((np.sign(te.pm)==np.sign(te.mar))[m]).sum())
    nn=(H[(H.season>=2015)].mar!=0).sum()
    out.append(dict(feature=f,n_active=int((x!=0).sum()),coef_pts=round(b[1],2),ci_lo=round(b[1]-1.96*se,2),ci_hi=round(b[1]+1.96*se,2),wf_acc=round(sum(acc)/nn,4),elo_acc=round(sum(base)/nn,4)))
R=pd.DataFrame(out);R['lift']=R.wf_acc-R.elo_acc
R['verdict']=np.where(((R.ci_lo>0)|(R.ci_hi<0))&(R.lift>0),'PASS-hist (2026 check next)',np.where((R.ci_lo>0)|(R.ci_hi<0),'sig effect, no pick lift','null'))
R.to_csv('edges_team.csv',index=False);pd.set_option('display.width',220);print(R.to_string())
