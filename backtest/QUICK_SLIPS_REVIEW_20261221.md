# Quick slips review, weeks 13 to 15 (v1.0, Dec 21 2026 ET)

Source: NCB `778050_bettingdb.trade_slips`, settled slips with `slip_json.week` in 13, 14, 15
(73 slips). Leg results are the trade bot's own `won` flags; legs the bot never graded are
"unknown" and left out of leg tables. Combo prices and `combo_test` come from `result_json`.
Queries: `backtest/quick_slips_review_sql.py` prints every query used here.

## 1. Slip size

| Legs | Slips | Wins | Cost | P&L | Avg combo price |
|---|---|---|---|---|---|
| 1-2 | 3 | 2 | $1.50 | -$0.09 | .610 |
| 3-4 | 4 | 1 | $2.41 | -$1.41 | .429 |
| 5-8 | 15 | 1 | $7.50 | -$5.53 | .129 |
| 9-20 | 9 | 0 | $17.92 | -$17.92 | .072 |
| 21-50 | 27 | 1 | $41.03 | -$31.20 | .024 |
| 51+ | 15 | 0 | $7.51 | -$7.51 | .048 |
| **All** | **73** | **5** | **$77.87** | **-$63.66** | |

By week: wk13 12 slips -$9.46, wk14 4 slips -$29.84, wk15 57 slips -$24.36.

## 2. Kalshi's combo price vs the legs' own prices

| Legs | Slips | Combo price / product of leg asks (avg) | Avg combo | Avg product of asks | Avg model P(all) |
|---|---|---|---|---|---|
| 2-4 | 7 | 1.11 | .507 | .480 | .492 |
| 5-8 | 15 | 1.35 | .129 | .100 | .204 |
| 9-20 | 10 | 102 (skewed by a few) | .065 | .061 | .055 |
| 21+ | 41 | 10,450 (skewed by a few) | .033 | .016 | .0026 |

Long combos are priced far above their legs: a 21+ leg slip cost 3.3 cents per $1 on average
while our own model put its chance at 0.26 cents.

## 3. The bot bought combos our own model said were overpriced

`combo_test` = model P(all) x contracts / (cost + fee). The bot's design value is 1.05
(`COMBO_TEST_MIN`), but since bot v2.3 (Nov 22 2026, James: "Lift all rules except the
cash/400") it is recorded only, not enforced, and manual (dashboard) slips skip the leg edge gate.

| Week | combo_test | Slips | Wins | Cost | P&L | Avg legs |
|---|---|---|---|---|---|---|
| 13 | under 0.5 | 9 | 1 | $14.37 | -$4.54 | 33.7 |
| 13 | 0.5 to 1.05 | 2 | 1 | $0.93 | +$0.07 | 9.5 |
| 13 | 1.05+ | 1 | 0 | $4.99 | -$4.99 | 24.0 |
| 14 | under 0.5 | 1 | 0 | $9.99 | -$9.99 | 44.0 |
| 14 | 0.5 to 1.05 | 3 | 0 | $19.85 | -$19.85 | 22.7 |
| 15 | under 0.5 | 31 | 0 | $14.89 | -$14.89 | 53.5 |
| 15 | 0.5 to 1.05 | 8 | 1 | $3.97 | -$3.37 | 15.1 |
| 15 | 1.05+ | 18 | 2 | $8.88 | -$6.10 | 15.6 |

Counterfactual, enforcing the bot's own 1.05 test (a preset value, not fitted to these weeks):
19 slips bought, $13.87 cost, P&L -$11.09, instead of 73 slips, $77.87, -$63.66. The refused
slips lost money in every week (wk13 -$4.47, wk14 -$29.84, wk15 -$18.26).

## 4. Legs the model priced below Kalshi's ask

Unique legs (week, ticker, side) with a known result. pnl = sum of (won - ask), the profit of one
$1 contract on each leg alone.

| Week | Group | Legs | Hit | Ask | Model | pnl per contract |
|---|---|---|---|---|---|---|
| 13 | model < ask | 177 | .859 | .901 | .804 | -7.45 |
| 13 | edge 0-5 | 49 | .898 | .845 | .869 | +2.60 |
| 13 | edge 5-15 | 39 | .744 | .781 | .877 | -1.45 |
| 13 | edge 15+ | 20 | .400 | .420 | .773 | -0.40 |
| 14 | model < ask | 56 | .946 | .950 | .895 | -0.21 |
| 14 | edge 0-5 | 6 | 1.000 | .857 | .868 | +0.86 |
| 14 | edge 5-15 | 4 | .500 | .658 | .748 | -0.63 |
| 14 | edge 15+ | 6 | .500 | .537 | .824 | -0.22 |
| 15 | model < ask | 196 | .806 | .879 | .801 | -14.36 |
| 15 | edge 0-5 | 39 | .718 | .806 | .831 | -3.42 |
| 15 | edge 5-15 | 63 | .730 | .710 | .803 | +1.29 |
| 15 | edge 15+ | 53 | .547 | .543 | .828 | +0.21 |

Model < ask: 429 legs, -$22.02, negative in all three weeks (about -5 cents a leg). Model >= ask:
279 legs, -$1.16 (about break even). Where the model disagreed with Kalshi by 15+ points, Kalshi's
price matched the result and the model was 25 to 30 points too high.

Counterfactual, same slips with model < ask legs removed (payout at the product of the kept legs'
asks, so it ignores Kalshi's combo markup): -$60.18 vs -$63.66. Removing legs alone does not fix
long slips, because the kept legs are only break even and still multiply.

## 5. Findings

1. The biggest loss is the bot buying long combos at prices our own model says are many times too
   high. Enforcing the bot's preset 1.05 combo test would have cut weeks 13-15 losses from -$63.66
   to -$11.09.
2. Legs the model prices below Kalshi lose about 5 cents each, every week. Quick slips pick legs by
   model chance only and never see the price, so 61% of sent legs (429 of 708) were these.
3. No rule found here makes Quick slips profitable yet: slips that passed the 1.05 test still went
   2 for 19. The model's combined chance runs high on long slips.
4. Slips with 9+ legs: 1 win in 51 (-$56.63). 1 to 8 legs: 4 wins in 22 (-$7.03). James's rule is
   no leg limit, so this is reported, not applied.
