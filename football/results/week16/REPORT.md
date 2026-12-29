# Week 16 results (football-grade)

Generated 2026-12-29 16:39 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 16 of 16 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 12/16; margin MAE 8.51 (baseline 10.62); total MAE 12.56 (baseline 10.82)
- Floor hit 92.8% (n=875); prediction hit 51.1% (n=875); within floor-ceiling 80.9% (n=875); above ceiling 11.9% (n=875); anytime TD hit 50.0% (n=10)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 175 | 93.7% | 0.9 to 0.961 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_ARI_NO | 51973368250 / full / old / 2026-12-26 11:23 | NO/NO OK | 16.7 | 14.0 | 98.0% (n=49) | 51.0% (n=49) | 91.7% (n=12) |
| 2026_16_BUF_DEN | 51655871337 / full / old / 2026-12-24 15:05 | BUF/BUF OK | 0.0 | 8.0 | 98.3% (n=58) | 62.1% (n=58) | 100.0% (n=13) |
| 2026_16_CAR_PIT | 52137981914 / post_inactives / old / 2026-12-27 11:32 | CAR/CAR OK | 4.1 | 26.0 | 90.3% (n=62) | 33.9% (n=62) | 100.0% (n=14) |
| 2026_16_CIN_IND | 51973368250 / full / old / 2026-12-26 11:23 | CIN/CIN OK | 13.5 | 19.0 | 94.2% (n=52) | 69.2% (n=52) | 90.0% (n=10) |
| 2026_16_CLE_BAL | 52137981914 / post_inactives / old / 2026-12-27 11:32 | BAL/BAL OK | 2.3 | 2.0 | 93.8% (n=48) | 58.3% (n=48) | 88.9% (n=9) |
| 2026_16_GB_CHI | 51655871337 / full / old / 2026-12-24 15:05 | CHI/CHI OK | 0.2 | 11.0 | 92.9% (n=56) | 37.5% (n=56) | 90.9% (n=11) |
| 2026_16_HOU_PHI | 51688608644 / post_inactives / old / 2026-12-24 18:47 | PHI/HOU MISS | 4.4 | 6.0 | 80.8% (n=52) | 36.5% (n=52) | 66.7% (n=9) |
| 2026_16_JAX_DAL | 52190113278 / post_inactives / old / 2026-12-27 18:47 | DAL/JAX MISS | 10.5 | 2.0 | 86.9% (n=61) | 57.4% (n=61) | 92.9% (n=14) |
| 2026_16_LAC_MIA | 52137981914 / post_inactives / old / 2026-12-27 11:32 | LAC/LAC OK | 0.4 | 6.0 | 98.4% (n=61) | 57.4% (n=61) | 100.0% (n=13) |
| 2026_16_LA_SEA | 51655871337 / full / old / 2026-12-24 15:05 | SEA/SEA OK | 3.4 | 12.0 | 93.9% (n=49) | 53.1% (n=49) | 100.0% (n=9) |
| 2026_16_NE_NYJ | 52137981914 / post_inactives / old / 2026-12-27 11:32 | NYJ/NYJ OK | 33.4 | 11.0 | 85.0% (n=60) | 43.3% (n=60) | 100.0% (n=12) |
| 2026_16_NYG_DET | 52411010967 / post_inactives / old / 2026-12-28 18:47 | DET/DET OK | 1.7 | 25.0 | 93.9% (n=49) | 40.8% (n=49) | 100.0% (n=8) |
| 2026_16_SF_KC | 52160049618 / post_inactives / old / 2026-12-27 14:32 | SF/KC MISS | 19.4 | 19.0 | 93.1% (n=58) | 48.3% (n=58) | 100.0% (n=10) |
| 2026_16_TB_ATL | 52137981914 / post_inactives / old / 2026-12-27 11:32 | ATL/TB MISS | 18.6 | 6.0 | 93.2% (n=44) | 65.9% (n=44) | 90.0% (n=10) |
| 2026_16_TEN_LV | 52160049618 / post_inactives / old / 2026-12-27 14:32 | LV/LV OK | 0.5 | 21.0 | 98.1% (n=53) | 50.9% (n=53) | 88.9% (n=9) |
| 2026_16_WAS_MIN | 51973368250 / full / old / 2026-12-26 11:23 | WAS/WAS OK | 7.0 | 13.0 | 95.2% (n=63) | 55.6% (n=63) | 91.7% (n=12) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=28) | 53.6% (n=28) | 92.9% (n=28) | 7.1% (n=28) |
| anytime TD | - | TD hit 50.0% (n=10) | - | - |
| completions | 89.3% (n=28) | 53.6% (n=28) | 78.6% (n=28) | 10.7% (n=28) |
| pass TD | 100.0% (n=28) | 57.1% (n=28) | 100.0% (n=28) | 0.0% (n=28) |
| pass att | 92.9% (n=28) | 60.7% (n=28) | 78.6% (n=28) | 14.3% (n=28) |
| pass yds | 71.4% (n=28) | 39.3% (n=28) | 71.4% (n=28) | 0.0% (n=28) |
| rec yds | 93.7% (n=175) | 45.7% (n=175) | 79.4% (n=175) | 14.3% (n=175) |
| receptions | 99.0% (n=200) | 59.0% (n=200) | 88.0% (n=200) | 11.0% (n=200) |
| rush att | 85.2% (n=54) | 53.7% (n=54) | 68.5% (n=54) | 16.7% (n=54) |
| rush yds | 84.3% (n=51) | 39.2% (n=51) | 68.6% (n=51) | 15.7% (n=51) |
| rush+rec yds | 92.9% (n=127) | 47.2% (n=127) | 79.5% (n=127) | 13.4% (n=127) |
| team FGs | 100.0% (n=32) | 68.8% (n=32) | 93.8% (n=32) | 6.2% (n=32) |
| team points | 87.5% (n=32) | 34.4% (n=32) | 78.1% (n=32) | 9.4% (n=32) |
| team sacks | 87.5% (n=32) | 56.2% (n=32) | 71.9% (n=32) | 15.6% (n=32) |
| team total yards | 87.5% (n=32) | 46.9% (n=32) | 75.0% (n=32) | 12.5% (n=32) |

