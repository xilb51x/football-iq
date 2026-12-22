# Week 15 results (football-grade)

Generated 2026-12-22 15:38 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 16 of 16 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 8/16; margin MAE 8.1 (baseline 10.62); total MAE 7.69 (baseline 10.82)
- Floor hit 95.3% (n=849); prediction hit 56.7% (n=849); within floor-ceiling 81.6% (n=849); above ceiling 13.7% (n=849); anytime TD hit 50.0% (n=12)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 175 | 95.4% | 0.921 to 0.974 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_ATL_WAS | 50433946824 / full / old / 2026-12-18 22:01 | WAS/ATL MISS | 5.4 | 1.0 | 90.4% (n=52) | 57.7% (n=52) | 90.0% (n=10) |
| 2026_15_BAL_PIT | 50433946824 / full / old / 2026-12-18 22:01 | BAL/TIE MISS | 0.4 | 16.0 | 93.8% (n=65) | 46.2% (n=65) | 93.8% (n=16) |
| 2026_15_CHI_BUF | 50433946824 / full / old / 2026-12-18 22:01 | BUF/BUF OK | 0.9 | 8.0 | 100.0% (n=53) | 75.5% (n=53) | 100.0% (n=10) |
| 2026_15_CIN_CAR | 50433946824 / full / old / 2026-12-18 22:01 | CAR/CAR OK | 23.2 | 14.0 | 98.4% (n=63) | 60.3% (n=63) | 100.0% (n=13) |
| 2026_15_CLE_NYG | 50433946824 / full / old / 2026-12-18 22:01 | CLE/NYG MISS | 8.5 | 11.0 | 93.8% (n=48) | 41.7% (n=48) | 100.0% (n=8) |
| 2026_15_DAL_LA | 50669910733 / post_inactives / old / 2026-12-20 14:32 | DAL/LA MISS | 17.3 | 2.0 | 95.8% (n=48) | 50.0% (n=48) | 100.0% (n=8) |
| 2026_15_DEN_LV | 50669910733 / post_inactives / old / 2026-12-20 14:32 | LV/DEN MISS | 1.9 | 11.0 | 96.6% (n=59) | 67.8% (n=59) | 100.0% (n=11) |
| 2026_15_DET_MIN | 50433946824 / full / old / 2026-12-18 22:01 | DET/DET OK | 0.5 | 3.0 | 96.2% (n=52) | 53.8% (n=52) | 90.9% (n=11) |
| 2026_15_IND_TEN | 50433946824 / full / old / 2026-12-18 22:01 | TEN/TEN OK | 1.4 | 10.0 | 97.2% (n=36) | 66.7% (n=36) | 100.0% (n=6) |
| 2026_15_JAX_HOU | 50433946824 / full / old / 2026-12-18 22:01 | JAX/JAX OK | 5.4 | 18.0 | 90.7% (n=54) | 48.1% (n=54) | 83.3% (n=12) |
| 2026_15_MIA_GB | 50433946824 / full / old / 2026-12-18 22:01 | GB/GB OK | 14.0 | 10.0 | 91.5% (n=47) | 46.8% (n=47) | 100.0% (n=10) |
| 2026_15_NE_KC | 50928289487 / post_inactives / old / 2026-12-21 18:47 | KC/NE MISS | 3.4 | 3.0 | 93.7% (n=63) | 49.2% (n=63) | 92.3% (n=13) |
| 2026_15_NO_TB | 50433946824 / full / old / 2026-12-18 22:01 | TB/NO MISS | 14.9 | 7.0 | 87.2% (n=47) | 53.2% (n=47) | 83.3% (n=12) |
| 2026_15_NYJ_ARI | 50669910733 / post_inactives / old / 2026-12-20 14:32 | ARI/NYJ MISS | 26.1 | 6.0 | 100.0% (n=47) | 72.3% (n=47) | 100.0% (n=12) |
| 2026_15_SEA_PHI | 50433946824 / full / old / 2026-12-18 22:01 | SEA/SEA OK | 4.5 | 1.0 | 100.0% (n=53) | 60.4% (n=53) | 100.0% (n=12) |
| 2026_15_SF_LAC | 50186086635 / post_inactives / old / 2026-12-17 18:47 | SF/SF OK | 1.8 | 2.0 | 98.4% (n=62) | 59.7% (n=62) | 100.0% (n=11) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=26) | 50.0% (n=26) | 92.3% (n=26) | 7.7% (n=26) |
| anytime TD | - | TD hit 50.0% (n=12) | - | - |
| completions | 92.3% (n=26) | 57.7% (n=26) | 73.1% (n=26) | 19.2% (n=26) |
| pass TD | 100.0% (n=26) | 65.4% (n=26) | 92.3% (n=26) | 7.7% (n=26) |
| pass att | 96.2% (n=26) | 53.8% (n=26) | 76.9% (n=26) | 19.2% (n=26) |
| pass yds | 88.5% (n=26) | 61.5% (n=26) | 80.8% (n=26) | 7.7% (n=26) |
| rec yds | 95.4% (n=175) | 50.9% (n=175) | 76.0% (n=175) | 19.4% (n=175) |
| receptions | 97.5% (n=203) | 63.1% (n=203) | 87.2% (n=203) | 10.3% (n=203) |
| rush att | 95.7% (n=47) | 55.3% (n=47) | 83.0% (n=47) | 12.8% (n=47) |
| rush yds | 88.6% (n=44) | 52.3% (n=44) | 65.9% (n=44) | 22.7% (n=44) |
| rush+rec yds | 92.6% (n=122) | 52.5% (n=122) | 77.9% (n=122) | 14.8% (n=122) |
| team FGs | 100.0% (n=32) | 59.4% (n=32) | 100.0% (n=32) | 0.0% (n=32) |
| team points | 100.0% (n=32) | 56.2% (n=32) | 90.6% (n=32) | 9.4% (n=32) |
| team sacks | 90.6% (n=32) | 62.5% (n=32) | 81.2% (n=32) | 9.4% (n=32) |
| team total yards | 93.8% (n=32) | 59.4% (n=32) | 78.1% (n=32) | 15.6% (n=32) |

