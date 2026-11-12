#!/usr/bin/env python3
"""game_script.py - per team per game script/football context from play-by-play (football-only; NO betting/line data).

Writes table `game_script` (one row per team per game; offense = the team, defense columns = what that team's defense did):
 pace (neutral sec/play, plays), pass rate over expected (PROE, pbp pass_oe), neutral-script / leading / trailing pass rates,
 pressure (pbp sacks + QB hits per dropback; PFR times_pressured / blitzed / hurried per dropback, since 2026 participation
 data is missing; FTN blitz rate + avg pass rushers where charted), explosive plays (pass >=20, rush >=10 yds),
 turnovers, penalties, red-zone trips and TD rate, plus final score context.
Neutral script = win prob 20-80%, not in the last 2 minutes of either half, downs 1-3.
Usage
  /usr/bin/python3 game_script.py --week 7            # (re)build week 7 of --season (default 2026); replaces that week's rows
  /usr/bin/python3 game_script.py --week 1 --week 7   # several weeks
  /usr/bin/python3 game_script.py --all               # every season/week present in pbp
Exit: 0 ok, 1 any error (logged to logs/game_script_YYYYMMDD.log; other weeks continue)."""
import sys,os,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pred_lib as P
SQL="""
with p as (
 select *, case when (qtr in (2,4) and quarter_seconds_remaining<=120) then 0 else 1 end as not2min,
  game_seconds_remaining - lead(game_seconds_remaining) over (partition by game_id order by play_id) as secs
 from pbp where season=$s and week=$w and posteam is not null and coalesce(two_point_attempt,0)=0),
sc as (select * from p where play_type in ('pass','run') ),
neu as (select * from sc where wp between 0.2 and 0.8 and not2min=1 and down between 1 and 3),
off as (
 select game_id, posteam team, any_value(defteam) opp,
  count(*) plays, sum(qb_dropback) dropbacks, avg(pass) pass_rate, avg(pass_oe)/100.0 proe,
  avg(xpass) xpass_rate,
  sum(case when pass=1 and yards_gained>=20 then 1 else 0 end) explosive_pass,
  sum(case when play_type='run' and yards_gained>=10 then 1 else 0 end) explosive_rush,
  sum(sack) sacks_taken, sum(qb_hit) qb_hits_taken,
  avg(case when score_differential>=8 then pass end) pass_rate_leading8,
  avg(case when score_differential<=-8 then pass end) pass_rate_trailing8,
  avg(epa) epa_per_play, avg(success) success_rate
 from sc group by 1,2),
n as (select game_id, posteam team, count(*) neutral_plays, avg(pass) neutral_pass_rate, avg(pass_oe)/100.0 neutral_proe,
  median(case when secs between 0 and 60 then secs end) neutral_sec_per_play from neu group by 1,2),
t as (select game_id, posteam team, sum(interception) ints, sum(fumble_lost) fumbles_lost from p group by 1,2),
pen as (select game_id, penalty_team team, count(*) penalties, sum(penalty_yards) penalty_yards from pbp
        where season=$s and week=$w and penalty=1 and penalty_team is not null group by 1,2),
rz as (select game_id, posteam team, count(distinct fixed_drive) rz_trips,
  count(distinct case when fixed_drive_result='Touchdown' then fixed_drive end) rz_tds
  from p where yardline_100<=20 group by 1,2),
pfr as (select game_id, team, sum(times_pressured) pfr_pressured, sum(times_blitzed) pfr_blitzed, sum(times_hurried) pfr_hurried,
  sum(times_hit) pfr_hit, sum(times_sacked) pfr_sacked from pfr_adv_pass where season=$s and week=$w group by 1,2),
ftn as (select x.nflverse_game_id game_id, q.posteam team, count(*) ftn_dropbacks, avg(case when n_blitzers>0 then 1.0 else 0 end) ftn_blitz_rate,
  avg(n_pass_rushers) ftn_avg_rushers from ftn_charting x join p q on q.game_id=x.nflverse_game_id and q.play_id=x.nflverse_play_id
  where x.season=$s and x.week=$w and q.qb_dropback=1 group by 1,2)
select $s as season, $w as "week", o.game_id, o.team, o.opp, case when g.home_team=o.team then 'home' else 'away' end home_away,
 case when g.home_team=o.team then g.home_score else g.away_score end points_for,
 case when g.home_team=o.team then g.away_score else g.home_score end points_against,
 o.plays, n.neutral_plays, n.neutral_sec_per_play, o.pass_rate, o.xpass_rate, o.proe, n.neutral_pass_rate, n.neutral_proe,
 o.pass_rate_leading8, o.pass_rate_trailing8, o.epa_per_play, o.success_rate, o.dropbacks,
 o.sacks_taken, o.qb_hits_taken, (o.sacks_taken+o.qb_hits_taken)/nullif(o.dropbacks,0) pbp_pressure_rate_faced,
 pfr.pfr_pressured, pfr.pfr_pressured/nullif(o.dropbacks,0) pfr_pressure_rate_faced, pfr.pfr_blitzed/nullif(o.dropbacks,0) pfr_blitz_rate_faced,
 pfr.pfr_hurried, pfr.pfr_hit,
 ftn.ftn_dropbacks, ftn.ftn_blitz_rate ftn_blitz_rate_faced, ftn.ftn_avg_rushers ftn_avg_rushers_faced,
 d.sacks_taken def_sacks, (d.sacks_taken+d.qb_hits_taken)/nullif(d.dropbacks,0) def_pbp_pressure_rate,
 dp.pfr_pressured/nullif(d.dropbacks,0) def_pfr_pressure_rate, dp.pfr_blitzed/nullif(d.dropbacks,0) def_pfr_blitz_rate,
 df.ftn_blitz_rate def_ftn_blitz_rate, df.ftn_avg_rushers def_ftn_avg_rushers,
 o.explosive_pass, o.explosive_rush, o.explosive_pass+o.explosive_rush explosive_plays,
 d.explosive_pass+d.explosive_rush explosive_allowed,
 coalesce(t.ints,0) ints, coalesce(t.fumbles_lost,0) fumbles_lost, coalesce(t.ints,0)+coalesce(t.fumbles_lost,0) turnovers,
 coalesce(dt.ints,0)+coalesce(dt.fumbles_lost,0) takeaways,
 coalesce(pen.penalties,0) penalties, coalesce(pen.penalty_yards,0) penalty_yards,
 coalesce(rz.rz_trips,0) rz_trips, coalesce(rz.rz_tds,0) rz_tds, rz.rz_tds/nullif(rz.rz_trips,0) rz_td_rate,
 now() at time zone 'America/New_York' built_at_et
from off o left join n using(game_id,team) left join t using(game_id,team) left join pen using(game_id,team)
 left join rz using(game_id,team) left join pfr using(game_id,team) left join ftn using(game_id,team)
 left join off d on d.game_id=o.game_id and d.team=o.opp left join pfr dp on dp.game_id=o.game_id and dp.team=o.opp
 left join ftn df on df.game_id=o.game_id and df.team=o.opp left join t dt on dt.game_id=o.game_id and dt.team=o.opp
 left join games g on g.game_id=o.game_id
order by o.game_id, o.team"""
def build(con,s,w):
    q=SQL.replace('$s',str(int(s))).replace('$w',str(int(w)))
    df=con.execute(q).df()
    if not len(df): raise ValueError(f'no pbp rows for {s} week {w}')
    con.execute('begin')
    try:
        if con.execute("select count(*) from information_schema.tables where table_name='game_script'").fetchone()[0]:
            con.execute('delete from game_script where season=? and week=?',[s,w]);con.execute('insert into game_script by name select * from df')
        else: con.execute('create table game_script as select * from df')
        con.execute('commit')
    except Exception: con.execute('rollback');raise
    return df
def main():
    ap=P.AP(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--week',type=int,action='append');ap.add_argument('--season',type=int,default=2026);ap.add_argument('--all',action='store_true')
    a=ap.parse_args()
    if not a.week and not a.all: ap.error('give --week N (repeatable) or --all')
    try: con=P.connect()
    except Exception as e: P.log(f'ERROR open DB: {e}','game_script');return 1
    sw=con.execute('select distinct season,week from pbp order by 1,2').fetchall() if a.all else [(a.season,w) for w in a.week]
    err=0
    for s,w in sw:
        try:
            df=build(con,s,w)
            miss=df.pfr_pressure_rate_faced.isna().sum();ftn=df.ftn_dropbacks.notna().sum()
            P.log(f'BUILT game_script {s} wk{w}: {len(df)} team-games ({df.game_id.nunique()} games); PFR pressure missing for {miss}; FTN charted for {ftn} team-games','game_script')
        except Exception as e: err+=1;P.log(f'ERROR {s} wk{w}: {e}','game_script')
    bad=P.guard_ok(con)
    if bad: err+=1;P.log('ERROR NO-MARKET GUARD FAIL: '+', '.join(bad[:10]),'game_script')
    con.close();return 1 if err else 0
if __name__=='__main__': sys.exit(main())
