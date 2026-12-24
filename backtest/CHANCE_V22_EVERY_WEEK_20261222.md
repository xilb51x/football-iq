# Chance v2.2: learn the spread from every week, not 7 saved weeks (v1.0, Dec 22 2026, Claude)

James, Dec 22 8:33 PM ET: "we are missing entire weeks of data ... that can absolutely change our prediction model fix it";
8:55 PM ET: "Rebuild everything and backdate all data and re run analysis and confirm findings and refine and improve".

## The gap
Our saved, graded projections cover only 2026 weeks 7 (retro test), 8, 10 (4 of 14 games), 11 (saved, never graded in the
database) and 12-15 (week 12 missing GB@LA). Weeks 1-6 and 9 were never saved. Chance v2.1 learned how far a projection
misses ("the spread") only from those lines.

## The rebuild
R23 (football/r23_model.py) predicted every regular-season week of 2022-2026, each block from a model fit only on earlier
games (refit every week in 2026, every 4 weeks before): 35,669 player lines with their real results. Weeks 1-3 of a
season are thin because R23 needs 3 games this season for a player.

## Test (walk-forward, Brier over a strike grid, lower is better)
| test | spread from our graded lines (2.1, live) | spread from R23 every week (2.2) |
|---|---|---|
| our published 2026 lines, weeks 10-15 (32,113 strike checks) | 0.1369 | **0.1332** |
| R23 2026 lines (after PR 192), weeks 9-15 overlap | 0.1338 (weeks 9-15) | **0.1270** (weeks 4-15) |

By week, published lines: 10: .2097 -> .1646, 11: .1311 -> .1252, 12: .1382 -> .1351, 13: .1409 -> .1399,
14: .1315 -> .1288, 15: .1329 -> .1304. Better in all 6 weeks. Mixing both sources (A + B, .1342) was worse than R23 alone.

## Change (chance_v2 2.2, export 2026.12.22-chance22)
- `football/r23_model.py --history`: writes r23_history.json (every rebuilt line) and r23_residuals.json (the spread table)
  through the last completed week; `football-r23-refit.yml` runs it and pushes both to the football-metrics branch (GitHub
  backup of every rebuilt week).
- `dashboard/chance_v2.py` 2.2: `load_r23_residuals()`, `r23_table()` (used only when its history ends before the week being
  priced) and `attach(..., r23=)`: per stat the R23 table is used when it has 30+ rows, else our graded lines.
- `export_slate.py` / `full_dist.py` pass it. Without the file everything stays as 2.1.

Script: `backtest/chance_v22_every_week.py`.