## Wide misses (61): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 27, efficiency 16, randomness 14, stale_role 9, turnovers 6, game_script 4

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_ATL_WAS | Drake London | receptions | 2 / 5 / 8 | 0 | stale_role|volume | role: snaps 28% vs 89% prior avg; injury: left early / limited snaps |
| 2026_15_ATL_WAS | Rachaad White | rush att | 1 / 5 / 8 | 0 | stale_role|volume|turnovers | role: snaps 27% vs 44% prior avg; turnovers: team gave it away 3x |
| 2026_15_ATL_WAS | Drake London | rush+rec yds | 25 / 90 / 155 | 0 | stale_role | role: snaps 28% vs 89% prior avg; injury: left early / limited snaps |
| 2026_15_ATL_WAS | Drake London | rec yds | 15 / 67 / 120 | 0 | stale_role|volume | role: snaps 28% vs 89% prior avg; injury: left early / limited snaps |
| 2026_15_ATL_WAS | Rachaad White | rush yds | 5 / 12 / 20 | 0 | stale_role|volume|turnovers | role: snaps 27% vs 44% prior avg; turnovers: team gave it away 3x |
| 2026_15_NO_TB | Devaughn Vele | receptions | 1 / 3 / 6 | 0 | game_script|volume | script: led (+12 vs -2.9 projected), clock-killing |
| 2026_15_NO_TB | Chris Godwin Jr. | receptions | 1 / 3 / 5 | 0 | stale_role|volume|turnovers | role: snaps 16% vs 83% prior avg; injury: left early / limited snaps; turnovers: team gave it away 4x |
| 2026_15_NO_TB | Devaughn Vele | rush+rec yds | 15 / 30 / 65 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_NO_TB | Devaughn Vele | rec yds | 15 / 38 / 65 | 0 | game_script|volume | script: led (+12 vs -2.9 projected), clock-killing |
| 2026_15_NO_TB | Chris Godwin Jr. | rec yds | 10 / 20 / 35 | 0 | stale_role|volume|turnovers | role: snaps 16% vs 83% prior avg; injury: left early / limited snaps; turnovers: team gave it away 4x |
| 2026_15_JAX_HOU | Jakobi Meyers | rush+rec yds | 10 / 25 / 40 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_JAX_HOU | Jakobi Meyers | rec yds | 10 / 20 / 35 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_JAX_HOU | Jakobi Meyers | receptions | 1 / 4 / 8 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_NO_TB | Chris Godwin Jr. | rush+rec yds | 10 / 25 / 40 | 0 | stale_role|turnovers | role: snaps 16% vs 83% prior avg; injury: left early / limited snaps; turnovers: team gave it away 4x |
| 2026_15_DAL_LA | DAL (team) | team sacks | 1 / 3 / 5 | 0 | game_script | script: blowout (-7 vs +10.3 projected) |
| 2026_15_DEN_LV | LV (team) | team sacks | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_DEN_LV | Marvin Mims Jr. | receptions | 1 / 2 / 3 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_DET_MIN | Jordan Mason | rec yds | 5 / 10 / 15 | 2 | stale_role|efficiency | role: snaps 25% vs 43% prior avg |
| 2026_15_JAX_HOU | Woody Marks | rush yds | 15 / 49 / 80 | 7 | volume|turnovers | turnovers: team gave it away 3x |
| 2026_15_CIN_CAR | CIN (team) | team sacks | 2 / 4 / 7 | 1 | game_script | script: blowout (-25 vs -1.8 projected) |
| 2026_15_MIA_GB | Kaleb Johnson | rush att | 4 / 8 / 12 | 2 | volume | no football cause flagged (variance / projection level) |
| 2026_15_MIA_GB | Kaleb Johnson | rush yds | 5 / 30 / 50 | 3 | volume | no football cause flagged (variance / projection level) |
| 2026_15_MIA_GB | Kaleb Johnson | rush+rec yds | 5 / 35 / 65 | 3 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_ATL_WAS | Jayden Daniels | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_15_CLE_NYG | Shedeur Sanders | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_15_NO_TB | Audric Estime | receptions | 0 / 0 / 1 | 2 | volume |  |
| 2026_15_DEN_LV | Bo Nix | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_15_DET_MIN | Kirk Cousins | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_15_CIN_CAR | John Metchie III | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_15_NE_KC | Eli Raridon | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_15_CLE_NYG | Dylan Sampson | rush att | 2 / 4 / 6 | 9 | volume |  |
| 2026_15_DEN_LV | Fernando Mendoza | rush yds | 15 / 20 / 25 | 70 | efficiency |  |
| 2026_15_DEN_LV | Jonah Coleman | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_15_NYJ_ARI | Kenyon Sadiq | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_15_NYJ_ARI | Reggie Virgil | receptions | 0 / 1 / 2 | 5 | volume |  |
| 2026_15_SF_LAC | Charlie Kolar | receptions | 0 / 1 / 3 | 5 | volume |  |
| 2026_15_IND_TEN | Elic Ayomanor | receptions | 1 / 2 / 4 | 6 | volume |  |
| 2026_15_SEA_PHI | Cooper Kupp | receptions | 0 / 2 / 3 | 6 | volume |  |
| 2026_15_BAL_PIT | DK Metcalf | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_15_DAL_LA | Colby Parkinson | receptions | 1 / 3 / 5 | 8 | volume |  |

