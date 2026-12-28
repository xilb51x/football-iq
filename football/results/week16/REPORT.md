# Week 16 results (football-grade)

Generated 2026-12-27 19:02 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 6 of 6 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 5/6; margin MAE 12.58 (baseline 10.62); total MAE 10.83 (baseline 10.82)
- Floor hit 92.9% (n=324); prediction hit 50.6% (n=324); within floor-ceiling 79.3% (n=324); above ceiling 13.6% (n=324); anytime TD hit 66.7% (n=3)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 70 | 95.7% | 0.898 to 0.983 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_ARI_NO | 51973368250 / full / old / 2026-12-26 11:23 | NO/NO OK | 16.7 | 14.0 | 98.0% (n=49) | 51.0% (n=49) | 91.7% (n=12) |
| 2026_16_CAR_PIT | 52137981914 / post_inactives / old / 2026-12-27 11:32 | CAR/CAR OK | 4.1 | 26.0 | 90.3% (n=62) | 33.9% (n=62) | 100.0% (n=14) |
| 2026_16_CLE_BAL | 52137981914 / post_inactives / old / 2026-12-27 11:32 | BAL/BAL OK | 2.3 | 2.0 | 93.8% (n=48) | 58.3% (n=48) | 88.9% (n=9) |
| 2026_16_LAC_MIA | 52137981914 / post_inactives / old / 2026-12-27 11:32 | LAC/LAC OK | 0.4 | 6.0 | 98.4% (n=61) | 57.4% (n=61) | 100.0% (n=13) |
| 2026_16_NE_NYJ | 52137981914 / post_inactives / old / 2026-12-27 11:32 | NYJ/NYJ OK | 33.4 | 11.0 | 85.0% (n=60) | 43.3% (n=60) | 100.0% (n=12) |
| 2026_16_TB_ATL | 52137981914 / post_inactives / old / 2026-12-27 11:32 | ATL/TB MISS | 18.6 | 6.0 | 93.2% (n=44) | 65.9% (n=44) | 90.0% (n=10) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=9) | 44.4% (n=9) | 100.0% (n=9) | 0.0% (n=9) |
| anytime TD | - | TD hit 66.7% (n=3) | - | - |
| completions | 77.8% (n=9) | 55.6% (n=9) | 77.8% (n=9) | 0.0% (n=9) |
| pass TD | 100.0% (n=9) | 66.7% (n=9) | 100.0% (n=9) | 0.0% (n=9) |
| pass att | 77.8% (n=9) | 66.7% (n=9) | 66.7% (n=9) | 11.1% (n=9) |
| pass yds | 66.7% (n=9) | 44.4% (n=9) | 66.7% (n=9) | 0.0% (n=9) |
| rec yds | 95.7% (n=70) | 41.4% (n=70) | 78.6% (n=70) | 17.1% (n=70) |
| receptions | 98.8% (n=81) | 55.6% (n=81) | 85.2% (n=81) | 13.6% (n=81) |
| rush att | 72.2% (n=18) | 55.6% (n=18) | 55.6% (n=18) | 16.7% (n=18) |
| rush yds | 93.8% (n=16) | 37.5% (n=16) | 93.8% (n=16) | 0.0% (n=16) |
| rush+rec yds | 97.8% (n=46) | 45.7% (n=46) | 80.4% (n=46) | 17.4% (n=46) |
| team FGs | 100.0% (n=12) | 75.0% (n=12) | 91.7% (n=12) | 8.3% (n=12) |
| team points | 83.3% (n=12) | 58.3% (n=12) | 66.7% (n=12) | 16.7% (n=12) |
| team sacks | 91.7% (n=12) | 66.7% (n=12) | 66.7% (n=12) | 25.0% (n=12) |
| team total yards | 83.3% (n=12) | 33.3% (n=12) | 58.3% (n=12) | 25.0% (n=12) |

