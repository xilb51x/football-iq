# NoCodeBackend schema — Football IQ operational layer

Dedicated **football NCB instance** (CTO provisions it; NOT the trading-system instance). No live NCB calls were made in this pass.

## Rules (from the CTO, Nov 12 2026)
- Table names match DuckDB exactly. "lines" means OUR model output lines, not betting lines.
- Tables: `games`, `game_script`, `inactives`, `injuries`, `load_log`, `prediction_grades`, `predictions_frozen`, `predictions_frozen_lines`. No `prediction_lines`. No views (the DuckDB `predictions` view is not mirrored; readers filter `is_test = 0` themselves).
- TEXT ~64 KB max (sync cuts at 60,000 chars); short text VARCHAR(255) (~250 chars); reads page at 500 rows with `metadata.hasMore`.
- NCB Quick Create column types seen in the dashboard (read-only inspection, ncb/dashboard-inspect.md): INT, BIGINT, VARCHAR(255 default), TEXT, BOOLEAN, DATE, DATETIME, TIMESTAMP, FLOAT, DOUBLE, DECIMAL, JSON. A second database is free on the current AppSumo Tier 3 plan (1 of 15 used).
- Open: `window` (inactives) and `tbl` (load_log) may be reserved words in NCB (untested). If rejected, rename in NCB only and map in the sync + Notte inactives function.
- Booleans as int 0/1; timestamps as ISO-8601 text.
- PBP, player_week, snaps, NGS, PFR, FTN, depth charts, referees and the rest of the warehouse (37 tables + 9 views in football.duckdb today) stay in DuckDB on the box and may be cold-archived. NCB is the operational / publish layer only.
- `row_key` does NOT exist on NCB (it was not in the create spec; Notte v1.1 stopped sending it). Composite DuckDB keys upsert on their
  natural NCB columns (below); `row_key` is only a local sync-state key on the box. NCB adds its own `id`.
- Column mapping: DuckDB `inactives.window` is `inactive_window` on NCB. NCB readers of `inactives` must filter `inactive_window`
  (`postgame_dnp` rows are post-game DNP backfill for grading, incl. healthy scratches - not pre-game inactives).

## Who writes what
| table | box sync (DuckDB -> NCB) | Notte writes | scope synced |
|---|---|---|---|
| games | yes, key `game_id` | final scores on existing rows (nightly) | `season >= 2025` (557 rows now) |
| game_script | yes, natural key (`game_id`, `team`) | - | `season >= 2026` (214 rows now) |
| inactives | yes, natural key (season, week, team, name, inactive_window, src) | ESPN didNotPlay rows, src=notte-espn (sunday-inactives) | `season >= 2026` (475 rows now) |
| injuries | yes, natural key (season, week, team, gsis_id, full_name) | - | `season >= 2026` (2459 rows now) |
| load_log | yes, natural key (ts_et, tbl, mode, n, note) | one row per run; report:* rows (weekly-review, daily-done); notte:refreeze-request | `ts_et >= strftime(current_date - 30, '%Y-%m-%d')` (675 rows now) |
| prediction_grades | yes, key `grade_id` | game-level rows, same grade_id as grade.py (nightly); box rows overwrite them | `season >= 2026` (1515 rows now) |
| predictions_frozen | yes, key `pred_id` | - (freeze needs the model; box predict.py) | `season >= 2026` (29 rows now) |
| predictions_frozen_lines | yes, key `line_id` | - (box predict.py) | `season >= 2026` (1486 rows now) |

## Tables (generated from football.duckdb, Nov 12 2026; full machine-readable form: ncb/tables.json)

