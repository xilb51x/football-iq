# Week 16 results (football-grade)

Generated 2026-12-25 10:29 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 16 listed; pending: 15; coverage gaps: 0.

## Headline

- Winner right 0/1; margin MAE 4.4 (baseline 10.62); total MAE 6.0 (baseline 10.82)
- Floor hit 80.8% (n=52); prediction hit 36.5% (n=52); within floor-ceiling 65.4% (n=52); above ceiling 15.4% (n=52); anytime TD hit 100.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 9 | 66.7% | 0.398 to 0.858 | BELOW ~80% but small n=9 (< 30), watch |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_HOU_PHI | 51688608644 / post_inactives / old / 2026-12-24 18:47 | PHI/HOU MISS | 4.4 | 6.0 | 80.8% (n=52) | 36.5% (n=52) | 66.7% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 100.0% (n=1) | - | - |
| completions | 50.0% (n=2) | 0.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| pass TD | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass yds | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) |
| rec yds | 66.7% (n=9) | 22.2% (n=9) | 55.6% (n=9) | 11.1% (n=9) |
| receptions | 100.0% (n=10) | 50.0% (n=10) | 90.0% (n=10) | 10.0% (n=10) |
| rush att | 66.7% (n=3) | 66.7% (n=3) | 0.0% (n=3) | 66.7% (n=3) |
| rush yds | 100.0% (n=3) | 66.7% (n=3) | 33.3% (n=3) | 66.7% (n=3) |
| rush+rec yds | 77.8% (n=9) | 44.4% (n=9) | 55.6% (n=9) | 22.2% (n=9) |
| team FGs | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team sacks | 50.0% (n=2) | 0.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |

## Wide misses (7): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): efficiency 3, volume 2, randomness 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI (team) | team sacks | 1 / 3 / 5 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rec yds | 10 / 39 / 70 | 5 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Xavier Hutchinson | rush+rec yds | 10 / 30 / 70 | 5 | randomness | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Nico Collins | rec yds | 15 / 62 / 105 | 8 | volume | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | C.J. Stroud | pass yds | 185 / 256 / 475 | 114 | efficiency | no football cause flagged (variance / projection level) |
| 2026_16_HOU_PHI | Emari Demercado | rush att | 3 / 6 / 9 | 14 | volume |  |
| 2026_16_HOU_PHI | Emari Demercado | rush yds | 10 / 20 / 30 | 54 | efficiency |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_HOU_PHI | PHI by 0.4, total 36 | HOU (-4 home), total 30 | 4.4 | 6.0 | winner wrong in a close projected game |

## Pending (not graded; checked again on the next run)

- 2026_16_GB_CHI: not played yet (kickoff Fri 12-25 13:00 ET)
- 2026_16_BUF_DEN: not played yet (kickoff Fri 12-25 16:30 ET)
- 2026_16_LA_SEA: not played yet (kickoff Fri 12-25 20:15 ET)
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
