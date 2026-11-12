# football.duckdb schema (generated 2026-10-29 09:34 ET by gen_docs.py)

Football-only. No betting or market-line data (James, Oct 27 2026). Betting data lives in /workspace/betting-db/ (Parlay Bot) and joins on game_id/season/week outside this DB. Guard: `no_market_guard.py football.duckdb`.

| table / view | type | rows | description |
|---|---|---|---|
| backtest_lines | table | 2,700 | OUR projected floor/prediction/ceiling stat lines vs actuals (floor_hitrate.py harness, W5-W7 MNF). No odds/market columns. |
| depth_charts_daily | table | 1,269,076 | ESPN daily depth charts: nflverse 2025 + football/depth.csv.gz 2026 (dt = pull time UTC). |
| depth_charts_weekly | table | 734,659 | nflverse weekly depth charts 2005-2024 (old format; history only). |
| espn_games | table | 41 | ESPN summary gameInfo: venue, weather, attendance (market keys never read). |
| espn_officials | table | 14 | ESPN officials by game. |
| ftn_charting | table | 201,285 | FTN charting 2022-2026 (motion, play action, blitz, no-huddle, box counts). |
| game_script | table | 214 | game_script.py: per team per game from pbp - plays, neutral sec/play (pace), PROE, neutral/leading/trailing pass rates, EPA/success, pressure faced and generated (pbp sacks+hits per dropback; PFR times_pressured/blitzed per dropback since 2026 participation is missing; FTN blitz rate + avg rushers where charted), explosive plays (pass>=20, rush>=10), turnovers/takeaways, penalties, red-zone trips/TDs. |
| games | table | 5,970 | nflverse schedules 2005-2026, one row per game. `total` renamed to game_total_points (actual points) BEFORE the market drop; `result` = home margin (home_score-away_score). Betting columns dropped at ingest. |
| inactives | table | 456 | Official inactives + manual window files (window column; manual week from file date). |
| injuries | table | 93,111 | nflverse official injury reports 2009-2026. |
| injuries_espn | table | 800 | ESPN live injury list snapshots (pulled_et; history kept). |
| injuries_nflcom | table | 220 | NFL.com injury report by week (football/nfl_inj.csv). |
| kick_wind | table | 73 | Kicking by wind bucket (derived). |
| load_log | table | 255 | One row per table per load (ts ET, mode, rows). |
| ngs_passing | table | 6,186 | Next Gen Stats passing (week 0 = season). |
| ngs_receiving | table | 15,348 | Next Gen Stats receiving. |
| ngs_rushing | table | 6,312 | Next Gen Stats rushing. |
| officials | table | 22,012 | nflverse game officials 2015-2026. |
| participation | table | 382,557 | NGS/FTN participation 2018-2025 (pass rushers, pressure, coverage, personnel). 2026 not published (404). |
| pbp | table | 1,020,899 | nflverse play-by-play 2005-2026 (2005-20 r11data parquet, 2021-25 football parquet, 2026 football/pbp.csv.gz). Key game_id+play_id. vegas_* / spread / total_line columns dropped (none present in sources). |
| pfr_adv_def | table | 65,408 | PFR advanced defense by game 2018-2026 (pressures, hurries, missed tackles, coverage). |
| pfr_adv_pass | table | 5,667 | PFR advanced passing by game 2018-2026 (drops, bad throws, pressures, blitzes). |
| player_usage | table | 108,764 | DERIVED from pbp per player-game: targets, carries, air yards, RZ/inside-10 looks and team shares. |
| player_week | table | 381,370 | nflverse player stats by game (stats_player), 2005-2026, REG+POST. |
| players | table | 24,863 | football/players.csv (gsis/pfr/espn ids). |
| practice_reports | table | 3,276 | Daily practice participation log (inactives/practice_log.csv). |
| prediction_grades | table | 732 | grade.py: kind=game rows (winner_right, margin_abs_err, total_abs_err) and kind=line rows (actual, floor_hit = actual>=floor, pred_hit = actual>=prediction, within_range = floor<=actual<=ceiling, above_ceiling, td_hit) with football cause flags role/injury/script/weather/turnovers + cause_summary for misses. is_test copied from the frozen row; live rates must filter is_test=false. |
| predictions_frozen | table | 14 | predict.py: ONE row per game per model_version, frozen before kickoff, never overwritten (pred_id=game_id|model_version, unique). Winner, margin (pred_margin for pred_winner; pred_home_margin signed), total, p_win (derived Phi(margin/13.5)), winner_lower_prob_flag, kickoff_et, source file+sha+as-of, late (frozen after kickoff via --force-late/--test), is_test. Other published game props kept in game_props_json (ungraded). |
| predictions_frozen_lines | table | 718 | predict.py: player/team stat lines for each frozen game (floor / prediction / ceiling, anytime-TD td_prob, lower_prob_flag = the published triangle marker). Child of predictions_frozen via pred_id. |
| qb_wind | table | 17 | QB by wind bucket (derived). |
| rosters_weekly | table | 833,205 | nflverse weekly rosters 2005-2026. |
| snaps | table | 334,593 | nflverse/PFR snap counts 2012-2026 (pfr_player_id; join players.pfr_id). |
| team_game | table | 11,610 | DERIVED from pbp+games per team-game: plays, EPA, success, sacks, turnovers, drives, RZ drives, no-huddle, shotgun, neutral pass rate, PROE (percent units), penalties, points for/against. |
| teams | table | 36 | nflverse teams. |
| venue_overrides | table | 1 | Neutral-site fixes keyed by game_id. |
| weather_forecast | table | 48 | weather.gov hourly forecast from football/wx.json (matchup, hour ET, wind, gusts). |
| predictions | view | 0 | VIEW, read-only contract for Parlay Bot / others: live frozen lines (is_test excluded) joined to their game winner/margin/total/p_win. No market data. |
| v_injuries_by_week | view | 93,787 |  |
| v_opponent_allowed | view | 11,610 |  |
| v_player_game_log | view | 381,370 |  |
| v_redzone_share | view | 50,363 |  |
| v_referee_crews | view | 24,734 |  |
| v_team_game_log | view | 11,610 |  |
| v_usage_shares | view | 108,764 |  |
| v_weather_venue | view | 5,970 |  |

