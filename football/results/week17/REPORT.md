# Week 17 results (football-grade)

Generated 2027-01-01 11:24 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 16 listed; pending: 15; coverage gaps: 0.

## Headline

- Winner right 1/1; margin MAE 6.6 (baseline 10.62); total MAE 20.0 (baseline 10.82)
- Floor hit 97.7% (n=44); prediction hit 81.8% (n=44); within floor-ceiling 68.2% (n=44); above ceiling 29.5% (n=44); anytime TD hit 50.0% (n=2)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 8 | 100.0% | 0.747 to 1.0 | OK so far (n=8 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_17_BAL_CIN | 53057415167 / post_inactives / old / 2026-12-31 18:47 | CIN/CIN OK | 6.6 | 20.0 | 97.7% (n=44) | 81.8% (n=44) | 100.0% (n=8) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 50.0% (n=2) | - | - |
| completions | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass TD | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass yds | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| rec yds | 100.0% (n=8) | 62.5% (n=8) | 75.0% (n=8) | 25.0% (n=8) |
| receptions | 100.0% (n=11) | 81.8% (n=11) | 72.7% (n=11) | 27.3% (n=11) |
| rush att | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| rush yds | 100.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) | 100.0% (n=1) |
| rush+rec yds | 100.0% (n=4) | 75.0% (n=4) | 50.0% (n=4) | 50.0% (n=4) |
| team FGs | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| team sacks | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |

## Wide misses (1): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_17_BAL_CIN | Mike Gesicki | receptions | 0 / 1 / 2 | 3 | volume |  |

## Games the winner or margin missed (0)


## Pending (not graded; checked again on the next run)

- 2026_17_WAS_JAX: not played yet (kickoff Sat 01-02 16:30 ET)
- 2026_17_KC_LAC: not played yet (kickoff Sat 01-02 20:00 ET)
- 2026_17_BUF_MIA: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_IND_CLE: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_LA_TB: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_MIN_NYJ: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_NO_ATL: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_NYG_DAL: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_PIT_TEN: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_SEA_CAR: not played yet (kickoff Sun 01-03 13:00 ET)
- 2026_17_LV_ARI: not played yet (kickoff Sun 01-03 16:05 ET)
- 2026_17_DET_CHI: not played yet (kickoff Sun 01-03 16:25 ET)
- 2026_17_PHI_SF: not played yet (kickoff Sun 01-03 16:25 ET)
- 2026_17_DEN_NE: not played yet (kickoff Sun 01-03 20:20 ET)
- 2026_17_HOU_GB: not played yet (kickoff Mon 01-04 20:15 ET)