### games  — upsert key `game_id`
| column | NCB type | note |
|---|---|---|
| game_id | VARCHAR(255) | max seen 15 **KEY** |
| season | INT |  |
| game_type | VARCHAR(255) | max seen 3 |
| week | INT |  |
| gameday | VARCHAR(255) | max seen 10 |
| weekday | VARCHAR(255) | max seen 9 |
| gametime | VARCHAR(255) | max seen 5 |
| away_team | VARCHAR(255) | max seen 3 |
| away_score | INT |  |
| home_team | VARCHAR(255) | max seen 3 |
| home_score | INT |  |
| location | VARCHAR(255) | max seen 7 |
| result | INT |  |
| game_total_points | INT |  |
| overtime | INT |  |
| old_game_id | VARCHAR(255) | max seen 10 |
| gsis | INT |  |
| nfl_detail_id | VARCHAR(255) | max seen 36 |
| pfr | VARCHAR(255) | max seen 12 |
| pff | INT |  |
| espn | VARCHAR(255) | max seen 9 |
| ftn | INT |  |
| away_rest | INT |  |
| home_rest | INT |  |
| div_game | INT |  |
| roof | VARCHAR(255) | max seen 8 |
| surface | VARCHAR(255) | max seen 10 |
| temp | INT |  |
| wind | INT |  |
| away_qb_id | VARCHAR(255) | max seen 10 |
| home_qb_id | VARCHAR(255) | max seen 10 |
| away_qb_name | VARCHAR(255) | max seen 24 |
| home_qb_name | VARCHAR(255) | max seen 24 |
| away_coach | VARCHAR(255) | max seen 20 |
| home_coach | VARCHAR(255) | max seen 20 |
| referee | VARCHAR(255) | max seen 16 |
| stadium_id | VARCHAR(255) | max seen 5 |
| stadium | VARCHAR(255) | max seen 35 |

### game_script  — natural key (`game_id`, `team`)  (row_key is local only)
| column | NCB type | note |
|---|---|---|
| row_key | local only | Not on NCB, never sent. Box sync-state key = game_id||'|'||team |
| season | INT |  |
| week | INT |  |
| game_id | VARCHAR(255) | max seen 15 |
| team | VARCHAR(255) | max seen 3 |
| opp | VARCHAR(255) | max seen 3 |
| home_away | VARCHAR(255) | max seen 4 |
| points_for | INT |  |
| points_against | INT |  |
| plays | INT |  |
| neutral_plays | INT |  |
| neutral_sec_per_play | DOUBLE |  |
| pass_rate | DOUBLE |  |
| xpass_rate | DOUBLE |  |
| proe | DOUBLE |  |
| neutral_pass_rate | DOUBLE |  |
| neutral_proe | DOUBLE |  |
| pass_rate_leading8 | DOUBLE |  |
| pass_rate_trailing8 | DOUBLE |  |
| epa_per_play | DOUBLE |  |
| success_rate | DOUBLE |  |
| dropbacks | DOUBLE |  |
| sacks_taken | DOUBLE |  |
| qb_hits_taken | DOUBLE |  |
| pbp_pressure_rate_faced | DOUBLE |  |
| pfr_pressured | DOUBLE |  |
| pfr_pressure_rate_faced | DOUBLE |  |
| pfr_blitz_rate_faced | DOUBLE |  |
| pfr_hurried | DOUBLE |  |
| pfr_hit | DOUBLE |  |
| ftn_dropbacks | INT |  |
| ftn_blitz_rate_faced | DOUBLE |  |
| ftn_avg_rushers_faced | DOUBLE |  |
| def_sacks | DOUBLE |  |
| def_pbp_pressure_rate | DOUBLE |  |
| def_pfr_pressure_rate | DOUBLE |  |
| def_pfr_blitz_rate | DOUBLE |  |
| def_ftn_blitz_rate | DOUBLE |  |
| def_ftn_avg_rushers | DOUBLE |  |
| explosive_pass | DOUBLE |  |
| explosive_rush | DOUBLE |  |
| explosive_plays | DOUBLE |  |
| explosive_allowed | DOUBLE |  |
| ints | DOUBLE |  |
| fumbles_lost | DOUBLE |  |
| turnovers | DOUBLE |  |
| takeaways | DOUBLE |  |
| penalties | INT |  |
| penalty_yards | DOUBLE |  |
| rz_trips | INT |  |
| rz_tds | INT |  |
| rz_td_rate | DOUBLE |  |
| built_at_et | VARCHAR(255) | ISO-8601 timestamp text |