Macros: `player_log(pattern)`, `team_log(team, season)`, `opp_allowed(team, season)` (table macros).

## Columns

### backtest_lines
`wk` varchar, `SET` varchar, `game` varchar, `who` varchar, `tm` varchar, `cat` varchar, `floor` double, `pred` double, `act` double, `src` varchar

### depth_charts_daily
`season` integer, `dt` varchar, `team` varchar, `player_name` varchar, `espn_id` varchar, `gsis_id` varchar, `pos_grp_id` varchar, `pos_grp` varchar, `pos_id` varchar, `pos_name` varchar, `pos_abb` varchar, `pos_slot` bigint, `pos_rank` bigint

### depth_charts_weekly
`season` integer, `team` varchar, `week` integer, `game_type` varchar, `depth_team` varchar, `last_name` varchar, `first_name` varchar, `football_name` varchar, `formation` varchar, `gsis_id` varchar, `jersey_number` varchar, `position` varchar, `elias_id` varchar, `depth_position` varchar, `full_name` varchar

### espn_games
`espn_id` varchar, `venue` varchar, `city` varchar, `grass` boolean, `attendance` double, `temp_f` double, `gust_mph` double, `precip_pct` double, `weather_text` varchar, `kickoff_utc` varchar, `pulled_et` varchar, `game_id` varchar

### espn_officials
`espn_id` varchar, `official_name` varchar, `position` varchar, `ord` double

### ftn_charting
`ftn_game_id` integer, `nflverse_game_id` varchar, `season` integer, `week` integer, `ftn_play_id` integer, `nflverse_play_id` integer, `starting_hash` varchar, `qb_location` varchar, `n_offense_backfield` integer, `n_defense_box` integer, `is_no_huddle` boolean, `is_motion` boolean, `is_play_action` boolean, `is_screen_pass` boolean, `is_rpo` boolean, `is_trick_play` boolean, `is_qb_out_of_pocket` boolean, `is_interception_worthy` boolean, `is_throw_away` boolean, `read_thrown` varchar, `is_catchable_ball` boolean, `is_contested_ball` boolean, `is_created_reception` boolean, `is_drop` boolean, `is_qb_sneak` boolean, `n_blitzers` integer, `n_pass_rushers` integer, `is_qb_fault_sack` boolean, `date_pulled` timestamp with time zone

### game_script
`season` integer, `week` integer, `game_id` varchar, `team` varchar, `opp` varchar, `home_away` varchar, `points_for` integer, `points_against` integer, `plays` bigint, `neutral_plays` bigint, `neutral_sec_per_play` double, `pass_rate` double, `xpass_rate` double, `proe` double, `neutral_pass_rate` double, `neutral_proe` double, `pass_rate_leading8` double, `pass_rate_trailing8` double, `epa_per_play` double, `success_rate` double, `dropbacks` double, `sacks_taken` double, `qb_hits_taken` double, `pbp_pressure_rate_faced` double, `pfr_pressured` double, `pfr_pressure_rate_faced` double, `pfr_blitz_rate_faced` double, `pfr_hurried` double, `pfr_hit` double, `ftn_dropbacks` bigint, `ftn_blitz_rate_faced` double, `ftn_avg_rushers_faced` double, `def_sacks` double, `def_pbp_pressure_rate` double, `def_pfr_pressure_rate` double, `def_pfr_blitz_rate` double, `def_ftn_blitz_rate` double, `def_ftn_avg_rushers` double, `explosive_pass` double, `explosive_rush` double, `explosive_plays` double, `explosive_allowed` double, `ints` double, `fumbles_lost` double, `turnovers` double, `takeaways` double, `penalties` bigint, `penalty_yards` double, `rz_trips` bigint, `rz_tds` bigint, `rz_td_rate` double, `built_at_et` timestamp

### games
`game_id` varchar, `season` integer, `game_type` varchar, `week` integer, `gameday` varchar, `weekday` varchar, `gametime` varchar, `away_team` varchar, `away_score` integer, `home_team` varchar, `home_score` integer, `location` varchar, `result` integer, `game_total_points` integer, `overtime` integer, `old_game_id` varchar, `gsis` integer, `nfl_detail_id` varchar, `pfr` varchar, `pff` integer, `espn` varchar, `ftn` integer, `away_rest` integer, `home_rest` integer, `div_game` integer, `roof` varchar, `surface` varchar, `temp` integer, `wind` integer, `away_qb_id` varchar, `home_qb_id` varchar, `away_qb_name` varchar, `home_qb_name` varchar, `away_coach` varchar, `home_coach` varchar, `referee` varchar, `stadium_id` varchar, `stadium` varchar

### inactives
`team` varchar, `name` varchar, `pos` varchar, `sources` varchar, `season` bigint, `week` bigint, `window` varchar, `src` varchar

