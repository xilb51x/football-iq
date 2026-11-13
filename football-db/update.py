#!/usr/bin/env python3
"""Football IQ football-only DuckDB: build / idempotent weekly upsert.  (Owner: Football IQ Bot. Football metrics only.)
James's hard rule (Oct 27 2026): NO betting/line data. Banned columns are dropped at ingest (no_market_guard.banned) after renames
(schedules `total` -> game_total_points first, so actual points are kept) and the guard runs after every load (build fails on exit 1).
Usage:
  /usr/bin/python3 update.py --full              # rebuild every table 2005-2026 (about 3-5 min)
  /usr/bin/python3 update.py --week N            # re-pull 2026 nflverse files, upsert season 2026 week N (+2026 snapshots), rebuild derived tables
  /usr/bin/python3 update.py --week N --no-fetch # same, without downloading (use files already in raw/ and /workspace/football)
Run after /workspace/football data_refresh.py (that script is not edited; this reads its outputs: pbp.csv.gz, sched.csv, players.csv, depth.csv.gz ...).
Re-running the same command gives the same rows (delete-by-key then insert)."""
import os,sys,glob,json,re,argparse,datetime,subprocess,duckdb
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from no_market_guard import banned
DB=os.environ.get('FDB',f'{H}/football.duckdb');F='/workspace/football';R='/workspace/r11data';N=f'{H}/raw/nflverse'
LO,CUR=2005,2026
def et_now(): return datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
def mt(p): return datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M')
def fl(x):
    try: return float(x)
    except Exception: return None
def q(c): return '"'+c.replace('"','""')+'"'
def L(paths): return '['+','.join("'"+p+"'" for p in paths)+']'
def pq(paths): return f"read_parquet({L(paths)},union_by_name=true)"
def csv(p,**kw):
    o=','.join(f"{k}={v}" for k,v in kw.items()); return f"read_csv('{p}',union_by_name=true,sample_size=-1{(','+o) if o else ''})"
def yrs(kind,first=LO,last=CUR):
    return [f for y in range(first,last+1) for f in [f'{N}/{kind}_{y}.parquet'] if os.path.exists(f)]
# ------------------------------------------------------------------ sources
# name: (relation SQL, renames, key cols, mode)  mode: 'week' = season+week upsert; 'season' = replace whole 2026 season; 'snap' = replace table
def pbp_src(con):
    hist=[f'{R}/pbp_{y}.parquet' for y in range(LO,2021)]+[f'{F}/pbp_{y}.parquet' for y in range(2021,CUR)]
    return {'hist':pbp_hist(hist),'cur':f"read_csv('{F}/pbp.csv.gz',sample_size=-1,all_varchar=false)"}
def pbp_hist(fs): return pq(fs)
def sources():
    S={}
    S['games']=(f"(select * from read_parquet('{N}/schedules.parquet') where season>={LO})",{'total':'game_total_points'},['game_id'],'season')
    S['player_week']=(pq(yrs('stats_player')),{},['player_id','season','week','season_type'],'week')
    S['rosters_weekly']=(pq(yrs('rosters')),{},['gsis_id','season','week','team'],'week')
    S['snaps']=(pq(yrs('snaps',2012)),{},['pfr_player_id','game_id'],'week')
    S['injuries']=(pq(yrs('injuries',2009)),{},['gsis_id','season','week','team'],'week')
    S['depth_charts_weekly']=(pq(yrs('depth_charts',LO,2024)),{'club_code':'team'},None,'static')
    S['pfr_adv_pass']=(pq(yrs('pfr_pass',2018)),{},['pfr_player_id','game_id'],'week')
    S['pfr_adv_def']=(pq(yrs('pfr_def',2018)),{},['pfr_player_id','game_id'],'week')
    S['ftn_charting']=(pq(sorted(glob.glob(f'{R}/ftn_20*.parquet'))),{},['nflverse_game_id','nflverse_play_id'],'week')
    S['participation']=(f"(select cast(substr(nflverse_game_id,1,4) as int) as season, cast(substr(nflverse_game_id,6,2) as int) as week, * from {pq(sorted(glob.glob(f'{R}/part_20*.parquet'))+yrs('participation',CUR))})",{},['nflverse_game_id','play_id'],'week')
    S['ngs_passing']=(f"(select * from read_parquet('{N}/ngs_passing.parquet') where season>={LO})",{},None,'season')
    S['ngs_rushing']=(f"(select * from read_parquet('{N}/ngs_rushing.parquet') where season>={LO})",{},None,'season')
    S['ngs_receiving']=(f"(select * from read_parquet('{N}/ngs_receiving.parquet') where season>={LO})",{},None,'season')
    S['officials']=(f"(select coalesce(g.game_id,o.game_id) as game_id, o.game_id as old_game_id, o.* exclude (game_id) from read_parquet('{N}/officials.parquet') o left join read_parquet('{N}/schedules.parquet') g on cast(g.old_game_id as varchar)=cast(o.game_id as varchar) where o.season>={LO})",{},None,'season')
    S['teams']=(f"read_parquet('{N}/teams.parquet')",{},None,'snap')
    S['players']=(csv(f'{F}/players.csv'),{},None,'snap')
    S['depth_charts_daily']=(f"(select 2025 as season,* from read_parquet('{N}/depth_charts_2025.parquet') union all by name select {CUR} as season,* from {csv(F+'/depth.csv.gz')})",{},None,'snap')
    return S
