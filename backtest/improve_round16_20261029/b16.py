"""R16 data build (read-only DuckDB, football metrics only, NO betting/line data).
PG: player-game REG 2018-2026 receptions/rec yds/rush yds/rush+rec with position, team, opp, prior trailing-8 means (pred proxies).
TG: team-game REG 2018-2026 defense sacks made + opponent dropbacks + pressure info (pfr) for sack models.
BL: 2026 backtest_lines rows mapped to game_id / player_id / position."""
import sys;sys.path.insert(0,'/workspace/football-db')
import duckdb,pandas as pd,numpy as np
from no_market_guard import scan
con=duckdb.connect('/workspace/football-db/football.duckdb',read_only=True)
bad,_,_=scan(con);assert not bad,bad
PG=con.execute("""
with p as (select * from pbp where season_type='REG' and season>=2018 and coalesce(two_point_attempt,0)=0),
rec as (select game_id,season,week,game_date,posteam team,defteam opp,receiver_player_id pid,sum(complete_pass) rec,sum(coalesce(receiving_yards,0)) recyd,count(*) tgt,
        sum(coalesce(air_yards,0)) ay from p where pass_attempt=1 and sack=0 and receiver_player_id is not null group by all),
ru as (select game_id,season,week,game_date,posteam team,defteam opp,rusher_player_id pid,sum(coalesce(rushing_yards,0)) rushyd,count(*) car from p where rush_attempt=1 and rusher_player_id is not null group by all)
select coalesce(rec.game_id,ru.game_id) game_id,coalesce(rec.season,ru.season) season,coalesce(rec."week",ru."week") "week",coalesce(rec.game_date,ru.game_date) game_date,
 coalesce(rec.team,ru.team) team,coalesce(rec.opp,ru.opp) opp,coalesce(rec.pid,ru.pid) pid,coalesce(rec,0) rec,coalesce(recyd,0) recyd,coalesce(tgt,0) tgt,coalesce(ay,0) ay,coalesce(rushyd,0) rushyd,coalesce(car,0) car
from rec full outer join ru on rec.game_id=ru.game_id and rec.pid=ru.pid""").df()
pos=con.execute("select gsis_id pid,position,display_name from players").df().drop_duplicates('pid')
PG=PG.merge(pos,on='pid',how='left');PG['rr']=PG.recyd+PG.rushyd
PG=PG.sort_values(['game_date','game_id']).reset_index(drop=True)
for c in ['rec','recyd','rushyd','rr','tgt','car','ay']:
    PG['m_'+c]=PG.groupby('pid')[c].transform(lambda x:x.shift().rolling(8,min_periods=3).mean())
PG.to_pickle('PG.pkl')
TG=con.execute("""select t.game_id,t.season,t.week,t.gameday,t.team,t.opp,o.sacks_taken sacks,o.pass_att+o.sacks_taken opp_db,o.qb_hits_taken opp_hits,
  t.sacks_taken,t.pass_att+t.sacks_taken own_db,t.qb_hits_taken from team_game t join team_game o on t.game_id=o.game_id and t.opp=o.team where t.game_type='REG' and t.season>=2018""").df()
pd_=con.execute("select game_id,team,sum(def_pressures) prs,sum(def_sacks) dsk,sum(def_times_hurried) hur,sum(def_times_hitqb) hit,sum(def_times_blitzed) blz from pfr_adv_def group by all").df()
pp_=con.execute("select game_id,team,sum(times_pressured) prd,sum(times_sacked) skd,sum(times_hurried) hud,sum(times_hit) htd from pfr_adv_pass group by all").df()
TG=TG.merge(pd_,on=['game_id','team'],how='left').merge(pp_.rename(columns={'team':'opp'}),on=['game_id','opp'],how='left')
TG.to_pickle('TG.pkl')
BL=con.execute('select * from backtest_lines').df()
G=con.execute("select game_id,season,week,away_team,home_team from games where season=2026").df()
BL['week']=BL.wk.str.extract(r'W(\d)').astype(int);BL[['away','home']]=BL.game.str.split('@',expand=True)
BL=BL.merge(G.rename(columns={'away_team':'away','home_team':'home'}),on=['week','away','home'],how='left')
BL['nm']=BL.who.str.replace(r' \d+ [A-Za-z +]+$','',regex=True)
P26=PG[PG.season==2026][['game_id','team','pid','display_name','position']]
BL=BL.merge(P26.rename(columns={'display_name':'nm','team':'tm2'}).drop_duplicates(['game_id','nm']),on=['game_id','nm'],how='left')
BL['tm']=BL.tm.fillna(BL.tm2)
nm=pos.drop_duplicates('display_name',keep=False).set_index('display_name').position
BL['position']=BL.position.fillna(BL.nm.map(nm))
print('unmapped games',BL.game_id.isna().sum(),'player rows',BL.who.notna().sum(),'unmapped players',(BL.who.notna()&BL.pid.isna()).sum(),'no position',(BL.who.notna()&BL.position.isna()).sum())
print(BL[BL.who.notna()&BL.position.isna()][['wk','who','tm','cat','act']].drop_duplicates('who').head(30).to_string())
BL.to_pickle('BL.pkl')
