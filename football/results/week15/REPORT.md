# Week 15 results (football-grade)

Generated 2026-12-20 22:30 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 3 of 3 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 0/3; margin MAE 15.1 (baseline 10.62); total MAE 6.33 (baseline 10.82)
- Floor hit 97.4% (n=154); prediction hit 63.6% (n=154); within floor-ceiling 79.9% (n=154); above ceiling 17.5% (n=154); anytime TD hit 25.0% (n=4)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 31 | 100.0% | 0.92 to 1.0 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_DAL_LA | 50669910733 / post_inactives / old / 2026-12-20 14:32 | DAL/LA MISS | 17.3 | 2.0 | 95.8% (n=48) | 50.0% (n=48) | 100.0% (n=8) |
| 2026_15_DEN_LV | 50669910733 / post_inactives / old / 2026-12-20 14:32 | LV/DEN MISS | 1.9 | 11.0 | 96.6% (n=59) | 67.8% (n=59) | 100.0% (n=11) |
| 2026_15_NYJ_ARI | 50669910733 / post_inactives / old / 2026-12-20 14:32 | ARI/NYJ MISS | 26.1 | 6.0 | 100.0% (n=47) | 72.3% (n=47) | 100.0% (n=12) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=5) | 60.0% (n=5) | 100.0% (n=5) | 0.0% (n=5) |
| anytime TD | - | TD hit 25.0% (n=4) | - | - |
| completions | 100.0% (n=5) | 60.0% (n=5) | 80.0% (n=5) | 20.0% (n=5) |
| pass TD | 100.0% (n=5) | 80.0% (n=5) | 80.0% (n=5) | 20.0% (n=5) |
| pass att | 100.0% (n=5) | 20.0% (n=5) | 80.0% (n=5) | 20.0% (n=5) |
| pass yds | 100.0% (n=5) | 80.0% (n=5) | 100.0% (n=5) | 0.0% (n=5) |
| rec yds | 100.0% (n=31) | 64.5% (n=31) | 77.4% (n=31) | 22.6% (n=31) |
| receptions | 97.4% (n=38) | 68.4% (n=38) | 78.9% (n=38) | 18.4% (n=38) |
| rush att | 100.0% (n=8) | 50.0% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| rush yds | 100.0% (n=7) | 57.1% (n=7) | 71.4% (n=7) | 28.6% (n=7) |
| rush+rec yds | 95.2% (n=21) | 66.7% (n=21) | 76.2% (n=21) | 19.0% (n=21) |
| team FGs | 100.0% (n=6) | 50.0% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team points | 100.0% (n=6) | 66.7% (n=6) | 83.3% (n=6) | 16.7% (n=6) |
| team sacks | 66.7% (n=6) | 50.0% (n=6) | 66.7% (n=6) | 0.0% (n=6) |
| team total yards | 100.0% (n=6) | 83.3% (n=6) | 50.0% (n=6) | 50.0% (n=6) |

## Wide misses (10): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 5, efficiency 2, randomness 2, game_script 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_DEN_LV | Marvin Mims Jr. | receptions | 1 / 2 / 3 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_15_DAL_LA | DAL (team) | team sacks | 1 / 3 / 5 | 0 | game_script | script: blowout (-7 vs +10.3 projected) |
| 2026_15_DEN_LV | LV (team) | team sacks | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_15_DEN_LV | Bo Nix | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_15_DEN_LV | Fernando Mendoza | rush yds | 15 / 20 / 25 | 70 | efficiency |  |
| 2026_15_NYJ_ARI | Kenyon Sadiq | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_15_DEN_LV | Jonah Coleman | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_15_NYJ_ARI | Reggie Virgil | receptions | 0 / 1 / 2 | 5 | volume |  |
| 2026_15_DAL_LA | Colby Parkinson | receptions | 1 / 3 / 5 | 8 | volume |  |
| 2026_15_NYJ_ARI | Kenyon Sadiq | rec yds | 0 / 10 / 25 | 48 | efficiency |  |

## Games the winner or margin missed (3)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_15_NYJ_ARI | ARI by 5.1, total 43 | NYJ (-21 home), total 49 | 26.1 | 6.0 | turnovers: NYJ gave it away 3x; turnovers: ARI gave it away 3x; script: margin off by 26.1 |
| 2026_15_DAL_LA | DAL by 10.3, total 51 | LA (+7 home), total 53 | 17.3 | 2.0 | script: margin off by 17.3 |
| 2026_15_DEN_LV | LV by 0.9, total 50 | DEN (-1 home), total 61 | 1.9 | 11.0 | winner wrong in a close projected game |
