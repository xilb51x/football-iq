# Player edge tests (pre-game only). Expectation = player's own rolling mean of last 8 games (min 3). Residual = actual - expectation.
# Effect = flagged minus unflagged mean residual (95% CI, player-clustered bootstrap-free approx via per-player means), and floor-proxy hit-rate change.
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('PW.pkl');P=P[P.season>=2004].copy()
X=pd.read_pickle('../improve_round9_20261026/X9i.pkl')[['game_id','pm']]
P=P.merge(X,on='game_id',how='left');P['tpm']=np.where(P.home==1,P.pm,-P.pm)  # team's Elo pregame margin
P['pos']=P.position.replace({'FB':'RB','HB':'RB'})
P['ryds']=P.rushing_yards.fillna(0)+P.receiving_yards.fillna(0)
for c in ['targets','receptions','receiving_yards','rushing_yards','carries','passing_yards','attempts','def_sacks','def_qb_hits']: P[c]=P[c].fillna(0)
P=P.sort_values(['gameday','game_id']).reset_index(drop=True)
STATS={'receptions':('WRTERB',1.0,.52),'receiving_yards':('WRTERB',10,.37),'rushing_yards':('RB',10,.46),'ryds':('RB',25,.62),'targets':('WRTERB',2,.5),'passing_yards':('QB',120,.60),'def_sacks':('DEF',.15,None)}
g=P.groupby('player_id')
for s in STATS: P['E_'+s]=g[s].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
P['ng']=g.cumcount()
# ---- flags
# former team: any prior game with team==opp
P['key_po']=P.player_id+'|'+P.opp;P['key_pt']=P.player_id+'|'+P.team
first_for=P.groupby('key_pt').gameday.min().to_dict();last_for=P.groupby('key_pt').gameday.max()
# prior games for opp as of this game
P['_pt_cum']=P.groupby('key_pt').cumcount()
seen={}  # (player,team)->last date played for that team (pre-game)
ff=[];rv=[];lastopp=[]
for r in P[['player_id','team','opp','gameday']].itertuples(index=False):
    k=(r.player_id,r.opp);lo=seen.get(k)
    ff.append(lo is not None);lastopp.append(lo)
    seen[(r.player_id,r.team)]=r.gameday
P['former']=ff;P['_lo']=pd.to_datetime(pd.Series(lastopp)).values;P['_gd']=pd.to_datetime(P.gameday)
P['former_recent']=P.former&((P._gd-P._lo).dt.days<=430)
# first meeting since leaving: count prior games vs that opp after leaving
P['_fk']=np.where(P.former,P.player_id+'|'+P.opp,None)
P['_fm']=P[P.former].groupby('_fk').cumcount().reindex(P.index)
P['revenge_first']=P.former_recent&(P._fm==0)
# former coach: opponent HC coached a team this player played for (as HC), coach not same as current
pc={}  # player -> set of coaches played under
fc=[]
for r in P[['player_id','coach','ocoach']].itertuples(index=False):
    s=pc.setdefault(r.player_id,set());fc.append(r.ocoach in s and r.ocoach!=r.coach);s.add(r.coach)
P['former_coach']=fc
# teammate out: team's top target-share player over last 3 team games (share>=.20) has no row this game
T=P.groupby(['game_id','team']).targets.sum().rename('tt');P=P.merge(T,on=['game_id','team']);P['tsh']=P.targets/P.tt.clip(lower=1)
P=P.sort_values(['gameday','game_id']).reset_index(drop=True)
tg=P[P.pos.isin(['WR','TE','RB'])][['game_id','gameday','team','player_id','tsh']]
gl=tg[['game_id','gameday','team']].drop_duplicates().sort_values('gameday')
hist={};topout={}
for t,grp in tg.sort_values('gameday').groupby('team'):
    games=grp.game_id.drop_duplicates().tolist();byg={k:v for k,v in grp.groupby('game_id')}
    for i,gid in enumerate(games):
        if i>=3:
            prev=pd.concat([byg[x] for x in games[i-3:i]]);sh=prev.groupby('player_id').tsh.sum()/3
            top=sh.idxmax() if sh.max()>=.20 else None
            topout[(gid,t)]=(top is not None) and (top not in set(byg[gid].player_id))
P['mate_out']=[topout.get((a,b),False) for a,b in zip(P.game_id,P.team)]
# return from absence: player missed >=2 consecutive team games right before this one
tgames=P[['game_id','gameday','team']].drop_duplicates().sort_values('gameday')
tidx={};
for t,grp in tgames.groupby('team'):
    for i,gid in enumerate(grp.game_id): tidx[(gid,t)]=i
