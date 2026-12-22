# Week 15 results (football-grade)

Generated 2026-12-22 13:40 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 1 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 0/1; margin MAE 3.4 (baseline 10.62); total MAE 3.0 (baseline 10.82)
- Floor hit 93.7% (n=63); prediction hit 49.2% (n=63); within floor-ceiling 85.7% (n=63); above ceiling 7.9% (n=63); anytime TD hit 100.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 13 | 92.3% | 0.718 to 0.983 | OK so far (n=13 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_15_NE_KC | 50928289487 / post_inactives / old / 2026-12-21 18:47 | KC/NE MISS | 3.4 | 3.0 | 93.7% (n=63) | 49.2% (n=63) | 92.3% (n=13) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 100.0% (n=1) | - | - |
| completions | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) | 50.0% (n=2) |
| pass TD | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass yds | 50.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| rec yds | 92.3% (n=13) | 30.8% (n=13) | 84.6% (n=13) | 7.7% (n=13) |
| receptions | 100.0% (n=15) | 53.3% (n=15) | 93.3% (n=15) | 6.7% (n=15) |
| rush att | 100.0% (n=3) | 66.7% (n=3) | 66.7% (n=3) | 33.3% (n=3) |
| rush yds | 100.0% (n=3) | 66.7% (n=3) | 100.0% (n=3) | 0.0% (n=3) |
| rush+rec yds | 90.9% (n=11) | 54.5% (n=11) | 90.9% (n=11) | 0.0% (n=11) |
| team FGs | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team sacks | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |

## Wide misses (2): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 1, efficiency 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_15_NE_KC | Eli Raridon | receptions | 0 / 1 / 2 | 3 | volume |  |
| 2026_15_NE_KC | Eli Raridon | rec yds | 0 / 18 / 45 | 75 | efficiency |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_15_NE_KC | KC by 0.4, total 46 | NE (-3 home), total 43 | 3.4 | 3.0 | winner wrong in a close projected game |