## Games the winner or margin missed (10)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_15_ATL_WAS | WAS by 4.4, total 42 | ATL (-1 home), total 43 | 5.4 | 1.0 | turnovers: WAS gave it away 3x |
| 2026_15_BAL_PIT | BAL by 0.4, total 42 | TIE (+0 home), total 26 | 0.4 | 16.0 | winner wrong in a close projected game |
| 2026_15_CIN_CAR | CAR by 1.8, total 51 | CAR (+25 home), total 65 | 23.2 | 14.0 | script: margin off by 23.2 |
| 2026_15_CLE_NYG | CLE by 0.5, total 45 | NYG (+8 home), total 34 | 8.5 | 11.0 | turnovers: CLE gave it away 3x |
| 2026_15_MIA_GB | GB by 7.0, total 45 | GB (+21 home), total 35 | 14.0 | 10.0 | script: margin off by 14.0 |
| 2026_15_NO_TB | TB by 2.9, total 45 | NO (-12 home), total 52 | 14.9 | 7.0 | turnovers: TB gave it away 4x; script: margin off by 14.9 |
| 2026_15_NYJ_ARI | ARI by 5.1, total 43 | NYJ (-21 home), total 49 | 26.1 | 6.0 | turnovers: NYJ gave it away 3x; turnovers: ARI gave it away 3x; script: margin off by 26.1 |
| 2026_15_DAL_LA | DAL by 10.3, total 51 | LA (+7 home), total 53 | 17.3 | 2.0 | script: margin off by 17.3 |
| 2026_15_DEN_LV | LV by 0.9, total 50 | DEN (-1 home), total 61 | 1.9 | 11.0 | winner wrong in a close projected game |
| 2026_15_NE_KC | KC by 0.4, total 46 | NE (-3 home), total 43 | 3.4 | 3.0 | winner wrong in a close projected game |