### injuries
`season` double, `game_type` varchar, `team` varchar, `week` double, `gsis_id` varchar, `position` varchar, `full_name` varchar, `first_name` varchar, `last_name` varchar, `report_primary_injury` varchar, `report_secondary_injury` varchar, `report_status` varchar, `practice_primary_injury` varchar, `practice_secondary_injury` varchar, `practice_status` varchar, `date_modified` timestamp with time zone, `season_type` varchar

### injuries_espn
`team` varchar, `name` varchar, `pos` varchar, `status` varchar, `inj` varchar, `ret` date, `date` timestamp, `comment` varchar, `pulled_et` varchar, `season` integer, `week` integer

### injuries_nflcom
`team` varchar, `name` varchar, `pos` varchar, `inj` varchar, `practice` varchar, `game_status` varchar, `pulled_et` varchar, `season` integer, `week` integer

### kick_wind
`column0` varchar, `column1` double, `column2` double, `column3` double, `column4` double

### load_log
`ts_et` varchar, `tbl` varchar, `mode` varchar, `n` bigint, `note` varchar

### ngs_passing
`season` integer, `season_type` varchar, `week` integer, `player_display_name` varchar, `player_position` varchar, `team_abbr` varchar, `avg_time_to_throw` double, `avg_completed_air_yards` double, `avg_intended_air_yards` double, `avg_air_yards_differential` double, `aggressiveness` double, `max_completed_air_distance` double, `avg_air_yards_to_sticks` double, `attempts` integer, `pass_yards` integer, `pass_touchdowns` integer, `interceptions` integer, `passer_rating` double, `completions` integer, `completion_percentage` double, `expected_completion_percentage` double, `completion_percentage_above_expectation` double, `avg_air_distance` double, `max_air_distance` double, `player_gsis_id` varchar, `player_first_name` varchar, `player_last_name` varchar, `player_jersey_number` integer, `player_short_name` varchar

### ngs_receiving
`season` integer, `season_type` varchar, `week` integer, `player_display_name` varchar, `player_position` varchar, `team_abbr` varchar, `avg_cushion` double, `avg_separation` double, `avg_intended_air_yards` double, `percent_share_of_intended_air_yards` double, `receptions` integer, `targets` integer, `catch_percentage` double, `yards` integer, `rec_touchdowns` integer, `avg_yac` double, `avg_expected_yac` double, `avg_yac_above_expectation` double, `player_gsis_id` varchar, `player_first_name` varchar, `player_last_name` varchar, `player_jersey_number` integer, `player_short_name` varchar

### ngs_rushing
`season` integer, `season_type` varchar, `week` integer, `player_display_name` varchar, `player_position` varchar, `team_abbr` varchar, `efficiency` double, `percent_attempts_gte_eight_defenders` double, `avg_time_to_los` double, `rush_attempts` integer, `rush_yards` integer, `avg_rush_yards` double, `rush_touchdowns` integer, `player_gsis_id` varchar, `player_first_name` varchar, `player_last_name` varchar, `player_jersey_number` integer, `player_short_name` varchar, `expected_rush_yards` double, `rush_yards_over_expected` double, `rush_yards_over_expected_per_att` double, `rush_pct_over_expected` double

### officials
`game_id` varchar, `old_game_id` varchar, `game_key` varchar, `official_name` varchar, `position` varchar, `jersey_number` integer, `official_id` varchar, `season` integer, `season_type` varchar, `week` integer

### participation
`season` integer, `week` integer, `nflverse_game_id` varchar, `old_game_id` varchar, `play_id` double, `possession_team` varchar, `offense_formation` varchar, `offense_personnel` varchar, `defenders_in_box` integer, `defense_personnel` varchar, `number_of_pass_rushers` integer, `players_on_play` varchar, `offense_players` varchar, `defense_players` varchar, `n_offense` integer, `n_defense` integer, `ngs_air_yards` double, `time_to_throw` double, `was_pressure` boolean, `route` varchar, `defense_man_zone_type` varchar, `defense_coverage_type` varchar, `offense_names` varchar, `defense_names` varchar, `offense_positions` varchar, `defense_positions` varchar, `offense_numbers` varchar, `defense_numbers` varchar