## Wide misses (28): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 19, game_script 9, turnovers 4, randomness 3, efficiency 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_CAR_PIT | Tommy Tremble | receptions | 1 / 3 / 6 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_16_CAR_PIT | Trevor Etienne | rush att | 1 / 4 / 7 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_16_LAC_MIA | Malik Willis | rush att | 1 / 5 / 9 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | NE (team) | team points | 9 / 20 / 32 | 0 | game_script | script: lost by more than projected (-34 vs -0.6) |
| 2026_16_NE_NYJ | Geno Smith | pass att | 19 / 30 / 41 | 3 | game_script|volume | script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_NE_NYJ | Geno Smith | pass yds | 185 / 239 / 400 | 35 | game_script|volume | script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_CLE_BAL | Justice Hill | rec yds | 5 / 22 / 40 | 1 | volume | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | Geno Smith | completions | 11 / 20 / 28 | 3 | game_script|volume | script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_NE_NYJ | Tommy DeVito | pass yds | 145 / 205 / 385 | 49 | game_script|volume | injury: Questionable (Chest); script: blowout (-34 vs -0.6 projected) |
| 2026_16_TB_ATL | ATL (team) | team sacks | 2 / 5 / 8 | 1 | game_script | script: blowout (-17 vs +1.6 projected) |
| 2026_16_TB_ATL | Brian Robinson | rush att | 15 / 21 / 27 | 8 | game_script|volume | script: trailed (-17 vs +1.6 projected), run game abandoned |
| 2026_16_CAR_PIT | PIT (team) | team points | 10 / 22 / 36 | 6 | turnovers | turnovers: team gave it away 5x |
| 2026_16_NE_NYJ | NE (team) | team total yards | 160 / 250 / 340 | 97 | game_script | script: lost by more than projected (-34 vs -0.6) |
| 2026_16_NE_NYJ | Tommy DeVito | pass att | 21 / 29 / 37 | 13 | game_script|volume | injury: Questionable (Chest); script: blowout (-34 vs -0.6 projected) |
| 2026_16_ARI_NO | Trey McBride | rec yds | 35 / 63 / 90 | 22 | volume|turnovers | turnovers: team gave it away 4x |
| 2026_16_TB_ATL | Sean Tucker | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_16_ARI_NO | Audric Estime | receptions | 0 / 0 / 1 | 3 | volume |  |
| 2026_16_NE_NYJ | Breece Hall | rush att | 5 / 10 / 14 | 21 | volume |  |
| 2026_16_NE_NYJ | Kenyon Sadiq | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_16_NE_NYJ | Omar Cooper Jr. | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_16_CLE_BAL | Ja'Kobi Lane | receptions | 0 / 2 / 3 | 5 | volume |  |
| 2026_16_LAC_MIA | Caleb Douglas | receptions | 1 / 3 / 5 | 8 | volume |  |
| 2026_16_CLE_BAL | BAL (team) | team sacks | 0 / 2 / 4 | 7 | randomness |  |
| 2026_16_CLE_BAL | Justice Hill | rush att | 2 / 6 / 9 | 16 | volume |  |
| 2026_16_LAC_MIA | Caleb Douglas | rec yds | 15 / 43 / 70 | 180 | efficiency |  |
| 2026_16_LAC_MIA | Caleb Douglas | rush+rec yds | 15 / 35 / 70 | 180 | randomness |  |
| 2026_16_NE_NYJ | Isaiah Williams | rec yds | 0 / 0 / 5 | 22 | randomness |  |
| 2026_16_NE_NYJ | Omar Cooper Jr. | rec yds | 0 / 15 / 35 | 62 | efficiency |  |

## Games the winner or margin missed (3)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_ARI_NO | NO by 8.3, total 43 | NO (+25 home), total 57 | 16.7 | 14.0 | turnovers: ARI gave it away 4x; script: margin off by 16.7 |
| 2026_16_NE_NYJ | NYJ by 0.6, total 45 | NYJ (+34 home), total 34 | 33.4 | 11.0 | script: margin off by 33.4 |
| 2026_16_TB_ATL | ATL by 1.6, total 41 | TB (-17 home), total 35 | 18.6 | 6.0 | script: margin off by 18.6 |
