#!/usr/bin/env python3
"""Regenerate SCHEMA.md (tables, row counts, columns) and QUALITY.md (data checks) from football.duckdb. Read-only on the DB."""
import duckdb,datetime,os,json
H=os.path.dirname(os.path.abspath(__file__));c=duckdb.connect(f'{H}/football.duckdb',read_only=True)
now=datetime.datetime.now().strftime('%Y-%m-%d %H:%M ET')
DESC={'games':'nflverse schedules 2005-2026, one row per game. `total` renamed to game_total_points (actual points) BEFORE the market drop; `result` = home margin (home_score-away_score). Betting columns dropped at ingest.',
'pbp':'nflverse play-by-play 2005-2026 (2005-20 r11data parquet, 2021-25 football parquet, 2026 football/pbp.csv.gz). Key game_id+play_id. vegas_* / spread / total_line columns dropped (none present in sources).',
'player_week':'nflverse player stats by game (stats_player), 2005-2026, REG+POST.','rosters_weekly':'nflverse weekly rosters 2005-2026.','snaps':'nflverse/PFR snap counts 2012-2026 (pfr_player_id; join players.pfr_id).',
'injuries':'nflverse official injury reports 2009-2026.','depth_charts_weekly':'nflverse weekly depth charts 2005-2024 (old format; history only).','depth_charts_daily':'ESPN daily depth charts: nflverse 2025 + football/depth.csv.gz 2026 (dt = pull time UTC).',
'pfr_adv_pass':'PFR advanced passing by game 2018-2026 (drops, bad throws, pressures, blitzes).','pfr_adv_def':'PFR advanced defense by game 2018-2026 (pressures, hurries, missed tackles, coverage).',
'ftn_charting':'FTN charting 2022-2026 (motion, play action, blitz, no-huddle, box counts).','participation':'NGS/FTN participation 2018-2025 (pass rushers, pressure, coverage, personnel). 2026 not published (404).',
'ngs_passing':'Next Gen Stats passing (week 0 = season).','ngs_rushing':'Next Gen Stats rushing.','ngs_receiving':'Next Gen Stats receiving.','officials':'nflverse game officials 2015-2026.','teams':'nflverse teams.','players':'football/players.csv (gsis/pfr/espn ids).',
'injuries_espn':'ESPN live injury list snapshots (pulled_et; history kept).','injuries_nflcom':'NFL.com injury report by week (football/nfl_inj.csv).','practice_reports':'Daily practice participation log (inactives/practice_log.csv).',
'inactives':'Official inactives + manual window files (window column; manual week from file date).','weather_forecast':'weather.gov hourly forecast from football/wx.json (matchup, hour ET, wind, gusts).','venue_overrides':'Neutral-site fixes keyed by game_id.',
'kick_wind':'Kicking by wind bucket (derived).','qb_wind':'QB by wind bucket (derived).','espn_games':'ESPN summary gameInfo: venue, weather, attendance (market keys never read).','espn_officials':'ESPN officials by game.',
'team_game':'DERIVED from pbp+games per team-game: plays, EPA, success, sacks, turnovers, drives, RZ drives, no-huddle, shotgun, neutral pass rate, PROE (percent units), penalties, points for/against.',
'player_usage':'DERIVED from pbp per player-game: targets, carries, air yards, RZ/inside-10 looks and team shares.',
'predictions_frozen':'predict.py: ONE row per game per model_version, frozen before kickoff, never overwritten (pred_id=game_id|model_version, unique). Winner, margin (pred_margin for pred_winner; pred_home_margin signed), total, p_win (derived Phi(margin/13.5)), winner_lower_prob_flag, kickoff_et, source file+sha+as-of, late (frozen after kickoff via --force-late/--test), is_test. Other published game props kept in game_props_json (ungraded).',
'predictions_frozen_lines':'predict.py: player/team stat lines for each frozen game (floor / prediction / ceiling, anytime-TD td_prob, lower_prob_flag = the published triangle marker). Child of predictions_frozen via pred_id.',
'predictions':'VIEW, read-only contract for Parlay Bot / others: live frozen lines (is_test excluded) joined to their game winner/margin/total/p_win. No market data.',
'prediction_grades':'grade.py: kind=game rows (winner_right, margin_abs_err, total_abs_err) and kind=line rows (actual, floor_hit = actual>=floor, pred_hit = actual>=prediction, within_range = floor<=actual<=ceiling, above_ceiling, td_hit) with football cause flags role/injury/script/weather/turnovers + cause_summary for misses. is_test copied from the frozen row; live rates must filter is_test=false.',
'game_script':'game_script.py: per team per game from pbp - plays, neutral sec/play (pace), PROE, neutral/leading/trailing pass rates, EPA/success, pressure faced and generated (pbp sacks+hits per dropback; PFR times_pressured/blitzed per dropback since 2026 participation is missing; FTN blitz rate + avg rushers where charted), explosive plays (pass>=20, rush>=10), turnovers/takeaways, penalties, red-zone trips/TDs.',
'backtest_lines':'OUR projected floor/prediction/ceiling stat lines vs actuals (floor_hitrate.py harness, W5-W7 MNF). No odds/market columns.','load_log':'One row per table per load (ts ET, mode, rows).'}
T=c.execute("select table_name,table_type from information_schema.tables order by table_type,table_name").fetchall()
o=[f'# football.duckdb schema (generated {now} by gen_docs.py)\n','Football-only. No betting or market-line data (James, Oct 27 2026). Betting data lives in /workspace/betting-db/ (Parlay Bot) and joins on game_id/season/week outside this DB. Guard: `no_market_guard.py football.duckdb`.\n',
'| table / view | type | rows | description |','|---|---|---|---|']
for t,ty in T:
    n=c.execute(f'select count(*) from "{t}"').fetchone()[0];o.append(f'| {t} | {"view" if ty=="VIEW" else "table"} | {n:,} | {DESC.get(t,"")} |')
