# NoCodeBackend schema — Football IQ operational layer

Dedicated **football NCB instance** (CTO provisions it; NOT the trading-system instance). No live NCB calls were made in this pass.

## Rules (from the CTO, Nov 12 2026)
- Table names match DuckDB exactly. "lines" means OUR model output lines, not betting lines.
- Tables: `games`, `game_script`, `inactives`, `injuries`, `load_log`, `prediction_grades`, `predictions_frozen`, `predictions_frozen_lines`, plus Stage 2 (Dec 1 2026) `coaches`, `referee_history`, `source_snapshots`, plus `backfill_lines` (Dec 28 2026). No `prediction_lines`. No views (the DuckDB `predictions` view is not mirrored; readers filter `is_test = 0` themselves).
- TEXT ~64 KB max (sync cuts at 60,000 chars); short text VARCHAR(255) (~250 chars); reads page at 500 rows with `metadata.hasMore`.
- NCB Quick Create column types seen in the dashboard (read-only inspection, ncb/dashboard-inspect.md): INT, BIGINT, VARCHAR(255 default), TEXT, BOOLEAN, DATE, DATETIME, TIMESTAMP, FLOAT, DOUBLE, DECIMAL, JSON. A second database is free on the current AppSumo Tier 3 plan (1 of 15 used).
- Open: `window` (inactives) and `tbl` (load_log) may be reserved words in NCB (untested). If rejected, rename in NCB only and map in the sync + Notte inactives function. Stage 2 uses `publish_window` (never `window`) and `game_key` (never `game_id`: NCB Quick Create auto-converts `game_id`/`pred_id`/`line_id` to bigint FKs).
- Booleans as int 0/1; timestamps as ISO-8601 text.
- PBP, player_week, snaps, and the rest of the warehouse stay in DuckDB (and the GitHub `football-metrics` data branch / publish artifacts). Stage 2 operational copies of coaches, referee history, fitted `metric_state.json` (43 features, weights, per-player snapshots, referee priors), and per-window `WHY.json` / `METRICS_APPLIED.json` are also synced to NCB so they are not box-only. No betting, line, or Kalshi data.
- Composite DuckDB keys get one extra column `row_key` (single-field upsert key). NCB adds its own `id`.

## Who writes what
| table | box sync (DuckDB -> NCB) | Notte writes | scope synced |
|---|---|---|---|
| games | yes, key `game_id` | final scores on existing rows (nightly) | `season >= 2025` (557 rows now) |
| game_script | yes, key `row_key` | - | `season >= 2026` (214 rows now) |
| inactives | yes, key `row_key` | ESPN didNotPlay rows, src=notte-espn (sunday-inactives) | `season >= 2026` (475 rows now) |
| injuries | yes, key `row_key` | - | `season >= 2026` (2459 rows now) |
| load_log | yes, key `row_key` | one row per run; report:* rows (weekly-review, daily-done); notte:refreeze-request | `ts_et >= strftime(current_date - 30, '%Y-%m-%d')` (675 rows now) |
| prediction_grades | yes, key `grade_id` | game-level rows, same grade_id as grade.py (nightly); box rows overwrite them | `season >= 2026` (1515 rows now) |
| predictions_frozen | yes, key `pred_id` | - (freeze needs the model; box predict.py) | `season >= 2026` (29 rows now) |
| predictions_frozen_lines | yes, key `line_id` | - (box predict.py) | `season >= 2026` (1486 rows now) |
| coaches | `ncb/sync_stage2_metrics.py`, key `row_key` | - | `season >= 2026` (34 rows now; mid-season staff changes keep separate week_from/week_to rows) |
| referee_history | `ncb/sync_stage2_metrics.py`, key `row_key` | - | `season >= 2024` (609 rows now) |
| source_snapshots | `ncb/sync_stage2_metrics.py`, key `row_key` | - | chunked JSON: `metric_state`, `referee_priors`, `free_sources`, `why`, `metrics_applied`, optional `referee_assignments` |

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

### game_script  — upsert key `row_key`
| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | upsert key = game_id||'|'||team |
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

### inactives  — upsert key `row_key`
| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | upsert key = cast(season as varchar)||'|'||cast(week as varchar)||'|'||team||'|'||name||'|'||coalesce("window",'')||'|'||coalesce(src,'') |
| team | VARCHAR(255) | max seen 3 |
| name | VARCHAR(255) | max seen 24 |
| pos | VARCHAR(255) | max seen 4 |
| sources | VARCHAR(255) | max seen 123 |
| season | INT |  |
| week | INT |  |
| window | VARCHAR(255) | max seen 12 |
| src | VARCHAR(255) | max seen 55 |