### inactives  — natural key (`season`, `week`, `team`, `name`, `inactive_window`, `src`)  (row_key is local only)
| column | NCB type | note |
|---|---|---|
| row_key | local only | Not on NCB, never sent. Box sync-state key = cast(season as varchar)||'|'||cast(week as varchar)||'|'||team||'|'||name||'|'||coalesce("window",'')||'|'||coalesce(src,'') |
| team | VARCHAR(255) | max seen 3 |
| name | VARCHAR(255) | max seen 24 |
| pos | VARCHAR(255) | max seen 4 |
| sources | VARCHAR(255) | max seen 123 |
| season | INT |  |
| week | INT |  |
| inactive_window | VARCHAR(255) | DuckDB `window` (max seen 12); `postgame_dnp` = post-game DNP backfill, filter it out for pre-game inactives |
| src | VARCHAR(255) | max seen 55 |

### injuries  — natural key (`season`, `week`, `team`, `gsis_id`, `full_name`)  (row_key is local only)
| column | NCB type | note |
|---|---|---|
| row_key | local only | Not on NCB, never sent. Box sync-state key = cast(cast(season as int) as varchar)||'|'||cast(cast(week as int) as varchar)||'|'||team||'|'||coalesce(gsis_id,full_name) |
| season | DOUBLE |  |
| game_type | VARCHAR(255) | max seen 3 |
| team | VARCHAR(255) | max seen 3 |
| week | DOUBLE |  |
| gsis_id | VARCHAR(255) | max seen 10 |
| position | VARCHAR(255) | max seen 5 |
| full_name | VARCHAR(255) | max seen 27 |
| first_name | VARCHAR(255) | max seen 18 |
| last_name | VARCHAR(255) | max seen 17 |
| report_primary_injury | VARCHAR(255) | max seen 154 |
| report_secondary_injury | VARCHAR(255) | max seen 98 |
| report_status | VARCHAR(255) | max seen 12 |
| practice_primary_injury | VARCHAR(255) | max seen 80 |
| practice_secondary_injury | VARCHAR(255) | max seen 36 |
| practice_status | VARCHAR(255) | max seen 33 |
| date_modified | VARCHAR(255) | ISO-8601 timestamp text |
| season_type | VARCHAR(255) | max seen 4 |

### load_log  — natural key (`ts_et`, `tbl`, `mode`, `n`, `note`)  (row_key is local only)
| column | NCB type | note |
|---|---|---|
| row_key | local only | Not on NCB, never sent. Box sync-state key = 'box|'||md5(concat_ws('|',ts_et,tbl,mode,cast(n as varchar),note)) |
| ts_et | VARCHAR(255) | max seen 16 |
| tbl | VARCHAR(255) | max seen 19 |
| mode | VARCHAR(255) | max seen 13 |
| n | INT |  |
| note | VARCHAR(255) | max seen 75 |

### prediction_grades  — upsert key `grade_id`
| column | NCB type | note |
|---|---|---|
| grade_id | VARCHAR(255) | max seen 52 **KEY** |
| pred_id | VARCHAR(255) | max seen 47 |
| line_id | VARCHAR(255) | max seen 51 |
| kind | VARCHAR(255) | max seen 4 |
| game_id | VARCHAR(255) | max seen 15 |
| season | INT |  |
| week | INT |  |
| model_version | VARCHAR(255) | max seen 32 |
| is_test | INT | boolean 0/1 |
| late | INT | boolean 0/1 |
| team | VARCHAR(255) | max seen 3 |
| player | VARCHAR(255) | max seen 19 |
| stat | VARCHAR(255) | max seen 16 |
| floor | DOUBLE |  |
| prediction | DOUBLE |  |
| ceiling | DOUBLE |  |
| td_prob | DOUBLE |  |
| actual | DOUBLE |  |
| status | VARCHAR(255) | max seen 16 |
| floor_hit | INT | boolean 0/1 |
| pred_hit | INT | boolean 0/1 |
| within_range | INT | boolean 0/1 |
| above_ceiling | INT | boolean 0/1 |
| td_hit | INT | boolean 0/1 |
| pred_winner | VARCHAR(255) | max seen 3 |
| actual_winner | VARCHAR(255) | max seen 3 |
| winner_right | INT | boolean 0/1 |
| pred_home_margin | DOUBLE |  |
| actual_home_margin | DOUBLE |  |
| margin_abs_err | DOUBLE |  |
| pred_total | DOUBLE |  |
| actual_total | DOUBLE |  |
| total_abs_err | DOUBLE |  |
| cause_role | INT | boolean 0/1 |
| cause_injury | INT | boolean 0/1 |
| cause_script | INT | boolean 0/1 |
| cause_weather | INT | boolean 0/1 |
| cause_turnovers | INT | boolean 0/1 |
| cause_summary | VARCHAR(255) | max seen 129 |
| graded_at_et | VARCHAR(255) | ISO-8601 timestamp text |