o.append('\nMacros: `player_log(pattern)`, `team_log(team, season)`, `opp_allowed(team, season)` (table macros).\n\n## Columns\n')
for t,ty in T:
    cols=c.execute(f"select column_name,data_type from information_schema.columns where table_name='{t}' order by ordinal_position").fetchall()
    o.append(f'### {t}\n'+', '.join(f'`{a}` {b.lower()}' for a,b in cols)+'\n')
o.append('''## Prediction scripts (not called by update.py; run on their own schedule)

All use `/usr/bin/python3`, exit 0 on success / 1 on any error, log to `logs/<script>_YYYYMMDD.log`, and keep going past a bad game.

| script | writes | usage |
|---|---|---|
| predict.py | predictions_frozen, predictions_frozen_lines (view predictions) | `predict.py --game 2026_08_CAR_GB` before kickoff; `--week 8` freezes every not-yet-kicked-off game; `--dry-run`; `--force-late` (marks late=true); `--test --model-version <x-test>` for retro tests; `--purge-test <x-test>` |
| grade.py | prediction_grades, logs/grades_YYYYMMDD.md, reports/week_N_report.md | `grade.py --week 7 [--game ID] [--model-version V] [--tuesday-report]` |
| game_script.py | game_script | `game_script.py --week 7` (repeatable `--week`, or `--all`) |
| review.py | /workspace/football/backtest/REVIEW_YYYYMMDD.md (read-only on the DB) | `review.py [--season 2026] [--test-only] [--out PATH]` |

Test rows: `is_test=true` and a model_version containing `test`; excluded from the `predictions` view, from live grade summaries and from review.py unless `--test-only`.
''')
open(f'{H}/SCHEMA.md','w').write('\n'.join(o))
# ---------------- QUALITY
def one(s): return c.execute(s).fetchone()
def tab(s):
    r=c.execute(s);cols=[d[0] for d in r.description];rows=r.fetchall()
    return '\n'.join(['| '+' | '.join(cols)+' |','|'+'---|'*len(cols)]+['| '+' | '.join('' if v is None else str(v) for v in x)+' |' for x in rows])
Q=[f'# QUALITY.md - football.duckdb data-quality report (generated {now})\n']
Q.append('## Guard\n`no_market_guard.py football.duckdb` -> see last line of the latest logs/build_*.log; it is run after every load and update.py exits 1 if it fails.\n')
Q.append('## Season coverage\n'+tab("""select g.season, count(*) games, count(*) filter (where home_score is not null) played,
 (select count(distinct game_id) from pbp p where p.season=g.season) pbp_games, (select count(*) from pbp p where p.season=g.season) plays,
 count(referee) games_with_referee from games g group by 1 order by 1""")+'\n')
Q.append('## 2026 by week and source\n'+tab(f"""select w.week, (select count(*) from games g where season=2026 and g.week=w.week and home_score is not null) played,
 (select count(distinct game_id) from pbp where season=2026 and week=w.week) pbp_games, (select count(distinct game_id) from player_week where season=2026 and week=w.week) stat_games,
 (select count(distinct game_id) from snaps where season=2026 and week=w.week) snap_games, (select count(distinct nflverse_game_id) from ftn_charting where season=2026 and week=w.week) ftn_games,
 (select count(*) from ftn_charting where season=2026 and week=w.week) ftn_plays, (select count(distinct game_id) from pfr_adv_pass where season=2026 and week=w.week) pfr_games,
 (select count(*) from injuries where season=2026 and week=w.week) nflverse_inj, (select count(distinct game_id) from officials where season=2026 and week=w.week) officials_games
 from (select distinct week from games where season=2026 and week<=9) w order by 1""")+'\n')
