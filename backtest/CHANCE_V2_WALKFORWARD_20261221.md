# Chance model v2: walk-forward test (v1.0, Dec 21 2026 ET)

James (Dec 21 2026): "do better at picking the over under ... flawed football metric data analysis and producing
improper ... probability and prediction models". Football numbers only: graded results and player game logs, no prices.

## Data
- 2,963 graded live player lines, one frozen version per game: weeks 8, 10, 12, 13, 14 from the `ncb-backup` branch
  (`prediction_grades.json.gz`, Dec 16 backup), week 15 from `football-results` `football/results/week15/grades_lines.csv`.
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

## Candidates tried (Brier, test weeks 12-15, lower is better)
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

## v2 vs the old curve, by week
| Test week | Lines | Strikes scored | Old Brier | v2 Brier |
|---|---|---|---|---|
| 12 | 526 | 6,067 | 0.1392 | 0.1357 |
| 13 | 551 | 5,936 | 0.1507 | 0.1423 |
| 14 | 620 | 6,791 | 0.1428 | 0.1319 |
| 15 | 666 | 7,515 | 0.1357 | 0.1323 |
| All | 2,363 | 26,309 | 0.1417 | 0.1352 |

Log loss 0.4428 -> 0.4219. Favored side right 79.9% -> 80.5%.

## By stat (test weeks 12-15)
| Stat | Strikes | Old Brier | v2 Brier | Projection miss | v2 center miss |
|---|---|---|---|---|---|
| pass att | 3,473 | 0.1218 | 0.1174 | 6.87 | 6.56 |
| completions | 2,537 | 0.1197 | 0.1130 | 5.07 | 4.76 |
| pass yds | 1,290 | 0.1186 | 0.1117 | 63.56 | 60.74 |
| pass TD | 252 | 0.2047 | 0.2021 | 0.99 | 1.03 |
| INT | 172 | 0.2428 | 0.2300 | 0.79 | 0.77 |
| rush att | 3,649 | 0.1336 | 0.1213 | 4.06 | 3.66 |
| rush yds | 1,641 | 0.1639 | 0.1616 | 25.37 | 23.82 |
| receptions | 4,800 | 0.1364 | 0.1289 | 1.38 | 1.37 |
| rec yds | 4,157 | 0.1619 | 0.1586 | 20.11 | 19.81 |
| rush+rec yds | 4,338 | 0.1549 | 0.1483 | 26.53 | 25.26 |

Strikes per line: whole numbers for counts, every 10 for rush/rec yds, every 25 for pass yds, 1-2 INT, 1-3 pass TD,
across floor - half the range to ceiling + half the range.

## Limits
- 4 test weeks, one season of graded lines. QB stats have about 20 lines a week.
- Anytime TD is unchanged (Poisson from td_prob); TD lines are graded only when td_prob >= .5, so they cannot be tested here.
- The published projection numbers are unchanged; v2 changes the Over/Under chances only.
