# QUALITY.md - football.duckdb data-quality report (generated 2026-10-29 09:34 ET)

## Guard
`no_market_guard.py football.duckdb` -> see last line of the latest logs/build_*.log; it is run after every load and update.py exits 1 if it fails.

## Season coverage
| season | games | played | pbp_games | plays | games_with_referee |
|---|---|---|---|---|---|
| 2005 | 267 | 267 | 267 | 46823 | 267 |
| 2006 | 267 | 267 | 267 | 46299 | 267 |
| 2007 | 267 | 267 | 267 | 46266 | 267 |
| 2008 | 267 | 267 | 267 | 45917 | 267 |
| 2009 | 267 | 267 | 267 | 46519 | 267 |
| 2010 | 267 | 267 | 267 | 46892 | 267 |
| 2011 | 267 | 267 | 267 | 47448 | 267 |
| 2012 | 267 | 267 | 267 | 47834 | 267 |
| 2013 | 267 | 267 | 267 | 48158 | 267 |
| 2014 | 267 | 267 | 267 | 47629 | 267 |
| 2015 | 267 | 267 | 267 | 48122 | 267 |
| 2016 | 267 | 267 | 267 | 47651 | 267 |
| 2017 | 267 | 267 | 267 | 47245 | 267 |
| 2018 | 267 | 267 | 267 | 47109 | 267 |
| 2019 | 267 | 267 | 267 | 47260 | 267 |
| 2020 | 269 | 269 | 269 | 47705 | 269 |
| 2021 | 285 | 285 | 285 | 49922 | 284 |
| 2022 | 284 | 284 | 284 | 49434 | 284 |
| 2023 | 285 | 285 | 285 | 49665 | 285 |
| 2024 | 285 | 285 | 285 | 49492 | 285 |
| 2025 | 285 | 285 | 285 | 48771 | 285 |
| 2026 | 272 | 107 | 107 | 18738 | 65 |

## 2026 by week and source
| week | played | pbp_games | stat_games | snap_games | ftn_games | ftn_plays | pfr_games | nflverse_inj | officials_games |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 16 | 16 | 16 | 16 | 16 | 2675 | 16 | 182 | 16 |
| 2 | 16 | 16 | 16 | 16 | 16 | 2649 | 16 | 251 | 0 |
| 3 | 16 | 16 | 16 | 16 | 16 | 2741 | 16 | 301 | 0 |
| 4 | 16 | 16 | 16 | 16 | 16 | 2764 | 16 | 318 | 0 |
| 5 | 15 | 15 | 15 | 15 | 15 | 2609 | 15 | 361 | 0 |
| 6 | 14 | 14 | 14 | 14 | 14 | 2466 | 14 | 376 | 0 |
| 7 | 14 | 14 | 14 | 14 | 1 | 166 | 14 | 350 | 0 |
| 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 220 | 0 |
| 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Key checks

| check | value |
|---|---|
| duplicate pbp keys (game_id, play_id) | 0 |
| duplicate games | 0 |
| played games missing from pbp (2005+) | 0 |
| team_game points != games score (rows) | 0 |
| game_total_points != home+away (played) | 0 |
| result != home-away margin (played) | 0 |
| player_week rows with no gsis match in players | 7 |
| 2026 snaps rows with no pfr_id match in players | 18 |
| 2026 played games with no referee in games | 42 |
| 2026 played games with no officials rows | 91 |
| weather_forecast rows matched to a week-8 game | 48 |
| participation rows 2026 | 0 |
| inactives manual rows (week from official match or file date) | 179 |

## Known issues / findings

- **Weather is stale**: football/wx.json was pulled 2026-10-29 09:14 ET for dates 10-29,11-01,11-02 (Week 7 matchups); wx.py has not been run for Week 8, so no Week 8 game has a forecast row. Run wx.py then `update.py --week 8 --light`.
- **Referees 2026**: nflverse schedules carry the referee for only part of the played 2026 games (table above); officials.parquet covers the rest only partly. ESPN gameInfo officials exist for the cached espn/*.json games only (espn_officials).
- **Participation 2026 not published** (nflverse pbp_participation_2026.parquet returns 404). Pressure features for 2026 must come from pfr_adv_pass/pfr_adv_def (times_pressured, hurries, hits) and FTN (blitz).
- **FTN 2026 partial for the latest week** (Week 7 ftn_plays far below a full week; FTN posts in batches). Re-run `update.py --week 7` later in the week.
- **Broken local files (not loaded)**: /workspace/football/ngs_pass.csv.gz and pp.csv.gz contain the text "Not Found", not data. NGS comes from nflverse nextgen_stats instead.
- **Manual inactives files have no season/week**: update.py assigns the official week their names match (>=80%), else the file-date week. All six manual_*.csv files (mtime Oct 28 10:09 ET) are Week 7 lists (100% match), so Week 8 has no inactives yet; TNF official inactives come ~6:45 PM ET.
- **depth charts change format in 2025** (weekly nflverse -> ESPN daily with dt); two tables: depth_charts_weekly (2005-24) and depth_charts_daily (2025-26).
- **PROE in team_game is in percent units** (nflverse pass_oe), neutral_pass_rate is a 0-1 rate.
- **Team abbreviations are historical** in nflverse (OAK/SD/STL in early seasons); join on game_id where possible.
- **kick_wind / qb_wind** CSVs have 3-row multi-index headers; loaded with generic column names (column0..). Use the source CSV header for labels.
- **Market data**: schedules arrive with spread/total/moneyline columns; they are renamed-then-dropped at ingest (`total` -> game_total_points first). ESPN summaries contain pickcenter/odds keys; only gameInfo is read.