Q.append('## Key checks\n')
chk=[('duplicate pbp keys (game_id, play_id)',"select count(*) from (select game_id,play_id from pbp group by 1,2 having count(*)>1)"),
('duplicate games',"select count(*)-count(distinct game_id) from games"),
('played games missing from pbp (2005+)',"select count(*) from games g where home_score is not null and game_id not in (select distinct game_id from pbp)"),
('team_game points != games score (rows)',"select count(*) from team_game where points is null"),
('game_total_points != home+away (played)',"select count(*) from games where home_score is not null and game_total_points<>home_score+away_score"),
('result != home-away margin (played)',"select count(*) from games where home_score is not null and result<>home_score-away_score"),
('player_week rows with no gsis match in players',"select count(*) from player_week s where season=2026 and not exists (select 1 from players p where p.gsis_id=s.player_id)"),
('2026 snaps rows with no pfr_id match in players',"select count(*) from snaps s where season=2026 and not exists (select 1 from players p where p.pfr_id=s.pfr_player_id)"),
('2026 played games with no referee in games',"select count(*) from games where season=2026 and home_score is not null and referee is null"),
('2026 played games with no officials rows',"select count(*) from games g where season=2026 and home_score is not null and not exists (select 1 from officials o where o.game_id=g.game_id)"),
('weather_forecast rows matched to a week-8 game',"select count(*) from weather_forecast w join games g using (game_id) where g.season=2026 and g.week=8"),
('participation rows 2026',"select count(*) from participation where season=2026"),
('inactives manual rows (week from official match or file date)',"select count(*) from inactives where src not like 'inactives/official%'")]
Q.append('| check | value |\n|---|---|')
for k,s in chk: Q.append(f'| {k} | {one(s)[0]} |')
Q.append('\n## Known issues / findings\n')
wx=one("select max(pulled_et), string_agg(distinct substr(hour_et,1,5),',') from weather_forecast")
Q+= [f'- **Weather is stale**: football/wx.json was pulled {wx[0]} ET for dates {wx[1]} (Week 7 matchups); wx.py has not been run for Week 8, so no Week 8 game has a forecast row. Run wx.py then `update.py --week 8 --light`.',
'- **Referees 2026**: nflverse schedules carry the referee for only part of the played 2026 games (table above); officials.parquet covers the rest only partly. ESPN gameInfo officials exist for the cached espn/*.json games only (espn_officials).',
'- **Participation 2026 not published** (nflverse pbp_participation_2026.parquet returns 404). Pressure features for 2026 must come from pfr_adv_pass/pfr_adv_def (times_pressured, hurries, hits) and FTN (blitz).',
'- **FTN 2026 partial for the latest week** (Week 7 ftn_plays far below a full week; FTN posts in batches). Re-run `update.py --week 7` later in the week.',
'- **Broken local files (not loaded)**: /workspace/football/ngs_pass.csv.gz and pp.csv.gz contain the text "Not Found", not data. NGS comes from nflverse nextgen_stats instead.',
'- **Manual inactives files have no season/week**: update.py assigns the official week their names match (>=80%), else the file-date week. All six manual_*.csv files (mtime Oct 28 10:09 ET) are Week 7 lists (100% match), so Week 8 has no inactives yet; TNF official inactives come ~6:45 PM ET.',
'- **depth charts change format in 2025** (weekly nflverse -> ESPN daily with dt); two tables: depth_charts_weekly (2005-24) and depth_charts_daily (2025-26).',
'- **PROE in team_game is in percent units** (nflverse pass_oe), neutral_pass_rate is a 0-1 rate.',
'- **Team abbreviations are historical** in nflverse (OAK/SD/STL in early seasons); join on game_id where possible.',
'- **kick_wind / qb_wind** CSVs have 3-row multi-index headers; loaded with generic column names (column0..). Use the source CSV header for labels.',
'- **Market data**: schedules arrive with spread/total/moneyline columns; they are renamed-then-dropped at ingest (`total` -> game_total_points first). ESPN summaries contain pickcenter/odds keys; only gameInfo is read.']
open(f'{H}/QUALITY.md','w').write('\n'.join(Q)+'\n')
print('wrote SCHEMA.md QUALITY.md')
