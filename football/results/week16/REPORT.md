# Week 16 results (football-grade)

Generated 2026-12-29 08:34 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 1 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 1/1; margin MAE 1.7 (baseline 10.62); total MAE 25.0 (baseline 10.82)
- Floor hit 93.9% (n=49); prediction hit 40.8% (n=49); within floor-ceiling 89.8% (n=49); above ceiling 4.1% (n=49); anytime TD hit 100.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 8 | 100.0% | 0.747 to 1.0 | OK so far (n=8 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_NYG_DET | 52411010967 / post_inactives / old / 2026-12-28 18:47 | DET/DET OK | 1.7 | 25.0 | 93.9% (n=49) | 40.8% (n=49) | 100.0% (n=8) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 100.0% (n=1) | - | - |
| completions | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass TD | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass yds | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| rec yds | 100.0% (n=8) | 37.5% (n=8) | 87.5% (n=8) | 12.5% (n=8) |
| receptions | 100.0% (n=9) | 44.4% (n=9) | 100.0% (n=9) | 0.0% (n=9) |
| rush att | 66.7% (n=3) | 33.3% (n=3) | 33.3% (n=3) | 33.3% (n=3) |
| rush yds | 66.7% (n=3) | 33.3% (n=3) | 66.7% (n=3) | 0.0% (n=3) |
| rush+rec yds | 100.0% (n=8) | 37.5% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| team FGs | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 50.0% (n=2) | 0.0% (n=2) | 50.0% (n=2) | 0.0% (n=2) |
| team sacks | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |

## Wide misses (1): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): stale_role 1, volume 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_NYG_DET | Cam Skattebo | rush att | 8 / 14 / 19 | 5 | stale_role|volume | role: snaps 35% vs 59% prior avg |

## Games the winner or margin missed (0)

