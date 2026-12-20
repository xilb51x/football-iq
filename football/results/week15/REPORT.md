# Week 15 results (football-grade)

Generated 2026-12-20 18:48 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 8 of 8 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 4/8; margin MAE 9.15 (baseline 10.62); total MAE 10.88 (baseline 10.82)
- Floor hit 93.0% (n=412); prediction hit 52.2% (n=412); within floor-ceiling 79.6% (n=412); above ceiling 13.3% (n=412); anytime TD hit 50.0% (n=4)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 87 | 93.1% | 0.872 to 0.964 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_ATL_WAS | 50433946824 / full / old / 2026-12-18 22:01 | WAS/ATL MISS | 5.4 | 1.0 | 90.4% (n=52) | 57.7% (n=52) | 90.0% (n=10) |
| 2026_15_BAL_PIT | 50433946824 / full / old / 2026-12-18 22:01 | BAL/TIE MISS | 0.4 | 16.0 | 93.8% (n=65) | 46.2% (n=65) | 93.8% (n=16) |
| 2026_15_CIN_CAR | 50433946824 / full / old / 2026-12-18 22:01 | CAR/CAR OK | 23.2 | 14.0 | 98.4% (n=63) | 60.3% (n=63) | 100.0% (n=13) |
| 2026_15_CLE_NYG | 50433946824 / full / old / 2026-12-18 22:01 | CLE/NYG MISS | 8.5 | 11.0 | 93.8% (n=48) | 41.7% (n=48) | 100.0% (n=8) |
| 2026_15_IND_TEN | 50433946824 / full / old / 2026-12-18 22:01 | TEN/TEN OK | 1.4 | 10.0 | 97.2% (n=36) | 66.7% (n=36) | 100.0% (n=6) |
| 2026_15_JAX_HOU | 50433946824 / full / old / 2026-12-18 22:01 | JAX/JAX OK | 5.4 | 18.0 | 90.7% (n=54) | 48.1% (n=54) | 83.3% (n=12) |
| 2026_15_MIA_GB | 50433946824 / full / old / 2026-12-18 22:01 | GB/GB OK | 14.0 | 10.0 | 91.5% (n=47) | 46.8% (n=47) | 100.0% (n=10) |
| 2026_15_NO_TB | 50433946824 / full / old / 2026-12-18 22:01 | TB/NO MISS | 14.9 | 7.0 | 87.2% (n=47) | 53.2% (n=47) | 83.3% (n=12) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=11) | 63.6% (n=11) | 81.8% (n=11) | 18.2% (n=11) |
| anytime TD | - | TD hit 50.0% (n=4) | - | - |
| completions | 90.9% (n=11) | 45.5% (n=11) | 81.8% (n=11) | 9.1% (n=11) |
| pass TD | 100.0% (n=11) | 54.5% (n=11) | 100.0% (n=11) | 0.0% (n=11) |
| pass att | 90.9% (n=11) | 63.6% (n=11) | 72.7% (n=11) | 18.2% (n=11) |
| pass yds | 81.8% (n=11) | 36.4% (n=11) | 81.8% (n=11) | 0.0% (n=11) |
| rec yds | 93.1% (n=87) | 47.1% (n=87) | 74.7% (n=87) | 18.4% (n=87) |
| receptions | 95.9% (n=98) | 59.2% (n=98) | 87.8% (n=98) | 8.2% (n=98) |
| rush att | 91.7% (n=24) | 58.3% (n=24) | 70.8% (n=24) | 20.8% (n=24) |
| rush yds | 81.8% (n=22) | 50.0% (n=22) | 50.0% (n=22) | 31.8% (n=22) |
| rush+rec yds | 90.3% (n=62) | 48.4% (n=62) | 75.8% (n=62) | 14.5% (n=62) |
| team FGs | 100.0% (n=16) | 50.0% (n=16) | 100.0% (n=16) | 0.0% (n=16) |
| team points | 100.0% (n=16) | 37.5% (n=16) | 87.5% (n=16) | 12.5% (n=16) |
| team sacks | 93.8% (n=16) | 62.5% (n=16) | 81.2% (n=16) | 12.5% (n=16) |
| team total yards | 87.5% (n=16) | 50.0% (n=16) | 81.2% (n=16) | 6.2% (n=16) |

