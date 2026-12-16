# Week 14 results (football-grade)

Generated 2026-12-15 22:34 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 15 of 15 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 10/15; margin MAE 10.3 (baseline 10.62); total MAE 13.13 (baseline 10.82)
- Floor hit 94.9% (n=740); prediction hit 61.4% (n=740); within floor-ceiling 78.9% (n=740); above ceiling 15.9% (n=740); anytime TD hit 66.7% (n=6)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 137 | 95.6% | 0.918 to 0.977 | OK (at or above ~80%) |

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
| 2026_14_LAC_LV | 49153576096 / post_inactives / old / 2026-12-13 14:31 | LV/LAC MISS | 32.0 | 15.0 | 96.7% (n=60) | 68.3% (n=60) | 91.7% (n=12) |
| 2026_14_LA_SF | 49153576096 / post_inactives / old / 2026-12-13 14:31 | SF/SF OK | 4.0 | 9.0 | 92.5% (n=53) | 56.6% (n=53) | 87.5% (n=8) |
| 2026_14_MIN_NE | 48675341551 / post_inactives / old / 2026-12-10 18:46 | NE/MIN MISS | 3.3 | 27.0 | 93.0% (n=57) | 57.9% (n=57) | 90.0% (n=10) |
| 2026_14_NO_CAR | 48872259545 / full / old / 2026-12-11 15:55 | CAR/CAR OK | 11.1 | 43.0 | 95.3% (n=43) | 65.1% (n=43) | 87.5% (n=8) |
| 2026_14_NYG_SEA | 49153576096 / post_inactives / old / 2026-12-13 14:31 | SEA/SEA OK | 24.3 | 2.0 | 87.5% (n=56) | 55.4% (n=56) | 90.9% (n=11) |
| 2026_14_PIT_JAX | 49422433836 / post_inactives / old / 2026-12-14 18:46 | JAX/JAX OK | 13.7 | 8.0 | 94.2% (n=52) | 53.8% (n=52) | 100.0% (n=11) |
| 2026_14_TB_BAL | 48872259545 / full / old / 2026-12-11 15:55 | BAL/TB MISS | 5.3 | 19.0 | 97.7% (n=44) | 65.9% (n=44) | 100.0% (n=9) |
| 2026_14_TEN_DET | 48872259545 / full / old / 2026-12-11 15:55 | DET/DET OK | 0.9 | 7.0 | 100.0% (n=46) | 71.7% (n=46) | 100.0% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=25) | 60.0% (n=25) | 96.0% (n=25) | 4.0% (n=25) |
| anytime TD | - | TD hit 66.7% (n=6) | - | - |
| completions | 88.0% (n=25) | 60.0% (n=25) | 76.0% (n=25) | 12.0% (n=25) |
| pass TD | 100.0% (n=25) | 72.0% (n=25) | 80.0% (n=25) | 20.0% (n=25) |
| pass att | 92.0% (n=25) | 52.0% (n=25) | 68.0% (n=25) | 24.0% (n=25) |
| pass yds | 84.0% (n=25) | 60.0% (n=25) | 68.0% (n=25) | 16.0% (n=25) |
| rec yds | 95.6% (n=137) | 56.2% (n=137) | 75.2% (n=137) | 20.4% (n=137) |
| receptions | 98.2% (n=166) | 69.3% (n=166) | 86.7% (n=166) | 11.4% (n=166) |
| rush att | 87.0% (n=46) | 67.4% (n=46) | 65.2% (n=46) | 21.7% (n=46) |
| rush yds | 93.2% (n=44) | 54.5% (n=44) | 70.5% (n=44) | 22.7% (n=44) |
| rush+rec yds | 93.1% (n=102) | 57.8% (n=102) | 77.5% (n=102) | 15.7% (n=102) |
| team FGs | 96.7% (n=30) | 63.3% (n=30) | 90.0% (n=30) | 6.7% (n=30) |
| team points | 96.7% (n=30) | 63.3% (n=30) | 73.3% (n=30) | 23.3% (n=30) |
| team sacks | 100.0% (n=30) | 53.3% (n=30) | 90.0% (n=30) | 10.0% (n=30) |
| team total yards | 93.3% (n=30) | 60.0% (n=30) | 80.0% (n=30) | 13.3% (n=30) |