### injuries  — upsert key `row_key`
| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | upsert key = cast(cast(season as int) as varchar)||'|'||cast(cast(week as int) as varchar)||'|'||team||'|'||coalesce(gsis_id,full_name) |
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

### load_log  — upsert key `row_key`
| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | upsert key = 'box|'||md5(concat_ws('|',ts_et,tbl,mode,cast(n as varchar),note)) |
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

## Stage 2 tables (Dec 1 2026) — must be created in the NCB UI first

NCB has **no auto-create API**. The eight original tables already exist in `778050_footballdb`. These three do **not**. Create them in the footballdb dashboard (Add table; Not null unchecked; Default empty; VARCHAR params 255; leave the auto `id` column). The sync script (`ncb/sync_stage2_metrics.py`) is fail-soft: if a table is missing it logs a pointer to this section and skips that dataset; it does not fail `football-metrics-r21.yml` or `football-publish.yml`.

Do **not** name columns `game_id`, `pred_id`, or `line_id` (Quick Create auto-converts those to bigint FKs). Do **not** name a column `window` (MySQL reserved; inactives already had to use `inactive_window`).

### coaches  — upsert key `row_key`
Source: `football/data/coaches_2026.csv` (32-team 2026 OC/DC play-caller tenure, with mid-season effective weeks).

| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | season\|team\|week_from **KEY** |
| team | VARCHAR(255) | |
| season | INT | |
| week_from | INT | first week this staff row is in force |
| week_to | INT | last week this staff row is in force |
| hc | VARCHAR(255) | |
| hc_since | INT | |
| oc | VARCHAR(255) | |
| oc_since | INT | |
| dc | VARCHAR(255) | |
| dc_since | INT | |
| off_play_caller | VARCHAR(255) | |
| off_play_caller_role | VARCHAR(255) | HC or OC |
| off_pc_since | INT | |
| def_play_caller | VARCHAR(255) | |
| def_play_caller_role | VARCHAR(255) | HC or DC |
| def_pc_since | INT | |
| notes | TEXT | mid-season notes can exceed 200 chars |
| sources | TEXT | citations can approach 255 chars |
| updated_at_et | VARCHAR(255) | ISO-8601 timestamp text |

### referee_history  — upsert key `row_key`
Source: `football/data/referee_history.csv` (game_id, season, week, referee, pens, plays_g). The NCB column is `game_key` (the nflverse game_id text) so Quick Create does not turn it into an FK.

| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | = game_key **KEY** |
| game_key | VARCHAR(255) | e.g. 2024_01_ARI_BUF; **not** named game_id |
| season | INT | |
| week | INT | |
| referee | VARCHAR(255) | crew chief |
| pens | INT | accepted penalties (football, not a market line) |
| plays_g | INT | pass+run plays |
| updated_at_et | VARCHAR(255) | ISO-8601 timestamp text |

Live referee crew assignments (Football Zebras / ESPN, used when `games.csv` referee is empty) are stored as a `source_snapshots` document (`dataset=referee_assignments`) when the publish-time cache file is present. Fitted crew priors from the R21 refit are stored as `dataset=referee_priors` (and also inside `metric_state`).

Stage 3 free-source last-good backups (`ncb/sync_stage2_metrics.py --free-sources-snapshot`) are stored in the same table as `dataset=free_sources`, `publish_window=refit`, one document per `source_name`: `espn_trench.json` (weekly ESPN team win-rate history), `participation_priors.json` (prior-season personnel / coverage priors), `sharp_personnel.json` and `sharp_coverage.json` (live Sharp Football 2026 team tables, active season only), `sleeper.json` (injury body part and volume projection, context only). They reuse the chunking, idempotent `row_key` upserts and the circuit breaker; no new table. Football data only, keys are checked by the no-market guard (plus a Kalshi / sportsbook key check) before anything is written. The refit job itself reads its last-good copy from the `football-metrics` data branch (`free_sources_snapshot.json`), not from NCB.

### source_snapshots  — upsert key `row_key`
Chunked JSON backup for documents larger than the NCB TEXT cap (~64 KB; sync cuts at 60,000, chunks at 50,000). Week 13 `metric_state.json` is ~1.0 MB; a full-slate `WHY.json` can be 0.4–1.0 MB. Reassemble one document by filtering `dataset`, `season`, `week`, `publish_window`, `source_name` and concatenating `content_json` ordered by `chunk_i` (verify `sha1` is the same on every chunk).

