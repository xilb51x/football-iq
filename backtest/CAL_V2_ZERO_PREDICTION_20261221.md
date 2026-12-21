# Cal v2: chance at the prediction ignores lines predicted 0 (Dec 21 2026, v1.0)

## Why
Week 15 Quick slips (NCB `bettingdb.trade_slips`, slips created Dec 18-21, settled legs): **QB throws 1+ INT (Yes)** legs
won 15 of 32 (47%). The page gave every one of them **83.7%**; Kalshi's ask averaged **50%**.

The chance comes from `dashboard/export_slate.py` `calibration()`: p_pred = share of graded lines with actual >= prediction.
For INT, 2026 graded lines (NCB `footballdb.prediction_grades`, season 2026, live lines):

| INT prediction | lines | actual >= prediction |
|---|---|---|
| 0 | 44 | 100% (always true) |
| 1 | 69 | 52.2% |
| pooled (old p_pred) | 113 | ~84% |

A line predicted 0 always "hits", so pooling it inflated the chance used at every positive prediction.

## Change (export_version 2026.12.21-cal2)
p_pred uses only graded lines with prediction > 0 when there are at least `--min-graded` (30) of them; otherwise the old
pooled share. p_floor and p_ceil unchanged. Display/probability only: projections (floor, prediction, ceiling) are not touched.

## Walk-forward backtest (beats current)
Test weeks 12, 13, 14, 15. Each test week uses anchors computed only from earlier graded weeks (8, 10, 12, ...), one frozen
version per game (post-inactives first, else latest freeze), same clamps and min_graded=30 as `calibration()`. Scored on
test lines with prediction > 0 (the only lines where p_pred is used for a Kalshi strike). Brier score, lower is better.
SQL: `backtest/cal_v2_walkforward_sql.py` (prints the query; run on the football NCB instance). Run Dec 21 2026 ~10:20 AM ET.

### p_pred (shipped)
| stat | test lines | hit rate | old chance | new chance | old Brier | new Brier |
|---|---|---|---|---|---|---|
| INT | 59 | .492 | .765 | .644 | .3366 | **.2816** |
| rec yds | 505 | .531 | .564 | .543 | .2504 | **.2494** |
| receptions | 622 | .616 | .608 | .592 | .2368 | .2373 |
| rush+rec yds | 380 | .576 | .602 | .602 | .2448 | .2448 |
| rush att | 170 | .594 | .578 | .578 | .2436 | .2436 |
| rush yds | 164 | .494 | .495 | .495 | .2521 | .2521 |
| pass yds | 84 | .619 | .568 | .568 | .2441 | .2441 |
| pass att | 84 | .452 | .456 | .456 | .2521 | .2521 |
| pass TD | 82 | .634 | .589 | .589 | .2304 | .2304 |
| completions | 84 | .536 | .490 | .490 | .2515 | .2515 |
| **all** | 2234 | .568 | .578 | .566 | .2467 | **.2451** |

Receptions is 0.0005 worse (inside noise); INT and rec yds improve; all stats together improve.
INT is still too high after the fix (.644 vs .492 actual): only 2-3 earlier weeks of INT lines predicted 1 existed for weeks
12-13. It keeps improving as weeks are graded.

### p_floor with the same cut (NOT shipped: worse)
| stat | test lines (floor > 0) | old Brier | new Brier |
|---|---|---|---|
| rec yds | 240 | .1481 | .1515 |
| receptions | 319 | .1043 | .1064 |
| rush+rec yds | 273 | .1342 | .1369 |
| rush yds | 140 | .1473 | .1479 |
| rush att | 158 | .1118 | .1120 |
| **all** | 1395 | .1245 | .1262 |

## Not fixed here (open)
- **Anytime TD No** legs won 70 of 109 (64%) in Week 15 against a model and Kalshi chance of ~87%. Our graded TD history only
  covers players with td_prob >= 0.5 (68 lines, hit 36-67% by bucket, below the model); low-probability players (the No
  legs) are never graded, so their chance cannot be checked yet.
- Rec yds Under (68% vs 83%) and rush att Under (59% vs 71%) were also below the page's chance in Week 15 (one week, n=50 / 29).