P['tix']=[tidx[(a,b)] for a,b in zip(P.game_id,P.team)]
P['prev_tix']=P.groupby(['player_id','team']).tix.shift(1)
P['returning']=(P.tix-P.prev_tix>=3)&(P.season==P.groupby(['player_id','team']).season.shift(1))
# QB change vs team's previous game
q=P[['game_id','gameday','team','qb']].drop_duplicates(['game_id','team']).sort_values('gameday');q['qprev']=q.groupby('team').qb.shift(1)
P=P.merge(q[['game_id','team','qprev']],on=['game_id','team'],how='left');P['qb_change']=(P.qb!=P.qprev)&P.qprev.notna()
P['home_f']=P.home==1
TURF={'fieldturf','astroturf','sportturf','matrixturf','a_turf','astroplay','fieldturf '}
P['turf']=P.surface.str.strip().str.lower().isin(TURF)
P['short_rest']=P.rest<=5;P['long_rest']=P.rest>=10
P['prime']=(P.gametime>='19:00')|P.weekday.isin(['Monday','Thursday'])
P['cold']=P.temp<=32;P['windy']=P.wind>=15;P['dome']=P.roof.isin(['dome','closed'])
P['fav7']=P.tpm>=7;P['dog7']=P.tpm<=-7
# weak defense: opponent rolling allowed (last 8) per position group top 20% (season-relative)
for s,(grp,_,_) in STATS.items():
    if grp=='DEF': continue
    m=P.pos.isin(['WR','TE','RB']) if grp=='WRTERB' else P.pos.eq(grp)
    A=P[m].groupby(['game_id','opp','gameday'])[s].sum().reset_index().sort_values('gameday')
    A['ra']=A.groupby('opp')[s].transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
    A['pct']=A.groupby(A.gameday.str[:4]).ra.rank(pct=True)
    P=P.merge(A[['game_id','opp','pct']].rename(columns={'pct':'oppct_'+s}),on=['game_id','opp'],how='left')
P.to_pickle('PWF.pkl')
# ---- persistence features (shrunk prior splits) computed per stat inside eval
FLAGS=['former','former_recent','revenge_first','former_coach','mate_out','returning','qb_change','home_f','turf','short_rest','long_rest','prime','cold','windy','dome','fav7','dog7','weak_def']
rows=[]
def ci(a,b):
    d=a.mean()-b.mean();se=np.sqrt(a.var()/len(a)+b.var()/len(b));return d,d-1.96*se,d+1.96*se
for s,(grp,emin,fr) in STATS.items():
    m=(P.pos.isin(['WR','TE','RB']) if grp=='WRTERB' else (P.pos.isin(['DE','DT','LB','OLB','ILB','DL','EDGE','NT','MLB']) if grp=='DEF' else P.pos.eq(grp)))
    Z=P[m&(P['E_'+s]>=emin)&(P.season>=2005)].copy();Z['r']=Z[s]-Z['E_'+s];Z['rr']=Z.r/Z['E_'+s]
    Z['weak_def']=Z.get('oppct_'+s,pd.Series(np.nan,index=Z.index))>=.8
    if fr: Z['hit']=Z[s]>=np.floor(fr*Z['E_'+s]) if s=='receptions' else Z[s]>=fr*Z['E_'+s]
    # player-vs-opponent career split (shrunk k=4, n>=2) and home/road split persistence
    Z=Z.sort_values(['gameday','game_id']);Z['po']=Z.player_id+'|'+Z.opp
    cs=Z.groupby('po').rr.transform(lambda x:x.shift(1).cumsum());cn=Z.groupby('po').cumcount()
    Z['vsopp']=np.where(cn>=2,cs/(cn+4),np.nan);Z['vsopp_pos']=Z.vsopp>=.15;Z['vsopp_neg']=Z.vsopp<=-.15
    for f in FLAGS+['vsopp_pos','vsopp_neg']:
        if f not in Z: continue
        a=Z[Z[f]==True];b=Z[Z[f]==False]
        if len(a)<30: rows.append((s,f,len(a),None,None,None,None,None,None,None));continue
        d,lo,hi=ci(a.rr,b.rr);dy=a.r.mean()-b.r.mean()
        # walk-forward stability: effect sign in 2005-14 vs 2015-26
        e1=a[a.season<2015].rr.mean()-b[b.season<2015].rr.mean();e2=a[a.season>=2015].rr.mean()-b[b.season>=2015].rr.mean()
        h=(a.hit.mean()-b.hit.mean()) if fr else np.nan
        rows.append((s,f,len(a),round(d,4),round(lo,4),round(hi,4),round(dy,2),round(e1,4),round(e2,4),round(h,4)))
R=pd.DataFrame(rows,columns=['stat','edge','n_flag','eff_pct','ci_lo','ci_hi','eff_units','eff_2005_14','eff_2015_26','floor_hit_delta'])
R['verdict']=np.where(R.n_flag<30,'n<30',np.where((R.ci_lo>0)|(R.ci_hi<0),np.where(np.sign(R.eff_2005_14)==np.sign(R.eff_2015_26),'REAL (stable sign)','sig, unstable'),'null'))
R.to_csv('edges_player.csv',index=False);pd.set_option('display.width',250);print(R.to_string())
