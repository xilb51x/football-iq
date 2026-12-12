# Week 14 results (football-grade)

Generated 2026-12-11 20:12 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 1 of 15 listed; pending: 14; coverage gaps: 0.

## Headline

- Winner right 0/1; margin MAE 3.3 (baseline 10.62); total MAE 27.0 (baseline 10.82)
- Floor hit 93.0% (n=57); prediction hit 57.9% (n=57); within floor-ceiling 84.2% (n=57); above ceiling 8.8% (n=57); anytime TD hit 0.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 10 | 90.0% | 0.652 to 0.977 | OK so far (n=10 < 30, watch) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_14_MIN_NE | 48675341551 / post_inactives / old / 2026-12-10 18:46 | NE/MIN MISS | 3.3 | 27.0 | 93.0% (n=57) | 57.9% (n=57) | 90.0% (n=10) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| anytime TD | - | TD hit 0.0% (n=1) | - | - |
| completions | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass TD | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| pass att | 100.0% (n=2) | 100.0% (n=2) | 50.0% (n=2) | 50.0% (n=2) |
| pass yds | 100.0% (n=2) | 100.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| rec yds | 90.0% (n=10) | 60.0% (n=10) | 60.0% (n=10) | 30.0% (n=10) |
| receptions | 100.0% (n=12) | 75.0% (n=12) | 100.0% (n=12) | 0.0% (n=12) |
| rush att | 100.0% (n=4) | 50.0% (n=4) | 100.0% (n=4) | 0.0% (n=4) |
| rush yds | 75.0% (n=4) | 0.0% (n=4) | 75.0% (n=4) | 0.0% (n=4) |
| rush+rec yds | 77.8% (n=9) | 55.6% (n=9) | 66.7% (n=9) | 11.1% (n=9) |
| team FGs | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team points | 100.0% (n=2) | 0.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team sacks | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |
| team total yards | 100.0% (n=2) | 50.0% (n=2) | 100.0% (n=2) | 0.0% (n=2) |

## Wide misses (3): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): stale_role 2, volume 2, turnovers 2

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_MIN_NE | Tai Felton | rec yds | 5 / 25 / 45 | 0 | stale_role|volume|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_MIN_NE | Tai Felton | rush+rec yds | 5 / 25 / 45 | 0 | stale_role|turnovers | role: snaps 19% vs 44% prior avg; injury: left early / limited snaps; turnovers: team gave it away 3x |
| 2026_14_MIN_NE | Tommy DeVito | rush yds | 10 / 20 / 30 | 3 | volume | no football cause flagged (variance / projection level) |

## Games the winner or margin missed (1)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_14_MIN_NE | NE by 2.3, total 46 | MIN (-1 home), total 19 | 3.3 | 27.0 | turnovers: MIN gave it away 3x |

## Pending (not graded; checked again on the next run)

- 2026_14_ATL_CLE: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_CHI_MIA: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_DEN_NYJ: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_HOU_WAS: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_IND_PHI: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_KC_CIN: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_NO_CAR: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_TB_BAL: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_TEN_DET: not played yet (kickoff Sun 12-13 13:00 ET)
- 2026_14_LAC_LV: not played yet (kickoff Sun 12-13 16:05 ET)
- 2026_14_LA_SF: not played yet (kickoff Sun 12-13 16:25 ET)
- 2026_14_NYG_SEA: not played yet (kickoff Sun 12-13 16:25 ET)
- 2026_14_BUF_GB: not played yet (kickoff Sun 12-13 20:20 ET)
- 2026_14_PIT_JAX: not played yet (kickoff Mon 12-14 20:15 ET)
