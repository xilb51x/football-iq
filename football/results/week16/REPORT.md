# Week 16 results (football-grade)

Generated 2026-12-26 09:49 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 4 of 16 listed; pending: 12; coverage gaps: 0.

## Headline

- Winner right 3/4; margin MAE 2.0 (baseline 10.62); total MAE 9.25 (baseline 10.82)
- Floor hit 91.6% (n=215); prediction hit 47.4% (n=215); within floor-ceiling 80.5% (n=215); above ceiling 11.2% (n=215); anytime TD hit 50.0% (n=2)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 42 | 90.5% | 0.804 to 0.957 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_BUF_DEN | 51655871337 / full / old / 2026-12-24 15:05 | BUF/BUF OK | 0.0 | 8.0 | 98.3% (n=58) | 62.1% (n=58) | 100.0% (n=13) |
| 2026_16_GB_CHI | 51655871337 / full / old / 2026-12-24 15:05 | CHI/CHI OK | 0.2 | 11.0 | 92.9% (n=56) | 37.5% (n=56) | 90.9% (n=11) |
| 2026_16_HOU_PHI | 51688608644 / post_inactives / old / 2026-12-24 18:47 | PHI/HOU MISS | 4.4 | 6.0 | 80.8% (n=52) | 36.5% (n=52) | 66.7% (n=9) |
| 2026_16_LA_SEA | 51655871337 / full / old / 2026-12-24 15:05 | SEA/SEA OK | 3.4 | 12.0 | 93.9% (n=49) | 53.1% (n=49) | 100.0% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=8) | 25.0% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| anytime TD | - | TD hit 50.0% (n=2) | - | - |
| completions | 87.5% (n=8) | 37.5% (n=8) | 75.0% (n=8) | 12.5% (n=8) |
| pass TD | 100.0% (n=8) | 50.0% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| pass att | 100.0% (n=8) | 50.0% (n=8) | 87.5% (n=8) | 12.5% (n=8) |
| pass yds | 50.0% (n=8) | 25.0% (n=8) | 50.0% (n=8) | 0.0% (n=8) |
| rec yds | 90.5% (n=42) | 45.2% (n=42) | 76.2% (n=42) | 14.3% (n=42) |
| receptions | 100.0% (n=49) | 61.2% (n=49) | 87.8% (n=49) | 12.2% (n=49) |
| rush att | 91.7% (n=12) | 66.7% (n=12) | 66.7% (n=12) | 25.0% (n=12) |
| rush yds | 91.7% (n=12) | 41.7% (n=12) | 66.7% (n=12) | 25.0% (n=12) |
| rush+rec yds | 89.3% (n=28) | 46.4% (n=28) | 78.6% (n=28) | 10.7% (n=28) |
| team FGs | 100.0% (n=8) | 62.5% (n=8) | 87.5% (n=8) | 12.5% (n=8) |
| team points | 100.0% (n=8) | 12.5% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| team sacks | 62.5% (n=8) | 37.5% (n=8) | 62.5% (n=8) | 0.0% (n=8) |
| team total yards | 87.5% (n=8) | 37.5% (n=8) | 87.5% (n=8) | 0.0% (n=8) |

## Wide misses (15): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): efficiency 7, volume 4, randomness 4

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_BUF_DEN | BUF (team) | team sacks | 1 / 2 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_LA_SEA | SEA (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rec yds | 10 / 39 / 70 | 5 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rush+rec yds | 10 / 30 / 70 | 5 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Nico Collins | rec yds | 15 / 62 / 105 | 8 | volume | no football cause flagged (variance / projection level) |
| 2026_16_GB_CHI | Caleb Williams | pass yds | 205 / 256 / 405 | 120 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | C.J. Stroud | pass yds | 185 / 256 / 475 | 114 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_LA_SEA | Emanuel Wilson | rush yds | 25 / 48 / 75 | 113 | efficiency |  |
| 2026_16_HOU_PHI | Emari Demercado | rush att | 3 / 6 / 9 | 14 | volume |  |
| 2026_16_BUF_DEN | James Cook | receptions | 0 / 1 / 2 | 4 | volume |  |
| 2026_16_HOU_PHI | Emari Demercado | rush yds | 10 / 20 / 30 | 54 | efficiency |  |
| 2026_16_LA_SEA | Kyren Williams | receptions | 0 / 2 / 4 | 6 | volume |  |
| 2026_16_BUF_DEN | James Cook | rec yds | 0 / 10 / 25 | 40 | efficiency |  |
| 2026_16_GB_CHI | Savion Williams | rec yds | 0 / 25 / 50 | 105 | efficiency |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI by 0.4, total 36 | HOU (-4 home), total 30 | 4.4 | 6.0 | winner wrong in a close projected game |

## Pending (not graded; checked again on the next run)

- 2026_16_CIN_IND: not played yet (kickoff Sat 12-26 16:30 ET)
- 2026_16_WAS_MIN: not played yet (kickoff Sat 12-26 20:00 ET)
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
