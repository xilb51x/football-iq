# Week 13 results (football-grade)

Generated 2026-12-08 20:03 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 14 of 14 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 7/14; margin MAE 11.48 (baseline 10.62); total MAE 12.0 (baseline 10.82)
- Floor hit 89.9% (n=663); prediction hit 55.8% (n=663); within floor-ceiling 76.2% (n=663); above ceiling 13.7% (n=663); anytime TD hit 41.2% (n=17)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 130 | 92.3% | 0.875 to 0.953 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_13_BUF_NE | 47562643074 / full / old / 2026-12-05 15:04 | BUF/NE MISS | 5.5 | 2.0 | 97.9% (n=47) | 76.6% (n=47) | 100.0% (n=9) |
| 2026_13_CAR_MIN | 47562643074 / full / old / 2026-12-05 15:04 | CAR/MIN MISS | 16.5 | 2.0 | 96.7% (n=60) | 65.0% (n=60) | 91.7% (n=12) |
| 2026_13_CIN_CLE | 47562643074 / full / old / 2026-12-05 15:04 | CIN/CLE MISS | 23.4 | 8.0 | 95.0% (n=40) | 60.0% (n=40) | 100.0% (n=10) |
| 2026_13_DAL_SEA | 47562643074 / full / old / 2026-12-05 15:04 | DAL/SEA MISS | 35.2 | 6.0 | 75.6% (n=41) | 51.2% (n=41) | 83.3% (n=6) |
| 2026_13_DET_ATL | 47562643074 / full / old / 2026-12-05 15:04 | DET/DET OK | 1.9 | 13.0 | 86.4% (n=44) | 47.7% (n=44) | 90.0% (n=10) |
| 2026_13_GB_NO | 47562643074 / full / old / 2026-12-05 15:04 | GB/GB OK | 10.8 | 12.0 | 94.0% (n=50) | 64.0% (n=50) | 92.3% (n=13) |
| 2026_13_HOU_PIT | 47562643074 / full / old / 2026-12-05 15:04 | HOU/PIT MISS | 3.9 | 21.0 | 86.3% (n=51) | 52.9% (n=51) | 81.8% (n=11) |
| 2026_13_JAX_CHI | 47562643074 / full / old / 2026-12-05 15:04 | CHI/CHI OK | 16.5 | 11.0 | 93.8% (n=48) | 45.8% (n=48) | 100.0% (n=8) |
| 2026_13_KC_LA | 47236230420 / post_inactives / old / 2026-12-03 19:28 | LA/KC MISS | 7.1 | 22.0 | 82.4% (n=51) | 45.1% (n=51) | 88.9% (n=9) |
| 2026_13_LAC_TB | 47562643074 / full / old / 2026-12-05 15:04 | TB/TB OK | 3.6 | 11.0 | 94.2% (n=52) | 53.8% (n=52) | 91.7% (n=12) |
| 2026_13_MIA_DEN | 47562643074 / full / old / 2026-12-05 15:04 | DEN/DEN OK | 23.9 | 14.0 | 85.4% (n=48) | 50.0% (n=48) | 87.5% (n=8) |
| 2026_13_PHI_ARI | 47562643074 / full / old / 2026-12-05 15:04 | PHI/ARI MISS | 4.1 | 37.0 | 92.5% (n=40) | 60.0% (n=40) | 100.0% (n=8) |
| 2026_13_SF_NYG | 47562643074 / full / old / 2026-12-05 15:04 | SF/SF OK | 2.6 | 6.0 | 100.0% (n=43) | 65.1% (n=43) | 100.0% (n=8) |
| 2026_13_WAS_TEN | 47562643074 / full / old / 2026-12-05 15:04 | TEN/TEN OK | 5.7 | 3.0 | 77.1% (n=48) | 43.8% (n=48) | 83.3% (n=6) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=19) | 63.2% (n=19) | 89.5% (n=19) | 10.5% (n=19) |
| anytime TD | - | TD hit 41.2% (n=17) | - | - |
| completions | 89.5% (n=19) | 42.1% (n=19) | 89.5% (n=19) | 0.0% (n=19) |
| pass TD | 100.0% (n=19) | 57.9% (n=19) | 94.7% (n=19) | 5.3% (n=19) |
| pass att | 78.9% (n=19) | 31.6% (n=19) | 68.4% (n=19) | 10.5% (n=19) |
| pass yds | 78.9% (n=19) | 52.6% (n=19) | 68.4% (n=19) | 10.5% (n=19) |
| rec yds | 92.3% (n=130) | 59.2% (n=130) | 67.7% (n=130) | 24.6% (n=130) |
| receptions | 96.8% (n=156) | 61.5% (n=156) | 91.7% (n=156) | 5.1% (n=156) |
| rush att | 73.2% (n=41) | 51.2% (n=41) | 61.0% (n=41) | 12.2% (n=41) |
| rush yds | 72.5% (n=40) | 37.5% (n=40) | 50.0% (n=40) | 22.5% (n=40) |
| rush+rec yds | 88.8% (n=89) | 58.4% (n=89) | 65.2% (n=89) | 23.6% (n=89) |
| team FGs | 100.0% (n=28) | 78.6% (n=28) | 96.4% (n=28) | 3.6% (n=28) |
| team points | 85.7% (n=28) | 46.4% (n=28) | 75.0% (n=28) | 10.7% (n=28) |
| team sacks | 85.7% (n=28) | 39.3% (n=28) | 78.6% (n=28) | 7.1% (n=28) |
| team total yards | 92.9% (n=28) | 57.1% (n=28) | 82.1% (n=28) | 10.7% (n=28) |