### pbp
`play_id` double, `game_id` varchar, `old_game_id` varchar, `home_team` varchar, `away_team` varchar, `season_type` varchar, `week` integer, `posteam` varchar, `posteam_type` varchar, `defteam` varchar, `side_of_field` varchar, `yardline_100` double, `game_date` varchar, `quarter_seconds_remaining` double, `half_seconds_remaining` double, `game_seconds_remaining` double, `game_half` varchar, `quarter_end` double, `drive` double, `sp` double, `qtr` double, `down` double, `goal_to_go` double, `time` varchar, `yrdln` varchar, `ydstogo` double, `ydsnet` double, `desc` varchar, `play_type` varchar, `yards_gained` double, `shotgun` double, `no_huddle` double, `qb_dropback` double, `qb_kneel` double, `qb_spike` double, `qb_scramble` double, `pass_length` varchar, `pass_location` varchar, `air_yards` double, `yards_after_catch` double, `run_location` varchar, `run_gap` varchar, `field_goal_result` varchar, `kick_distance` double, `extra_point_result` varchar, `two_point_conv_result` varchar, `home_timeouts_remaining` double, `away_timeouts_remaining` double, `timeout` double, `timeout_team` varchar, `td_team` varchar, `td_player_name` varchar, `td_player_id` varchar, `posteam_timeouts_remaining` double, `defteam_timeouts_remaining` double, `total_home_score` double, `total_away_score` double, `posteam_score` double, `defteam_score` double, `score_differential` double, `posteam_score_post` double, `defteam_score_post` double, `score_differential_post` double, `no_score_prob` double, `opp_fg_prob` double, `opp_safety_prob` double, `opp_td_prob` double, `fg_prob` double, `safety_prob` double, `td_prob` double, `extra_point_prob` double, `two_point_conversion_prob` double, `ep` double, `epa` double, `total_home_epa` double, `total_away_epa` double, `total_home_rush_epa` double, `total_away_rush_epa` double, `total_home_pass_epa` double, `total_away_pass_epa` double, `air_epa` double, `yac_epa` double, `comp_air_epa` double, `comp_yac_epa` double, `total_home_comp_air_epa` double, `total_away_comp_air_epa` double, `total_home_comp_yac_epa` double, `total_away_comp_yac_epa` double, `total_home_raw_air_epa` double, `total_away_raw_air_epa` double, `total_home_raw_yac_epa` double, `total_away_raw_yac_epa` double, `wp` double, `def_wp` double, `home_wp` double, `away_wp` double, `wpa` double, `home_wp_post` double, `away_wp_post` double, `total_home_rush_wpa` double, `total_away_rush_wpa` double, `total_home_pass_wpa` double, `total_away_pass_wpa` double, `air_wpa` double, `yac_wpa` double, `comp_air_wpa` double, `comp_yac_wpa` double, `total_home_comp_air_wpa` double, `total_away_comp_air_wpa` double, `total_home_comp_yac_wpa` double, `total_away_comp_yac_wpa` double, `total_home_raw_air_wpa` double, `total_away_raw_air_wpa` double, `total_home_raw_yac_wpa` double, `total_away_raw_yac_wpa` double, `punt_blocked` double, `first_down_rush` double, `first_down_pass` double, `first_down_penalty` double, `third_down_converted` double, `third_down_failed` double, `fourth_down_converted` double, `fourth_down_failed` double, `incomplete_pass` double, `touchback` double, `interception` double, `punt_inside_twenty` double, `punt_in_endzone` double, `punt_out_of_bounds` double, `punt_downed` double, `punt_fair_catch` double, `kickoff_inside_twenty` double, `kickoff_in_endzone` double, `kickoff_out_of_bounds` double, `kickoff_downed` double, `kickoff_fair_catch` double, `fumble_forced` double, `fumble_not_forced` double, `fumble_out_of_bounds` double, `solo_tackle` double, `safety` double, `penalty` double, `tackled_for_loss` double, `fumble_lost` double, `own_kickoff_recovery` double, `own_kickoff_recovery_td` double, `qb_hit` double, `rush_attempt` double, `pass_attempt` double, `sack` double, `touchdown` double, `pass_touchdown` double, `rush_touchdown` double, `return_touchdown` double, `extra_point_attempt` double, `two_point_attempt` double, `field_goal_attempt` double, `kickoff_attempt` double, `punt_attempt` double, `fumble` double, `complete_pass` double, `assist_tackle` double, `lateral_reception` double, `lateral_rush` double, `lateral_return` double, `lateral_recovery` double, `passer_player_id` varchar, `passer_player_name` varchar, `passing_yards` double, `receiver_player_id` varchar, `receiver_player_name` varchar, `receiving_yards` double, `rusher_player_id` varchar, `rusher_player_name` varchar, `rushing_yards` double, `lateral_receiver_player_id` varchar, `lateral_receiver_player_name` varchar, `lateral_receiving_yards` double, `lateral_rusher_player_id` varchar, `lateral_rusher_player_name` varchar, `lateral_rushing_yards` double, `lateral_sack_player_id` varchar, `lateral_sack_player_name` varchar, `interception_player_id` varchar, `interception_player_name` varchar, `lateral_interception_player_id` varchar, `lateral_interception_player_name` varchar, `punt_returner_player_id` varchar, `punt_returner_player_name` varchar, `lateral_punt_returner_player_id` varchar, `lateral_punt_returner_player_name` varchar, `kickoff_returner_player_name` varchar, `kickoff_returner_player_id` varchar, `lateral_kickoff_returner_player_id` varchar, `lateral_kickoff_returner_player_name` varchar, `punter_player_id` varchar, `punter_player_name` varchar, `kicker_player_name` varchar, `kicker_player_id` varchar, `own_kickoff_recovery_player_id` varchar, `own_kickoff_recovery_player_name` varchar, `blocked_player_id` varchar, `blocked_player_name` varchar, `tackle_for_loss_1_player_id` varchar, `tackle_for_loss_1_player_name` varchar, `tackle_for_loss_2_player_id` varchar, `tackle_for_loss_2_player_name` varchar, `qb_hit_1_player_id` varchar, `qb_hit_1_player_name` varchar, `qb_hit_2_player_id` varchar, `qb_hit_2_player_name` varchar, `forced_fumble_player_1_team` varchar, `forced_fumble_player_1_player_id` varchar, `forced_fumble_player_1_player_name` varchar, `forced_fumble_player_2_team` varchar, `forced_fumble_player_2_player_id` varchar, `forced_fumble_player_2_player_name` varchar, `solo_tackle_1_team` varchar, `solo_tackle_2_team` varchar, `solo_tackle_1_player_id` varchar, `solo_tackle_2_player_id` varchar, `solo_tackle_1_player_name` varchar, `solo_tackle_2_player_name` varchar, `assist_tackle_1_player_id` varchar, `assist_tackle_1_player_name` varchar, `assist_tackle_1_team` varchar, `assist_tackle_2_player_id` varchar, `assist_tackle_2_player_name` varchar, `assist_tackle_2_team` varchar, `assist_tackle_3_player_id` varchar, `assist_tackle_3_player_name` varchar, `assist_tackle_3_team` varchar, `assist_tackle_4_player_id` varchar, `assist_tackle_4_player_name` varchar, `assist_tackle_4_team` varchar, `tackle_with_assist` double, `tackle_with_assist_1_player_id` varchar, `tackle_with_assist_1_player_name` varchar, `tackle_with_assist_1_team` varchar, `tackle_with_assist_2_player_id` varchar, `tackle_with_assist_2_player_name` varchar, `tackle_with_assist_2_team` varchar, `pass_defense_1_player_id` varchar, `pass_defense_1_player_name` varchar, `pass_defense_2_player_id` varchar, `pass_defense_2_player_name` varchar, `fumbled_1_team` varchar, `fumbled_1_player_id` varchar, `fumbled_1_player_name` varchar, `fumbled_2_player_id` varchar, `fumbled_2_player_name` varchar, `fumbled_2_team` varchar, `fumble_recovery_1_team` varchar, `fumble_recovery_1_yards` double, `fumble_recovery_1_player_id` varchar, `fumble_recovery_1_player_name` varchar, `fumble_recovery_2_team` varchar, `fumble_recovery_2_yards` double, `fumble_recovery_2_player_id` varchar, `fumble_recovery_2_player_name` varchar, `sack_player_id` varchar, `sack_player_name` varchar, `half_sack_1_player_id` varchar, `half_sack_1_player_name` varchar, `half_sack_2_player_id` varchar, `half_sack_2_player_name` varchar, `return_team` varchar, `return_yards` double, `penalty_team` varchar, `penalty_player_id` varchar, `penalty_player_name` varchar, `penalty_yards` double, `replay_or_challenge` double, `replay_or_challenge_result` varchar, `penalty_type` varchar, `defensive_two_point_attempt` double, `defensive_two_point_conv` double, `defensive_extra_point_attempt` double, `defensive_extra_point_conv` double, `safety_player_name` varchar, `safety_player_id` varchar, `season` integer, `cp` double, `cpoe` double, `series` double, `series_success` double, `series_result` varchar, `order_sequence` double, `start_time` varchar, `time_of_day` varchar, `stadium` varchar, `weather` varchar, `nfl_api_id` varchar, `play_clock` varchar, `play_deleted` double, `play_type_nfl` varchar, `special_teams_play` double, `st_play_type` varchar, `end_clock_time` varchar, `end_yard_line` varchar, `fixed_drive` double, `fixed_drive_result` varchar, `drive_real_start_time` varchar, `drive_play_count` double, `drive_time_of_possession` varchar, `drive_first_downs` double, `drive_inside20` double, `drive_ended_with_score` double, `drive_quarter_start` double, `drive_quarter_end` double, `drive_yards_penalized` double, `drive_start_transition` varchar, `drive_end_transition` varchar, `drive_game_clock_start` varchar, `drive_game_clock_end` varchar, `drive_start_yard_line` varchar, `drive_end_yard_line` varchar, `drive_play_id_started` double, `drive_play_id_ended` double, `away_score` integer, `home_score` integer, `location` varchar, `result` integer, `total` integer, `div_game` integer, `roof` varchar, `surface` varchar, `temp` integer, `wind` integer, `home_coach` varchar, `away_coach` varchar, `stadium_id` varchar, `game_stadium` varchar, `aborted_play` double, `success` double, `passer` varchar, `passer_jersey_number` integer, `rusher` varchar, `rusher_jersey_number` integer, `receiver` varchar, `receiver_jersey_number` integer, `pass` double, `rush` double, `first_down` double, `special` double, `play` double, `passer_id` varchar, `rusher_id` varchar, `receiver_id` varchar, `name` varchar, `jersey_number` integer, `id` varchar, `fantasy_player_name` varchar, `fantasy_player_id` varchar, `fantasy` varchar, `fantasy_id` varchar, `out_of_bounds` double, `home_opening_kickoff` double, `qb_epa` double, `xyac_epa` double, `xyac_mean_yardage` double, `xyac_median_yardage` double, `xyac_success` double, `xyac_fd` double, `xpass` double, `pass_oe` double

