# /workspace/football-db - football-only DuckDB (owner: Football IQ Bot, Oct 29 2026)

**Football metrics only.** James's hard rule (Oct 27 2026): no betting or line data (spreads, totals, odds, moneylines, implied totals, Linemate money flow) in any table here. Betting data lives in `/workspace/betting-db/` (Parlay Bot) and is joined outside this DB on `game_id` / `season` / `week`. No table or view in this DB reads betting-db. See LINEMATE-NOTE.md.
Technology's helper runs the scheduled refresh and the Scribd baseline model on top of this DB using FIELDS-FOR-CTO.md and `no_market_guard.py`.

## Files
| file | what |
|---|---|
| football.duckdb | the database (~1.3 GB). Tables and row counts: SCHEMA.md |
| update.py | build / idempotent upsert; runs the guard after each load; exit 1 on any load error or guard failure |
| fetch_nflverse.py | downloads nflverse releases into raw/nflverse/, stripping banned columns at download |
| no_market_guard.py | fails (exit 1) if any table/view has a betting/line column. `--self-test` checks the rule set |
| floor_hitrate.py | floor hit-rate harness; `--export-duckdb football.duckdb` writes backtest_lines (OUR projections vs actuals, no market columns); `--db football.duckdb` re-checks Round 14 |
| gen_docs.py | regenerates SCHEMA.md and QUALITY.md from the DB (read-only) |
| inventory.py | INVENTORY.md of the local source files |
| fdb | `fdb [-csv|-md|-json] "SQL"` read-only query CLI (also linked as /usr/local/bin/fdb) |
| FIELDS-FOR-CTO.md | field spec / DROP list / gaps for Technology |
| QUALITY.md | data-quality report |

## Update commands (for scheduling; always /usr/bin/python3 - it has duckdb)
```
cd /workspace/football-db
/usr/bin/python3 update.py --full                  # full rebuild 2005-2026 (~1-3 min after downloads)
/usr/bin/python3 update.py --week 8                # weekly: re-download 2026 nflverse files, upsert season 2026 week 8, refresh 2026 games/snapshots, rebuild derived, guard, backtest_lines
/usr/bin/python3 update.py --week 8 --no-fetch     # same, using files already on disk
/usr/bin/python3 update.py --week 8 --light        # fast (~5 s): 2026 games + injuries/inactives/practice/weather/ESPN snapshots only, guard
/usr/bin/python3 gen_docs.py                       # refresh SCHEMA.md / QUALITY.md
/usr/bin/python3 no_market_guard.py football.duckdb   # exit 0 = clean
```
Suggested schedule (ET): Tue 6:00 AM `--week <last week>` (final stats; FTN/PFR fill in late) ; Wed-Sun 7:00 AM and 30 min before each window `--week <current> --light` (injuries, inactives, weather) ; Fri 6:00 AM `--week <last week> --no-fetch` is not needed (idempotent anyway).
Exit codes: 0 OK; 1 = a load step errored (others still loaded; see the FAILED line and `load_log`) or the guard failed. Logs: write to `logs/`.

### Hook to /workspace/football/data_refresh.py (not edited)
data_refresh.py refreshes `/workspace/football/` (pbp.csv.gz, sched.csv, players.csv, depth.csv.gz, snaps.csv, espn_inj_all.csv, nfl_inj.csv ...). update.py reads those files, so run it **after** data_refresh.py finishes, e.g.
`cd /workspace/football && /usr/bin/python3 data_refresh.py && cd /workspace/football-db && /usr/bin/python3 update.py --week $(python3 -c "import json;print(json.load(open('/workspace/football/week.json'))['week'])")`
(week.json key is "week"; for a just-finished week pass that week number). Weather: run football `wx.py` before `--light` or weather_forecast stays stale.

## Rules applied at ingest
1. Renames first: schedules `total` -> **game_total_points** (actual points scored, kept); `result` (home margin) kept; depth `club_code` -> team.
2. Then every column matching no_market_guard.banned() is dropped (spread_line, total_line, moneylines, odds, implied totals, vegas_*). ESPN summaries: only gameInfo (venue/weather/attendance/officials) is read; pickcenter/odds keys are never parsed.
3. Guard after every load; build stops with exit 1 if it fails.

