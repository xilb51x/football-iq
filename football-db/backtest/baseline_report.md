# Baseline football game model: walk-forward backtest (Oct 29 2026)
Football data only. No betting/market columns read into any model frame (asserted with the no_market_guard pattern; baseline.duckdb guard exit 0).

## Verdict
**No replacement.** Best new model (M3 = Elo/SRS average + rest + injury) vs current elo_pick (EP) on 2012-2025 pooled (3829 games, 299 week clusters):
- Winner accuracy +0.26 pp, 95% CI [-0.66, +1.11] pp: **not significant**.
- Brier -0.0019, CI [-0.0030, -0.0006]: **better, CI excludes zero** (about 0.9% of Brier; small).
- Margin MAE -0.038 pts, CI [-0.081, +0.009]: not significant.
- 2026 to date (106 non-tie games, 7 weeks, small n): M3 is WORSE on winners (58.5% vs EP 62.3%, CI includes zero), slightly better Brier (CI includes zero).
- Against the live published winner rule (live model + .15 Elo blend, 60/89) M3 gets 52/89. The live rule stays.
Only the probability (Brier/log loss) gain is real, and it is small. It could be used for win-probability display, not for picks. Nothing was changed in the live gate or model_flags.json.

## Method
- Data: /workspace/football/sched.csv, read with usecols-style keep list (game_id, season, game_type, week, gameday, gametime, teams, scores, location, result, total, overtime, rest, roof, qb ids); everything else dropped on load. Injuries: /workspace/r11data/inj_2009..2026.parquet (official weekly reports). Seasons 2002+ for ratings.
- M1 Elo: 538-style, MOV multiplier, carryover to 1500, HFA = mean home margin of prior 3 seasons (2.5 if none) x 25 Elo pts. K and carryover grid-tuned on 2005-2011 only: K 20, carryover 0.67. Margin = b x Elo diff, b refit on prior seasons. Totals: online offense/defense points ratings (KP 0.05), same as elo_pick.
- M2 SRS ridge: before each game date, weighted ridge on completed games in the prior 700 days, weights 0.5^(age/200 days), lambda 3 (shrink to mean), HFA column unpenalized. Totals: team offense/defense ridge (lambda 10). Tuned on 2005-2011 only.
- ENS = (M1+M2)/2 (pre-specified, no weight search).
- M3 = ENS + rest diff (clipped +-7 days) + injury features, ridge (lambda 50) on ENS residuals of seasons 2009..s-1 only, then applied to season s. Features (home minus away for margin, sum for total): previous-game starting QB Out/Doubtful, same QB Questionable, Out/Doubtful counts for OL, WR/TE, RB, DL, LB, DB.
- 2026 weights (fit 2009-2025, n 4607): margin {"rest_d": 0.145, "d_qb_out": -3.385, "d_qb_q": -1.265, "d_OL": -0.291, "d_WRTE": -0.378, "d_RB": -0.499, "d_DL": 0.138, "d_LB": -0.454, "d_DB": -0.271}; total {"s_qb_out": -1.458, "s_qb_q": -1.828, "s_OL": -0.332, "s_WRTE": -0.139, "s_RB": 0.158, "s_DL": 0.238, "s_LB": 0.242, "s_DB": 0.156}.
- Win prob for every model (incl. EP) = Phi(a x margin), a by MLE on that model's prior-season predictions.
- EP = /workspace/football/elo_pick.py elo_table() imported read-only (K .06, KP .05, carryover .67), probit added the same way.
- Eval: all completed games (REG + playoffs) 2012-2025 pooled, and 2026 weeks 1-7. Ties excluded from accuracy/Brier/log loss, kept for MAE.
- Bootstrap: 2000 paired resamples of season-week clusters; diff = model minus EP (negative Brier/MAE = better).

## Leakage checks
- Ratings: Elo updated only after a game is final; within one kickoff slot games share no team, so no rating leak (league mean total moves by 0.4% per game, negligible; elo_pick has the same order). SRS uses only games on earlier dates.
- HFA, margin scale, probit slope, rest and injury weights: fit on prior seasons only.
- Starting QB = starter of the team's previous game (not this game's actual starter).
- Injury rows: 38008 of 44036 matched rows carry date_modified; 11 dated after kickoff were dropped. 2009 and 2025-2026 rows have no timestamp: they are official final reports (published before kickoff by rule) but unverified by timestamp.
- Tuning window 2005-2011 is before every evaluated season; no parameter was chosen on 2012+.
- Guard: no_market_guard.py baseline.duckdb exit 0; assert on schedule, injuries, model input frame and predictions.