### pfr_adv_def
`game_id` varchar, `pfr_game_id` varchar, `season` integer, `week` integer, `game_type` varchar, `team` varchar, `opponent` varchar, `pfr_player_name` varchar, `pfr_player_id` varchar, `def_ints` double, `def_targets` double, `def_completions_allowed` double, `def_completion_pct` double, `def_yards_allowed` double, `def_yards_allowed_per_cmp` double, `def_yards_allowed_per_tgt` double, `def_receiving_td_allowed` double, `def_passer_rating_allowed` double, `def_adot` double, `def_air_yards_completed` double, `def_yards_after_catch` double, `def_times_blitzed` double, `def_times_hurried` double, `def_times_hitqb` double, `def_sacks` double, `def_pressures` double, `def_tackles_combined` double, `def_missed_tackles` double, `def_missed_tackle_pct` double

### pfr_adv_pass
`game_id` varchar, `pfr_game_id` varchar, `season` integer, `week` integer, `game_type` varchar, `team` varchar, `opponent` varchar, `pfr_player_name` varchar, `pfr_player_id` varchar, `passing_drops` double, `passing_drop_pct` double, `receiving_drop` double, `receiving_drop_pct` double, `passing_bad_throws` double, `passing_bad_throw_pct` double, `times_sacked` double, `times_blitzed` double, `times_hurried` double, `times_hit` double, `times_pressured` double, `times_pressured_pct` double, `def_times_blitzed` double, `def_times_hurried` double, `def_times_hitqb` double

