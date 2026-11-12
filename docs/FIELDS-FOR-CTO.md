# Football model field spec for the CTO DuckDB store (/workspace/football/db)
Football IQ Bot, Oct 29 2026. Football metrics only. **James's hard rule (Oct 27): no betting/line data in football tables.** Run `python3 /workspace/football-db/no_market_guard.py <db>` after every load (exit 1 = banned column present).

Keys everywhere: `game_id` (nflverse `2026_08_NE_CHI` style), `season`, `week`, `season_type`, `team` (nflverse abbr), `player_id` = gsis_id (`00-00xxxxx`). Map ESPN/PFR ids through players.csv (`gsis_id, espn_id, pfr_id`).

| Area | Source (nflverse release or local file) | Seasons | Key columns the model uses | Grain / key |
|---|---|---|---|---|
| Play-by-play (base for team stats, pace, red zone, EPA) | `pbp/play_by_play_{yr}.parquet`; local: r11data/pbp_2005-2020, football/pbp_2021-2025.parquet, football/pbp.csv.gz (2026) | 2005-26 | play_id, posteam, defteam, down, ydstogo, yardline_100, play_type, pass_attempt, rush_attempt, complete_pass, yards_gained, air_yards, yards_after_catch, epa, success, wp, sack, qb_hit, interception, touchdown, pass_touchdown, field_goal_result, kick_distance, passer/rusher/receiver_player_id, qb_dropback, no_huddle, shotgun, game_seconds_remaining, score_differential, posteam_score, defteam_score | game_id+play_id |
| Player week stats | `stats_player/stats_player_week_{yr}.parquet` | 2005-26 | completions, attempts, passing_yards/tds/interceptions, sacks_suffered, carries, rushing_yards/tds, targets, receptions, receiving_yards/tds, air_yards, target_share, air_yards_share, wopr, fg_made/att, def_sacks, def_qb_hits | player_id+game_id |
| Team week stats | `stats_team/stats_team_week_{yr}.parquet` (or aggregate pbp) | 2005-26 | points (from schedule scores), total yards, plays, sacks, FGs, INT | team+game_id |
| Usage / red-zone shares | derived from pbp | 2005-26 | target, carry, air-yard share per team-game; RZ (yardline_100<=20) and inside-10 targets/carries/TD share; trailing 4/8-game means | player+game |
| Pace | derived from pbp | 2005-26 | plays/game, sec/play (game_seconds_remaining deltas), no_huddle rate, neutral-script pass rate (wp .2-.8), PROE vs xpass | team+game |
| Pressure / coverage | `pbp_participation/pbp_participation_{yr}.parquet` (local r11data/part_2018-2025) | 2018-25 | was_pressure, time_to_throw, number_of_pass_rushers, defenders_in_box, offense_personnel, defense_coverage_type, defense_man_zone_type, route | nflverse_game_id+play_id |
| FTN charting | `ftn_charting/ftn_charting_{yr}.parquet` (local r11data/ftn_2022-2026) | 2022-26 | is_play_action, is_screen_pass, is_rpo, is_motion, n_blitzers, n_pass_rushers, n_defense_box, is_qb_out_of_pocket, is_catchable_ball, is_contested_ball, is_drop, is_interception_worthy, is_throw_away, is_qb_fault_sack | nflverse_game_id+nflverse_play_id |
| Snaps | `snap_counts/snap_counts_{yr}.parquet`; local football/snaps.csv | 2012-26 | offense_snaps/pct, defense_snaps/pct, st_snaps/pct (PFR ids: pfr_player_id, pfr_game_id) | pfr_player_id+game_id |
| Rosters | `weekly_rosters/roster_weekly_{yr}.parquet`; football/players.csv | 2005-26 | gsis_id, team, position, depth_chart_position, status, jersey_number, years_exp | player+season+week |
| Depth charts / starters | football/depth.csv.gz (ESPN, daily `dt`) ; nflverse `depth_charts` (history; check coverage) | 2026 (+history) | dt, team, gsis_id, espn_id, pos_abb, pos_slot, pos_rank (rank 1 = starter) | team+dt+pos_slot+pos_rank |
| Injuries (official) | `injuries/injuries_{yr}.parquet` (local r11data/inj_2009-2026); football/nfl_inj.csv | 2009-26 | gsis_id, team, week, position, report_status (Out/Doubtful/Questionable), report_primary_injury, practice_status | player+season+week |
| Injuries (live) | football/espn_inj_all.csv (+ src_hist snapshots); inactives/practice_log.csv | 2026 | team, name, pos, status, inj, ret, date (ET), comment | team+name+date snapshot |
| Inactives | football/inactives/official_inactives.csv, inactives/manual_{tnf,early,1pm,late,snf,mnf}.csv | 2026 | team, name, pos, sources, season, week (manual files lack season/week: add from week.json at load) | team+name+season+week |
| Schedule / venue | `schedules/games.parquet` (football/sched.csv is the stripped copy) | 1999-26 | game_id, gameday, gametime, weekday, home/away_team, home/away_score, result (actual margin), total (actual points), overtime, away/home_rest, div_game, roof, surface, temp, wind, stadium_id, stadium, home/away_coach, home/away_qb_id, referee | game_id |
| Referee crews | `officials/officials.parquet` + schedules.referee | 2015-26 | game_id, official_id, official_name, position, jersey_number; derive per-crew penalties/game, flags, pace from pbp penalty | game_id+official_id |
| Weather (forecast) | football/wx.json (wx.py, hourly per matchup), wx_kick.json, kick_wind.csv, qb_wind.csv, venue_overrides.json | 2026 | matchup key, hour (ET), temp F, wind mph, wind dir, precip, sky, day gusts; dome/roof override | game+hour |
| Teams | `teams/teams_colors_logos.csv` | all | team_abbr, team_name, team_conf, team_division | team |
| Model snapshots (optional) | football/off.pkl, de.pkl, st.pkl (32-row team ratings: epa, sr, expl, proe, sack, hit, punt_net...) | 2026 | as-is, stamp with build time | team+build_ts |
| Backtest lines | football/backtest/triplet_backtest_lines_20261026.csv + backtest/w7_mnf/lines.csv (pub) | 2026 W2-W7 | wk, SET, game, who, tm, cat, floor, pred, act | wk+game+who+cat. Load with `python3 /workspace/football-db/floor_hitrate.py --export-duckdb <db>` |