### predictions_frozen  — upsert key `pred_id`
| column | NCB type | note |
|---|---|---|
| pred_id | VARCHAR(255) | max seen 47 **KEY** |
| game_id | VARCHAR(255) | max seen 15 |
| season | INT |  |
| week | INT |  |
| model_version | VARCHAR(255) | max seen 32 |
| created_at_et | VARCHAR(255) | ISO-8601 timestamp text |
| kickoff_et | VARCHAR(255) | ISO-8601 timestamp text |
| source_file | VARCHAR(255) | max seen 72 |
| source_sha | VARCHAR(255) | max seen 12 |
| source_asof_et | VARCHAR(255) | ISO-8601 timestamp text |
| away_team | VARCHAR(255) | max seen 3 |
| home_team | VARCHAR(255) | max seen 3 |
| pred_winner | VARCHAR(255) | max seen 3 |
| pred_margin | DOUBLE |  |
| pred_home_margin | DOUBLE |  |
| pred_total | DOUBLE |  |
| p_win | DOUBLE |  |
| winner_lower_prob_flag | INT | boolean 0/1 |
| line_form | VARCHAR(255) | max seen 7 |
| n_lines | INT |  |
| game_props_json | TEXT | max seen 719 |
| late | INT | boolean 0/1 |
| is_test | INT | boolean 0/1 |
| note | VARCHAR(255) | max seen 51 |

### predictions_frozen_lines  — upsert key `line_id`
| column | NCB type | note |
|---|---|---|
| line_id | VARCHAR(255) | max seen 51 **KEY** |
| pred_id | VARCHAR(255) | max seen 47 |
| game_id | VARCHAR(255) | max seen 15 |
| season | INT |  |
| week | INT |  |
| model_version | VARCHAR(255) | max seen 32 |
| team | VARCHAR(255) | max seen 3 |
| player | VARCHAR(255) | max seen 19 |
| stat | VARCHAR(255) | max seen 16 |
| floor | DOUBLE |  |
| prediction | DOUBLE |  |
| ceiling | DOUBLE |  |
| td_prob | DOUBLE |  |
| lower_prob_flag | INT | boolean 0/1 |
| line_text | VARCHAR(255) | max seen 149 |
| late | INT | boolean 0/1 |
| is_test | INT | boolean 0/1 |

## Sync (DuckDB -> NCB): `box/sync_duckdb_to_ncb.py`
- Read-only on DuckDB; default is a dry run with no network; `--apply` needs `NOCODEBACKEND_API_KEY` + `NCB_INSTANCE` in the box env.
- Idempotent: stable keys + a local sha1 per row (box/state/ncb_sync_state.json), so unchanged rows are skipped and a failed run resumes. Exact-duplicate source rows collapse to one key (73 repeated load_log lines today).
- Runs the no-market guard on every column name before sending; aborts on a hit.
- One full first load is ~7,400 rows (~7,400 create calls + 8 paged index reads); later nights send only changed rows.
- Writes `load_log` tbl=`box:sync` on success; the Notte nightly flags BOX_UPDATE_STALE when that row is older than 36 h.
- Open item for CTO: confirm the NCB `page` query parameter and column type names on the new instance with one read, and whether NCB can bulk-create (would cut the first load to a few calls).