`dataset` values: `metric_state`, `referee_priors`, `free_sources`, `why`, `metrics_applied`, `referee_assignments`. `publish_window` is `refit` for the weekly fit, `full` for the pre-inactives publish, or the window name (`tnf`, `1pm`, `late`, `snf`, `mnf`, ...).

| column | NCB type | note |
|---|---|---|
| row_key | VARCHAR(255) | dataset\|season\|week\|publish_window\|source_name\|chunk_i **KEY** |
| dataset | VARCHAR(255) | see values above |
| season | INT | |
| week | INT | |
| publish_window | VARCHAR(255) | **not** named window |
| source_name | VARCHAR(255) | metric_state.json / WHY.json / ... |
| chunk_i | INT | 0-based |
| chunk_n | INT | |
| sha1 | VARCHAR(255) | sha1 of the full unchunked document |
| content_json | TEXT | one chunk, <= 50,000 chars |
| built | VARCHAR(255) | fit/publish timestamp text |
| n | INT | equals chunk_n |
| updated_at_et | VARCHAR(255) | ISO-8601 timestamp text |

## Sync (Stage 2 -> NCB): `ncb/sync_stage2_metrics.py`
- Default is a dry run with no network. `--apply` needs `NOCODEBACKEND_API_KEY` + `NCB_INSTANCE` in the environment (GitHub Actions maps `secrets.NCB_FOOTBALL_KEY` / `secrets.NCB_FOOTBALL_INSTANCE`; values are never printed or committed).
- Idempotent upserts on `row_key`. Unchanged `source_snapshots` chunks (same sha1 + chunk_n) are skipped. Shrinking a document deletes leftover higher-index chunks. `load_log` is upserted with a stable key `gh:stage2-sync|{season}|{week}|{window}` (not appended).
- Fail-soft if a Stage 2 table has not been created in the dashboard yet.
- Wired in `.github/workflows/football-metrics-r21.yml` (job `ncb_sync` after a successful `commit=true` / scheduled publish of `metric_state.json`; `timeout-minutes: 5`, `continue-on-error: true`) and `.github/workflows/football-publish.yml` (separate `ncb_sync` job, `needs: publish`, outside the `football-publish` concurrency group so it cannot delay Full-dist or the next window; `timeout-minutes: 5`, `continue-on-error: true`; reads `WHY.json` / `METRICS_APPLIED.json` / referee assignments from the `football-stage2-ncb-<run_id>` artifact). A circuit breaker in `upsert_rows` aborts after 3 consecutive NCB HTTP/network failures. Recurring syncs run only on GitHub Actions, never on the Grok box.
- Offline tests: `tests/test_sync_stage2_metrics.py`.

## backfill_lines (Dec 28 2026) — upsert key `row_key`
James (Dec 28 2026): "back data all data we can get into a database that should have been the entire time".
Created in footballdb by SQL on Dec 28 2026 (Claude). Written only by `tools/ncb_backfill.py` via `.github/workflows/football-backfill.yml`
(Tue 9:47 AM ET, after football-r23-refit; idempotent, creates missing `row_key`s with NCB bulk create, 500 per call).
| column | type | meaning |
|---|---|---|
| id | int, auto | NCB key |
| row_key | varchar(190), indexed | `season|week|game_id|team|norm(player)|stat|source` |
| season, week | int, indexed together | NFL season / week |
| game_id, team, player, stat | varchar | nflverse game id, team, player name, stat (chance_v2 STATS names) |
| prediction | double | the line's projection (R23 walk-forward, or history-only center) |
| actual | double | real result (nflverse) |
| source | varchar(40) | `published` (our pre-kickoff published lines, added by football-grade right after each game is graded), `r23-walkforward` (2022-2026, each week from a model fit only on earlier games) or `history-only` (2026 weeks 1-3: player's own recent games before the week; R23 needs 3 games this season) |
| model_version | varchar(60) | R23 history version + build time, or `history-only recent() chance_v2 <ver>` |
| built_at_et | varchar(30) | when the job built the row |
Our published, pre-kickoff projections stay in `predictions_frozen_lines` / `prediction_grades` (2026 weeks 7, 8, 10-16; weeks 1-6 and 9 were never saved).