## Metrics: 2012-2025 pooled
| model | games | non_tie | acc | brier | logloss | mae | rmse | tot_mae |
|---|---|---|---|---|---|---|---|---|
| EP (elo_pick, current) | 3829 | 3816 | 0.6460 | 0.2203 | 0.6309 | 10.2836 | 13.2738 | 10.8222 |
| M1 Elo | 3829 | 3816 | 0.6418 | 0.2205 | 0.6310 | 10.3307 | 13.3110 | 10.8224 |
| M2 SRS ridge | 3829 | 3816 | 0.6431 | 0.2204 | 0.6308 | 10.3089 | 13.2835 | 10.8014 |
| ENS (M1+M2)/2 | 3829 | 3816 | 0.6478 | 0.2196 | 0.6290 | 10.2792 | 13.2569 | 10.8011 |
| M3 ENS+rest+injury | 3829 | 3816 | 0.6486 | 0.2185 | 0.6267 | 10.2459 | 13.2244 | 10.8043 |

## Metrics: 2026 to date (weeks 1-7, 107 games, small n)
| model | games | non_tie | acc | brier | logloss | mae | rmse | tot_mae |
|---|---|---|---|---|---|---|---|---|
| EP (elo_pick, current) | 107 | 106 | 0.6226 | 0.2374 | 0.6668 | 9.8598 | 12.4958 | 11.0734 |
| M1 Elo | 107 | 106 | 0.5943 | 0.2360 | 0.6630 | 9.8311 | 12.5643 | 11.0734 |
| M2 SRS ridge | 107 | 106 | 0.5566 | 0.2389 | 0.6702 | 10.0266 | 12.6132 | 11.1988 |
| ENS (M1+M2)/2 | 107 | 106 | 0.5755 | 0.2371 | 0.6660 | 9.8982 | 12.5546 | 11.1336 |
| M3 ENS+rest+injury | 107 | 106 | 0.5849 | 0.2330 | 0.6591 | 9.9212 | 12.5457 | 11.0351 |

## Bootstrap differences vs EP (current elo_pick)
| set | model | metric | diff | ci95 | excludes_zero | clusters |
|---|---|---|---|---|---|---|
| 2012-2025 pooled | M1 Elo | acc | -0.0042 | [-0.0130, +0.0046] | False | 299 |
| 2012-2025 pooled | M1 Elo | brier | +0.0001 | [-0.0012, +0.0016] | False | 299 |
| 2012-2025 pooled | M1 Elo | margin_mae | +0.0470 | [-0.0050, +0.0987] | False | 299 |
| 2012-2025 pooled | M2 SRS ridge | acc | -0.0029 | [-0.0103, +0.0046] | False | 299 |
| 2012-2025 pooled | M2 SRS ridge | brier | +0.0000 | [-0.0010, +0.0011] | False | 299 |
| 2012-2025 pooled | M2 SRS ridge | margin_mae | +0.0252 | [-0.0161, +0.0681] | False | 299 |
| 2012-2025 pooled | ENS (M1+M2)/2 | acc | +0.0018 | [-0.0048, +0.0088] | False | 299 |
| 2012-2025 pooled | ENS (M1+M2)/2 | brier | -0.0008 | [-0.0016, +0.0001] | False | 299 |
| 2012-2025 pooled | ENS (M1+M2)/2 | margin_mae | -0.0044 | [-0.0375, +0.0298] | False | 299 |
| 2012-2025 pooled | M3 ENS+rest+injury | acc | +0.0026 | [-0.0066, +0.0111] | False | 299 |
| 2012-2025 pooled | M3 ENS+rest+injury | brier | -0.0019 | [-0.0030, -0.0006] | True | 299 |
| 2012-2025 pooled | M3 ENS+rest+injury | margin_mae | -0.0377 | [-0.0811, +0.0095] | False | 299 |
| 2026 to date | M1 Elo | acc | -0.0283 | [-0.0909, +0.0288] | False | 7 |
| 2026 to date | M1 Elo | brier | -0.0014 | [-0.0083, +0.0054] | False | 7 |
| 2026 to date | M1 Elo | margin_mae | -0.0287 | [-0.2974, +0.2423] | False | 7 |
| 2026 to date | M2 SRS ridge | acc | -0.0660 | [-0.1111, -0.0189] | True | 7 |
| 2026 to date | M2 SRS ridge | brier | +0.0015 | [-0.0059, +0.0104] | False | 7 |
| 2026 to date | M2 SRS ridge | margin_mae | +0.1668 | [-0.1643, +0.4814] | False | 7 |
| 2026 to date | ENS (M1+M2)/2 | acc | -0.0472 | [-0.0943, +0.0000] | False | 7 |
| 2026 to date | ENS (M1+M2)/2 | brier | -0.0002 | [-0.0058, +0.0052] | False | 7 |
| 2026 to date | ENS (M1+M2)/2 | margin_mae | +0.0384 | [-0.1854, +0.2416] | False | 7 |
| 2026 to date | M3 ENS+rest+injury | acc | -0.0377 | [-0.0817, +0.0094] | False | 7 |
| 2026 to date | M3 ENS+rest+injury | brier | -0.0044 | [-0.0150, +0.0054] | False | 7 |
| 2026 to date | M3 ENS+rest+injury | margin_mae | +0.0614 | [-0.3055, +0.4005] | False | 7 |

