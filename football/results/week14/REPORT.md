# Week 14 results (football-grade)

Generated 2026-12-13 18:28 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 10 of 15 listed; pending: 5; coverage gaps: 0.

## Headline

- Winner right 6/10; margin MAE 7.88 (baseline 10.62); total MAE 13.5 (baseline 10.82)
- Floor hit 95.5% (n=468); prediction hit 60.9% (n=468); within floor-ceiling 78.8% (n=468); above ceiling 16.7% (n=468); anytime TD hit 75.0% (n=4)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 86 | 96.5% | 0.916 to 0.986 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_14_ATL_CLE | 48872259545 / full / old / 2026-12-11 15:55 | CLE/CLE OK | 8.9 | 3.0 | 95.8% (n=24) | 45.8% (n=24) | 100.0% (n=5) |
| 2026_14_CHI_MIA | 48872259545 / full / old / 2026-12-11 15:55 | CHI/CHI OK | 1.3 | 11.0 | 97.6% (n=41) | 73.2% (n=41) | 100.0% (n=7) |
| 2026_14_DEN_NYJ | 48872259545 / full / old / 2026-12-11 15:55 | NYJ/DEN MISS | 7.2 | 1.0 | 98.3% (n=60) | 63.3% (n=60) | 100.0% (n=13) |
| 2026_14_HOU_WAS | 48872259545 / full / old / 2026-12-11 15:55 | WAS/WAS OK | 3.0 | 5.0 | 93.5% (n=46) | 65.2% (n=46) | 100.0% (n=5) |
| 2026_14_IND_PHI | 48872259545 / full / old / 2026-12-11 15:55 | PHI/IND MISS | 29.5 | 16.0 | 83.0% (n=47) | 42.6% (n=47) | 87.5% (n=8) |
| 2026_14_KC_CIN | 48872259545 / full / old / 2026-12-11 15:55 | CIN/CIN OK | 8.3 | 3.0 | 100.0% (n=60) | 55.0% (n=60) | 100.0% (n=12) |
| 2026_14_MIN_NE | 48675341551 / post_inactives / old / 2026-12-10 18:46 | NE/MIN MISS | 3.3 | 27.0 | 93.0% (n=57) | 57.9% (n=57) | 90.0% (n=10) |
| 2026_14_NO_CAR | 48872259545 / full / old / 2026-12-11 15:55 | CAR/CAR OK | 11.1 | 43.0 | 95.3% (n=43) | 65.1% (n=43) | 87.5% (n=8) |
| 2026_14_TB_BAL | 48872259545 / full / old / 2026-12-11 15:55 | BAL/TB MISS | 5.3 | 19.0 | 97.7% (n=44) | 65.9% (n=44) | 100.0% (n=9) |
| 2026_14_TEN_DET | 48872259545 / full / old / 2026-12-11 15:55 | DET/DET OK | 0.9 | 7.0 | 100.0% (n=46) | 71.7% (n=46) | 100.0% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=16) | 62.5% (n=16) | 93.8% (n=16) | 6.2% (n=16) |
| anytime TD | - | TD hit 75.0% (n=4) | - | - |
| completions | 81.2% (n=16) | 62.5% (n=16) | 68.8% (n=16) | 12.5% (n=16) |
| pass TD | 100.0% (n=16) | 68.8% (n=16) | 87.5% (n=16) | 12.5% (n=16) |
| pass att | 87.5% (n=16) | 56.2% (n=16) | 56.2% (n=16) | 31.2% (n=16) |
| pass yds | 81.2% (n=16) | 62.5% (n=16) | 68.8% (n=16) | 12.5% (n=16) |
| rec yds | 96.5% (n=86) | 58.1% (n=86) | 74.4% (n=86) | 22.1% (n=86) |
| receptions | 100.0% (n=103) | 68.9% (n=103) | 86.4% (n=103) | 13.6% (n=103) |
| rush att | 89.3% (n=28) | 64.3% (n=28) | 64.3% (n=28) | 25.0% (n=28) |
| rush yds | 96.2% (n=26) | 46.2% (n=26) | 69.2% (n=26) | 26.9% (n=26) |
| rush+rec yds | 95.4% (n=65) | 58.5% (n=65) | 76.9% (n=65) | 18.5% (n=65) |
| team FGs | 95.0% (n=20) | 60.0% (n=20) | 90.0% (n=20) | 5.0% (n=20) |
| team points | 95.0% (n=20) | 65.0% (n=20) | 80.0% (n=20) | 15.0% (n=20) |
| team sacks | 100.0% (n=20) | 50.0% (n=20) | 95.0% (n=20) | 5.0% (n=20) |
| team total yards | 95.0% (n=20) | 55.0% (n=20) | 85.0% (n=20) | 10.0% (n=20) |