## Wide misses (40): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 19, randomness 10, efficiency 9, turnovers 6, game_script 3

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_ATL_WAS | Drake London | receptions | 2 / 5 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_ATL_WAS | Drake London | rec yds | 15 / 67 / 120 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_ATL_WAS | Drake London | rush+rec yds | 25 / 90 / 155 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_ATL_WAS | Rachaad White | rush yds | 5 / 12 / 20 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_15_ATL_WAS | Rachaad White | rush att | 1 / 5 / 8 | 0 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_15_NO_TB | Chris Godwin Jr. | receptions | 1 / 3 / 5 | 0 | volume|turnovers | turnovers: team gave it away 4x |
| 2026_15_NO_TB | Devaughn Vele | receptions | 1 / 3 / 6 | 0 | game_script|volume | script: led (+12 vs -2.9 projected), clock-killing |
| 2026_15_JAX_HOU | Jakobi Meyers | receptions | 1 / 4 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_NO_TB | Devaughn Vele | rec yds | 15 / 38 / 65 | 0 | game_script|volume | script: led (+12 vs -2.9 projected), clock-killing |
| 2026_15_NO_TB | Chris Godwin Jr. | rush+rec yds | 10 / 25 / 40 | 0 | turnovers | turnovers: team gave it away 4x |
| 2026_15_JAX_HOU | Jakobi Meyers | rush+rec yds | 10 / 25 / 40 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_NO_TB | Devaughn Vele | rush+rec yds | 15 / 30 / 65 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_NO_TB | Chris Godwin Jr. | rec yds | 10 / 20 / 35 | 0 | volume|turnovers | turnovers: team gave it away 4x |
| 2026_15_JAX_HOU | Jakobi Meyers | rec yds | 10 / 20 / 35 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_JAX_HOU | Woody Marks | rush yds | 15 / 49 / 80 | 7 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_15_MIA_GB | Kaleb Johnson | rush att | 4 / 8 / 12 | 2 | volume | no football cause flagged (variance / projection level) |
| 2026_15_CIN_CAR | CIN (team) | team sacks | 2 / 4 / 7 | 1 | game_script | script: blowout (-25 vs -1.8 projected) |
| 2026_15_MIA_GB | Kaleb Johnson | rush+rec yds | 5 / 35 / 65 | 3 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_MIA_GB | Kaleb Johnson | rush yds | 5 / 30 / 50 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_15_ATL_WAS | Jayden Daniels | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_15_CLE_NYG | Shedeur Sanders | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_15_NO_TB | Audric Estime | receptions | 0 / 0 / 1 | 2 | volume |  |
| 2026_15_CIN_CAR | John Metchie III | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_15_CLE_NYG | Dylan Sampson | rush att | 2 / 4 / 6 | 9 | volume |  |
| 2026_15_IND_TEN | Elic Ayomanor | receptions | 1 / 2 / 4 | 6 | volume |  |
| 2026_15_BAL_PIT | DK Metcalf | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_15_ATL_WAS | Zachariah Branch | rec yds | 10 / 18 / 30 | 81 | efficiency |  |
| 2026_15_CIN_CAR | Chase Brown | rush yds | 10 / 30 / 50 | 88 | efficiency |  |
| 2026_15_IND_TEN | Xavier Restrepo | receptions | 0 / 2 / 5 | 8 | volume |  |
| 2026_15_CIN_CAR | Tetairoa McMillan | rush+rec yds | 15 / 55 / 110 | 171 | randomness |  |
| 2026_15_MIA_GB | Savion Williams | rec yds | 5 / 21 / 40 | 62 | efficiency |  |
| 2026_15_IND_TEN | Elic Ayomanor | rec yds | 5 / 24 / 45 | 70 | efficiency |  |
| 2026_15_IND_TEN | Elic Ayomanor | rush+rec yds | 5 / 20 / 45 | 70 | randomness |  |
| 2026_15_ATL_WAS | Zachariah Branch | rush+rec yds | 5 / 15 / 30 | 81 | randomness |  |
| 2026_15_MIA_GB | Josh Jacobs | rush yds | 5 / 30 / 50 | 82 | efficiency |  |
| 2026_15_NO_TB | Audric Estime | rec yds | 0 / 0 / 5 | 16 | randomness |  |
| 2026_15_CIN_CAR | Tetairoa McMillan | rec yds | 10 / 62 / 110 | 171 | efficiency |  |
| 2026_15_CIN_CAR | Jonathon Brooks | rush yds | 0 / 15 / 30 | 45 | efficiency |  |
| 2026_15_BAL_PIT | Ja'Kobi Lane | rec yds | 0 / 16 / 40 | 63 | efficiency |  |
| 2026_15_CIN_CAR | John Metchie III | rec yds | 0 / 10 / 20 | 83 | efficiency |  |

## Games the winner or margin missed (6)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_15_ATL_WAS | WAS by 4.4, total 42 | ATL (-1 home), total 43 | 5.4 | 1.0 | turnovers: WAS gave it away 3x |
| 2026_15_BAL_PIT | BAL by 0.4, total 42 | TIE (+0 home), total 26 | 0.4 | 16.0 | winner wrong in a close projected game |
| 2026_15_CIN_CAR | CAR by 1.8, total 51 | CAR (+25 home), total 65 | 23.2 | 14.0 | script: margin off by 23.2 |
| 2026_15_CLE_NYG | CLE by 0.5, total 45 | NYG (+8 home), total 34 | 8.5 | 11.0 | turnovers: CLE gave it away 3x |
| 2026_15_MIA_GB | GB by 7.0, total 45 | GB (+21 home), total 35 | 14.0 | 10.0 | script: margin off by 14.0 |
| 2026_15_NO_TB | TB by 2.9, total 45 | NO (-12 home), total 52 | 14.9 | 7.0 | turnovers: TB gave it away 4x; script: margin off by 14.9 |
