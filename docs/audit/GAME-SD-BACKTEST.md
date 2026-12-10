# FIB-33 game-line SD backtest (walk-forward, football data only)

Pre-game mean: walk-forward exponentially weighted team points for/against (no betting lines). Per-game SD:
log SD = b0 + b1 log(projected total/44) + b2 dome + b3 wind>=15 mph + b4 |projected margin|/7 (pace z was tried first: b=0.002, dropped).
Test seasons 2015-2026, each fit only on earlier seasons. Lower is better for NLL, Brier and log loss; coverage targets 50% and 80%.

## total (pooled 2481 games)

| metric | flat SD | per-game SD |
|---|---|---|
| nll | 4.02796 | 4.02658 |
| strike_brier | 0.21989 | 0.21984 |
| strike_logloss | 0.63064 | 0.63052 |
| cov50 | 0.51350 | 0.51511 |
| cov80 | 0.80653 | 0.80774 |

## margin (pooled 2481 games)

| metric | flat SD | per-game SD |
|---|---|---|
| nll | 4.00193 | 4.00220 |
| strike_brier | 0.21484 | 0.21481 |
| strike_logloss | 0.61986 | 0.61978 |
| cov50 | 0.57316 | 0.57759 |
| cov80 | 0.81822 | 0.82144 |
| win_brier | 0.22510 | 0.22528 |
| win_logloss | 0.64173 | 0.64216 |

## Per season (NLL flat / per-game)

| season | n | total | margin |
|---|---|---|---|
| 2015 | 208 | 4.0131 / 4.0172 | 3.9979 / 3.9998 |
| 2016 | 208 | 3.9381 / 3.9369 | 3.9371 / 3.9403 |
| 2017 | 207 | 4.0790 / 4.0743 | 4.0292 / 4.0286 |
| 2018 | 208 | 4.0922 / 4.0826 | 4.0374 / 4.0421 |
| 2019 | 208 | 4.0453 / 4.0479 | 4.0217 / 4.0203 |
| 2020 | 208 | 4.0438 / 4.0390 | 4.0327 / 4.0316 |
| 2021 | 224 | 4.0541 / 4.0535 | 4.0838 / 4.0827 |
| 2022 | 223 | 4.0250 / 4.0261 | 3.9068 / 3.9042 |
| 2023 | 224 | 4.0332 / 4.0401 | 4.0128 / 4.0151 |
| 2024 | 224 | 3.9986 / 3.9945 | 4.0059 / 4.0049 |
| 2025 | 224 | 4.0057 / 4.0013 | 3.9949 / 3.9943 |
| 2026 | 115 | 3.9948 / 3.9916 | 3.9316 / 3.9309 |

## 2026 on our real graded predictions (shape fit on 2006-2025; level = graded SD from earlier weeks)

| line | n | metric | flat | per-game |
|---|---|---|---|---|
| total | 30 | nll | 4.09427 | 4.08835 |
| total | 30 | cov50 | 0.53333 | 0.56667 |
| total | 30 | cov80 | 0.83333 | 0.83333 |
| total | 30 | strike_brier | 0.21760 | 0.21736 |
| total | 30 | strike_logloss | 0.62572 | 0.62511 |
| margin | 30 | nll | 3.86448 | 3.86398 |
| margin | 30 | cov50 | 0.50000 | 0.53333 |
| margin | 30 | cov80 | 0.90000 | 0.93333 |
| margin | 30 | win_brier | 0.18925 | 0.19031 |
| margin | 30 | win_logloss | 0.56268 | 0.56579 |
| margin | 30 | strike_brier | 0.22155 | 0.22107 |
| margin | 30 | strike_logloss | 0.63410 | 0.63292 |

## Final coefficients (all seasons)

```
{
 "features": [
  "intercept",
  "log_total",
  "dome",
  "wind15",
  "abs_margin7"
 ],
 "pace_mean": 125.20160620866777,
 "pace_sd": 4.0388807624002006,
 "fit_seasons": [
  2006,
  2026
 ],
 "n_games": 4350,
 "total": {
  "b": [
   2.611223357132712,
   0.4680265571452843,
   0.014113775532210937,
   0.08042955899861365,
   -0.047288567076618736
  ],
  "shape_mean": 0.9984520754964701,
  "flat_sd_baseline": 13.608524488383834
 },
 "margin": {
  "b": [
   2.5934360893168837,
   0.2111628292779171,
   -0.003946364547965402,
   0.024212789376140645,
   0.048222516381182516
  ],
  "shape_mean": 1.0274530842817833,
  "flat_sd_baseline": 13.746992172675585
 }
}
```