# ------------------------------------------------------------------ helpers
def cols_of(con,rel): return [r[0] for r in con.execute(f"describe select * from {rel}").fetchall()]
def select_list(con,rel,ren,existing=None):
    out=[];dropped=[]
    for c in cols_of(con,rel):
        n=ren.get(c,c)                       # rename FIRST (total -> game_total_points), then the market drop
        if banned(n): dropped.append(c);continue
        if existing is not None and n not in existing: continue
        out.append(f"{q(c)} as {q(n)}" if n!=c else q(c))
    return ', '.join(out),dropped
LOG=[]
def log(t,mode,n,note=''): LOG.append((et_now(),t,mode,n,note));print(f'  {t:<22} {mode:<10} {n:>10} {note}',flush=True)
def tcols(con,t): return {r[0] for r in con.execute(f"select column_name from information_schema.columns where table_name='{t}'").fetchall()}
def exists(con,t): return bool(con.execute(f"select 1 from information_schema.tables where table_name='{t}'").fetchone())
def load(con,t,rel,ren,mode,full,week):
    if full or not exists(con,t) or mode in ('snap',):
        sl,dr=select_list(con,rel,ren);con.execute(f"create or replace table {t} as select {sl} from {rel}")
        log(t,'create',con.execute(f'select count(*) from {t}').fetchone()[0],f"dropped market cols: {','.join(dr)}" if dr else '');return
    if mode=='static': log(t,'kept',con.execute(f'select count(*) from {t}').fetchone()[0],'history only');return
    have=tcols(con,t);sl,dr=select_list(con,rel,ren,have)
    w=f"season={CUR}"+(f" and week={week}" if mode=='week' else '')
    con.execute(f"delete from {t} where {w}")
    con.execute(f"insert into {t} by name select {sl} from {rel} where {w}")
    log(t,f'upsert {mode}',con.execute(f'select count(*) from {t} where {w}').fetchone()[0],f'rows for {w}')
# ------------------------------------------------------------------ pbp
def load_pbp(con,full,week):
    hist=[f'{R}/pbp_{y}.parquet' for y in range(LO,2021)]+[f'{F}/pbp_{y}.parquet' for y in range(2021,CUR)]
    cur=f"read_csv('{F}/pbp.csv.gz',sample_size=-1)"
    if full or not exists(con,'pbp'):
        sl,dr=select_list(con,pq(hist),{});con.execute(f"create or replace table pbp as select {sl} from {pq(hist)}")
        log('pbp','create',con.execute('select count(*) from pbp').fetchone()[0],f'2005-2025 (local parquet){"; dropped "+",".join(dr) if dr else ""}')
        w=f"season={CUR}"
    else: w=f"season={CUR} and week={week}"
    have=tcols(con,'pbp');sl,dr=select_list(con,cur,{},have)
    # cast to the table's types (csv inference can differ from parquet)
    ty=dict(con.execute("select column_name,data_type from information_schema.columns where table_name='pbp'").fetchall())
    curc=set(cols_of(con,cur));sel=','.join(f"try_cast({q(c)} as {ty[c]}) as {q(c)}" for c in ty if c in curc and not banned(c))
    con.execute(f"delete from pbp where {w}");con.execute(f"insert into pbp by name select {sel} from {cur} where {w}")
    log('pbp','upsert',con.execute(f'select count(*) from pbp where {w}').fetchone()[0],f'2026 from football/pbp.csv.gz ({mt(F+"/pbp.csv.gz")} ET), {w}')