## 10 example queries
```
fdb "select * from team_log('GB',2026)"                                          -- 1 team game log (EPA, success, PROE, points)
fdb "select week,targets,target_share,rz_target_share,offense_pct from player_log('%Tucker Kraft%') where season=2026"   -- 2 player log + usage + snaps
fdb "select defense_team, round(avg(points_allowed),1) pa, round(avg(epa_play_allowed),3) epa from v_opponent_allowed where season=2026 group by 1 order by epa"   -- 3 defenses by EPA allowed
fdb "select team, player_id, sum(rz_targets+rz_carries) rz_looks from player_usage where season=2026 group by 1,2 order by 3 desc limit 15"   -- 4 red-zone usage leaders
fdb "select * from v_injuries_by_week where season=2026 and week=8 and team in ('CAR','GB') order by team,status"   -- 5 injuries/inactives this week
fdb "select official_name, count(*) games, round(avg(penalties_both),1) pen from v_referee_crews where position='Referee' and season>=2024 group by 1 order by pen desc"   -- 6 referee crews and penalties
fdb "select game_id, stadium, roof, surface, forecast_max_wind_mph, espn_temp_f from v_weather_venue where season=2026 and week=8"   -- 7 weather / venue
fdb "select season, round(avg(game_total_points),1) pts, round(avg(abs(result)),1) margin from games where home_score is not null group by 1 order by 1"   -- 8 scoring environment by season (actual points)
fdb "select p.pfr_player_name, sum(times_pressured) pressured, sum(times_sacked) sacked from pfr_adv_pass p where season=2026 group by 1 order by 2 desc limit 10"   -- 9 QB pressure (2026 pressure source)
fdb "select cat, count(*) n, round(avg((act>=floor)::int),3) floor_hit from backtest_lines group by 1 order by 1"   -- 10 our projection floor hit rates (W5-W7 MNF harness)
```

## Prediction freeze / grading / game script / review (scheduled by the CTO; NOT called by update.py)
All four use `/usr/bin/python3`, exit 0 on success and 1 on any error, log to `logs/<script>_YYYYMMDD.log`, and keep going past a bad game. Football-only; each runs the no-market guard on the DB before exiting.
```
cd /workspace/football-db
/usr/bin/python3 predict.py --game 2026_08_CAR_GB        # freeze ONE game before kickoff -> predictions_frozen (+ predictions_frozen_lines)
/usr/bin/python3 predict.py --week 8                      # freeze every week-8 game that has not kicked off (already-frozen = SKIP, exit 0)
/usr/bin/python3 predict.py --week 8 --dry-run            # parse + show, write nothing
/usr/bin/python3 predict.py --game ID --force-late        # after kickoff: freezes with late=true (otherwise refused, exit 1)
/usr/bin/python3 grade.py --week 8                        # grade after the games -> prediction_grades, logs/grades_YYYYMMDD.md, summary paragraph
/usr/bin/python3 grade.py --week 8 --tuesday-report       # + reports/week_8_report.md (misses, football causes, ONE model change to test)
/usr/bin/python3 game_script.py --week 8                  # pbp -> game_script (pace, PROE, neutral splits, pressure, explosives, TOs, penalties, RZ)
/usr/bin/python3 review.py                                # read-only -> /workspace/football/backtest/REVIEW_YYYYMMDD.md
```
- Source for predict.py = latest `/workspace/football/week*/PUBLISHED.json` (or `--source GLOB`) whose as-of time (window `pulled`, else file mtime) is before kickoff and that contains the game. model_version defaults to `live-<sha12 of model_flags.json>`. Never overwrites a frozen row; a new model_version is a new row.
- Readers (e.g. Parlay Bot) should use the `predictions` view: live rows only, read-only.
- Test rows: `--test --model-version <something-test>` marks `is_test=true`; they are excluded from the `predictions` view, live grade summaries and review.py (`review.py --test-only` reviews them separately). Remove with `predict.py --purge-test <model_version>`.
- Week 7 retro test (Oct 29): `predict.py --week 7 --test --model-version retro-w7-test --source '/workspace/football/week7_window_*/PUBLISHED.json'` (floors filled from backtest_lines because the week-7 files are median-form).

---
**Repo note (Nov 12 2026):** `football.duckdb`, `raw/` and `logs/*` are runtime data on the box and are not in git. The DB path
is `$FDB` (default `<this folder>/football.duckdb`); scripts read model files from `/workspace/football`. See the top-level README.
