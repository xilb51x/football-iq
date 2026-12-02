# Week 12 results (football-grade)

Generated 2026-12-02 07:47 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 15 of 15 listed; pending: 0; coverage gaps: 1.

## Headline

- Winner right 11/15; margin MAE 9.77 (baseline 10.62); total MAE 13.47 (baseline 10.82)
- Floor hit 84.4% (n=646); prediction hit 58.5% (n=646); within floor-ceiling 72.0% (n=646); above ceiling 12.4% (n=646); anytime TD hit 47.4% (n=19)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 13 | 84.6% | 0.625 to 0.948 | OK so far (n=13 < 30, watch) |
| old | 104 | 76.9% | 0.695 to 0.83 | SLIPPING (below ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_12_ATL_MIN | 45872947281 / full / old / 2026-11-26 13:07 | MIN/MIN OK | 14.0 | 2.0 | 89.7% (n=39) | 64.1% (n=39) | 87.5% (n=8) |
| 2026_12_BAL_HOU | 45872947281 / full / old / 2026-11-26 13:07 | HOU/HOU OK | 2.6 | 2.0 | 84.4% (n=32) | 68.8% (n=32) | 66.7% (n=6) |
| 2026_12_CAR_TB | 46539350549 / post_inactives / A2 / 2026-11-30 18:46 | CAR/CAR OK | 17.7 | 10.0 | 86.8% (n=53) | 67.9% (n=53) | 83.3% (n=6) |
| 2026_12_CHI_DET | 45868067811 / full / old / 2026-11-26 12:32 | DET/CHI MISS | 13.9 | 24.0 | 91.7% (n=36) | 80.6% (n=36) | 71.4% (n=7) |
| 2026_12_DEN_PIT | 45872947281 / full / old / 2026-11-26 13:07 | DEN/PIT MISS | 24.1 | 11.0 | 77.3% (n=44) | 50.0% (n=44) | 55.6% (n=9) |
| 2026_12_KC_BUF | 45872947281 / full / old / 2026-11-26 13:07 | BUF/BUF OK | 1.8 | 31.0 | 61.2% (n=49) | 40.8% (n=49) | 55.6% (n=9) |
| 2026_12_LV_CLE | 46327656361 / post_inactives / A2 / 2026-11-29 19:19 | LV/LV OK | 2.6 | 17.0 | 88.1% (n=42) | 54.8% (n=42) | 85.7% (n=7) |
| 2026_12_NE_LAC | 45872947281 / full / old / 2026-11-26 13:07 | LAC/NE MISS | 25.2 | 4.0 | 84.2% (n=38) | 68.4% (n=38) | 75.0% (n=8) |
| 2026_12_NO_CIN | 45872947281 / full / old / 2026-11-26 13:07 | CIN/CIN OK | 1.0 | 20.0 | 74.5% (n=51) | 39.2% (n=51) | 71.4% (n=7) |
| 2026_12_NYG_IND | 45872947281 / full / old / 2026-11-26 13:07 | NYG/NYG OK | 1.4 | 22.0 | 79.5% (n=39) | 51.3% (n=39) | 66.7% (n=6) |
| 2026_12_NYJ_MIA | 45872947281 / full / old / 2026-11-26 13:07 | NYJ/NYJ OK | 8.7 | 5.0 | 89.3% (n=56) | 60.7% (n=56) | 92.3% (n=13) |
| 2026_12_PHI_DAL | 45872947281 / full / old / 2026-11-26 13:07 | DAL/PHI MISS | 12.0 | 28.0 | 90.5% (n=42) | 66.7% (n=42) | 90.0% (n=10) |
| 2026_12_SEA_SF | 45872947281 / full / old / 2026-11-26 13:07 | SF/SF OK | 2.2 | 13.0 | 90.0% (n=40) | 62.5% (n=40) | 87.5% (n=8) |
| 2026_12_TEN_JAX | 45872947281 / full / old / 2026-11-26 13:07 | JAX/JAX OK | 11.1 | 10.0 | 97.6% (n=42) | 76.2% (n=42) | 100.0% (n=6) |
| 2026_12_WAS_ARI | 45872947281 / full / old / 2026-11-26 13:07 | WAS/WAS OK | 8.2 | 3.0 | 86.0% (n=43) | 37.2% (n=43) | 71.4% (n=7) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=18) | 83.3% (n=18) | 83.3% (n=18) | 16.7% (n=18) |
| anytime TD | - | TD hit 47.4% (n=19) | - | - |
| completions | 88.9% (n=18) | 50.0% (n=18) | 77.8% (n=18) | 11.1% (n=18) |
| pass TD | 68.8% (n=16) | 50.0% (n=16) | 68.8% (n=16) | 0.0% (n=16) |
| pass att | 94.4% (n=18) | 38.9% (n=18) | 88.9% (n=18) | 5.6% (n=18) |
| pass yds | 83.3% (n=18) | 72.2% (n=18) | 72.2% (n=18) | 11.1% (n=18) |
| rec yds | 77.8% (n=117) | 53.8% (n=117) | 68.4% (n=117) | 9.4% (n=117) |
| receptions | 83.7% (n=153) | 58.8% (n=153) | 68.6% (n=153) | 15.0% (n=153) |
| rush att | 100.0% (n=41) | 63.4% (n=41) | 87.8% (n=41) | 12.2% (n=41) |
| rush yds | 82.9% (n=41) | 53.7% (n=41) | 65.9% (n=41) | 17.1% (n=41) |
| rush+rec yds | 76.7% (n=86) | 62.8% (n=86) | 61.6% (n=86) | 15.1% (n=86) |
| team FGs | 86.7% (n=30) | 63.3% (n=30) | 83.3% (n=30) | 3.3% (n=30) |
| team points | 86.7% (n=30) | 50.0% (n=30) | 66.7% (n=30) | 20.0% (n=30) |
| team sacks | 93.3% (n=30) | 60.0% (n=30) | 83.3% (n=30) | 10.0% (n=30) |
| team total yards | 93.3% (n=30) | 63.3% (n=30) | 83.3% (n=30) | 10.0% (n=30) |

