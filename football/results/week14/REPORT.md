# Week 14 results (football-grade)

Generated 2026-12-14 06:53 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 11 of 11 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 7/11; margin MAE 7.32 (baseline 10.62); total MAE 14.82 (baseline 10.82)
- Floor hit 95.8% (n=519); prediction hit 62.4% (n=519); within floor-ceiling 78.4% (n=519); above ceiling 17.3% (n=519); anytime TD hit 80.0% (n=5)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 95 | 96.8% | 0.924 to 0.987 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_14_ATL_CLE | 48872259545 / full / old / 2026-12-11 15:55 | CLE/CLE OK | 8.9 | 3.0 | 95.8% (n=24) | 45.8% (n=24) | 100.0% (n=5) |
| 2026_14_BUF_GB | 49180607281 / post_inactives / old / 2026-12-13 18:46 | BUF/BUF OK | 1.7 | 28.0 | 98.0% (n=51) | 76.5% (n=51) | 100.0% (n=9) |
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
| INT | 100.0% (n=18) | 61.1% (n=18) | 94.4% (n=18) | 5.6% (n=18) |
| anytime TD | - | TD hit 80.0% (n=5) | - | - |
| completions | 83.3% (n=18) | 66.7% (n=18) | 66.7% (n=18) | 16.7% (n=18) |
| pass TD | 100.0% (n=18) | 72.2% (n=18) | 83.3% (n=18) | 16.7% (n=18) |
| pass att | 88.9% (n=18) | 55.6% (n=18) | 55.6% (n=18) | 33.3% (n=18) |
| pass yds | 83.3% (n=18) | 61.1% (n=18) | 66.7% (n=18) | 16.7% (n=18) |
| rec yds | 96.8% (n=95) | 61.1% (n=95) | 74.7% (n=95) | 22.1% (n=95) |
| receptions | 100.0% (n=116) | 70.7% (n=116) | 85.3% (n=116) | 14.7% (n=116) |
| rush att | 87.1% (n=31) | 64.5% (n=31) | 64.5% (n=31) | 22.6% (n=31) |
| rush yds | 96.6% (n=29) | 48.3% (n=29) | 69.0% (n=29) | 27.6% (n=29) |
| rush+rec yds | 95.7% (n=70) | 61.4% (n=70) | 78.6% (n=70) | 17.1% (n=70) |
| team FGs | 95.5% (n=22) | 54.5% (n=22) | 90.9% (n=22) | 4.5% (n=22) |
| team points | 95.5% (n=22) | 68.2% (n=22) | 72.7% (n=22) | 22.7% (n=22) |
| team sacks | 100.0% (n=22) | 45.5% (n=22) | 95.5% (n=22) | 4.5% (n=22) |
| team total yards | 95.5% (n=22) | 59.1% (n=22) | 86.4% (n=22) | 9.1% (n=22) |

## Wide misses (38): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 18, efficiency 10, randomness 7, game_script 6, stale_role 2, turnovers 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_MIN_NE | Tai Felton | rec yds | 5 / 25 / 45 | 0 | stale_role|volume|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_MIN_NE | Tai Felton | rush+rec yds | 5 / 25 / 45 | 0 | stale_role|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_IND_PHI | PHI (team) | team points | 10 / 23 / 36 | 0 | game_script | script: lost by more than projected (-27 vs +2.5) |
| 2026_14_NO_CAR | Trevor Etienne | rush att | 2 / 5 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_NO_CAR | Trevor Etienne | rec yds | 5 / 10 / 15 | 0 | game_script|volume | script: led (+17 vs +5.9 projected), clock-killing |
| 2026_14_IND_PHI | Will Shipley | rush att | 2 / 7 / 11 | 0 | game_script|volume | script: trailed (-27 vs +2.5 projected), run game abandoned |
| 2026_14_TB_BAL | TB (team) | team FGs | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_14_MIN_NE | Tommy DeVito | rush yds | 10 / 20 / 30 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_14_IND_PHI | Darius Cooper | rush+rec yds | 5 / 25 / 45 | 2 | game_script | script: blowout (-27 vs +2.5 projected) |
| 2026_14_IND_PHI | Darius Cooper | rec yds | 5 / 25 / 45 | 2 | game_script|efficiency | script: blowout (-27 vs +2.5 projected) |
| 2026_14_HOU_WAS | Jayden Daniels | pass yds | 170 / 220 / 365 | 79 | volume | no football cause flagged (variance / projection level) |
| 2026_14_IND_PHI | Joe Milton III | pass yds | 125 / 180 / 355 | 69 | game_script|volume | script: blowout (-27 vs +2.5 projected) |
| 2026_14_KC_CIN | Patrick Mahomes | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_14_CHI_MIA | Kevin Coleman Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_BUF_GB | James Cook | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_DEN_NYJ | Omar Cooper Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_NO_CAR | CAR (team) | team sacks | 0 / 0 / 2 | 3 | randomness |  |
| 2026_14_TB_BAL | Baker Mayfield | pass TD | 0 / 1 / 2 | 4 | randomness |  |
| 2026_14_NO_CAR | Tommy Tremble | receptions | 0 / 2 / 3 | 5 | volume |  |
| 2026_14_TB_BAL | Ted Hurst III | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_14_IND_PHI | Jonathan Taylor | rush yds | 15 / 35 / 60 | 107 | efficiency |  |
| 2026_14_TEN_DET | Jameson Williams | rec yds | 15 / 45 / 70 | 132 | efficiency |  |
| 2026_14_TEN_DET | Jameson Williams | rush+rec yds | 15 / 45 / 75 | 135 | randomness |  |
| 2026_14_ATL_CLE | KC Concepcion | receptions | 1 / 3 / 5 | 9 | volume |  |
| 2026_14_TEN_DET | Gunnar Helm | receptions | 0 / 2 / 3 | 8 | volume |  |
| 2026_14_NO_CAR | Jalen Coker | receptions | 0 / 3 / 5 | 8 | volume |  |
| 2026_14_BUF_GB | Khalil Shakir | receptions | 1 / 3 / 5 | 9 | volume |  |
| 2026_14_TB_BAL | Cade Otton | receptions | 0 / 3 / 5 | 9 | volume |  |
| 2026_14_IND_PHI | Jonathan Taylor | rush att | 3 / 9 / 16 | 31 | volume |  |
| 2026_14_HOU_WAS | Jacory Croskey-Merritt | rush yds | 10 / 30 / 50 | 130 | efficiency |  |
| 2026_14_BUF_GB | Josh Jacobs | rush yds | 5 / 30 / 50 | 76 | efficiency |  |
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
