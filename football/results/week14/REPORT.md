# Week 14 results (football-grade)

Generated 2026-12-14 18:58 ET by `tools/football_grade.py` on GitHub Actions. Football metrics only; no betting or line data.
Predictions graded are the ones published/frozen BEFORE each kickoff (no look-ahead); only FINAL games are graded.

Games graded: 3 of 3 listed; pending: 0; coverage gaps: 0.

## Headline

- Winner right 2/3; margin MAE 20.1 (baseline 10.62); total MAE 8.67 (baseline 10.82)
- Floor hit 92.3% (n=169); prediction hit 60.4% (n=169); within floor-ceiling 77.5% (n=169); above ceiling 14.8% (n=169); anytime TD hit 0.0% (n=1)

## Receiving-yards floor: new per-player floor (A2) vs the old ~80%

| floor variant | n lines | floor hit | 90% interval | verdict |
|---|---|---|---|---|
| A2 | 0 | - | - to - | NO DATA: no graded game this week was published with the A2 floor |
| old | 31 | 90.3% | 0.781 to 0.961 | OK (at or above ~80%) |

Variant = which rec-yds floor the build that PRODUCED the published numbers used (read from the code at that run's commit): `A2` = per-player 14th-percentile game-log floor (PR #40), `old` = k-formula floor, `db-frozen` = frozen row from the DB (source build not identifiable). Players with fewer than 3 games use the old floor inside an A2 build. Off switch: `football/rules/flags_override.json` (`rec_yds_player_floor.enabled:false`).

## By game

| game | source (run / kind / variant / as-of ET) | winner pred/actual | margin err | total err | floor hit | pred hit | rec-yds floor |
|---|---|---|---|---|---|---|---|
| 2026_14_LAC_LV | 49153576096 / post_inactives / old / 2026-12-13 14:31 | LV/LAC MISS | 32.0 | 15.0 | 96.7% (n=60) | 68.3% (n=60) | 91.7% (n=12) |
| 2026_14_LA_SF | 49153576096 / post_inactives / old / 2026-12-13 14:31 | SF/SF OK | 4.0 | 9.0 | 92.5% (n=53) | 56.6% (n=53) | 87.5% (n=8) |
| 2026_14_NYG_SEA | 49153576096 / post_inactives / old / 2026-12-13 14:31 | SEA/SEA OK | 24.3 | 2.0 | 87.5% (n=56) | 55.4% (n=56) | 90.9% (n=11) |

## By stat

| stat | floor hit | prediction hit | within range | above ceiling |
|---|---|---|---|---|
| INT | 100.0% (n=6) | 50.0% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| anytime TD | - | TD hit 0.0% (n=1) | - | - |
| completions | 100.0% (n=6) | 50.0% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| pass TD | 100.0% (n=6) | 66.7% (n=6) | 66.7% (n=6) | 33.3% (n=6) |
| pass att | 100.0% (n=6) | 50.0% (n=6) | 100.0% (n=6) | 0.0% (n=6) |
| pass yds | 83.3% (n=6) | 66.7% (n=6) | 66.7% (n=6) | 16.7% (n=6) |
| rec yds | 90.3% (n=31) | 45.2% (n=31) | 71.0% (n=31) | 19.4% (n=31) |
| receptions | 91.9% (n=37) | 64.9% (n=37) | 86.5% (n=37) | 5.4% (n=37) |
| rush att | 91.7% (n=12) | 75.0% (n=12) | 66.7% (n=12) | 25.0% (n=12) |
| rush yds | 91.7% (n=12) | 75.0% (n=12) | 75.0% (n=12) | 16.7% (n=12) |
| rush+rec yds | 82.6% (n=23) | 52.2% (n=23) | 69.6% (n=23) | 13.0% (n=23) |
| team FGs | 100.0% (n=6) | 83.3% (n=6) | 83.3% (n=6) | 16.7% (n=6) |
| team points | 100.0% (n=6) | 50.0% (n=6) | 66.7% (n=6) | 33.3% (n=6) |
| team sacks | 100.0% (n=6) | 83.3% (n=6) | 83.3% (n=6) | 16.7% (n=6) |
| team total yards | 100.0% (n=6) | 66.7% (n=6) | 66.7% (n=6) | 33.3% (n=6) |

## Wide misses (16): floor missed by >= 35% of the floor, or above the ceiling by >= 50%

Root-cause tags (a miss can carry several): volume 8, game_script 7, stale_role 4, randomness 3, efficiency 3

| game | player / team | stat | floor / pred / ceiling | actual | tags | detail |
|---|---|---|---|---|---|---|
| 2026_14_LAC_LV | KeAndre Lambert-Smith | rec yds | 15 / 25 / 35 | 0 | stale_role|game_script|volume | role: snaps 22% vs 37% prior avg; script: led (+23 vs -9.0 projected), clock-killing |
| 2026_14_LAC_LV | KeAndre Lambert-Smith | rush+rec yds | 15 / 25 / 35 | 0 | stale_role|game_script | role: snaps 22% vs 37% prior avg; script: blowout (+23 vs -9.0 projected) |
| 2026_14_LA_SF | Kyren Williams | receptions | 1 / 5 / 9 | 0 | volume | no football cause flagged (variance / projection level) |
| 2026_14_NYG_SEA | Malachi Fields | receptions | 1 / 3 / 5 | 0 | game_script|volume | script: blowout (-28 vs -3.7 projected) |
| 2026_14_NYG_SEA | Cooper Kupp | rec yds | 10 / 20 / 30 | 2 | stale_role|game_script|volume | role: snaps 47% vs 73% prior avg; script: led (+28 vs +3.7 projected), clock-killing |
| 2026_14_NYG_SEA | Cooper Kupp | rush+rec yds | 10 / 20 / 30 | 2 | stale_role|game_script | role: snaps 47% vs 73% prior avg; script: blowout (+28 vs +3.7 projected) |
| 2026_14_NYG_SEA | Tyrone Tracy Jr. | rush att | 14 / 19 / 24 | 4 | game_script|volume | injury: practice Limited Participation in Practice (?); script: trailed (-28 vs -3.7 projected), run game abandoned |
| 2026_14_NYG_SEA | Tyrone Tracy Jr. | rush yds | 15 / 60 / 105 | 5 | game_script|volume | injury: practice Limited Participation in Practice (?); script: trailed (-28 vs -3.7 projected), run game abandoned |
| 2026_14_LA_SF | Mike Evans | receptions | 2 / 4 / 6 | 1 | volume | injury: Questionable (Achilles) |
| 2026_14_LAC_LV | Justin Herbert | pass TD | 0 / 1 / 2 | 3 | randomness |  |
| 2026_14_NYG_SEA | Zach Charbonnet | rec yds | 5 / 10 / 15 | 24 | efficiency |  |
| 2026_14_NYG_SEA | Jaxon Smith-Njigba | rec yds | 35 / 70 / 110 | 171 | efficiency |  |
| 2026_14_NYG_SEA | Sam Darnold | pass TD | 0 / 2 / 3 | 5 | randomness |  |
| 2026_14_LAC_LV | Quentin Johnston | receptions | 0 / 1 / 2 | 5 | volume |  |
| 2026_14_NYG_SEA | SEA (team) | team sacks | 0 / 2 / 4 | 6 | randomness |  |
| 2026_14_LAC_LV | Quentin Johnston | rec yds | 5 / 20 / 35 | 136 | efficiency |  |

## Games the winner or margin missed (2)

| game | predicted | actual | margin err | total err | why |
|---|---|---|---|---|---|
| 2026_14_LAC_LV | LV by 9.0, total 44 | LAC (-23 home), total 59 | 32.0 | 15.0 | script: margin off by 32.0 |
| 2026_14_NYG_SEA | SEA by 3.7, total 46 | SEA (+28 home), total 48 | 24.3 | 2.0 | script: margin off by 24.3 |
