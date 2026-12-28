# Week 16 results (football-grade)

Generated 2026-12-27 23:11 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 2 of 2 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 1/2; margin MAE 9.95 (baseline 10.62); total MAE 20.0 (baseline 10.82)
- Floor hit 95.5% (n=111); prediction hit 49.5% (n=111); within floor-ceiling 87.4% (n=111); above ceiling 8.1% (n=111); anytime TD hit 33.3% (n=3)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 19 | 94.7% | 0.795 to 0.988 | OK so far (n=19 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_16_SF_KC | 52160049618 / post_inactives / old / 2026-12-27 14:32 | SF/KC MISS | 19.4 | 19.0 | 93.1% (n=58) | 48.3% (n=58) | 100.0% (n=10) |
| 2026_16_TEN_LV | 52160049618 / post_inactives / old / 2026-12-27 14:32 | LV/LV OK | 0.5 | 21.0 | 98.1% (n=53) | 50.9% (n=53) | 88.9% (n=9) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=4) | 100.0% (n=4) | 75.0% (n=4) | 25.0% (n=4) |
| anytime TD | - | TD hit 33.3% (n=3) | - | - |
| completions | 100.0% (n=4) | 75.0% (n=4) | 75.0% (n=4) | 25.0% (n=4) |
| pass TD | 100.0% (n=4) | 25.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| pass att | 100.0% (n=4) | 75.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| pass yds | 100.0% (n=4) | 25.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| rec yds | 94.7% (n=19) | 42.1% (n=19) | 89.5% (n=19) | 5.3% (n=19) |
| receptions | 100.0% (n=22) | 59.1% (n=22) | 86.4% (n=22) | 13.6% (n=22) |
| rush att | 100.0% (n=8) | 37.5% (n=8) | 100.0% (n=8) | 0.0% (n=8) |
| rush yds | 75.0% (n=8) | 25.0% (n=8) | 62.5% (n=8) | 12.5% (n=8) |
| rush+rec yds | 100.0% (n=18) | 44.4% (n=18) | 100.0% (n=18) | 0.0% (n=18) |
| team FGs | 100.0% (n=4) | 100.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| team points | 75.0% (n=4) | 0.0% (n=4) | 75.0% (n=4) | 0.0% (n=4) |
| team sacks | 100.0% (n=4) | 50.0% (n=4) | 75.0% (n=4) | 25.0% (n=4) |
| team total yards | 75.0% (n=4) | 75.0% (n=4) | 50.0% (n=4) | 25.0% (n=4) |

## Wide misses (3): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): randomness 2, game_script 1, turnovers 1

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_16_SF_KC | SF (team) | team points | 14 / 26 / 40 | 9 | game_script|turnovers | script: lost by more than projected (-11 vs +8.4); turnovers: team gave it away 3x |
| 2026_16_SF_KC | Brock Purdy | INT | 0 / 0 / 1 | 2 | randomness |  |
| 2026_16_SF_KC | KC (team) | team sacks | 0 / 0 / 1 | 3 | randomness |  |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_16_SF_KC | SF by 8.4, total 48 | KC (+11 home), total 29 | 19.4 | 19.0 | turnovers: SF gave it away 3x; script: margin off by 19.4 |