Not needed in the DB: all.pkl / clean.pkl (pbp copies), R/US/VP/VPB/VPN.pkl (model outputs; keep in model dirs).

## DROP list (strip at ingest, never load into football tables)
Exact columns: `spread_line, total_line, away_moneyline, home_moneyline, away_spread_odds, home_spread_odds, over_odds, under_odds, vegas_wp, vegas_home_wp, vegas_wpa, vegas_home_wpa` (nflverse schedules + pbp), ESPN keys `pickcenter, odds, againstTheSpread` (summary JSON; also `spread`/`overUnder` in the nfl_game_pull.py snippet), and any implied team total, money %, bets %, handle, opening/closing line, DraftKings/FanDuel/sportsbook or Linemate field.
Pattern the guard applies to every column and table name: `spread|moneyline|odds|vegas|implied|total_line|over_?under|pickcenter|against_the_spread|ats_|money_pct|bets_pct|handle|sportsbook|draftkings|fanduel|linemate|opening_line|closing_line|line_move`.
Allowed and needed: schedules `total` and `result` (actual points and margin), nflfastR `wp`/`home_wp`/`wpa` (model, not market).
Linemate/betting-side data belongs in a separate database owned by Parlay Bot/Technology; no football table or view may join to it.

## Checks the hook expects
- `no_market_guard.py <db>` → exit 0.
- `floor_hitrate.py --db <db> [--table backtest_lines]` → `ROUND14 CHECK: OK all 14 categories match` (verified Oct 29 on the harness CSVs and on a DuckDB export).

## Gaps vs /workspace/football/db/schema.json (read 8:44 AM ET Oct 29)
Covered: games, team_game, player_game, snaps, pbp_agg, injuries, injuries_espn, practice_reports, inactives, depth, players.
Missing for the model: officials (referee crews), weather (wx.json, kick_wind/qb_wind, venue_overrides), FTN charting, participation/pressure (was_pressure, time_to_throw), weekly rosters, teams, red-zone and usage-share fields in pbp_agg/player_game (or play-level pbp), manual_*.csv inactives (only official_inactives.csv listed), backtest_lines.
Check: `global_drop_columns` includes `total` while games renames `total` -> `game_total_points`. Make sure the rename happens before the drop, or actual game points are lost (the guard allows `game_total_points`).