## Wide misses (67): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 33, randomness 17, efficiency 12, game_script 11, turnovers 5, stale_role 4

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_LA_SEA | SEA (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_BUF_DEN | BUF (team) | team sacks | 1 / 2 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | PHI (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_JAX_DAL | Ryan Flournoy | rush+rec yds | 10 / 35 / 60 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_JAX_DAL | Ameer Abdullah | rush att | 2 / 6 / 10 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_JAX_DAL | Ameer Abdullah | rush yds | 5 / 20 / 40 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_CAR_PIT | Tommy Tremble | receptions | 1 / 3 / 6 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_16_LAC_MIA | Malik Willis | rush att | 1 / 5 / 9 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_CAR_PIT | Trevor Etienne | rush att | 1 / 4 / 7 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_16_JAX_DAL | Ryan Flournoy | rec yds | 5 / 24 / 45 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | NE (team) | team points | 9 / 20 / 32 | 0 | game_script | script: lost by more than projected (-34 vs -0.6) |
| 2026_16_JAX_DAL | Ryan Flournoy | receptions | 1 / 3 / 5 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | Geno Smith | pass att | 19 / 30 / 41 | 3 | stale_role|game_script|volume | role: snaps 12% vs 87% prior avg; injury: left early / limited snaps; script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_NE_NYJ | Geno Smith | pass yds | 185 / 239 / 400 | 35 | stale_role|game_script|volume | role: snaps 12% vs 87% prior avg; injury: left early / limited snaps; script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_CLE_BAL | Justice Hill | rec yds | 5 / 22 / 40 | 1 | volume | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | Geno Smith | completions | 11 / 20 / 28 | 3 | stale_role|game_script|volume | role: snaps 12% vs 87% prior avg; injury: left early / limited snaps; script: led (+34 vs +0.6 projected), clock-killing |
| 2026_16_WAS_MIN | Stefon Diggs | rec yds | 25 / 45 / 65 | 7 | volume | injury: practice Limited Participation in Practice (?) |
| 2026_16_JAX_DAL | Chris Rodriguez Jr. | rush+rec yds | 10 / 35 / 65 | 3 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_CIN_IND | Tee Higgins | rush+rec yds | 10 / 60 / 120 | 3 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_CIN_IND | Tee Higgins | rec yds | 10 / 64 / 120 | 3 | game_script|volume | script: led (+18 vs +4.5 projected), clock-killing |
| 2026_16_NE_NYJ | Tommy DeVito | pass yds | 145 / 205 / 385 | 49 | game_script|volume | injury: Questionable (Chest); script: blowout (-34 vs -0.6 projected) |
| 2026_16_WAS_MIN | Stefon Diggs | rush+rec yds | 20 / 35 / 65 | 7 | randomness | injury: practice Limited Participation in Practice (?) |
| 2026_16_TB_ATL | ATL (team) | team sacks | 2 / 5 / 8 | 1 | game_script | script: blowout (-17 vs +1.6 projected) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rec yds | 10 / 39 / 70 | 5 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rush+rec yds | 10 / 30 / 70 | 5 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_TB_ATL | Brian Robinson | rush att | 15 / 21 / 27 | 8 | game_script|volume | script: trailed (-17 vs +1.6 projected), run game abandoned |
| 2026_16_HOU_PHI | Nico Collins | rec yds | 15 / 62 / 105 | 8 | volume | no football cause flagged (variance / projection level) |
| 2026_16_GB_CHI | Caleb Williams | pass yds | 205 / 256 / 405 | 120 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_JAX_DAL | Chris Rodriguez Jr. | rush yds | 5 / 26 / 45 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_16_CAR_PIT | PIT (team) | team points | 10 / 22 / 36 | 6 | turnovers | turnovers: team gave it away 5x |
| 2026_16_NE_NYJ | NE (team) | team total yards | 160 / 250 / 340 | 97 | game_script | script: lost by more than projected (-34 vs -0.6) |
| 2026_16_HOU_PHI | C.J. Stroud | pass yds | 185 / 256 / 475 | 114 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_NE_NYJ | Tommy DeVito | pass att | 21 / 29 / 37 | 13 | game_script|volume | injury: Questionable (Chest); script: blowout (-34 vs -0.6 projected) |
| 2026_16_NYG_DET | Cam Skattebo | rush att | 8 / 14 / 19 | 5 | stale_role|volume | role: snaps 35% vs 59% prior avg |
| 2026_16_ARI_NO | Trey McBride | rec yds | 35 / 63 / 90 | 22 | volume|turnovers | turnovers: team gave it away 4x |
| 2026_16_SF_KC | SF (team) | team points | 14 / 26 / 40 | 9 | game_script|turnovers | script: lost by more than projected (-11 vs +8.4); turnovers: team gave it away 3x |
| 2026_16_SF_KC | Brock Purdy | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_16_SF_KC | KC (team) | team sacks | 0 / 0 / 1 | 3 | randomness |  |
| 2026_16_TB_ATL | Sean Tucker | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_16_ARI_NO | Audric Estime | receptions | 0 / 0 / 1 | 3 | volume |  |

## Games the winner or margin missed (6)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI by 0.4, total 36 | HOU (-4 home), total 30 | 4.4 | 6.0 | winner wrong in a close projected game |
| 2026_16_ARI_NO | NO by 8.3, total 43 | NO (+25 home), total 57 | 16.7 | 14.0 | turnovers: ARI gave it away 4x; script: margin off by 16.7 |
| 2026_16_NE_NYJ | NYJ by 0.6, total 45 | NYJ (+34 home), total 34 | 33.4 | 11.0 | script: margin off by 33.4 |
| 2026_16_TB_ATL | ATL by 1.6, total 41 | TB (-17 home), total 35 | 18.6 | 6.0 | script: margin off by 18.6 |
| 2026_16_SF_KC | SF by 8.4, total 48 | KC (+11 home), total 29 | 19.4 | 19.0 | turnovers: SF gave it away 3x; script: margin off by 19.4 |
| 2026_16_JAX_DAL | DAL by 4.5, total 52 | JAX (-6 home), total 54 | 10.5 | 2.0 | winner wrong in a close projected game |