## Wide misses (64): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 30, stale_role 16, randomness 15, efficiency 12, game_script 8, turnovers 6

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_13_HOU_PIT | Rico Dowdle | rush+rec yds | 10 / 40 / 75 | -7 | stale_role | role: snaps 11% vs 43% prior avg; injury: left early / limited snaps |
| 2026_13_KC_LA | LA (team) | team sacks | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_13_DET_ATL | Khalil Herbert | receptions | 1 / 2 / 3 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_13_DET_ATL | Olamide Zaccheaus | rec yds | 10 / 15 / 20 | 0 | stale_role|volume | role: snaps 28% vs 49% prior avg |
| 2026_13_LAC_TB | KeAndre Lambert-Smith | rush+rec yds | 15 / 25 / 35 | 0 | stale_role | role: snaps 11% vs 37% prior avg |
| 2026_13_WAS_TEN | Jayden Daniels | pass yds | 140 / 235 / 330 | 0 | stale_role|volume | role: snaps 17% vs 100% prior avg; injury: left early / limited snaps |
| 2026_13_WAS_TEN | Rachaad White | rush yds | 5 / 20 / 35 | 0 | stale_role|volume | role: snaps 9% vs 44% prior avg; injury: left early / limited snaps |
| 2026_13_LAC_TB | KeAndre Lambert-Smith | rec yds | 15 / 25 / 35 | 0 | stale_role|volume | role: snaps 11% vs 37% prior avg |
| 2026_13_WAS_TEN | Jayden Daniels | completions | 15 / 22 / 29 | 0 | stale_role|volume | role: snaps 17% vs 100% prior avg; injury: left early / limited snaps |
| 2026_13_WAS_TEN | Rachaad White | rush att | 1 / 5 / 9 | 0 | stale_role|volume | role: snaps 9% vs 44% prior avg; injury: left early / limited snaps |
| 2026_13_CAR_MIN | Trevor Etienne | rush att | 2 / 5 / 8 | 0 | game_script|volume | script: trailed (-13 vs +3.5 projected), run game abandoned |
| 2026_13_LAC_TB | LAC (team) | team sacks | 2 / 5 / 8 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_13_CAR_MIN | Trevor Etienne | rec yds | 5 / 10 / 15 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_13_HOU_PIT | Rico Dowdle | rush yds | 10 / 30 / 50 | 0 | stale_role|volume | role: snaps 11% vs 43% prior avg; injury: left early / limited snaps |
| 2026_13_KC_LA | Emmett Johnson | rush att | 7 / 17 / 28 | 1 | volume | no football cause flagged (variance / projection level) |
| 2026_13_WAS_TEN | Jayden Daniels | pass att | 24 / 33 / 42 | 4 | stale_role|volume | role: snaps 17% vs 100% prior avg; injury: left early / limited snaps |
| 2026_13_MIA_DEN | Jaylen Wright | rush yds | 5 / 10 / 15 | 1 | game_script|efficiency | script: trailed (-31 vs -7.1 projected), run game abandoned |
| 2026_13_WAS_TEN | Jayden Daniels | rush att | 3 / 6 / 9 | 1 | stale_role|volume | role: snaps 17% vs 100% prior avg; injury: left early / limited snaps |
| 2026_13_GB_NO | Chris Olave | rec yds | 25 / 65 / 105 | 9 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_13_GB_NO | Chris Olave | rush+rec yds | 25 / 65 / 105 | 9 | turnovers | turnovers: team gave it away 3x |
| 2026_13_WAS_TEN | Austin Ekeler | rush yds | 10 / 20 / 30 | 5 | volume | no football cause flagged (variance / projection level) |
| 2026_13_PHI_ARI | ARI (team) | team sacks | 2 / 4 / 7 | 1 | turnovers | turnovers: team gave it away 3x |
| 2026_13_HOU_PIT | Nico Collins | rec yds | 30 / 70 / 115 | 15 | volume | no football cause flagged (variance / projection level) |
| 2026_13_HOU_PIT | Nico Collins | rush+rec yds | 30 / 75 / 120 | 15 | randomness | no football cause flagged (variance / projection level) |
| 2026_13_MIA_DEN | Jonah Coleman | receptions | 2 / 4 / 6 | 1 | game_script|volume | script: led (+31 vs +7.1 projected), clock-killing |
| 2026_13_HOU_PIT | Rico Dowdle | rush att | 4 / 8 / 12 | 2 | stale_role|volume | role: snaps 11% vs 43% prior avg; injury: left early / limited snaps |
| 2026_13_DAL_SEA | Jaxon Smith-Njigba | receptions | 4 / 7 / 10 | 2 | stale_role|game_script|volume | role: snaps 62% vs 81% prior avg; script: led (+26 vs -9.2 projected), clock-killing |
| 2026_13_GB_NO | Chris Olave | receptions | 2 / 5 / 7 | 1 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_13_DAL_SEA | DAL (team) | team sacks | 2 / 4 / 7 | 1 | game_script|turnovers | script: blowout (-26 vs +9.2 projected); turnovers: team gave it away 3x |
| 2026_13_DAL_SEA | Jaxon Smith-Njigba | rush+rec yds | 60 / 95 / 130 | 32 | stale_role|game_script | role: snaps 62% vs 81% prior avg; script: blowout (+26 vs -9.2 projected) |
| 2026_13_PHI_ARI | Trey McBride | receptions | 5 / 9 / 12 | 3 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_13_DET_ATL | Bijan Robinson | rush yds | 30 / 75 / 120 | 18 | efficiency | no football cause flagged (variance / projection level) |
| 2026_13_MIA_DEN | Jonah Coleman | rec yds | 5 / 25 / 45 | 3 | game_script|volume | script: led (+31 vs +7.1 projected), clock-killing |
| 2026_13_HOU_PIT | Germie Bernard | rush+rec yds | 5 / 25 / 50 | 3 | stale_role | role: snaps 72% vs 91% prior avg |
| 2026_13_DAL_SEA | Jaxon Smith-Njigba | rec yds | 50 / 85 / 120 | 32 | stale_role|game_script|volume | role: snaps 62% vs 81% prior avg; script: led (+26 vs -9.2 projected), clock-killing |
| 2026_13_PHI_ARI | Joe Milton III | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_13_CIN_CLE | Andrei Iosivas | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_13_SF_NYG | Jordan Watkins | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_13_MIA_DEN | Bo Nix | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_13_MIA_DEN | Marvin Mims Jr. | receptions | 0 / 1 / 2 | 3 | volume |  |