### player_usage
`game_id` varchar, `season` integer, `week` integer, `team` varchar, `player_id` varchar, `targets` hugeint, `carries` hugeint, `air_yards` double, `rz_targets` hugeint, `rz_carries` hugeint, `i10_targets` hugeint, `i10_carries` hugeint, `tds` hugeint, `target_share` double, `carry_share` double, `air_yards_share` double, `rz_target_share` double, `rz_carry_share` double, `i10_target_share` double, `i10_carry_share` double

### player_week
`player_id` varchar, `player_name` varchar, `player_display_name` varchar, `position` varchar, `position_group` varchar, `headshot_url` varchar, `season` integer, `week` integer, `season_type` varchar, `game_id` varchar, `team` varchar, `opponent_team` varchar, `completions` integer, `attempts` integer, `passing_yards` integer, `passing_tds` integer, `passing_interceptions` integer, `sacks_suffered` integer, `sack_yards_lost` integer, `sack_fumbles` integer, `sack_fumbles_lost` integer, `passing_air_yards` integer, `passing_yards_after_catch` integer, `passing_first_downs` integer, `passing_epa` double, `passing_cpoe` double, `passing_2pt_conversions` integer, `pacr` double, `passing_10` integer, `passing_16` integer, `passing_20` integer, `passing_40` integer, `carries` integer, `rushing_yards` integer, `rushing_tds` integer, `rushing_fumbles` integer, `rushing_fumbles_lost` integer, `rushing_first_downs` integer, `rushing_epa` double, `rushing_2pt_conversions` integer, `rushing_10` integer, `rushing_12` integer, `rushing_20` integer, `rushing_40` integer, `receptions` integer, `targets` integer, `receiving_yards` integer, `receiving_tds` integer, `receiving_fumbles` integer, `receiving_fumbles_lost` integer, `receiving_air_yards` integer, `receiving_yards_after_catch` integer, `receiving_first_downs` integer, `receiving_epa` double, `receiving_2pt_conversions` integer, `receiving_10` integer, `receiving_16` integer, `receiving_20` integer, `receiving_40` integer, `racr` double, `target_share` double, `air_yards_share` double, `wopr` double, `special_teams_tds` integer, `def_tackles_solo` integer, `def_tackles_with_assist` integer, `def_tackle_assists` integer, `def_tackles_for_loss` integer, `def_tackles_for_loss_yards` integer, `def_fumbles_forced` integer, `def_sacks` double, `def_sack_yards` double, `def_qb_hits` integer, `def_interceptions` integer, `def_interception_yards` integer, `def_pass_defended` integer, `def_tds` integer, `def_fumbles` integer, `def_safeties` integer, `def_punt_blocks` integer, `def_pat_blocks` integer, `def_fg_blocks` integer, `def_2pt_atts` integer, `def_2pt_made` integer, `misc_yards` integer, `fumble_recovery_own` integer, `fumble_recovery_yards_own` integer, `fumble_recovery_opp` integer, `fumble_recovery_yards_opp` integer, `fumble_recovery_tds` integer, `penalties` integer, `penalty_yards` integer, `fumbles_forced_by_opp` integer, `fumbles_not_forced` integer, `fumbles_out_of_bounds` integer, `fumbles_total` integer, `fumbles_lost_total` integer, `punt_returns` integer, `punt_return_yards` integer, `kickoff_returns` integer, `kickoff_return_yards` integer, `fg_made` integer, `fg_att` integer, `fg_missed` integer, `fg_blocked` integer, `fg_long` integer, `fg_pct` double, `fg_made_0_19` integer, `fg_made_20_29` integer, `fg_made_30_39` integer, `fg_made_40_49` integer, `fg_made_50_59` integer, `fg_made_60_` integer, `fg_missed_0_19` integer, `fg_missed_20_29` integer, `fg_missed_30_39` integer, `fg_missed_40_49` integer, `fg_missed_50_59` integer, `fg_missed_60_` integer, `fg_made_list` varchar, `fg_missed_list` varchar, `fg_blocked_list` varchar, `fg_made_distance` integer, `fg_missed_distance` integer, `fg_blocked_distance` integer, `pat_made` integer, `pat_att` integer, `pat_missed` integer, `pat_blocked` integer, `pat_pct` double, `gwfg_made` integer, `gwfg_att` integer, `gwfg_missed` integer, `gwfg_blocked` integer, `gwfg_distance` integer, `pt_att` integer, `pt_blocked` integer, `pt_long` integer, `pt_yards` integer, `pt_inside_20` integer, `pt_out_of_bounds` integer, `pt_downed` integer, `pt_touchback` integer, `pt_fair_caught` integer, `pt_returned` integer, `pt_return_yards` integer, `pt_return_tds` integer, `pt_net_yards` integer, `fantasy_points` double, `fantasy_points_ppr` double