## Same 89 graded 2026 games as IMPROVE_ROUND7/8 (triplet_backtest_picks_20261026.csv)
| model | games | wins | acc | margin_mae | total_mae |
|---|---|---|---|---|---|
| LIVE model (harness) | 89 | 56 | 0.6290 | 9.3890 | 11.5740 |
| LIVE + .15 Elo blend (published rule) | 89 | 60 | 0.6740 | 9.2220 | 11.5740 |
| EP (elo_pick, current) | 89 | 55 | 0.6180 | 9.3990 | 10.8370 |
| M1 Elo | 89 | 53 | 0.5960 | 9.3490 | 10.8370 |
| M2 SRS ridge | 89 | 50 | 0.5620 | 9.5220 | 10.9790 |
| ENS (M1+M2)/2 | 89 | 52 | 0.5840 | 9.4030 | 10.9060 |
| M3 ENS+rest+injury | 89 | 52 | 0.5840 | 9.3930 | 10.7830 |

Reproduces the reported live numbers (56/89 model, 60/89 with .15 Elo blend, margin MAE 9.39 / 9.22).

## Calibration, 2012-2025 pooled (home win prob buckets)
| model | bucket | n | mean_p | home_win |
|---|---|---|---|---|
| EP (elo_pick, current) | (-0.001, 0.1] | 6 | 0.0910 | 0.3330 |
| EP (elo_pick, current) | (0.1, 0.2] | 35 | 0.1710 | 0.1710 |
| EP (elo_pick, current) | (0.2, 0.3] | 188 | 0.2610 | 0.3030 |
| EP (elo_pick, current) | (0.3, 0.4] | 401 | 0.3600 | 0.3240 |
| EP (elo_pick, current) | (0.4, 0.5] | 686 | 0.4520 | 0.4260 |
| EP (elo_pick, current) | (0.5, 0.6] | 890 | 0.5500 | 0.5380 |
| EP (elo_pick, current) | (0.6, 0.7] | 807 | 0.6480 | 0.6600 |
| EP (elo_pick, current) | (0.7, 0.8] | 556 | 0.7460 | 0.7480 |
| EP (elo_pick, current) | (0.8, 0.9] | 217 | 0.8390 | 0.8290 |
| EP (elo_pick, current) | (0.9, 1.0] | 30 | 0.9190 | 0.9330 |
| M3 ENS+rest+injury | (-0.001, 0.1] | 2 | 0.0880 | 0.0000 |
| M3 ENS+rest+injury | (0.1, 0.2] | 46 | 0.1620 | 0.2610 |
| M3 ENS+rest+injury | (0.2, 0.3] | 204 | 0.2580 | 0.2840 |
| M3 ENS+rest+injury | (0.3, 0.4] | 430 | 0.3580 | 0.3300 |
| M3 ENS+rest+injury | (0.4, 0.5] | 666 | 0.4520 | 0.4290 |
| M3 ENS+rest+injury | (0.5, 0.6] | 816 | 0.5480 | 0.5260 |
| M3 ENS+rest+injury | (0.6, 0.7] | 804 | 0.6460 | 0.6690 |
| M3 ENS+rest+injury | (0.7, 0.8] | 560 | 0.7460 | 0.7430 |
| M3 ENS+rest+injury | (0.8, 0.9] | 255 | 0.8370 | 0.8240 |
| M3 ENS+rest+injury | (0.9, 1.0] | 33 | 0.9200 | 0.9700 |

Both are well calibrated in the 0.2-0.9 range; extreme buckets are tiny.

## Comparison to existing numbers
- IMPROVE_ROUND5 history baseline (eval 2015-2026 wk6, n 3121): margin MAE 10.16, total MAE 10.79. Here 2012-2025: EP 10.28 / 10.82, M3 10.25 / 10.80 (different years, same ballpark).
- record_check: the only record_check is /workspace/betting/tools/record_check.py, a Kalshi-leg calibration check (betting side). It has no game winner or margin numbers, so it is not comparable and was not used.
- Winner/margin "current" = live published rule 60/89 (.674), margin MAE 9.22 (IMPROVE_ROUND8, model_flags winner_elo_blend w .15).

## Caveats
- Gains are small; NFL game outcomes are noisy (margin SD about 13). 14 seasons give about +-0.9 pp CI on accuracy, so small accuracy edges cannot be detected.
- Injury features are a proxy: starter status is known only for QB (previous-game starter); other groups count all Out/Doubtful players, not starters (no historical snap counts on the box; snaps.csv is 2026 only). Players on IR are not on reports, so long absences are already in ratings.
- 2026: 7 weeks, 106 non-tie games, 7 clusters; any 2026 number is weak evidence.
- EP's totals and M1 totals use the same algorithm, so total MAE is nearly identical.
- EP has no native win probability; its Brier uses the same walk-forward probit added here, so the Brier edge is vs that conversion.
- The live harness model itself has no history before 2026 here, so it can only be compared on the 89 games.

## Files
baseline.py, make_report.py, README.md, predictions.parquet/.csv (per game, no betting columns), metrics.csv, bootstrap.csv, calibration.csv, live_89.csv, run_info.json, baseline.duckdb (all in /workspace/football-db/backtest/).
