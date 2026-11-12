#!/usr/bin/env python3
"""BOOK FEATURES (R16, Oct 29 2026): the football-only features from betting-db/BOOK-FEATURES.md, built from pbp/games
(football results only; no market columns read). One row per team-game (all games incl. scheduled), every bf_* value is PRE-GAME:
trailing 8 prior games (crosses seasons, REG+POST), min 3 games. Table: book_features. Revert: DROP TABLE book_features.
Usage: python3 book_features.py [--write]   (without --write: build + print summary only)
Not available / approximated: time-to-pressure (no source) -> pbp pressure proxy (qb hits + sacks per dropback)."""
import sys,duckdb,numpy as np,pandas as pd
DB='/workspace/football-db/football.duckdb'
TZ={'ARI':-7,'ATL':-5,'BAL':-5,'BUF':-5,'CAR':-5,'CHI':-6,'CIN':-5,'CLE':-5,'DAL':-6,'DEN':-7,'DET':-5,'GB':-6,'HOU':-6,'IND':-5,
    'JAX':-5,'KC':-6,'LA':-8,'LAC':-8,'LV':-8,'OAK':-8,'SD':-8,'STL':-6,'MIA':-5,'MIN':-6,'NE':-5,'NO':-6,'NYG':-5,'NYJ':-5,'PHI':-5,
    'PIT':-5,'SEA':-8,'SF':-8,'TB':-5,'TEN':-6,'WAS':-5}