## Wide misses (57): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 28, efficiency 13, game_script 13, randomness 11, stale_role 9, turnovers 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_MIN_NE | Tai Felton | rec yds | 5 / 25 / 45 | 0 | stale_role|volume|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_MIN_NE | Tai Felton | rush+rec yds | 5 / 25 / 45 | 0 | stale_role|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_NO_CAR | Trevor Etienne | rec yds | 5 / 10 / 15 | 0 | game_script|volume | script: led (+17 vs +5.9 projected), clock-killing |
| 2026_14_IND_PHI | Will Shipley | rush att | 2 / 7 / 11 | 0 | game_script|volume | script: trailed (-27 vs +2.5 projected), run game abandoned |
| 2026_14_IND_PHI | PHI (team) | team points | 10 / 23 / 36 | 0 | game_script | script: lost by more than projected (-27 vs +2.5) |
| 2026_14_NO_CAR | Trevor Etienne | rush att | 2 / 5 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_LAC_LV | KeAndre Lambert-Smith | rush+rec yds | 15 / 25 / 35 | 0 | stale_role|game_script | role: snaps 22% vs 37% prior avg; script: blowout (+23 vs -9.0 projected) |
| 2026_14_LA_SF | Kyren Williams | receptions | 1 / 5 / 9 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_TB_BAL | TB (team) | team FGs | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_14_LAC_LV | KeAndre Lambert-Smith | rec yds | 15 / 25 / 35 | 0 | stale_role|game_script|volume | role: snaps 22% vs 37% prior avg; script: led (+23 vs -9.0 projected), clock-killing |
| 2026_14_NYG_SEA | Malachi Fields | receptions | 1 / 3 / 5 | 0 | game_script|volume | script: blowout (-28 vs -3.7 projected) |
| 2026_14_PIT_JAX | Ameer Abdullah | rush att | 5 / 8 / 12 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_PIT_JAX | Ameer Abdullah | rush yds | 10 / 30 / 55 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_NYG_SEA | Cooper Kupp | rec yds | 10 / 20 / 30 | 2 | stale_role|game_script|volume | role: snaps 47% vs 73% prior avg; script: led (+28 vs +3.7 projected), clock-killing |
| 2026_14_NYG_SEA | Cooper Kupp | rush+rec yds | 10 / 20 / 30 | 2 | stale_role|game_script | role: snaps 47% vs 73% prior avg; script: blowout (+28 vs +3.7 projected) |
| 2026_14_NYG_SEA | Tyrone Tracy Jr. | rush att | 14 / 19 / 24 | 4 | game_script|volume | injury: practice Limited Participation in Practice (?); script: trailed (-28 vs -3.7 projected), run game abandoned |
| 2026_14_MIN_NE | Tommy DeVito | rush yds | 10 / 20 / 30 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_14_NYG_SEA | Tyrone Tracy Jr. | rush yds | 15 / 60 / 105 | 5 | game_script|volume | injury: practice Limited Participation in Practice (?); script: trailed (-28 vs -3.7 projected), run game abandoned |
| 2026_14_IND_PHI | Darius Cooper | rec yds | 5 / 25 / 45 | 2 | stale_role|game_script|efficiency | role: snaps 59% vs 93% prior avg; script: blowout (-27 vs +2.5 projected) |
| 2026_14_IND_PHI | Darius Cooper | rush+rec yds | 5 / 25 / 45 | 2 | stale_role|game_script | role: snaps 59% vs 93% prior avg; script: blowout (-27 vs +2.5 projected) |
| 2026_14_HOU_WAS | Jayden Daniels | pass yds | 170 / 220 / 365 | 79 | volume | no football cause flagged (variance / projection level) |
| 2026_14_LA_SF | Mike Evans | receptions | 2 / 4 / 6 | 1 | volume | injury: Questionable (Achilles) |
| 2026_14_IND_PHI | Joe Milton III | pass yds | 125 / 180 / 355 | 69 | stale_role|game_script|volume | role: snaps 76% vs 100% prior avg; script: blowout (-27 vs +2.5 projected) |
| 2026_14_KC_CIN | Patrick Mahomes | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_14_NO_CAR | CAR (team) | team sacks | 0 / 0 / 2 | 3 | randomness |  |
| 2026_14_LAC_LV | Justin Herbert | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_14_PIT_JAX | JAX (team) | team sacks | 0 / 0 / 2 | 3 | randomness |  |
| 2026_14_DEN_NYJ | Omar Cooper Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_CHI_MIA | Kevin Coleman Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_BUF_GB | James Cook | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_14_NYG_SEA | Zach Charbonnet | rec yds | 5 / 10 / 15 | 24 | efficiency |  |
| 2026_14_NYG_SEA | Jaxon Smith-Njigba | rec yds | 35 / 70 / 110 | 171 | efficiency |  |
| 2026_14_TB_BAL | Baker Mayfield | pass TD | 0 / 1 / 2 | 4 | randomness |  |
| 2026_14_NYG_SEA | Sam Darnold | pass TD | 0 / 2 / 3 | 5 | randomness |  |
| 2026_14_NO_CAR | Tommy Tremble | receptions | 0 / 2 / 3 | 5 | volume |  |
| 2026_14_LAC_LV | Quentin Johnston | receptions | 0 / 1 / 2 | 5 | volume |  |
| 2026_14_TB_BAL | Ted Hurst III | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_14_NYG_SEA | SEA (team) | team sacks | 0 / 2 / 4 | 6 | randomness |  |
| 2026_14_IND_PHI | Jonathan Taylor | rush yds | 15 / 35 / 60 | 107 | efficiency |  |
| 2026_14_TEN_DET | Jameson Williams | rec yds | 15 / 45 / 70 | 132 | efficiency |  |

## Games the winner or margin missed (6)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_14_MIN_NE | NE by 2.3, total 46 | MIN (-1 home), total 19 | 3.3 | 27.0 | turnovers: MIN gave it away 3x |
| 2026_14_DEN_NYJ | NYJ by 5.2, total 45 | DEN (-2 home), total 46 | 7.2 | 1.0 | winner wrong in a close projected game |
| 2026_14_IND_PHI | PHI by 2.5, total 43 | IND (-27 home), total 27 | 29.5 | 16.0 | script: margin off by 29.5 |
| 2026_14_TB_BAL | BAL by 4.3, total 46 | TB (-1 home), total 65 | 5.3 | 19.0 | turnovers: BAL gave it away 4x |
| 2026_14_LAC_LV | LV by 9.0, total 44 | LAC (-23 home), total 59 | 32.0 | 15.0 | script: margin off by 32.0 |
| 2026_14_NYG_SEA | SEA by 3.7, total 46 | SEA (+28 home), total 48 | 24.3 | 2.0 | script: margin off by 24.3 |
