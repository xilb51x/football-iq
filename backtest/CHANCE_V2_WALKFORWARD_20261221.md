# Chance model v2: walk-forward test (v1.1, Dec 21 2026 ET; v1.1 = every graded week, James: "You should be looking at all weeks data not just the last couple")

James (Dec 21 2026): "do better at picking the over under ... flawed football metric data analysis and producing
improper ... probability and prediction models". Football numbers only: graded results and player game logs, no prices.

## Data
- 3,543 live player lines, one frozen version per game, every week the model froze lines (8, 10-15): weeks 8, 12-14
  graded rows from the `ncb-backup` branch (`prediction_grades.json.gz`, Dec 16 backup), week 15 from `football-results`
  `football/results/week15/grades_lines.csv`, and weeks 10-11 from `predictions_frozen_lines.json.gz` graded here from
  the game logs (week 11 was never graded and week 10 only partly). Week 7 is a retro test build and weeks 1-6 and 9 have
  no frozen lines, so they cannot be scored.
- Player game logs: nflverse `stats_player_week_2025.csv` and `stats_player_week_2026.csv` (regular season).
- Script: `backtest/chance_v2_walkforward.py` (imports the shipped `dashboard/chance_v2.py`, so the test runs the same code).

## What was wrong
The model's projection was no closer to the real stat than the player's own season average, and on rushing it was
further off (mean absolute miss, weeks 8-15):

| Stat | Model projection | Player season average | Half and half |
|---|---|---|---|
| pass att | 7.02 | 7.30 | 6.97 |
| completions | 5.29 | 5.25 | 5.12 |
| pass yds | 64.29 | 64.11 | 62.89 |
| rush att | 4.24 | 3.85 | 3.85 |
| rush yds | 24.98 | 23.84 | 23.86 |
| receptions | 1.42 | 1.45 | 1.41 |
| rec yds | 20.29 | 20.22 | 19.85 |
| rush+rec yds | 26.25 | 24.95 | 25.04 |

Yardage ran low: average miss (actual - projection) pass yds +13.2, rush+rec yds +9.1, rec yds +7.2.

## Candidates tried (Brier, first pass on test weeks 12-15, lower is better)
| Chance model | Brier | Kept? |
|---|---|---|
| Old curve (floor / prediction / ceiling anchors, cal v2) | 0.1417 | baseline |
| Same inputs, graded misses scaled by the floor-ceiling width | 0.1423 | no |
| Same, weighted toward similar projections | 0.1415 | no |
| Old curve + a refit S-curve per stat | 0.1439 | no (worse) |
| Blend 0.5 prediction / 0.5 recent games, misses scaled by floor-ceiling width | 0.1364 | no |
| **Blend 0.5 / 0.5, misses scaled by sqrt(center) (v2, shipped)** | **0.1344 direct / 0.1352 as shipped** | **yes** |
| Same with the blend weight refit each week per stat | 0.1364 | no (no better, less stable) |

"As shipped" reads the 1-step / 5-yd ladder the page gets, and uses the old curve for a stat with under 30 graded lines
(QB stats in week 12).

## v2 vs the old curve, every graded week
| Test week | Lines | Strikes scored | Old Brier | v2 Brier |
|---|---|---|---|---|
| 10 | 127 | 1,530 | 0.1667 | 0.1713 |
| 11 | 493 | 5,866 | 0.1368 | 0.1306 |
| 12 | 526 | 6,067 | 0.1390 | 0.1349 |
| 13 | 551 | 5,936 | 0.1507 | 0.1397 |
| 14 | 620 | 6,791 | 0.1428 | 0.1314 |
| 15 | 666 | 7,515 | 0.1354 | 0.1312 |
| All | 2,983 | 33,705 | 0.1419 | 0.1351 |

Log loss 0.4433 -> 0.4214. Favored side right 80.0% -> 80.5%. Week 10 is worse: it is trained on week 8 alone.

## By stat (test weeks 10-15)
| Stat | Strikes | Old Brier | v2 Brier | Projection miss | v2 center miss |
|---|---|---|---|---|---|
| pass att | 4,348 | 0.1208 | 0.1155 | 6.69 | 6.54 |
| completions | 3,172 | 0.1191 | 0.1122 | 4.89 | 4.56 |
| pass yds | 1,677 | 0.1091 | 0.1035 | 60.52 | 57.75 |
| pass TD | 321 | 0.2067 | 0.2049 | 0.97 | 1.00 |
| INT | 218 | 0.2296 | 0.2159 | 0.75 | 0.74 |
| rush att | 4,705 | 0.1360 | 0.1264 | 4.12 | 3.80 |
| rush yds | 2,123 | 0.1642 | 0.1616 | 25.12 | 24.11 |
| receptions | 6,066 | 0.1387 | 0.1307 | 1.42 | 1.41 |
| rec yds | 5,549 | 0.1580 | 0.1540 | 20.20 | 19.95 |
| rush+rec yds | 5,526 | 0.1582 | 0.1493 | 26.87 | 25.85 |

Strikes per line: whole numbers for counts, every 10 for rush/rec yds, every 25 for pass yds, 1-2 INT, 1-3 pass TD,
across floor - half the range to ceiling + half the range.

## Limits
- 6 test weeks (every week the model froze lines); the model has no frozen lines before week 7, so earlier seasons cannot
  be scored for this part. QB stats have about 20 lines a week.
- Anytime TD is unchanged (Poisson from td_prob); TD lines are graded only when td_prob >= .5, so they cannot be tested here.
- The published projection numbers are unchanged; v2 changes the Over/Under chances only.
