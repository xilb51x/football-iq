# Week 15 results (football-grade)

Generated 2026-12-20 09:02 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 3 of 16 listed; pending: 13; coverage gaps: 0.

## Headline

- Winner right 3/3; margin MAE 2.4 (baseline 10.62); total MAE 3.67 (baseline 10.82)
- Floor hit 99.4% (n=168); prediction hit 64.9% (n=168); within floor-ceiling 86.3% (n=168); above ceiling 13.1% (n=168); anytime TD hit 50.0% (n=2)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 33 | 100.0% | 0.924 to 1.0 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_CHI_BUF | 50433946824 / full / old / 2026-12-18 22:01 | BUF/BUF OK | 0.9 | 8.0 | 100.0% (n=53) | 75.5% (n=53) | 100.0% (n=10) |
| 2026_15_SEA_PHI | 50433946824 / full / old / 2026-12-18 22:01 | SEA/SEA OK | 4.5 | 1.0 | 100.0% (n=53) | 60.4% (n=53) | 100.0% (n=12) |
| 2026_15_SF_LAC | 50186086635 / post_inactives / old / 2026-12-17 18:47 | SF/SF OK | 1.8 | 2.0 | 98.4% (n=62) | 59.7% (n=62) | 100.0% (n=11) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=6) | 33.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| anytime TD | - | TD hit 50.0% (n=2) | - | - |
| completions | 100.0% (n=6) | 83.3% (n=6) | 83.3% (n=6) | 16.7% (n=6) |
| pass TD | 100.0% (n=6) | 83.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| pass att | 100.0% (n=6) | 66.7% (n=6) | 83.3% (n=6) | 16.7% (n=6) |
| pass yds | 100.0% (n=6) | 100.0% (n=6) | 66.7% (n=6) | 33.3% (n=6) |
| rec yds | 100.0% (n=33) | 60.6% (n=33) | 72.7% (n=33) | 27.3% (n=33) |
| receptions | 100.0% (n=41) | 68.3% (n=41) | 92.7% (n=41) | 7.3% (n=41) |
| rush att | 100.0% (n=10) | 50.0% (n=10) | 100.0% (n=10) | 0.0% (n=10) |
| rush yds | 90.0% (n=10) | 50.0% (n=10) | 80.0% (n=10) | 10.0% (n=10) |
| rush+rec yds | 100.0% (n=20) | 50.0% (n=20) | 80.0% (n=20) | 20.0% (n=20) |
| team FGs | 100.0% (n=6) | 66.7% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team points | 100.0% (n=6) | 83.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team sacks | 100.0% (n=6) | 83.3% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| team total yards | 100.0% (n=6) | 83.3% (n=6) | 83.3% (n=6) | 16.7% (n=6) |

## Wide misses (6): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): efficiency 3, volume 2, randomness 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_SF_LAC | Charlie Kolar | receptions | 0 / 1 / 3 | 5 | volume |  |
| 2026_15_SEA_PHI | Cooper Kupp | receptions | 0 / 2 / 3 | 6 | volume |  |
| 2026_15_CHI_BUF | Khalil Shakir | rush+rec yds | 15 / 50 / 85 | 140 | randomness |  |
| 2026_15_CHI_BUF | Khalil Shakir | rec yds | 10 / 45 / 80 | 130 | efficiency |  |
| 2026_15_SEA_PHI | Cooper Kupp | rec yds | 0 / 17 / 30 | 46 | efficiency |  |
| 2026_15_SF_LAC | Charlie Kolar | rec yds | 0 / 13 / 25 | 52 | efficiency |  |

## Games the winner or margin missed (0)


## Pending (not graded; checked again on the next run)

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