def build():
    c=duckdb.connect(DB,read_only=True)
    O=c.sql("""select game_id,posteam team,defteam opp,
      sum(case when (pass=1 or rush=1) then 1 else 0 end) plays, sum(case when (pass=1 or rush=1) then yards_gained else 0 end) yds,
      sum(coalesce(interception,0))+sum(coalesce(fumble_lost,0)) tov,
      sum(case when (pass=1 or rush=1) and yards_gained>=20 then 1 else 0 end) xp20,
      sum(case when rush=1 and yards_gained>=12 then 1 else 0 end) run12, sum(rush) rushes,
      sum(case when pass=1 and sack=0 and yards_gained>=16 then 1 else 0 end) pass16, sum(case when pass=1 and sack=0 then 1 else 0 end) passes,
      sum(case when pass=1 and sack=0 and yards_gained>=25 then 1 else 0 end) shot25,
      sum(case when down=3 and (pass=1 or rush=1) then 1 else 0 end) d3, sum(case when down=3 then coalesce(third_down_converted,0) else 0 end) d3c,
      sum(coalesce(first_down,0)) fd, sum(case when down=3 then coalesce(first_down,0) else 0 end) fd3,
      sum(case when abs(score_differential)<=7 and (pass=1 or rush=1) then 1 else 0 end) nplays,
      sum(case when abs(score_differential)<=7 and (pass=1 or rush=1) then yards_gained else 0 end) nyds,
      sum(case when abs(score_differential)<=7 and (pass=1 or rush=1) then epa else 0 end) nepa,
      sum(case when down in (3,4) and ydstogo<=1 and rush=1 then 1 else 0 end) sy, 
      sum(case when down in (3,4) and ydstogo<=1 and rush=1 and (coalesce(first_down,0)=1 or coalesce(touchdown,0)=1) then 1 else 0 end) syc,
      sum(case when down in (3,4) and ydstogo<=1 and rush=1 then yards_gained else 0 end) syy,
      sum(coalesce(qb_dropback,0)) db, sum(coalesce(qb_hit,0))+sum(coalesce(sack,0)) prs
      from pbp where posteam is not null and play_type<>'no_play' group by 1,2,3""").df()
    DV=c.sql("""with d as (select game_id,posteam team,fixed_drive, arg_min(yardline_100,play_id) y0, min(yardline_100) ymin,
         max(case when coalesce(touchdown,0)=1 and td_team=posteam then 1 else 0 end) tdd
         from pbp where posteam is not null and fixed_drive is not null and play_type not in ('kickoff') group by 1,2,3)
      select game_id,team,count(*) drives,avg(y0) start_y100,sum(case when ymin<=20 then 1 else 0 end) rz,sum(case when ymin<=20 then tdd else 0 end) rztd from d group by 1,2""").df()
    RT=c.sql("""select game_id,return_team team,sum(coalesce(return_yards,0)) ret_yds,count(*) rets from pbp
      where play_type in ('kickoff','punt') and return_team is not null group by 1,2""").df()
    G=c.sql("select game_id,season,week,game_type,gameday,gametime,away_team,home_team,away_score,home_score,location,away_qb_id,home_qb_id from games").df()
    c.close()
    a=G.rename(columns={'away_team':'team','home_team':'opp','away_score':'pf','home_score':'pa','away_qb_id':'qb'}).assign(is_home=0)
    h=G.rename(columns={'home_team':'team','away_team':'opp','home_score':'pf','away_score':'pa','home_qb_id':'qb'}).assign(is_home=1)
    cols=['game_id','season','week','game_type','gameday','gametime','location','team','opp','pf','pa','qb','is_home']
    T=pd.concat([a[cols],h[cols]]).merge(O.drop(columns='opp'),on=['game_id','team'],how='left').merge(DV,on=['game_id','team'],how='left').merge(RT,on=['game_id','team'],how='left')
    D=O.drop(columns='opp').rename(columns={'team':'opp'});D=D[['game_id','opp','plays','yds','tov','xp20','db','prs','nplays','nyds']].add_prefix('o_').rename(columns={'o_game_id':'game_id','o_opp':'opp'})
    T=T.merge(D,on=['game_id','opp'],how='left')
    for _c in ['pf','pa']: T[_c]=pd.to_numeric(T[_c],errors='coerce').astype(float)
    T['played']=T.pf.notna()&T.plays.notna()
    T['dt']=pd.to_datetime(T.gameday);T=T.sort_values(['team','dt','game_id']).reset_index(drop=True)
    T['mg']=T.pf-T.pa;T['win']=np.where(T.mg>0,1.,np.where(T.mg<0,0.,.5));T.loc[~T.played,['mg','win']]=np.nan
    NUM=['pf','pa','mg','win','plays','yds','tov','o_tov','xp20','o_xp20','o_plays','o_yds','run12','rushes','pass16','passes','shot25','d3','d3c','fd','fd3',
         'nplays','nyds','nepa','o_nplays','o_nyds','sy','syc','syy','db','prs','o_db','o_prs','drives','start_y100','rz','rztd','ret_yds','rets']
    X=T[NUM].apply(pd.to_numeric,errors='coerce').astype(float).where(T.played,np.nan)
    g=X.groupby(T.team)
    R=g.transform(lambda s:s.shift(1).rolling(8,min_periods=3).sum())   # NaN rows (future games) do not count
    n=T.played.astype(float).groupby(T.team).transform(lambda s:s.shift(1).rolling(8,min_periods=1).sum())
    # note: rolling over rows; unplayed rows only exist after the last played game, so windows of past games are exact
    F=pd.DataFrame({'game_id':T.game_id,'season':T.season,'week':T.week,'game_type':T.game_type,'team':T.team,'opp':T.opp,'is_home':T.is_home})
    F['bf_games']=n
    F['bf_tov_lost_pg']=R.tov/n; F['bf_tov_forced_pg']=R.o_tov/n; F['bf_tov_margin_pg']=(R.o_tov-R.tov)/n          # 1
    F['bf_ypp_off']=R.yds/R.plays; F['bf_ypp_def']=R.o_yds/R.o_plays; F['bf_ypp_diff']=F.bf_ypp_off-F.bf_ypp_def          # 2 (raw; opp-adjusted below)
    F['bf_xp20_diff_pg']=(R.xp20-R.o_xp20)/n; F['bf_xp20_rate']=R.xp20/R.plays                                           # 3
    F['bf_run12_rate']=R.run12/R.rushes; F['bf_pass16_rate']=R.pass16/R.passes; F['bf_shot25_rate']=R.shot25/R.passes    # 4
    F['bf_margin_pg']=R.mg/n                                                                                              # 5
    pyth=R.pf**2.37/(R.pf**2.37+R.pa**2.37); F['bf_pyth']=pyth; F['bf_win_minus_pyth']=R.win/n-pyth                      # 6
    F['bf_press_def']=R.o_prs/R.o_db; F['bf_press_allowed']=R.prs/R.db                                                    # 7 (pbp proxy)
    tz_t=T.team.map(TZ);tz_o=T.opp.map(TZ);hm=T.is_home==1
    F['bf_tz_shift']=np.where(hm|T.location.eq('Neutral'),0,(tz_o-tz_t).abs())                                           # 8
    F['bf_west_early']=((~hm)&(tz_t<=-7)&(tz_o==-5)&(T.gametime.fillna('13:00')<'14:00')).astype(int)
    F['bf_altitude']=((~hm)&(T.opp=='DEN')&T.location.ne('Neutral')).astype(int)
    # 9 starter QB vs backup: this game's QB differs from the team's most-used QB in its prior 8 games (0 when unknown)
    qbs=T.qb.where(T.played);prev=[]
    for tm,idx in T.groupby('team').groups.items():
        q=qbs.loc[idx].tolist();cur=T.qb.loc[idx].tolist()
        for i in range(len(q)):
            w=[x for x in q[max(0,i-8):i] if isinstance(x,str)]
            mode=max(set(w),key=w.count) if w else None
            prev.append((idx[i],int(isinstance(cur[i],str) and mode is not None and cur[i]!=mode)))
    F['bf_backup_qb']=pd.Series(dict(prev)).reindex(F.index).fillna(0).astype(int)
    F['bf_3d_conv']=R.d3c/R.d3; F['bf_fd_from_3d_share']=R.fd3/R.fd                                                    # 10
    F['bf_rz_trips_pg']=R.rz/n; F['bf_rz_td_rate']=R.rztd/R.rz; F['bf_drive_start_y100']=R.start_y100/n                 # 11
    F['bf_neutral_ypp']=R.nyds/R.nplays; F['bf_neutral_epa']=R.nepa/R.nplays; F['bf_neutral_ypp_def']=R.o_nyds/R.o_nplays  # 12
    F['bf_short_yd_rate']=R.sy/R.plays; F['bf_short_yd_conv']=R.syc/R.sy; F['bf_short_yd_ypc']=R.syy/R.sy               # 13
    F['bf_ret_yds_pg']=R.ret_yds/n                                                                                        # 15
    # 14 SOS: mean pre-game margin_pg of the opponents this team faced in its prior 8 games; opp-adjusted YPP diff
    key=F.set_index(['game_id','team'])
    om=key.bf_margin_pg.reindex(list(zip(F.game_id,F.opp))).values;oyd=key.bf_ypp_diff.reindex(list(zip(F.game_id,F.opp))).values
    F['_om']=np.where(T.played,om,np.nan);F['_oyd']=np.where(T.played,oyd,np.nan)
    F['bf_sos']=F.groupby('team')._om.transform(lambda s:s.shift(1).rolling(8,min_periods=3).mean())
    F['bf_ypp_diff_adj']=F.bf_ypp_diff+F.groupby('team')._oyd.transform(lambda s:s.shift(1).rolling(8,min_periods=3).mean())   # 2 opp-adjusted
    F=F.drop(columns=['_om','_oyd'])
    return F
if __name__=='__main__':
    F=build();bf=[c for c in F if c.startswith('bf_')]
    print(F.shape,len(bf),'features');print(F[F.season==2026][bf].describe().T[['count','mean','min','max']].round(3).to_string())
    import re;sys.path.insert(0,'/workspace/football-db');from no_market_guard import banned
    bad=[c for c in F if banned(c)];assert not bad,bad
    if '--write' in sys.argv:
        c=duckdb.connect(DB);c.register('F',F);c.execute('create or replace table book_features as select * from F');c.close()
        print('WROTE book_features',len(F))
