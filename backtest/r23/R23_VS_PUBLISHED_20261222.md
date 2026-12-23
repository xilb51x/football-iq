# R23 learned model vs published projections vs plain averages (v1.0, Dec 22 2026, Claude)

James, Dec 22 8:14 PM ET: "are we actually looking at the football metrics to determine predictions ... It looks like we are just
taking the players avg and making up a number and that's not how this is supposed to work."

## What the published number was
- Old path (all weeks before 15, and QB lines still): the player's own 2026 game log (attempts x yards per attempt, targets x
  catch rate, etc.) times a few multipliers: opponent yards per attempt / per carry allowed vs league, lead or trail script,
  wind, the defense-advantage fade, check-down and role-bump notches (football/volume.py, gen.py). Then the R21 metric layer
  (about 30 football metrics, ridge-fit) moves it; its own backtest beat a last-8 average by about 0.2% on rec yds
  (backtest/r21, backtest/r23/R23_RESULTS.md).
- R23 (live since Dec 16, five stats only): a learned model on about 90 pre-game football features (season / last 3 / 8 / 16
  game volume and efficiency, target / carry / air-yard share, aDOT, snap share, team pace and pass rate, team EPA and win
  probability, opponent EPA and pass / rush yards allowed, home, roof, wind, temperature), refit on earlier games only.

## Graded 2026 lines, walk-forward (weeks 8, 10-15; same lines for every method; players with 3+ games)
| stat | lines | MAE published | MAE R23 | MAE season avg | MAE recency avg | actual - published | actual - R23 |
|---|---|---|---|---|---|---|---|
| pass att | 132 | 6.92 | 6.89 | 7.38 | 7.17 | -1.23 | -0.60 |
| completions | 132 | 5.20 | 4.98 | 5.08 | 4.95 | -0.45 | -0.50 |
| pass yds | 132 | 62.38 | 57.86 | 61.39 | 60.47 | +12.79 | -0.49 |
| rush att | 191 | 4.57 | 4.12 | 4.44 | 4.37 | +1.50 | +0.47 |
| rush yds | 187 | 26.64 | 26.32 | 26.76 | 26.54 | +7.41 | +3.70 |
| receptions | 710 | 1.61 | 1.56 | 1.63 | 1.60 | +0.31 | +0.25 |
| rec yds | 590 | 24.08 | 23.58 | 23.66 | 23.70 | +8.77 | +8.07 |
| rush+rec yds | 132 | 26.28 | 25.93 | 26.11 | 25.54 | +6.96 | +0.21 |

| week | lines | published | R23 | season avg | recency avg |
|---|---|---|---|---|---|
| 8 | 352 | 0.517 | 0.491 | 0.519 | 0.512 |
| 10 | 81 | 0.639 | 0.618 | 0.638 | 0.647 |
| 11 | 306 | 0.498 | 0.490 | 0.522 | 0.511 |
| 12 | 347 | 0.518 | 0.497 | 0.487 | 0.493 |
| 13 | 331 | 0.532 | 0.489 | 0.496 | 0.492 |
| 14 | 379 | 0.555 | 0.520 | 0.511 | 0.509 |
| 15 | 410 | 0.531 | 0.527 | 0.560 | 0.547 |

Scaled MAE = |actual - prediction| / the player's season average, so every stat counts. Weeks 8-14 published lines are the old
path; week 15 already used R23 for the five non-QB stats.

## What this says
1. James is right about the old path: the published number lost to a plain season average in weeks 10, 12, 13 and 14 and on 5
   of 8 stats (pass yds, completions, rush att, rec yds, rush+rec yds), and it ran low (pass yds 12.8 under the actual on average, rush yds 7.4, rec yds 8.8).
2. R23, the model that actually learns from the football metrics, beat the published number on all 8 stats and in all 7 weeks
   (scaled MAE 0.531 -> 0.508 overall) and beat the plain season average overall (0.521). It is not better than an average
   every single week (weeks 12 and 14), which is why it should keep being checked weekly.
3. QB lines never got R23: pass yds MAE 62.38 published vs 57.86 R23, and the published pass yds sat 12.8 yards low on average
   (R23: 0.5).

## Change (r23-2)
`football/r23_model.py` KEEP_STATS and `football/rules/flags_override.json` r23.stats add pass att, completions and pass yds.
The next football-r23-refit run (Wed 8:17 AM ET) writes QB predictions; thresholds.py then uses them exactly like the other R23
stats (same 0.5-1.8 ratio guard to the old number, same model-range floor and ceiling). Pass TD and INT keep their Poisson rules.
Off switch: remove the three stats from flags_override.json r23.stats and merge.

Script: `backtest/r23/r23_vs_published.py` (needs nflverse; the graded files are the NCB backups, not committed here).