# ------------------------------------------------------------------ local 2026 football files (snapshots)
def week_of(con,ts):
    """2026 week a local file belongs to: first week whose last game day is on/after the file date (Tue/Wed files -> upcoming week)."""
    r=con.execute(f"select min(week) from (select week,max(cast(gameday as date)) d from games where season={CUR} and game_type='REG' group by week) where d>=cast('{ts[:10]}' as date)").fetchone()[0]
    return r
def load_local(con,week):
    wk=json.load(open(f'{F}/week.json'))
    # injuries / practice / inactives
    p=f'{F}/espn_inj_all.csv'
    con.execute("create table if not exists injuries_espn as select *, ''::varchar pulled_et, 0 as season, 0 as week from "+csv(p)+" limit 0")
    con.execute(f"delete from injuries_espn where pulled_et='{mt(p)}'")
    con.execute(f"insert into injuries_espn by name select *, '{mt(p)}' pulled_et, {CUR} as season, {week_of(con,mt(p))} as week from {csv(p)}")
    log('injuries_espn','snapshot',con.execute(f"select count(*) from injuries_espn where pulled_et='{mt(p)}'").fetchone()[0],f'ESPN live list pulled {mt(p)} ET (history of snapshots kept)')
    p=f'{F}/nfl_inj.csv';wn=week_of(con,mt(p))
    con.execute("create table if not exists injuries_nflcom as select *, ''::varchar pulled_et, 0 as season, 0 as week from "+csv(p)+" limit 0")
    con.execute(f"delete from injuries_nflcom where season={CUR} and week={wn}")
    con.execute(f"insert into injuries_nflcom by name select *, '{mt(p)}' pulled_et, {CUR} as season, {wn} as week from {csv(p)}")
    log('injuries_nflcom','upsert',con.execute(f"select count(*) from injuries_nflcom where week={wn}").fetchone()[0],f'NFL.com report week {wn} pulled {mt(p)} ET')
    con.execute(f"create or replace table practice_reports as select * from {csv(F+'/inactives/practice_log.csv')}")
    log('practice_reports','create',con.execute('select count(*) from practice_reports').fetchone()[0],'inactives/practice_log.csv (all days)')
    parts=[f"select team,name,pos,sources,season,week,'official' as window,'inactives/official_inactives.csv' src from {csv(F+'/inactives/official_inactives.csv')}"]
    if os.path.exists(f'{F}/inactives/postgame_dnp.csv'):   # ROUND 19 (Nov 13 2026): post-game ESPN didNotPlay backfill (fetch_extra.py); grading/backtest data only
        parts.append(f"select team,name,pos,sources,season,week,'postgame_dnp' as window,'inactives/postgame_dnp.csv' src from {csv(F+'/inactives/postgame_dnp.csv')}")
    for f in sorted(glob.glob(f'{F}/inactives/manual_*.csv')):
        win=os.path.basename(f)[7:-4];w=week_of(con,mt(f))
        parts.append(f"select team,name,pos,sources,{CUR} as season,{w} as week,'{win}' as window,'inactives/{os.path.basename(f)} ({mt(f)} ET)' src from {csv(f)}")
    con.execute("create or replace table inactives as "+' union all by name '.join(parts))
    # manual window files have no season/week: if their names match an official week (>=80% of rows), use that week; else keep the file-date week
    con.execute("""update inactives m set week=x.wk from (
        select src, arg_max(o.week, cnt) wk, max(cnt)*1.0/any_value(tot) share from (
          select m.src, o.week, count(*) cnt, (select count(*) from inactives z where z.src=m.src) tot
          from inactives m join inactives o on o.team=m.team and o.name=m.name and o.src like 'inactives/official%'
          where m.src like 'inactives/manual%' group by 1,2) o group by src) x
      where m.src=x.src and x.share>=0.8""")
    log('inactives','create',con.execute('select count(*) from inactives').fetchone()[0],'official + manual window files (manual week = file date)')
    # weather / venue
    rows=[]
    for fn in ('wx.json',):
        p=f'{F}/{fn}';d=json.load(open(p))
        for k,v in d.items():
            if k.startswith('_') or not isinstance(v,list): continue
            gust={}
            for r in v:
                if r and r[0]=='gusts_mph_that_day': gust={g[0][5:16]:g[1] for g in r[1]}
            for r in v:
                if r and r[0]!='gusts_mph_that_day' and len(r)>=6:
                    rows.append((k,r[0],fl(r[1]),r[2],r[3],fl(r[4]),r[5],fl(gust.get(r[0])),mt(p)))
    con.execute("create or replace table weather_forecast(matchup varchar, hour_et varchar, temp_f double, wind varchar, wind_dir varchar, precip_pct double, sky varchar, gust_mph double, pulled_et varchar)")
    if rows: con.executemany("insert into weather_forecast values (?,?,?,?,?,?,?,?,?)",rows)
    con.execute(f"""create or replace table weather_forecast as select w.*, try_cast(regexp_extract(wind,'(\\d+)',1) as int) wind_mph,
        (select game_id from games g where g.season={CUR} and g.away_team||'_'||g.home_team=w.matchup and abs(datediff('day',cast(g.gameday as date),cast('{CUR}-'||substr(w.hour_et,1,5) as date)))<=1) game_id from weather_forecast w""")
    log('weather_forecast','create',len(rows),f'wx.json pulled {mt(F+"/wx.json")} ET')
    vo=json.load(open(f'{F}/venue_overrides.json'));vr=[(k,json.dumps(v)) for k,v in vo.items() if not k.startswith('_')]
    con.execute("create or replace table venue_overrides(game_id varchar, override_json varchar)");vr and con.executemany("insert into venue_overrides values (?,?)",vr)
    log('venue_overrides','create',len(vr))
    for t,fn in (('kick_wind','kick_wind.csv'),('qb_wind','qb_wind.csv')):
        con.execute(f"create or replace table {t} as select * from read_csv('{F}/{fn}',skip=3,header=false)")
        log(t,'create',con.execute(f'select count(*) from {t}').fetchone()[0],f'{fn} (derived split table, header rows skipped)')
    # ESPN game summaries: venue/weather/attendance/officials only (market keys never read)
    eg=[];eo=[]
    for f in sorted(glob.glob(f'{F}/espn/*.json')):
        try: d=json.load(open(f))
        except Exception: continue
        gi=d.get('gameInfo') or {};v=gi.get('venue') or {};wx=gi.get('weather') or {};hd=(d.get('header') or {}).get('competitions',[{}])[0]
        eid=os.path.basename(f)[:-5]
        eg.append((eid,v.get('fullName'),(v.get('address') or {}).get('city'),v.get('grass'),gi.get('attendance'),wx.get('temperature'),wx.get('gust'),wx.get('precipitation'),wx.get('displayValue'),hd.get('date'),mt(f)))
        for o in gi.get('officials') or []: eo.append((eid,o.get('displayName') or o.get('fullName'),(o.get('position') or {}).get('displayName'),o.get('order')))
    con.execute("create or replace table espn_games(espn_id varchar, venue varchar, city varchar, grass boolean, attendance double, temp_f double, gust_mph double, precip_pct double, weather_text varchar, kickoff_utc varchar, pulled_et varchar)")
    eg and con.executemany("insert into espn_games values (?,?,?,?,?,?,?,?,?,?,?)",eg)
    con.execute("create or replace table espn_games as select e.*, g.game_id from espn_games e left join games g on cast(g.espn as varchar)=e.espn_id")
    con.execute("create or replace table espn_officials(espn_id varchar, official_name varchar, position varchar, ord double)");eo and con.executemany("insert into espn_officials values (?,?,?,?)",eo)
    log('espn_games','create',len(eg),'espn/*.json gameInfo only');log('espn_officials','create',len(eo))
