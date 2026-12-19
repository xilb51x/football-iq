# Week 15 results (football-grade)

Generated 2026-12-19 08:59 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 16 listed; pending: 15; coverage gaps: 0.

## Headline

- Winner right 1/1; margin MAE 1.8 (baseline 10.62); total MAE 2.0 (baseline 10.82)
- Floor hit 98.4% (n=62); prediction hit 59.7% (n=62); within floor-ceiling 85.5% (n=62); above ceiling 12.9% (n=62); anytime TD hit 100.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 11 | 100.0% | 0.803 to 1.0 | OK so far (n=11 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_SF_LAC | 50186086635 / post_inactives / old / 2026-12-17 18:47 | SF/SF OK | 1.8 | 2.0 | 98.4% (n=62) | 59.7% (n=62) | 100.0% (n=11) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 100.0% (n=1) | - | - |
| completions | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass TD | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass yds | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| rec yds | 100.0% (n=11) | 45.5% (n=11) | 81.8% (n=11) | 18.2% (n=11) |
| receptions | 100.0% (n=15) | 66.7% (n=15) | 93.3% (n=15) | 6.7% (n=15) |
| rush att | 100.0% (n=5) | 40.0% (n=5) | 100.0% (n=5) | 0.0% (n=5) |
| rush yds | 80.0% (n=5) | 40.0% (n=5) | 80.0% (n=5) | 0.0% (n=5) |
| rush+rec yds | 100.0% (n=8) | 25.0% (n=8) | 75.0% (n=8) | 25.0% (n=8) |
| team FGs | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team sacks | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |

## Wide misses (2): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 1, efficiency 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_SF_LAC | Charlie Kolar | receptions | 0 / 1 / 3 | 5 | volume |  |
| 2026_15_SF_LAC | Charlie Kolar | rec yds | 0 / 13 / 25 | 52 | efficiency |  |

## Games the winner or margin missed (0)


## Pending (not graded; checked again on the next run)

- 2026_15_SEA_PHI: not played yet (kickoff Sat 12-19 17:00 ET)
- 2026_15_CHI_BUF: not played yet (kickoff Sat 12-19 20:20 ET)
- 2026_15_ATL_WAS: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_BAL_PIT: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_CIN_CAR: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_CLE_NYG: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_IND_TEN: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_JAX_HOU: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_MIA_GB: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_NO_TB: not played yet (kickoff Sun 12-20 13:00 ET)
- 2026_15_NYJ_ARI: not played yet (kickoff Sun 12-20 16:05 ET)
- 2026_15_DAL_LA: not played yet (kickoff Sun 12-20 16:25 ET)
- 2026_15_DEN_LV: not played yet (kickoff Sun 12-20 16:25 ET)
- 2026_15_DET_MIN: not played yet (kickoff Sun 12-20 20:20 ET)
- 2026_15_NE_KC: not played yet (kickoff Mon 12-21 20:15 ET)