## Wide misses (35): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 16, efficiency 9, randomness 7, game_script 6, stale_role 2, turnovers 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_MIN_NE | Tai Felton | rec yds | 5 / 25 / 45 | 0 | stale_role|volume|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_MIN_NE | Tai Felton | rush+rec yds | 5 / 25 / 45 | 0 | stale_role|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_IND_PHI | PHI (team) | team points | 10 / 23 / 36 | 0 | game_script | script: lost by more than projected (-27 vs +2.5) |
| 2026_14_TB_BAL | TB (team) | team FGs | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_14_NO_CAR | Trevor Etienne | rush att | 2 / 5 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_IND_PHI | Will Shipley | rush att | 2 / 7 / 11 | 0 | game_script|volume | script: trailed (-27 vs +2.5 projected), run game abandoned |
| 2026_14_NO_CAR | Trevor Etienne | rec yds | 5 / 10 / 15 | 0 | game_script|volume | script: led (+17 vs +5.9 projected), clock-killing |
| 2026_14_MIN_NE | Tommy DeVito | rush yds | 10 / 20 / 30 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_14_IND_PHI | Darius Cooper | rec yds | 5 / 25 / 45 | 2 | game_script|efficiency | script: blowout (-27 vs +2.5 projected) |
| 2026_14_IND_PHI | Darius Cooper | rush+rec yds | 5 / 25 / 45 | 2 | game_script | script: blowout (-27 vs +2.5 projected) |
| 2026_14_HOU_WAS | Jayden Daniels | pass yds | 170 / 220 / 365 | 79 | volume | no football cause flagged (variance / projection level) |
| 2026_14_IND_PHI | Joe Milton III | pass yds | 125 / 180 / 355 | 69 | game_script|volume | script: blowout (-27 vs +2.5 projected) |
| 2026_14_KC_CIN | Patrick Mahomes | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_14_CHI_MIA | Kevin Coleman Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_DEN_NYJ | Omar Cooper Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_NO_CAR | CAR (team) | team sacks | 0 / 0 / 2 | 3 | randomness |  |
| 2026_14_TB_BAL | Baker Mayfield | pass TD | 0 / 1 / 2 | 4 | randomness |  |
| 2026_14_NO_CAR | Tommy Tremble | receptions | 0 / 2 / 3 | 5 | volume |  |
| 2026_14_TB_BAL | Ted Hurst III | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_14_IND_PHI | Jonathan Taylor | rush yds | 15 / 35 / 60 | 107 | efficiency |  |
| 2026_14_TEN_DET | Jameson Williams | rec yds | 15 / 45 / 70 | 132 | efficiency |  |
| 2026_14_TEN_DET | Jameson Williams | rush+rec yds | 15 / 45 / 75 | 135 | randomness |  |
| 2026_14_NO_CAR | Jalen Coker | receptions | 0 / 3 / 5 | 8 | volume |  |
| 2026_14_ATL_CLE | KC Concepcion | receptions | 1 / 3 / 5 | 9 | volume |  |
| 2026_14_TEN_DET | Gunnar Helm | receptions | 0 / 2 / 3 | 8 | volume |  |
| 2026_14_TB_BAL | Cade Otton | receptions | 0 / 3 / 5 | 9 | volume |  |
| 2026_14_IND_PHI | Jonathan Taylor | rush att | 3 / 9 / 16 | 31 | volume |  |
| 2026_14_HOU_WAS | Jacory Croskey-Merritt | rush yds | 10 / 30 / 50 | 130 | efficiency |  |
| 2026_14_CHI_MIA | Jaylen Wright | rec yds | 0 / 5 / 15 | 36 | efficiency |  |
| 2026_14_CHI_MIA | Kevin Coleman Jr. | rec yds | 0 / 10 / 20 | 70 | efficiency |  |
| 2026_14_TB_BAL | Ted Hurst III | rec yds | 0 / 25 / 45 | 75 | efficiency |  |
| 2026_14_TB_BAL | Ted Hurst III | rush+rec yds | 0 / 25 / 50 | 75 | randomness |  |
| 2026_14_TB_BAL | Ja'Kobi Lane | rec yds | 0 / 20 / 50 | 80 | efficiency |  |
| 2026_14_NO_CAR | Tommy Tremble | rush+rec yds | 0 / 15 / 30 | 87 | randomness |  |
| 2026_14_NO_CAR | Tommy Tremble | rec yds | 0 / 15 / 30 | 87 | efficiency |  |

## Games the winner or margin missed (4)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_14_MIN_NE | NE by 2.3, total 46 | MIN (-1 home), total 19 | 3.3 | 27.0 | turnovers: MIN gave it away 3x |
| 2026_14_DEN_NYJ | NYJ by 5.2, total 45 | DEN (-2 home), total 46 | 7.2 | 1.0 | winner wrong in a close projected game |
| 2026_14_IND_PHI | PHI by 2.5, total 43 | IND (-27 home), total 27 | 29.5 | 16.0 | script: margin off by 29.5 |
| 2026_14_TB_BAL | BAL by 4.3, total 46 | TB (-1 home), total 65 | 5.3 | 19.0 | turnovers: BAL gave it away 4x |

## Pending (not graded; checked again on the next run)

- 2026_14_LAC_LV: score not final in nflverse yet
- 2026_14_LA_SF: score not final in nflverse yet
- 2026_14_NYG_SEA: score not final in nflverse yet
- 2026_14_BUF_GB: not played yet (kickoff Sun 12-13 20:20 ET)
- 2026_14_PIT_JAX: not played yet (kickoff Mon 12-14 20:15 ET)