### players
`gsis_id` varchar, `display_name` varchar, `common_first_name` varchar, `first_name` varchar, `last_name` varchar, `short_name` varchar, `football_name` varchar, `suffix` varchar, `esb_id` varchar, `nfl_id` bigint, `pfr_id` varchar, `pff_id` bigint, `otc_id` bigint, `espn_id` bigint, `smart_id` varchar, `birth_date` date, `position_group` varchar, `position` varchar, `ngs_position_group` varchar, `ngs_position` varchar, `height` bigint, `weight` bigint, `headshot` varchar, `college_name` varchar, `college_conference` varchar, `jersey_number` bigint, `rookie_season` bigint, `last_season` bigint, `latest_team` varchar, `status` varchar, `ngs_status` varchar, `ngs_status_short_description` varchar, `years_of_experience` bigint, `pff_position` varchar, `pff_status` varchar, `draft_year` bigint, `draft_round` bigint, `draft_pick` bigint, `draft_team` varchar

### practice_reports
`season` bigint, `week` bigint, `report_day` date, `pulled` timestamp, `team` varchar, `name` varchar, `pos` varchar, `inj` varchar, `practice` varchar, `game_status` varchar, `src` varchar

### prediction_grades
`grade_id` varchar, `pred_id` varchar, `line_id` varchar, `kind` varchar, `game_id` varchar, `season` integer, `week` integer, `model_version` varchar, `is_test` boolean, `late` boolean, `team` varchar, `player` varchar, `stat` varchar, `floor` double, `prediction` double, `ceiling` double, `td_prob` double, `actual` double, `status` varchar, `floor_hit` boolean, `pred_hit` boolean, `within_range` boolean, `above_ceiling` boolean, `td_hit` boolean, `pred_winner` varchar, `actual_winner` varchar, `winner_right` boolean, `pred_home_margin` double, `actual_home_margin` double, `margin_abs_err` double, `pred_total` double, `actual_total` double, `total_abs_err` double, `cause_role` boolean, `cause_injury` boolean, `cause_script` boolean, `cause_weather` boolean, `cause_turnovers` boolean, `cause_summary` varchar, `graded_at_et` timestamp

### predictions_frozen
`pred_id` varchar, `game_id` varchar, `season` integer, `week` integer, `model_version` varchar, `created_at_et` timestamp, `kickoff_et` timestamp, `source_file` varchar, `source_sha` varchar, `source_asof_et` timestamp, `away_team` varchar, `home_team` varchar, `pred_winner` varchar, `pred_margin` double, `pred_home_margin` double, `pred_total` double, `p_win` double, `winner_lower_prob_flag` boolean, `line_form` varchar, `n_lines` integer, `game_props_json` varchar, `late` boolean, `is_test` boolean, `note` varchar

### predictions_frozen_lines
`line_id` varchar, `pred_id` varchar, `game_id` varchar, `season` integer, `week` integer, `model_version` varchar, `team` varchar, `player` varchar, `stat` varchar, `floor` double, `prediction` double, `ceiling` double, `td_prob` double, `lower_prob_flag` boolean, `line_text` varchar, `late` boolean, `is_test` boolean

### qb_wind
`column0` varchar, `column1` double, `column2` double, `column3` double, `column4` double

### rosters_weekly
`season` integer, `team` varchar, `position` varchar, `depth_chart_position` varchar, `jersey_number` varchar, `status` varchar, `full_name` varchar, `first_name` varchar, `last_name` varchar, `birth_date` date, `height` double, `weight` integer, `college` varchar, `gsis_id` varchar, `espn_id` varchar, `sportradar_id` varchar, `yahoo_id` varchar, `rotowire_id` varchar, `pff_id` varchar, `pfr_id` varchar, `fantasy_data_id` varchar, `sleeper_id` varchar, `years_exp` integer, `headshot_url` varchar, `ngs_position` varchar, `week` integer, `game_type` varchar, `status_description_abbr` varchar, `football_name` varchar, `esb_id` varchar, `gsis_it_id` varchar, `smart_id` varchar, `entry_year` integer, `rookie_year` integer, `draft_club` varchar, `draft_number` varchar

### snaps
`game_id` varchar, `pfr_game_id` varchar, `season` integer, `game_type` varchar, `week` integer, `player` varchar, `pfr_player_id` varchar, `position` varchar, `team` varchar, `opponent` varchar, `offense_snaps` double, `offense_pct` double, `defense_snaps` double, `defense_pct` double, `st_snaps` double, `st_pct` double

### team_game
`game_id` varchar, `season` integer, `week` integer, `team` varchar, `opp` varchar, `plays` bigint, `pass_att` double, `rush_att` double, `yards` double, `pass_yds_net` double, `rush_yds` double, `epa_play` double, `success_rate` double, `pass_epa` double, `rush_epa` double, `sacks_taken` double, `qb_hits_taken` double, `ints_thrown` double, `fumbles_lost` double, `tds` double, `fg_made` hugeint, `drives` bigint, `rz_drives` bigint, `no_huddle_rate` double, `shotgun_rate` double, `neutral_pass_rate` double, `proe` double, `penalties` double, `points` integer, `points_allowed` integer, `is_home` boolean, `game_type` varchar, `gameday` varchar, `game_total_points` integer, `roof` varchar, `surface` varchar, `temp` integer, `wind` integer, `referee` varchar

### teams
`team_abbr` varchar, `team_name` varchar, `team_id` varchar, `team_nick` varchar, `team_conf` varchar, `team_division` varchar, `team_color` varchar, `team_color2` varchar, `team_color3` varchar, `team_color4` varchar, `team_logo_wikipedia` varchar, `team_logo_espn` varchar, `team_wordmark` varchar, `team_conference_logo` varchar, `team_league_logo` varchar, `team_logo_squared` varchar

