# Fix A: anytime-TD share model v2 (Dec 5 2026, ET)

James approved (Dec 5, 2:40 PM ET) the audit fixes, walk-forward first. Football data only (nflverse play-by-play, no betting lines or prices). No hit-rate targets or gates: scored with log loss and Brier.

## What changed
Current model (v1, `football/user_stats.py`): each team's projected TDs are split into a rush pool and a pass pool. A player's share of each pool is 50% his projected yards share and 50% his red-zone share (carries inside the 10, targets inside the 20). Chance = 1 - e^(-expected TDs).

v2 (`football/td_share.py`):
1. Same team TD pools (team points, field goals, pass/rush split unchanged).
2. Share weights refit walk-forward by non-negative least squares on player TD counts:
   - rush pool: projected rush-yards share 0.518, projected carry share 0.097, inside-10 carry share 0.202, inside-5 carry share 0.038
   - pass pool: projected rec-yards share 0.252, target share 0.599, inside-20 target share 0.007, inside-10 target share 0.055
   - v1 was 0.5 / 0.5 on yards and red zone in both pools. History says targets and yards carry most of the receiving signal and inside-20 targets add almost nothing once targets are known.
3. Position-aware calibration: p = logistic(a + b ln(e) + c e + position offset), fit on the same training seasons. This fixes v1's two calibration faults: low-usage players scored far more often than 1 - e^(-etd) says (bottom decile 3.3% predicted vs 9.5% actual), top-decile players less often (53.9% vs 48.0%), and QBs with no projected rush line got 0%.
4. Consumers are unchanged: US['etd'] holds -ln(1 - p), so 1 - e^(-etd) reproduces the calibrated chance everywhere. v1 stays in US['etd_v1']; every input is in US['td_v2']. Kill switch: env `FIQ_TD_SHARE=v1` or `td_share.ENABLED = False`.

## Walk-forward design (no look-ahead)
- Data: nflverse regular-season pbp 2019-2026 (2026 through week 12), players.csv positions.
- For each test season Y in 2020-2026: weights and calibration are fit on seasons < Y only, then scored on Y.
- Every feature is season-to-date through the prior week (shift before cumsum): player yards, carries, targets per game, inside-10/5 carries, inside-20/10 targets, team TDs per game shrunk to league (4-game prior), team pass-TD mix and pass-yards share. A player-game needs 3 prior team games and 2 prior player games.
- Population: player-games with at least one carry or target (the same population as the round-11 TD study). Both models get identical team pools and inputs, so the comparison isolates the share and calibration change.
- Harness: `backtest/fix_a_20261205/bt_td.py`. The final weights for week 13 (`final_td.py`) are fit on 2019 to 2026 week 12.

## Results (lower is better)
| test season | n | actual TD rate | log loss v1 | log loss v2 | Brier v1 | Brier v2 |
|---|---|---|---|---|---|---|
| 2020 | 3652 | .249 | .5382 | .5298 | .1763 | .1750 |
| 2021 | 3871 | .222 | .5158 | .5016 | .1644 | .1624 |
| 2022 | 3863 | .209 | .4936 | .4795 | .1563 | .1535 |
| 2023 | 3947 | .212 | .4722 | .4708 | .1510 | .1511 |
| 2024 | 3866 | .231 | .5082 | .5007 | .1644 | .1635 |
| 2025 | 3878 | .223 | .5003 | .4936 | .1612 | .1602 |
| 2026 wk 3-12 | 2165 | .233 | .5116 | .4994 | .1642 | .1619 |
| **all** | 25242 | .225 | **.5049** | **.4959** | **.1623** | **.1609** |

- Log loss is better in 7 of 7 test seasons. Brier is better in 6 of 7 (2023 is +.0001).
- Game-clustered bootstrap (1,000 resamples), v2 minus v1: log loss -0.0090 (95% CI -0.0114 to -0.0066); Brier -0.0014 (95% CI -0.0019 to -0.0008).

By position, all test seasons:
| pos | n | actual | mean p v1 | mean p v2 | LL v1 | LL v2 | Brier v1 | Brier v2 |
|---|---|---|---|---|---|---|---|---|
| RB | 6697 | .288 | .315 | .284 | .5488 | .5411 | .1831 | .1815 |
| WR | 10512 | .217 | .221 | .212 | .4987 | .4935 | .1609 | .1599 |
| TE | 5344 | .185 | .173 | .194 | .4729 | .4612 | .1471 | .1454 |
| QB | 2348 | .188 | .149 | .193 | .4956 | .4737 | .1509 | .1495 |

Calibration by v2 bucket: predicted .342 / actual .363; .443 / .455; .540 / .548; .638 / .600; .744 / .561 (n = 41, small).

Caveats, stated plainly:
- In history v1 over-predicts RBs (.315 predicted vs .288 actual). The audit's "RBs are under-credited" reading came from comparing TD share with touch share, and the backtest does not support it as a calibration fault. What v2 fixes is the weighting (targets and yards over raw red-zone share) and the calibration at the low and high ends and for QBs.
- 2026 RBs alone (n = 551) are slightly worse under v2: LL .5297 to .5370, Brier .1790 to .1810. 2026 WR, TE and QB are better.
- The harness uses season-to-date averages where the live pipeline uses the volume model's projections. Live-input check: week 11 was rebuilt with the real pipeline inputs (inputs bundle, Nov 25) under v1 and v2 and graded against week-11 results, 196 lines. LL v1 .4667 vs v2 .4430 (better, mostly from QBs). Brier v1 .1339 vs v2 .1363 (worse). RB and TE slightly worse that week. This is one week only.

## Week 13 effect (reconstructed from the Dec 4 build, `wk13_td_old_vs_new.csv`)
Mean absolute move is 4.2 points across 242 TD lines. Dylan Sampson goes from 13.5% to 19.4%. Quinshon Judkins goes from 43.5% to 32.1%. QBs with no rush line get a real chance instead of 0%. Full table: `dashboard/web/fixes/td-share-v2-w13.html`.

## TD write-up (added after PR #90 merged)
- `football/line_why.py` `render_td` shows the v2 chain: team pools, then each weighted share with its number, the raw expected TDs, the calibration formula with its coefficients, and the old v1 chance for comparison. The math check now compares the calibrated chance with the line.
- New "Football facts behind it" section, recorded by `user_stats.td_facts()` from 2026 play-by-play. It shows:
  - his carries, targets and TDs
  - his carries inside the 20/10/5 against the team totals
  - targets inside the 20/10
  - who has the team's carries inside the 5
  - the team's red-zone trips per game and TD rate, with league ranks
  - the opponent's red-zone trips and TD rate allowed and designed-run rush TDs allowed, with ranks

  These are context only, not inputs. Snap share is flagged as not loaded.
- Corrected a false sentence from PR #90. It said team points "already carry the opponent". The points model dropped the opponent-defense term after backtest R17, and the write-up now says so.