## Games the winner or margin missed (9)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_13_KC_LA | LA by 0.1, total 49 | KC (-7 home), total 27 | 7.1 | 22.0 | winner wrong in a close projected game |
| 2026_13_CIN_CLE | CIN by 6.4, total 45 | CLE (+17 home), total 37 | 23.4 | 8.0 | script: margin off by 23.4 |
| 2026_13_JAX_CHI | CHI by 1.5, total 47 | CHI (+18 home), total 36 | 16.5 | 11.0 | turnovers: JAX gave it away 4x; script: margin off by 16.5 |
| 2026_13_MIA_DEN | DEN by 7.1, total 37 | DEN (+31 home), total 51 | 23.9 | 14.0 | script: margin off by 23.9 |
| 2026_13_PHI_ARI | PHI by 3.1, total 40 | ARI (+1 home), total 77 | 4.1 | 37.0 | turnovers: ARI gave it away 3x |
| 2026_13_BUF_NE | BUF by 3.5, total 48 | NE (+2 home), total 50 | 5.5 | 2.0 | winner wrong in a close projected game |
| 2026_13_CAR_MIN | CAR by 3.5, total 45 | MIN (+13 home), total 47 | 16.5 | 2.0 | script: margin off by 16.5 |
| 2026_13_HOU_PIT | HOU by 0.9, total 44 | PIT (+3 home), total 23 | 3.9 | 21.0 | winner wrong in a close projected game |
| 2026_13_DAL_SEA | DAL by 9.2, total 52 | SEA (+26 home), total 46 | 35.2 | 6.0 | turnovers: DAL gave it away 3x; script: margin off by 35.2 |
