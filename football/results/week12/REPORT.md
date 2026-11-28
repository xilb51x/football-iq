# Week 12 results (football-grade)

Generated 2026-11-27 19:53 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 3 of 15 listed; pending: 12; coverage gaps: 1.

## Headline

- Winner right 1/3; margin MAE 9.23 (baseline 10.62); total MAE 27.67 (baseline 10.82)
- Floor hit 79.5% (n=127); prediction hit 60.6% (n=127); within floor-ceiling 66.1% (n=127); above ceiling 13.4% (n=127); anytime TD hit 66.7% (n=6)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 26 | 73.1% | 0.571 to 0.847 | BELOW ~80% but small n=26 (< 30), watch |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_12_CHI_DET | 45868067811 / full / old / 2026-11-26 12:32 | DET/CHI MISS | 13.9 | 24.0 | 91.7% (n=36) | 80.6% (n=36) | 71.4% (n=7) |
| 2026_12_KC_BUF | 45872947281 / full / old / 2026-11-26 13:07 | BUF/BUF OK | 1.8 | 31.0 | 61.2% (n=49) | 40.8% (n=49) | 55.6% (n=9) |
| 2026_12_PHI_DAL | 45872947281 / full / old / 2026-11-26 13:07 | DAL/PHI MISS | 12.0 | 28.0 | 90.5% (n=42) | 66.7% (n=42) | 90.0% (n=10) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=4) | 100.0% (n=4) | 75.0% (n=4) | 25.0% (n=4) |
| anytime TD | - | TD hit 66.7% (n=6) | - | - |
| completions | 75.0% (n=4) | 25.0% (n=4) | 75.0% (n=4) | 0.0% (n=4) |
| pass TD | 50.0% (n=4) | 25.0% (n=4) | 50.0% (n=4) | 0.0% (n=4) |
| pass att | 100.0% (n=4) | 25.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| pass yds | 50.0% (n=4) | 50.0% (n=4) | 50.0% (n=4) | 0.0% (n=4) |
| rec yds | 73.1% (n=26) | 42.3% (n=26) | 61.5% (n=26) | 11.5% (n=26) |
| receptions | 80.0% (n=30) | 63.3% (n=30) | 70.0% (n=30) | 10.0% (n=30) |
| rush att | 100.0% (n=5) | 100.0% (n=5) | 80.0% (n=5) | 20.0% (n=5) |
| rush yds | 100.0% (n=5) | 100.0% (n=5) | 60.0% (n=5) | 40.0% (n=5) |
| rush+rec yds | 76.5% (n=17) | 58.8% (n=17) | 52.9% (n=17) | 23.5% (n=17) |
| team FGs | 100.0% (n=6) | 83.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team points | 66.7% (n=6) | 66.7% (n=6) | 33.3% (n=6) | 33.3% (n=6) |
| team sacks | 100.0% (n=6) | 83.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team total yards | 66.7% (n=6) | 66.7% (n=6) | 50.0% (n=6) | 16.7% (n=6) |

## Wide misses (22): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 11, randomness 8, stale_role 3, efficiency 2, game_script 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_12_CHI_DET | Isaac TeSlaa | rec yds | 10 / 25 / 70 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_CHI_DET | Isaac TeSlaa | receptions | 1 / 1 / 2 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_PHI_DAL | Saquon Barkley | receptions | 1 / 1 / 2 | 0 | stale_role|game_script|volume | role: snaps 17% vs 42% prior avg; injury: left early / limited snaps; script: led (+1 vs -11.0 projected), clock-killing |
| 2026_12_PHI_DAL | Will Shipley | receptions | 1 / 1 / 2 | 0 | game_script|volume | injury: practice Limited Participation in Practice (?); script: led (+1 vs -11.0 projected), clock-killing |
| 2026_12_KC_BUF | Xavier Worthy | rec yds | 15 / 35 / 85 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Patrick Mahomes | pass TD | 1 / 2 / 3 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Dawson Knox | rush+rec yds | 10 / 15 / 50 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Dawson Knox | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Xavier Worthy | receptions | 1 / 3 / 6 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Dawson Knox | rec yds | 5 / 15 / 50 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Keon Coleman | receptions | 1 / 2 / 4 | 0 | stale_role|volume | role: snaps 49% vs 68% prior avg |
| 2026_12_KC_BUF | Xavier Worthy | rush+rec yds | 25 / 35 / 85 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Josh Allen | pass TD | 1 / 1 / 2 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Rashee Rice | rush+rec yds | 45 / 65 / 135 | 19 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_PHI_DAL | Dallas Goedert | rush+rec yds | 15 / 20 / 60 | 9 | stale_role | role: snaps 15% vs 81% prior avg; injury: left early / limited snaps |
| 2026_12_KC_BUF | Josh Allen | pass yds | 130 / 220 / 335 | 81 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Rashee Rice | rec yds | 30 / 65 / 135 | 19 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Josh Allen | INT | 0 / 1 / 1 | 2 | randomness |  |
| 2026_12_PHI_DAL | DeVonta Smith | rush+rec yds | 40 / 60 / 125 | 200 | randomness |  |
| 2026_12_CHI_DET | D'Andre Swift | rush+rec yds | 30 / 40 / 75 | 162 | randomness |  |
| 2026_12_PHI_DAL | DeVonta Smith | rec yds | 30 / 60 / 125 | 200 | efficiency |  |
| 2026_12_CHI_DET | D'Andre Swift | rec yds | 10 / 20 / 60 | 97 | efficiency |  |

## Games the winner or margin missed (2)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_12_CHI_DET | DET by 9.9, total 50 | CHI (-4 home), total 74 | 13.9 | 24.0 | winner wrong in a close projected game |
| 2026_12_PHI_DAL | DAL by 11.0, total 49 | PHI (-1 home), total 77 | 12.0 | 28.0 | winner wrong in a close projected game |

## Pending (not graded; checked again on the next run)

- 2026_12_DEN_PIT: final score in but player stats not loaded yet (player rows 0)
- 2026_12_ATL_MIN: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_BAL_HOU: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_NO_CIN: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_NYG_IND: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_NYJ_MIA: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_TEN_JAX: not played yet (kickoff Sun 11-29 13:00 ET)
- 2026_12_NE_LAC: not played yet (kickoff Sun 11-29 16:05 ET)
- 2026_12_SEA_SF: not played yet (kickoff Sun 11-29 16:25 ET)
- 2026_12_WAS_ARI: not played yet (kickoff Sun 11-29 16:25 ET)
- 2026_12_LV_CLE: not played yet (kickoff Sun 11-29 20:20 ET)
- 2026_12_CAR_TB: not played yet (kickoff Mon 11-30 20:15 ET)

## COVERAGE GAPS (alert)

- 2026_12_GB_LA: final game with no pre-kickoff frozen row and no pre-kickoff published projection found
