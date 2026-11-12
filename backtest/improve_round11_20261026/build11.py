import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('../improve_round10_20261026/PWR.pkl').sort_values(['gameday','game_id']).reset_index(drop=True)
TG=pd.read_pickle('TG.pkl');OL=pd.read_pickle('OLC.pkl');U=pd.read_pickle('U.pkl');TZ=pd.read_pickle('TZ.pkl');I=pd.read_pickle('INJ.pkl');SN=pd.read_pickle('SN.pkl');K=pd.read_pickle('K.pkl')
# 2026 game_id format in pbp matches nflverse game_id
own=TG[['game_id','team']+[c for c in TG if c.startswith('L_') and not c.startswith('L_d_')]]
P=P.merge(own,on=['game_id','team'],how='left')
opp=TG[['game_id','team']+[c for c in TG if c.startswith('L_d_')]].rename(columns={'team':'opp'})
P=P.merge(opp,on=['game_id','opp'],how='left')
P=P.merge(OL[['game_id','team','L_ol_cont','ol_miss']],on=['game_id','team'],how='left')
oo=OL[['game_id','team','ol_miss']].rename(columns={'team':'opp','ol_miss':'opp_ol_miss'});P=P.merge(oo,on=['game_id','opp'],how='left')
# RZ/GL rolling shares
P=P.merge(U,on=['game_id','player_id'],how='left');P=P.merge(TZ.rename(columns={'posteam':'team'}),on=['game_id','team'],how='left')
for c in ['rz_tgt','rz_car','gl_car','td','t_rz_tgt','t_rz_car','t_gl_car']: P[c]=P[c].fillna(0)
g=P.groupby('player_id')
for a,b in [('rz_tgt','t_rz_tgt'),('rz_car','t_rz_car'),('gl_car','t_gl_car')]:
    n=g[a].transform(lambda x:x.shift(1).rolling(8,min_periods=3).sum());d=g[b].transform(lambda x:x.shift(1).rolling(8,min_periods=3).sum())
    P['sh_'+a]=n/d.replace(0,np.nan)
P['L_td']=g.td.transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
# snaps: match name+team+season+week
SN['k']=SN.player.str.lower().str.replace(r'[^a-z]','',regex=True)
P['k']=P.player_display_name.str.lower().str.replace(r'[^a-z]','',regex=True)
P=P.merge(SN[['k','team','season','week','offense_pct']].drop_duplicates(['k','team','season','week']),on=['k','team','season','week'],how='left')
g=P.groupby('player_id')
P['L_snap']=g.offense_pct.transform(lambda x:x.shift(1).rolling(4,min_periods=2).mean())
P['L_snap_sd']=g.offense_pct.transform(lambda x:x.shift(1).rolling(6,min_periods=3).std())
P['L_snap_trend']=g.offense_pct.transform(lambda x:x.shift(1))-P.L_snap
# same-QB consecutive team games
tq=P[['game_id','team','season','gameday','qb']].drop_duplicates(['game_id','team']).sort_values('gameday')
tq['run']=tq.groupby('team').qb.transform(lambda x:x.groupby((x!=x.shift()).cumsum()).cumcount())
P=P.merge(tq[['game_id','team','run']].rename(columns={'run':'sameqb'}),on=['game_id','team'],how='left')
# injury status
P=P.merge(I.rename(columns={'gsis_id':'player_id'})[['season','week','player_id','report_status','practice_status']],on=['season','week','player_id'],how='left')
P['inj_q']=P.report_status.eq('Questionable');P['inj_d']=P.report_status.eq('Doubtful')
P['dnp_any']=P.practice_status.fillna('').str.contains('Did Not',case=False)
P['missed']=(P.tix-P.prev_tix-1).clip(lower=0)
P['ret1']=P.missed.eq(1);P['ret2_3']=P.missed.between(2,3);P['ret4']=P.missed>=4
P['g2back']=g.missed.shift(1).fillna(0).ge(2) if False else P.groupby('player_id').missed.shift(1).fillna(0).ge(2)
# contract year
KK=K.merge(P[['player_id','season']].drop_duplicates(),left_on='gsis_id',right_on='player_id')
KK=KK[(KK.season>=KK.year_signed)&(KK.season<=KK['last'])].sort_values('year_signed').drop_duplicates(['player_id','season'],keep='last')
KK['cyear']=KK.season==KK['last'];P=P.merge(KK[['player_id','season','cyear']],on=['player_id','season'],how='left')
# defense-vs-position: opp's rolling allowed (by pos) receptions/rec yds relative to league; and opposing WR1/TE residual allowed
P['E8']=P.E_receptions
P['rr_rec']=((P.receptions-P.E_receptions)/P.E_receptions).where(P.E_receptions>=1).clip(-1,3)
P['rr_ryd']=((P.receiving_yards-P.E_receiving_yards)/P.E_receiving_yards).where(P.E_receiving_yards>=10).clip(-1,3)
P['wr1']=(P.pos=='WR')&(P.groupby(['game_id','team','pos']).E_targets.rank(ascending=False,method='first')==1)
for tag,msk in [('wr1',P.wr1),('te',P.pos.eq('TE')),('rb',P.pos.eq('RB')),('wr',P.pos.eq('WR'))]:
    a=P[msk&P.rr_ryd.notna()].groupby(['game_id','opp','gameday']).rr_ryd.mean().reset_index().sort_values('gameday')
    a['A_'+tag]=a.groupby('opp').rr_ryd.transform(lambda x:x.shift(1).rolling(8,min_periods=3).mean())
    P=P.merge(a[['game_id','opp','A_'+tag]],on=['game_id','opp'],how='left')
P['dvp']=np.select([P.wr1,P.pos.eq('TE'),P.pos.eq('RB'),P.pos.eq('WR')],[P.A_wr1,P.A_te,P.A_rb,P.A_wr],np.nan)
P['newhc']=P.groupby(['team','season']).coach.transform(lambda x:x.ne(x.iloc[0]))  # in-season HC change (interim)
P.to_pickle('P11.pkl');print(P.shape);print(P[P.season==2026][['L_proe','L_ol_cont','sh_rz_tgt','L_snap','sameqb','report_status','cyear','dvp','L_d_press','L_pa']].notna().mean().round(2).to_dict())
print(P[P.season<2026][['L_proe','L_ol_cont','sh_rz_tgt','L_snap','sameqb','report_status','cyear','dvp','L_d_press','L_pa']].notna().mean().round(2).to_dict())