## Wide misses (105): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 64, randomness 24, game_script 23, turnovers 19, stale_role 15, efficiency 5

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_12_CAR_TB | Trevor Etienne | rush yds | 10 / 15 / 35 | -3 | game_script|volume | script: blowout (+18 vs +0.3 projected) |
| 2026_12_NYG_IND | Darnell Mooney | rec yds | 10 / 20 / 60 | -2 | volume | no football cause flagged (variance / projection level) |
| 2026_12_CAR_TB | Trevor Etienne | rush+rec yds | 15 / 25 / 55 | -3 | game_script | script: blowout (+18 vs +0.3 projected) |
| 2026_12_NYG_IND | J.J. McCarthy | rush yds | 10 / 20 / 45 | -1 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Josh Allen | pass TD | 1 / 1 / 2 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_PHI_DAL | Saquon Barkley | receptions | 1 / 1 / 2 | 0 | stale_role|game_script|volume | role: snaps 17% vs 42% prior avg; injury: left early / limited snaps; script: led (+1 vs -11.0 projected), clock-killing |
| 2026_12_CHI_DET | Isaac TeSlaa | rec yds | 10 / 25 / 70 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_PHI_DAL | Will Shipley | receptions | 1 / 1 / 2 | 0 | game_script|volume | injury: practice Limited Participation in Practice (?); script: led (+1 vs -11.0 projected), clock-killing |
| 2026_12_CHI_DET | Isaac TeSlaa | receptions | 1 / 1 / 2 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_ATL_MIN | Olamide Zaccheaus | rec yds | 5 / 10 / 35 | 0 | stale_role|volume|turnovers | role: snaps 32% vs 49% prior avg; turnovers: team gave it away 4x |
| 2026_12_ATL_MIN | Olamide Zaccheaus | receptions | 1 / 1 / 2 | 0 | stale_role|volume|turnovers | role: snaps 32% vs 49% prior avg; turnovers: team gave it away 4x |
| 2026_12_ATL_MIN | ATL (team) | team FGs | 1 / 1 / 3 | 0 | turnovers | turnovers: team gave it away 4x |
| 2026_12_ATL_MIN | MIN (team) | team FGs | 1 / 2 / 3 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_BAL_HOU | Emari Demercado | receptions | 1 / 1 / 2 | 0 | stale_role|volume | role: snaps 0% vs 27% prior avg |
| 2026_12_KC_BUF | Dawson Knox | rec yds | 5 / 15 / 50 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Dawson Knox | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Keon Coleman | receptions | 1 / 2 / 4 | 0 | stale_role|volume | role: snaps 49% vs 68% prior avg |
| 2026_12_DEN_PIT | Bo Nix | pass TD | 1 / 1 / 2 | 0 | game_script|turnovers | script: blowout (-22 vs +2.1 projected); turnovers: team gave it away 3x |
| 2026_12_KC_BUF | Dawson Knox | rush+rec yds | 10 / 15 / 50 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_DEN_PIT | Marvin Mims Jr. | receptions | 1 / 2 / 4 | 0 | game_script|volume|turnovers | script: blowout (-22 vs +2.1 projected); turnovers: team gave it away 3x |
| 2026_12_DEN_PIT | Evan Engram | receptions | 1 / 3 / 6 | 0 | game_script|volume|turnovers | script: blowout (-22 vs +2.1 projected); turnovers: team gave it away 3x |
| 2026_12_DEN_PIT | Jaylen Warren | rec yds | 10 / 25 / 70 | 0 | game_script|volume | script: led (+22 vs -2.1 projected), clock-killing |
| 2026_12_WAS_ARI | Devin Duvernay | rush+rec yds | 15 / 25 / 70 | 0 | stale_role|turnovers | role: snaps 8% vs 30% prior avg; turnovers: team gave it away 6x |
| 2026_12_SEA_SF | Rashid Shaheed | rec yds | 10 / 20 / 60 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_SEA_SF | Rashid Shaheed | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_BAL_HOU | HOU (team) | team sacks | 1 / 3 / 6 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_NYG_IND | NYG (team) | team sacks | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_NYJ_MIA | Breece Hall | receptions | 1 / 2 / 4 | 0 | stale_role|volume | role: snaps 35% vs 53% prior avg |
| 2026_12_NYG_IND | Ashton Dulin | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_NYJ_MIA | Isaiah Davis | receptions | 1 / 1 / 2 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_NYJ_MIA | Tim Patrick | receptions | 1 / 1 / 2 | 0 | stale_role|volume | role: snaps 19% vs 54% prior avg; injury: left early / limited snaps |
| 2026_12_NYJ_MIA | Jaylen Wright | rush yds | 10 / 15 / 35 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_NYJ_MIA | Tim Patrick | rec yds | 5 / 15 / 50 | 0 | stale_role|volume | role: snaps 19% vs 54% prior avg; injury: left early / limited snaps |
| 2026_12_BAL_HOU | Emari Demercado | rec yds | 5 / 10 / 35 | 0 | stale_role|volume | role: snaps 0% vs 27% prior avg |
| 2026_12_NO_CIN | Samaje Perine | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_NYG_IND | Devin Singletary | receptions | 1 / 2 / 4 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_NYG_IND | Devin Singletary | rec yds | 5 / 10 / 35 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Xavier Worthy | rec yds | 15 / 35 / 85 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Xavier Worthy | rush+rec yds | 25 / 35 / 85 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_12_KC_BUF | Xavier Worthy | receptions | 1 / 3 / 6 | 0 | volume | no football cause flagged (variance / projection level) |