# ------------------------------------------------------------------ derived tables (rebuilt every run; deterministic)
DERIVED=r"""
create or replace table team_game as
with p as (select * from pbp where season_type='REG' or season_type='POST'),
g as (select game_id, season, week, game_type, gameday, home_team, away_team, home_score, away_score, game_total_points, result, roof, surface, temp, wind, referee from games),
o as (
 select game_id, any_value(season) as season, any_value(week) as week, posteam team, any_value(defteam) opp,
  count(*) filter (where play_type in ('pass','run')) plays,
  sum(pass_attempt) pass_att, sum(rush_attempt) rush_att, sum(yards_gained) filter (where play_type in ('pass','run')) yards,
  sum(yards_gained) filter (where play_type='pass') pass_yds_net, sum(yards_gained) filter (where play_type='run') rush_yds,
  avg(epa) filter (where play_type in ('pass','run')) epa_play, avg(success) filter (where play_type in ('pass','run')) success_rate,
  avg(epa) filter (where play_type='pass') pass_epa, avg(epa) filter (where play_type='run') rush_epa,
  sum(sack) sacks_taken, sum(qb_hit) qb_hits_taken, sum(interception) ints_thrown, sum(fumble_lost) fumbles_lost,
  sum(touchdown) filter (where posteam=td_team) tds, sum(case when field_goal_result='made' then 1 else 0 end) fg_made,
  count(distinct fixed_drive) drives, count(distinct fixed_drive) filter (where yardline_100<=20) rz_drives,
  avg(no_huddle) filter (where play_type in ('pass','run')) no_huddle_rate, avg(shotgun) filter (where play_type in ('pass','run')) shotgun_rate,
  avg(pass_attempt) filter (where play_type in ('pass','run') and wp between .2 and .8 and down<=2 and qtr<=3) neutral_pass_rate,
  avg(pass_oe) filter (where play_type in ('pass','run')) proe,
  sum(penalty) filter (where penalty_team=posteam) penalties
 from p where posteam is not null group by game_id, posteam)
select o.*, case when o.team=g.home_team then g.home_score else g.away_score end points,
 case when o.team=g.home_team then g.away_score else g.home_score end points_allowed, (o.team=g.home_team) is_home,
 g.game_type, g.gameday, g.game_total_points, g.roof, g.surface, g.temp, g.wind, g.referee
from o join g using (game_id);

create or replace table player_usage as
with p as (select * from pbp where play_type in ('pass','run') and posteam is not null),
t as (select game_id, posteam team, count(*) filter (where receiver_player_id is not null) tm_targets, count(*) filter (where rusher_player_id is not null and play_type='run') tm_carries,
      sum(air_yards) filter (where receiver_player_id is not null) tm_air, count(*) filter (where receiver_player_id is not null and yardline_100<=20) tm_rz_targets,
      count(*) filter (where play_type='run' and rusher_player_id is not null and yardline_100<=20) tm_rz_carries,
      count(*) filter (where receiver_player_id is not null and yardline_100<=10) tm_i10_targets, count(*) filter (where play_type='run' and rusher_player_id is not null and yardline_100<=10) tm_i10_carries
      from p group by 1,2),
u as (
 select game_id, any_value(season) as season, any_value(week) as week, posteam team, pid player_id,
  sum(tgt) targets, sum(car) carries, sum(ay) air_yards, sum(rzt) rz_targets, sum(rzc) rz_carries, sum(i10t) i10_targets, sum(i10c) i10_carries, sum(tdn) tds
 from (select game_id, season, week, posteam, receiver_player_id pid, 1 tgt, 0 car, coalesce(air_yards,0) ay, (yardline_100<=20)::int rzt, 0 rzc, (yardline_100<=10)::int i10t, 0 i10c, (td_player_id=receiver_player_id)::int tdn from p where receiver_player_id is not null
       union all select game_id, season, week, posteam, rusher_player_id, 0,1,0,0,(yardline_100<=20)::int,0,(yardline_100<=10)::int,(td_player_id=rusher_player_id)::int from p where play_type='run' and rusher_player_id is not null)
 group by game_id, posteam, pid)
select u.*, targets/nullif(tm_targets,0) target_share, carries/nullif(tm_carries,0) carry_share, air_yards/nullif(tm_air,0) air_yards_share,
 rz_targets/nullif(tm_rz_targets,0) rz_target_share, rz_carries/nullif(tm_rz_carries,0) rz_carry_share,
 i10_targets/nullif(tm_i10_targets,0) i10_target_share, i10_carries/nullif(tm_i10_carries,0) i10_carry_share
from u join t on u.game_id=t.game_id and u.team=t.team;

create or replace view v_team_game_log as select * from team_game order by season, week, team;
create or replace view v_player_game_log as
 select s.season, s.week, s.season_type, s.game_id, s.team, s.opponent_team, s.player_id, s.player_display_name, s.position,
  s.completions, s.attempts, s.passing_yards, s.passing_tds, s.passing_interceptions, s.sacks_suffered, s.carries, s.rushing_yards, s.rushing_tds,
  s.targets, s.receptions, s.receiving_yards, s.receiving_tds, s.fantasy_points_ppr,
  u.target_share, u.carry_share, u.air_yards_share, u.rz_target_share, u.rz_carry_share, u.i10_target_share, u.i10_carry_share,
  sn.offense_snaps, sn.offense_pct
 from player_week s left join player_usage u on u.game_id=s.game_id and u.player_id=s.player_id
 left join players pl on pl.gsis_id=s.player_id
 left join snaps sn on sn.game_id=s.game_id and sn.pfr_player_id=pl.pfr_id;
create or replace view v_opponent_allowed as
 select d.season, d.week, d.game_id, d.opp as defense_team, d.team as offense_team, d.points as points_allowed, d.yards as yards_allowed,
  d.pass_yds_net pass_yds_allowed, d.rush_yds rush_yds_allowed, d.epa_play epa_play_allowed, d.success_rate success_allowed, d.sacks_taken as def_sacks, d.ints_thrown as def_ints
 from team_game d;
create or replace view v_usage_shares as select season, week, game_id, team, player_id, targets, carries, air_yards, target_share, carry_share, air_yards_share from player_usage;
create or replace view v_redzone_share as select season, week, game_id, team, player_id, rz_targets, rz_carries, i10_targets, i10_carries, tds, rz_target_share, rz_carry_share, i10_target_share, i10_carry_share from player_usage where rz_targets+rz_carries>0;
create or replace view v_injuries_by_week as
 select season, week, team, full_name as name, position, report_status as status, report_primary_injury as injury, practice_status, 'nflverse injuries' src from injuries
 union all by name select season, week, team, name, pos as position, game_status as status, inj as injury, practice as practice_status, 'NFL.com report '||pulled_et src from injuries_nflcom
 union all by name select season, week, team, name, pos as position, 'Inactive' as status, null injury, null practice_status, src from inactives
  where coalesce("window",'') <> 'postgame_dnp';  -- r19-followups: post-game DNP backfill (healthy scratches too) is not a pre-game inactive
create or replace view v_referee_crews as
 select o.season, o.week, o.game_id, o.official_name, o.position, o.src, g.home_team, g.away_team, tg.penalties_both, tg.plays_both
 from (select game_id, season, week, official_name, position, 'officials' src from officials
       union all select game_id, season, week, referee, 'Referee', 'games.referee' from games x where referee is not null and not exists (select 1 from officials y where y.game_id=x.game_id)) o
 left join games g using (game_id)
 left join (select game_id, sum(penalties) penalties_both, sum(plays) plays_both from team_game group by 1) tg using (game_id);
create or replace view v_weather_venue as
 select g.game_id, g.season, g.week, g.gameday, g.gametime, g.away_team, g.home_team, g.stadium, g.roof, g.surface, g.temp, g.wind,
  vo.override_json, e.venue espn_venue, e.temp_f espn_temp_f, e.gust_mph espn_gust_mph, e.precip_pct espn_precip_pct,
  (select max(wind_mph) from weather_forecast w where w.game_id=g.game_id) forecast_max_wind_mph, (select max(pulled_et) from weather_forecast w where w.game_id=g.game_id) forecast_pulled_et
 from games g left join venue_overrides vo using (game_id) left join espn_games e using (game_id);
create or replace macro player_log(pat) as table select * from v_player_game_log where player_display_name ilike pat order by season, week;
create or replace macro team_log(tm, yr) as table select * from team_game where team=tm and season=yr order by week;
create or replace macro opp_allowed(tm, yr) as table select * from v_opponent_allowed where defense_team=tm and season=yr order by week;
"""
def guard():
    r=subprocess.run([sys.executable,f'{H}/no_market_guard.py',DB],capture_output=True,text=True)
    print('  '+(r.stdout.strip() or r.stderr.strip()).replace('\n','\n  '))
    if r.returncode!=0: sys.exit(f'NO-MARKET GUARD FAILED (exit {r.returncode}) - stop; fix the ingest before using the DB')
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--full',action='store_true');ap.add_argument('--week',type=int);ap.add_argument('--no-fetch',action='store_true');ap.add_argument('--light',action='store_true',help='with --week: no download, skip pbp/derived rebuild; only 2026 games + live snapshot tables (injuries, inactives, weather, ESPN)')
    a=ap.parse_args()
    if not a.full and not a.week: ap.error('give --full or --week N')
    if a.light and not a.week: ap.error('--light needs --week N')
    if not a.no_fetch and not a.light:
        print('fetch:',flush=True);subprocess.run([sys.executable,f'{H}/fetch_nflverse.py']+([] if a.full else ['--current']),check=False)
        # ROUND 19 (Nov 13 2026): data-gap step - FTN charting refresh, post-game inactives backfill for this week and the one before, participation probe
        if a.week: subprocess.run([sys.executable,f'{H}/fetch_extra.py','--dnp-weeks',','.join(str(w) for w in sorted({max(1,a.week-1),a.week}))],check=False)
    import time
    for i in range(60):                      # another process (scheduled job / reader in write mode) may hold the lock: wait up to 10 min
        try: con=duckdb.connect(DB);break
        except duckdb.IOException as e:
            if 'lock' not in str(e).lower() or i==59: raise
            print(f'  DB locked by another process; retry {i+1}/60 in 10 s',flush=True);time.sleep(10)
    con.execute("set memory_limit='3GB'; set threads=4; set preserve_insertion_order=false");con.execute(f"set temp_directory='{H}/.tmp'")
    print(f'{"FULL BUILD" if a.full else f"WEEK {a.week} UPSERT"} -> {DB} at {et_now()} ET',flush=True)
    for t,(rel,ren,key,mode) in sources().items():
        if a.light and t!='games': continue
        try:
            load(con,t,rel,ren,mode,a.full,a.week)
            if t=='games' and not a.light: load_pbp(con,a.full,a.week)
        except Exception as e: log(t,'ERROR',0,str(e)[:160])
    try: load_local(con,a.week)
    except Exception as e: log('local_files','ERROR',0,str(e)[:160])
    if not a.light:
        try: con.execute(DERIVED);log('team_game','derived',con.execute('select count(*) from team_game').fetchone()[0]);log('player_usage','derived',con.execute('select count(*) from player_usage').fetchone()[0])
        except Exception as e: log('derived','ERROR',0,str(e)[:160])
    con.execute("create table if not exists load_log(ts_et varchar, tbl varchar, mode varchar, n bigint, note varchar)");con.executemany("insert into load_log values (?,?,?,?,?)",LOG)
    con.close();guard()
    # backtest_lines = OUR projected floor/prediction/ceiling + actuals (no odds/market columns); guard re-run after it (parent clarification Oct 29 9:05 AM ET)
    r=subprocess.run([sys.executable,f'{H}/floor_hitrate.py','--export-duckdb',DB],capture_output=True,text=True);print('  backtest_lines:',(r.stdout+r.stderr).strip()[-200:]);guard()
    if r.returncode!=0: LOG.append((et_now(),'backtest_lines','ERROR',0,'floor_hitrate export failed'))
    errs=[x for x in LOG if x[2]=='ERROR']
    if errs: sys.exit(f'FAILED: {len(errs)} load error(s): '+'; '.join(f'{x[1]}: {x[4]}' for x in errs))
    print(f'DONE {et_now()} ET')
if __name__=='__main__': main()
