# Week 13 results (football-grade)

Generated 2026-12-05 11:59 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 14 listed; pending: 13; coverage gaps: 0.

## Headline

- Winner right 0/1; margin MAE 7.1 (baseline 10.62); total MAE 22.0 (baseline 10.82)
- Floor hit 82.4% (n=51); prediction hit 45.1% (n=51); within floor-ceiling 70.6% (n=51); above ceiling 11.8% (n=51); anytime TD hit 0.0% (n=2)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 9 | 88.9% | 0.623 to 0.975 | OK so far (n=9 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_13_KC_LA | 47236230420 / post_inactives / old / 2026-12-03 19:28 | LA/KC MISS | 7.1 | 22.0 | 82.4% (n=51) | 45.1% (n=51) | 88.9% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 0.0% (n=2) | - | - |
| completions | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass TD | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass yds | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| rec yds | 88.9% (n=9) | 44.4% (n=9) | 66.7% (n=9) | 22.2% (n=9) |
| receptions | 100.0% (n=13) | 61.5% (n=13) | 92.3% (n=13) | 7.7% (n=13) |
| rush att | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) | 0.0% (n=2) |
| rush yds | 0.0% (n=1) | 0.0% (n=1) | 0.0% (n=1) | 0.0% (n=1) |
| rush+rec yds | 87.5% (n=8) | 50.0% (n=8) | 62.5% (n=8) | 25.0% (n=8) |
| team FGs | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 50.0% (n=2) | 0.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| team sacks | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| team total yards | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |

## Wide misses (3): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 2, randomness 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_13_KC_LA | LA (team) | team sacks | 1 / 2 / 4 | 0 | randomness | no football cause flagged (variance / projection level) |
| 2026_13_KC_LA | Emmett Johnson | rush att | 7 / 17 / 28 | 1 | volume | no football cause flagged (variance / projection level) |
| 2026_13_KC_LA | Josh Downs | receptions | 1 / 3 / 4 | 8 | volume |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_13_KC_LA | LA by 0.1, total 49 | KC (-7 home), total 27 | 7.1 | 22.0 | winner wrong in a close projected game |

## Pending (not graded; checked again on the next run)

- 2026_13_CIN_CLE: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_DET_ATL: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_GB_NO: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_JAX_CHI: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_LAC_TB: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_SF_NYG: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_WAS_TEN: not played yet (kickoff Sun 12-06 13:00 ET)
- 2026_13_MIA_DEN: not played yet (kickoff Sun 12-06 16:05 ET)
- 2026_13_PHI_ARI: not played yet (kickoff Sun 12-06 16:05 ET)
- 2026_13_BUF_NE: not played yet (kickoff Sun 12-06 16:25 ET)
- 2026_13_CAR_MIN: not played yet (kickoff Sun 12-06 16:25 ET)
- 2026_13_HOU_PIT: not played yet (kickoff Sun 12-06 20:20 ET)
- 2026_13_DAL_SEA: not played yet (kickoff Mon 12-07 20:15 ET)