## Games the winner or margin missed (6)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_12_CHI_DET | DET by 9.9, total 50 | CHI (-4 home), total 74 | 13.9 | 24.0 | winner wrong in a close projected game |
| 2026_12_PHI_DAL | DAL by 11.0, total 49 | PHI (-1 home), total 77 | 12.0 | 28.0 | winner wrong in a close projected game |
| 2026_12_DEN_PIT | DEN by 2.1, total 43 | PIT (+22 home), total 32 | 24.1 | 11.0 | turnovers: DEN gave it away 3x; script: margin off by 24.1 |
| 2026_12_ATL_MIN | MIN by 0.0, total 40 | MIN (+14 home), total 42 | 14.0 | 2.0 | turnovers: ATL gave it away 4x; script: margin off by 14.0 |
| 2026_12_NE_LAC | LAC by 0.2, total 41 | NE (-25 home), total 45 | 25.2 | 4.0 | turnovers: LAC gave it away 3x; script: margin off by 25.2 |
| 2026_12_CAR_TB | CAR by 0.3, total 48 | CAR (-18 home), total 58 | 17.7 | 10.0 | turnovers: TB gave it away 3x; script: margin off by 17.7 |

## COVERAGE GAPS (alert)

- 2026_12_GB_LA: final game with no pre-kickoff frozen row and no pre-kickoff published projection found (older than 72h: reported, no longer alerts)