### venue_overrides
`game_id` varchar, `override_json` varchar

### weather_forecast
`matchup` varchar, `hour_et` varchar, `temp_f` double, `wind` varchar, `wind_dir` varchar, `precip_pct` double, `sky` varchar, `gust_mph` double, `pulled_et` varchar, `wind_mph` integer, `game_id` varchar

### predictions
`line_id` varchar, `pred_id` varchar, `game_id` varchar, `season` integer, `week` integer, `model_version` varchar, `frozen_at_et` timestamp, `kickoff_et` timestamp, `team` varchar, `player` varchar, `stat` varchar, `floor` double, `prediction` double, `ceiling` double, `td_prob` double, `winner` varchar, `margin` double, `home_margin` double, `total` double, `p_win` double, `lower_prob_flag` boolean, `late` boolean

### v_injuries_by_week
`season` double, `week` double, `team` varchar, `name` varchar, `position` varchar, `status` varchar, `injury` varchar, `practice_status` varchar, `src` varchar

### v_opponent_allowed
`season` integer, `week` integer, `game_id` varchar, `defense_team` varchar, `offense_team` varchar, `points_allowed` integer, `yards_allowed` double, `pass_yds_allowed` double, `rush_yds_allowed` double, `epa_play_allowed` double, `success_allowed` double, `def_sacks` double, `def_ints` double

### v_player_game_log
`season` integer, `week` integer, `season_type` varchar, `game_id` varchar, `team` varchar, `opponent_team` varchar, `player_id` varchar, `player_display_name` varchar, `position` varchar, `completions` integer, `attempts` integer, `passing_yards` integer, `passing_tds` integer, `passing_interceptions` integer, `sacks_suffered` integer, `carries` integer, `rushing_yards` integer, `rushing_tds` integer, `targets` integer, `receptions` integer, `receiving_yards` integer, `receiving_tds` integer, `fantasy_points_ppr` double, `target_share` double, `carry_share` double, `air_yards_share` double, `rz_target_share` double, `rz_carry_share` double, `i10_target_share` double, `i10_carry_share` double, `offense_snaps` double, `offense_pct` double

### v_redzone_share
`season` integer, `week` integer, `game_id` varchar, `team` varchar, `player_id` varchar, `rz_targets` hugeint, `rz_carries` hugeint, `i10_targets` hugeint, `i10_carries` hugeint, `tds` hugeint, `rz_target_share` double, `rz_carry_share` double, `i10_target_share` double, `i10_carry_share` double

### v_referee_crews
`season` integer, `week` integer, `game_id` varchar, `official_name` varchar, `position` varchar, `src` varchar, `home_team` varchar, `away_team` varchar, `penalties_both` double, `plays_both` hugeint

### v_team_game_log
`game_id` varchar, `season` integer, `week` integer, `team` varchar, `opp` varchar, `plays` bigint, `pass_att` double, `rush_att` double, `yards` double, `pass_yds_net` double, `rush_yds` double, `epa_play` double, `success_rate` double, `pass_epa` double, `rush_epa` double, `sacks_taken` double, `qb_hits_taken` double, `ints_thrown` double, `fumbles_lost` double, `tds` double, `fg_made` hugeint, `drives` bigint, `rz_drives` bigint, `no_huddle_rate` double, `shotgun_rate` double, `neutral_pass_rate` double, `proe` double, `penalties` double, `points` integer, `points_allowed` integer, `is_home` boolean, `game_type` varchar, `gameday` varchar, `game_total_points` integer, `roof` varchar, `surface` varchar, `temp` integer, `wind` integer, `referee` varchar

### v_usage_shares
`season` integer, `week` integer, `game_id` varchar, `team` varchar, `player_id` varchar, `targets` hugeint, `carries` hugeint, `air_yards` double, `target_share` double, `carry_share` double, `air_yards_share` double

### v_weather_venue
`game_id` varchar, `season` integer, `week` integer, `gameday` varchar, `gametime` varchar, `away_team` varchar, `home_team` varchar, `stadium` varchar, `roof` varchar, `surface` varchar, `temp` integer, `wind` integer, `override_json` varchar, `espn_venue` varchar, `espn_temp_f` double, `espn_gust_mph` double, `espn_precip_pct` double, `forecast_max_wind_mph` integer, `forecast_pulled_et` varchar

## Prediction scripts (not called by update.py; run on their own schedule)

All use `/usr/bin/python3`, exit 0 on success / 1 on any error, log to `logs/<script>_YYYYMMDD.log`, and keep going past a bad game.

| script | writes | usage |
|---|---|---|
| predict.py | predictions_frozen, predictions_frozen_lines (view predictions) | `predict.py --game 2026_08_CAR_GB` before kickoff; `--week 8` freezes every not-yet-kicked-off game; `--dry-run`; `--force-late` (marks late=true); `--test --model-version <x-test>` for retro tests; `--purge-test <x-test>` |
| grade.py | prediction_grades, logs/grades_YYYYMMDD.md, reports/week_N_report.md | `grade.py --week 7 [--game ID] [--model-version V] [--tuesday-report]` |
| game_script.py | game_script | `game_script.py --week 7` (repeatable `--week`, or `--all`) |
| review.py | /workspace/football/backtest/REVIEW_YYYYMMDD.md (read-only on the DB) | `review.py [--season 2026] [--test-only] [--out PATH]` |

Test rows: `is_test=true` and a model_version containing `test`; excluded from the `predictions` view, from live grade summaries and from review.py unless `--test-only`.
