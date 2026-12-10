# FIB-34 QB volatility backtest (walk-forward, football data only)

FIB-34 walk-forward backtest: add QB volatility features to the per-game total and margin widths.

Compared with what is CURRENTLY shipped (FIB-33): totals = per-game shape (log total, dome, wind15, |margin|/7);
margin/winner = flat. Same harness, pre-game means and test seasons as game_sd_backtest.py (fit only on earlier seasons).

QB features per team-game, built only from games BEFORE this one (football data only):
  qb_vol   ln(shrunk SD of team points in the starter's earlier starts / league SD); empirical-Bayes shrink
           var = (n*s^2 + K*L^2)/(n+K), K=8, last 16 starts
  new_qb   starter has < 3 earlier starts in the db (first start / backup / rookie proxy)
  qb_chg   starter differs from the team's previous game starter
  qb_q     starter was Questionable or Doubtful on that week's final injury report
Game features = both teams combined: mean qb_vol, count new_qb, count qb_chg, count qb_q.
Note: the starter is the listed game starter (games.*_qb_id); in production it is the projected starter from the QB notes.

Rule: ship a width only if it beats CURRENT out of sample on NLL and (margin) does not worsen winner Brier. Result: total=SHIP, margin=NO SHIP.

## total (2481 test games, 2015-2026)

| metric | current (FIB-33 per-game) | + QB features |
|---|---|---|
| nll | 4.02658 | 4.02651 |
| cov50 | 0.51511 | 0.51511 |
| cov80 | 0.80774 | 0.80854 |
| strike_brier | 0.21984 | 0.21984 |
| strike_logloss | 0.63052 | 0.63052 |

## margin (2481 test games, 2015-2026)

| metric | current (flat) | + QB features |
|---|---|---|
| nll | 4.00193 | 4.00318 |
| cov50 | 0.57316 | 0.57316 |
| cov80 | 0.81822 | 0.82265 |
| win_brier | 0.22510 | 0.22497 |
| win_logloss | 0.64173 | 0.64146 |
| strike_brier | 0.21484 | 0.21487 |
| strike_logloss | 0.61986 | 0.61995 |

## 2026 real graded predictions

| line | n | metric | current | + QB |
|---|---|---|---|---|
| total | 30 | nll | 4.08835 | 4.09385 |
| total | 30 | cov50 | 0.56667 | 0.56667 |
| total | 30 | cov80 | 0.83333 | 0.80000 |
| total | 30 | strike_brier | 0.21736 | 0.21741 |
| total | 30 | strike_logloss | 0.62511 | 0.62521 |
| margin | 30 | nll | 3.86448 | 3.85922 |
| margin | 30 | cov50 | 0.50000 | 0.53333 |
| margin | 30 | cov80 | 0.90000 | 0.90000 |
| margin | 30 | win_brier | 0.18925 | 0.18944 |
| margin | 30 | win_logloss | 0.56268 | 0.56308 |
| margin | 30 | strike_brier | 0.22155 | 0.22124 |
| margin | 30 | strike_logloss | 0.63410 | 0.63330 |

## All-season fit with QB features (coefficients: intercept, base..., qb_vol, new_qb, qb_chg, qb_q)

```
{
 "total": {
  "b": [
   2.6107604565916396,
   0.47553665712223425,
   0.014409426379294012,
   0.07937605266242018,
   -0.049501367923312604,
   0.06136674306534808,
   0.08331375930087684,
   -0.040615009960818745,
   0.08625140532161767
  ],
  "shape_mean": 0.9984070567744405
 },
 "margin": {
  "b": [
   2.6209626223394413,
   0.19280370840830874,
   -0.056101297104411384,
   0.05467198147504779,
   0.08327387174359806
  ],
  "shape_mean": 0.999341953194383
 }
}
```
