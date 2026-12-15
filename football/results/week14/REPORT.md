# Week 14 results (football-grade)

Generated 2026-12-15 04:29 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 1 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 1/1; margin MAE 13.7 (baseline 10.62); total MAE 8.0 (baseline 10.82)
- Floor hit 94.2% (n=52); prediction hit 53.8% (n=52); within floor-ceiling 88.5% (n=52); above ceiling 5.8% (n=52); anytime TD hit -

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 11 | 100.0% | 0.803 to 1.0 | OK so far (n=11 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_14_PIT_JAX | 49422433836 / post_inactives / old / 2026-12-14 18:46 | JAX/JAX OK | 13.7 | 8.0 | 94.2% (n=52) | 53.8% (n=52) | 100.0% (n=11) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=1) | 100.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) |
| completions | 100.0% (n=1) | 0.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) |
| pass TD | 100.0% (n=1) | 100.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) |
| pass att | 100.0% (n=1) | 0.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) |
| pass yds | 100.0% (n=1) | 0.0% (n=1) | 100.0% (n=1) | 0.0% (n=1) |
| rec yds | 100.0% (n=11) | 45.5% (n=11) | 90.9% (n=11) | 9.1% (n=11) |
| receptions | 100.0% (n=13) | 69.2% (n=13) | 100.0% (n=13) | 0.0% (n=13) |
| rush att | 66.7% (n=3) | 66.7% (n=3) | 66.7% (n=3) | 0.0% (n=3) |
| rush yds | 66.7% (n=3) | 33.3% (n=3) | 66.7% (n=3) | 0.0% (n=3) |
| rush+rec yds | 100.0% (n=9) | 44.4% (n=9) | 88.9% (n=9) | 11.1% (n=9) |
| team FGs | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team sacks | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| team total yards | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |

## Wide misses (3): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 2, randomness 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_PIT_JAX | Ameer Abdullah | rush att | 5 / 8 / 12 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_PIT_JAX | Ameer Abdullah | rush yds | 10 / 30 / 55 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_PIT_JAX | JAX (team) | team sacks | 0 / 0 / 2 | 3 | randomness |  |

## Games the winner or margin missed (0)

