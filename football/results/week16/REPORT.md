# Week 16 results (football-grade)

Generated 2026-12-27 10:01 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 6 of 16 listed; pending: 10; coverage gaps: 0.

## Headline

- Winner right 5/6; margin MAE 4.75 (baseline 10.62); total MAE 11.5 (baseline 10.82)
- Floor hit 92.7% (n=330); prediction hit 52.4% (n=330); within floor-ceiling 80.0% (n=330); above ceiling 12.7% (n=330); anytime TD hit 50.0% (n=2)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 64 | 90.6% | 0.829 to 0.951 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_BUF_DEN | 51655871337 / full / old / 2026-12-24 15:05 | BUF/BUF OK | 0.0 | 8.0 | 98.3% (n=58) | 62.1% (n=58) | 100.0% (n=13) |
| 2026_16_CIN_IND | 51973368250 / full / old / 2026-12-26 11:23 | CIN/CIN OK | 13.5 | 19.0 | 94.2% (n=52) | 69.2% (n=52) | 90.0% (n=10) |
| 2026_16_GB_CHI | 51655871337 / full / old / 2026-12-24 15:05 | CHI/CHI OK | 0.2 | 11.0 | 92.9% (n=56) | 37.5% (n=56) | 90.9% (n=11) |
| 2026_16_HOU_PHI | 51688608644 / post_inactives / old / 2026-12-24 18:47 | PHI/HOU MISS | 4.4 | 6.0 | 80.8% (n=52) | 36.5% (n=52) | 66.7% (n=9) |
| 2026_16_LA_SEA | 51655871337 / full / old / 2026-12-24 15:05 | SEA/SEA OK | 3.4 | 12.0 | 93.9% (n=49) | 53.1% (n=49) | 100.0% (n=9) |
| 2026_16_WAS_MIN | 51973368250 / full / old / 2026-12-26 11:23 | WAS/WAS OK | 7.0 | 13.0 | 95.2% (n=63) | 55.6% (n=63) | 91.7% (n=12) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=12) | 41.7% (n=12) | 91.7% (n=12) | 8.3% (n=12) |
| anytime TD | - | TD hit 50.0% (n=2) | - | - |
| completions | 91.7% (n=12) | 41.7% (n=12) | 83.3% (n=12) | 8.3% (n=12) |
| pass TD | 100.0% (n=12) | 58.3% (n=12) | 100.0% (n=12) | 0.0% (n=12) |
| pass att | 100.0% (n=12) | 50.0% (n=12) | 83.3% (n=12) | 16.7% (n=12) |
| pass yds | 58.3% (n=12) | 33.3% (n=12) | 58.3% (n=12) | 0.0% (n=12) |
| rec yds | 90.6% (n=64) | 50.0% (n=64) | 75.0% (n=64) | 15.6% (n=64) |
| receptions | 100.0% (n=73) | 64.4% (n=73) | 91.8% (n=73) | 8.2% (n=73) |
| rush att | 95.0% (n=20) | 65.0% (n=20) | 70.0% (n=20) | 25.0% (n=20) |
| rush yds | 90.0% (n=20) | 50.0% (n=20) | 55.0% (n=20) | 35.0% (n=20) |
| rush+rec yds | 88.9% (n=45) | 53.3% (n=45) | 73.3% (n=45) | 15.6% (n=45) |
| team FGs | 100.0% (n=12) | 50.0% (n=12) | 91.7% (n=12) | 8.3% (n=12) |
| team points | 100.0% (n=12) | 25.0% (n=12) | 91.7% (n=12) | 8.3% (n=12) |
| team sacks | 75.0% (n=12) | 41.7% (n=12) | 66.7% (n=12) | 8.3% (n=12) |
| team total yards | 91.7% (n=12) | 50.0% (n=12) | 91.7% (n=12) | 0.0% (n=12) |

## Wide misses (25): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): efficiency 9, randomness 9, volume 7, game_script 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_LA_SEA | SEA (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_BUF_DEN | BUF (team) | team sacks | 1 / 2 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_WAS_MIN | Stefon Diggs | rec yds | 25 / 45 / 65 | 7 | volume | injury: practice Limited Participation in Practice (?) |
| 2026_16_CIN_IND | Tee Higgins | rec yds | 10 / 64 / 120 | 3 | game_script|volume | script: led (+18 vs +4.5 projected), clock-killing |
| 2026_16_CIN_IND | Tee Higgins | rush+rec yds | 10 / 60 / 120 | 3 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_WAS_MIN | Stefon Diggs | rush+rec yds | 20 / 35 / 65 | 7 | randomness | injury: practice Limited Participation in Practice (?) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rush+rec yds | 10 / 30 / 70 | 5 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rec yds | 10 / 39 / 70 | 5 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Nico Collins | rec yds | 15 / 62 / 105 | 8 | volume | no football cause flagged (variance / projection level) |
| 2026_16_GB_CHI | Caleb Williams | pass yds | 205 / 256 / 405 | 120 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | C.J. Stroud | pass yds | 185 / 256 / 475 | 114 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_LA_SEA | Emanuel Wilson | rush yds | 25 / 48 / 75 | 113 | efficiency |  |
| 2026_16_HOU_PHI | Emari Demercado | rush att | 3 / 6 / 9 | 14 | volume |  |
| 2026_16_CIN_IND | Anthony Richardson Sr. | INT | 0 / 1 / 2 | 4 | randomness |  |
| 2026_16_WAS_MIN | MIN (team) | team sacks | 0 / 1 / 2 | 4 | randomness |  |
| 2026_16_BUF_DEN | James Cook | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_16_HOU_PHI | Emari Demercado | rush yds | 10 / 20 / 30 | 54 | efficiency |  |
| 2026_16_LA_SEA | Kyren Williams | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_16_CIN_IND | Samaje Perine | rush att | 0 / 5 / 10 | 20 | volume |  |
| 2026_16_WAS_MIN | Jacory Croskey-Merritt | rush yds | 5 / 46 / 85 | 128 | efficiency |  |
| 2026_16_BUF_DEN | James Cook | rec yds | 0 / 10 / 25 | 40 | efficiency |  |
| 2026_16_GB_CHI | Savion Williams | rec yds | 0 / 25 / 50 | 105 | efficiency |  |
| 2026_16_CIN_IND | Samaje Perine | rush yds | 0 / 20 / 45 | 137 | efficiency |  |
| 2026_16_CIN_IND | Samaje Perine | rush+rec yds | 0 / 30 / 80 | 166 | randomness |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI by 0.4, total 36 | HOU (-4 home), total 30 | 4.4 | 6.0 | winner wrong in a close projected game |

## Pending (not graded; checked again on the next run)

- 2026_16_ARI_NO: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_CAR_PIT: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_CLE_BAL: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_LAC_MIA: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_NE_NYJ: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_TB_ATL: not played yet (kickoff Sun 12-27 13:00 ET)
- 2026_16_TEN_LV: not played yet (kickoff Sun 12-27 16:05 ET)
- 2026_16_SF_KC: not played yet (kickoff Sun 12-27 16:25 ET)
- 2026_16_JAX_DAL: not played yet (kickoff Sun 12-27 20:20 ET)
- 2026_16_NYG_DET: not played yet (kickoff Mon 12-28 20:15 ET)
