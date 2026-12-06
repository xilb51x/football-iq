# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-06 19:24 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), and for the upcoming week the current Out/Doubtful report plus suspensions when nflverse has no rows yet; not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 353 | 0.0% | 21 / 31.1 / 42 | 0.64 | 0.6% | 1.36 | 0.873 | 0.915 |
| pass att (held-out) | 1948 | 0.0% | 21 / 31.1 / 42 | 0.64 | 0.5% | 1.36 | 0.873 | 0.901 |
| completions (2026) | 353 | 0.0% | 13 / 19.9 / 27 | 0.61 | 0.3% | 1.38 | 0.867 | 0.901 |
| completions (held-out) | 1948 | 0.0% | 13 / 19.9 / 27 | 0.61 | 0.5% | 1.39 | 0.873 | 0.899 |
| pass yds (2026) | 353 | 0.0% | 135 / 224.0 / 315 | 0.57 | 1.1% | 1.43 | 0.875 | 0.881 |
| pass yds (held-out) | 1948 | 0.0% | 135 / 224.0 / 315 | 0.57 | 1.0% | 1.43 | 0.864 | 0.894 |
| pass TDs (2026) | 353 | 0.0% | 0 / 1.4 / 3 | 0.06 | 91.8% | 2.08 | 0.992 | 0.946 |
| pass TDs (held-out) | 1948 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.3% | 2.11 | 0.994 | 0.943 |
| INTs (2026) | 353 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.64 | 1.000 | 0.946 |
| INTs (held-out) | 1948 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.926 |
| rush att (2026) | 596 | 0.0% | 5 / 11.3 / 18 | 0.48 | 10.6% | 1.53 | 0.894 | 0.876 |
| rush att (held-out) | 3271 | 0.0% | 5 / 11.3 / 18 | 0.46 | 10.3% | 1.55 | 0.903 | 0.889 |
| rush yds (2026) | 596 | 0.0% | 10 / 46.8 / 85 | 0.29 | 29.5% | 1.75 | 0.879 | 0.866 |
| rush yds (held-out) | 3271 | 0.0% | 10 / 46.8 / 85 | 0.27 | 32.7% | 1.78 | 0.904 | 0.878 |
| receptions (2026) | 1744 | 0.0% | 1 / 3.0 / 6 | 0.25 | 45.8% | 1.78 | 0.954 | 0.920 |
| receptions (held-out) | 9771 | 0.0% | 1 / 3.0 / 6 | 0.25 | 44.5% | 1.77 | 0.955 | 0.926 |
| rec yds (2026) | 1744 | 0.0% | 0 / 33.5 / 65 | 0.18 | 54.6% | 1.91 | 0.919 | 0.860 |
| rec yds (held-out) | 9771 | 0.0% | 0 / 33.5 / 65 | 0.19 | 52.8% | 1.90 | 0.917 | 0.876 |
| rush+rec yds (2026) | 596 | 0.0% | 20 / 58.7 / 105 | 0.35 | 19.5% | 1.67 | 0.894 | 0.851 |
| rush+rec yds (held-out) | 3271 | 0.0% | 20 / 58.7 / 105 | 0.34 | 20.8% | 1.68 | 0.899 | 0.878 |
| team points (2026) | 360 | 0.0% | 12 / 23.2 / 35 | 0.49 | 0.3% | 1.51 | 0.894 | 0.900 |
| team points (held-out) | 1992 | 0.0% | 12 / 23.2 / 35 | 0.49 | 1.6% | 1.51 | 0.888 | 0.886 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 353 | 7.58 -> 7.77 | 0.856 -> 0.873 | 0.72 -> 0.68 | 0.0% -> 0.0% | 0.499 -> 0.510 | 0.850 -> 0.884 | 1.28 -> 1.34 |
| pass att (held-out) | 1948 | 7.56 -> 7.62 | 0.842 -> 0.861 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.503 -> 0.506 | 0.861 -> 0.879 | 1.28 -> 1.33 |
| completions (2026) | 353 | 5.27 -> 5.31 | 0.878 -> 0.878 | 0.67 -> 0.64 | 0.0% -> 0.0% | 0.527 -> 0.521 | 0.850 -> 0.881 | 1.29 -> 1.36 |
| completions (held-out) | 1948 | 5.29 -> 5.32 | 0.860 -> 0.867 | 0.66 -> 0.63 | 0.0% -> 0.0% | 0.529 -> 0.528 | 0.853 -> 0.882 | 1.29 -> 1.36 |
| pass yds (2026) | 353 | 63.57 -> 64.74 | 0.870 -> 0.875 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.510 -> 0.527 | 0.924 -> 0.870 | 1.52 -> 1.40 |
| pass yds (held-out) | 1948 | 64.95 -> 64.92 | 0.860 -> 0.850 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.492 -> 0.491 | 0.932 -> 0.871 | 1.52 -> 1.40 |
| pass TDs (2026) | 353 | 0.91 -> 0.91 | 0.915 -> 0.975 | 0.34 -> 0.10 | 51.6% -> 86.1% | 0.618 -> 0.635 | 0.870 -> 0.938 | 1.61 -> 2.06 |
| pass TDs (held-out) | 1948 | 0.92 -> 0.92 | 0.916 -> 0.973 | 0.33 -> 0.11 | 54.7% -> 84.1% | 0.612 -> 0.628 | 0.870 -> 0.930 | 1.61 -> 2.01 |
| INTs (2026) | 353 | 0.65 -> 0.65 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.9% -> 100.0% | 0.714 -> 0.680 | 0.901 -> 0.952 | 1.89 -> 2.77 |
| INTs (held-out) | 1948 | 0.69 -> 0.70 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.8% -> 100.0% | 0.684 -> 0.649 | 0.876 -> 0.937 | 1.87 -> 2.81 |
| rush att (2026) | 596 | 4.44 -> 4.52 | 0.898 -> 0.893 | 0.47 -> 0.49 | 0.0% -> 0.0% | 0.487 -> 0.482 | 0.872 -> 0.891 | 1.53 -> 1.58 |
| rush att (held-out) | 3271 | 4.34 -> 4.35 | 0.876 -> 0.887 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.478 -> 0.485 | 0.889 -> 0.895 | 1.53 -> 1.58 |
| rush yds (2026) | 596 | 26.24 -> 26.25 | 0.716 -> 0.851 | 0.50 -> 0.34 | 0.0% -> 2.2% | 0.414 -> 0.408 | 0.883 -> 0.886 | 1.77 -> 1.85 |
| rush yds (held-out) | 3271 | 25.73 -> 25.61 | 0.736 -> 0.865 | 0.50 -> 0.32 | 0.0% -> 2.8% | 0.423 -> 0.426 | 0.885 -> 0.884 | 1.77 -> 1.81 |
| receptions (2026) | 1744 | 1.68 -> 1.68 | 0.940 -> 0.939 | 0.29 -> 0.27 | 34.0% -> 33.9% | 0.530 -> 0.537 | 0.919 -> 0.904 | 1.80 -> 1.75 |
| receptions (held-out) | 9771 | 1.69 -> 1.69 | 0.939 -> 0.947 | 0.30 -> 0.26 | 32.0% -> 33.8% | 0.514 -> 0.517 | 0.926 -> 0.916 | 1.80 -> 1.75 |
| rec yds (2026) | 1744 | 23.52 -> 23.50 | 0.826 -> 0.911 | 0.34 -> 0.17 | 28.1% -> 41.1% | 0.412 -> 0.419 | 0.929 -> 0.864 | 2.33 -> 1.95 |
| rec yds (held-out) | 9771 | 23.26 -> 23.23 | 0.828 -> 0.918 | 0.34 -> 0.18 | 27.6% -> 39.8% | 0.407 -> 0.410 | 0.940 -> 0.876 | 2.32 -> 1.94 |
| rush+rec yds (2026) | 596 | 29.88 -> 29.98 | 0.653 -> 0.864 | 0.69 -> 0.40 | 0.0% -> 0.3% | 0.446 -> 0.438 | 0.871 -> 0.866 | 1.67 -> 1.75 |
| rush+rec yds (held-out) | 3271 | 29.70 -> 29.72 | 0.648 -> 0.866 | 0.69 -> 0.39 | 0.0% -> 0.2% | 0.433 -> 0.431 | 0.882 -> 0.876 | 1.67 -> 1.72 |
| team points (2026) | 360 | 8.06 -> 7.87 | 0.892 -> 0.886 | 0.50 -> 0.52 | 0.0% -> 0.0% | 0.531 -> 0.519 | 0.842 -> 0.883 | 1.45 -> 1.55 |
| team points (held-out) | 1992 | 7.86 -> 7.76 | 0.889 -> 0.885 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.513 -> 0.518 | 0.849 -> 0.872 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.001c / +0.000 | -0.002c / +0.000 | -0.010c / +0.000 | -0.007c / +0.000 | -0.003c / +0.000 | +0.013c / +0.000 | +0.014c / +0.000 | +0.000c / +0.000 | -0.009c / +0.000 | +0.012c / +0.000 | -0.006c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.003c / +0.000 | +0.001c / +0.000 | -0.004c / +0.000 | -0.007c / +0.000 | -0.039c / +0.000 | +0.006c / +0.000 | +0.003c / +0.000 | -0.010c / +0.000 | -0.006c / +0.000 | +0.004c / +0.000 | -0.003c / +0.000 |
| QB career wind split | wind_split | pbp | +0.005c / +0.000 | +0.008c / +0.000 | +0.007c / +0.000 | +0.006c / +0.000 | +0.012c / +0.000 | -0.007c / +0.000 | -0.009c / +0.000 | +0.008c / +0.000 | +0.010c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.010s / +0.001 | +0.010s / +0.000 | -0.013s / -0.002 | +0.017s / +0.000 | +0.013 / +0.000 | -0.011s / -0.007 | -0.027s / -0.020 | +0.016s / +0.000 | -0.007s / -0.001 | -0.020s / -0.008 | -0.005c / +0.000 |
| Lead/trail role split | state_split | pbp | -0.002c / +0.000 | -0.006c / +0.000 | -0.010c / +0.000 | -0.005c / +0.000 | +0.012c / +0.000 | +0.009c / +0.000 | +0.018c / +0.000 | -0.006c / +0.000 | -0.009c / +0.000 | +0.016c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | -0.002s / -0.011 | -0.004s / -0.008 | -0.018s / +0.010 | -0.060s / +0.000 | +0.026s / -0.001 | +0.008s / -0.001 | +0.002 / -0.011 | +0.010s / -0.000 | -0.006s / -0.001 | -0.006s / -0.002 | -0.089c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.001 / -0.002 | +0.001 / -0.000 | -0.001s / -0.004 | +0.018s / -0.000 | -0.015s / -0.000 | -0.009 / +0.001 | -0.006s / +0.001 | -0.001s / -0.000 | +0.002 / +0.000 | -0.005s / -0.002 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.007s / -0.000 | +0.012s / -0.000 | +0.010 / +0.002 | -0.000s / -0.000 | +0.001s / -0.000 | -0.004s / +0.000 | -0.003s / +0.000 | +0.016s / -0.000 | +0.008s / +0.000 | -0.003 / +0.022 | -0.004s / -0.000 |
| Referee crew tendencies | ref_plays | pbp | +0.000s / -0.001 | -0.000s / -0.000 | -0.007s / -0.003 | -0.010s / -0.000 | -0.044s / -0.000 | -0.014s / -0.001 | -0.022s / -0.004 | +0.003 / +0.000 | +0.003 / +0.011 | -0.013s / -0.008 | -0.014 / +0.005 |
| Seconds per play (pace) | pace | pbp | +0.004c / +0.000 | -0.004c / +0.000 | +0.000c / +0.000 | -0.000c / +0.000 | +0.004c / +0.000 | +0.001c / +0.000 | +0.007c / +0.000 | -0.007c / +0.000 | +0.000c / +0.000 | +0.010c / +0.000 | +0.005c / +0.000 |
| OL continuity | ol_cont | pbp | +0.000s / -0.001 | -0.004s / -0.001 | -0.003s / +0.009 | +0.012s / -0.000 | +0.006s / +0.000 | +0.022s / +0.000 | +0.024s / -0.003 | +0.007s / -0.000 | +0.012s / -0.006 | +0.024s / -0.009 | +0.009s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.003s / -0.002 | -0.000s / -0.001 | +0.000s / -0.012 | +0.016s / -0.000 | -0.017s / +0.000 | +0.007s / +0.000 | +0.012s / -0.001 | -0.004 / +0.000 | -0.006 / +0.012 | +0.011s / -0.005 | +0.004s / -0.000 |
| Pass rate over expected (PROE) | proe | pbp | -0.026c / +0.000 | -0.026c / +0.000 | -0.029c / +0.000 | -0.026c / +0.000 | +0.006c / +0.000 | +0.038c / +0.000 | +0.052c / +0.000 | -0.022c / +0.000 | -0.018c / +0.000 | +0.033c / +0.000 | +0.004c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.003s / -0.001 | +0.005s / -0.000 | +0.028 / +0.187 | +0.006s / -0.000 | +0.004s / +0.000 | -0.015s / -0.000 | +0.007 / +0.004 | +0.014s / -0.000 | +0.034s / -0.001 | +0.016s / +0.003 | +0.036 / +0.035 |
| Opponent pass/run defense | opp_run | pbp | +0.009 / +0.002 | +0.001 / -0.005 | +0.012 / -0.014 | +0.025 / +0.000 | +0.001s / +0.000 | +0.008 / +0.010 | +0.034 / +0.083 | -0.007s / -0.001 | -0.003s / -0.003 | +0.025 / +0.099 | +0.016s / +0.001 |
| Opponent points allowed | opp_pts | pbp | -0.007 / +0.002 | -0.006 / +0.001 | -0.002 / +0.017 | +0.000s / -0.000 | -0.070 / +0.002 | +0.012s / -0.000 | +0.021 / +0.024 | -0.013 / +0.000 | -0.004 / +0.003 | +0.016 / +0.035 | +0.042c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.005s / -0.001 | +0.008s / -0.001 | +0.006s / -0.006 | +0.011s / -0.000 | -0.021s / +0.000 | +0.008s / +0.000 | +0.022s / -0.004 | -0.000s / -0.000 | +0.002s / -0.001 | +0.027 / +0.020 | +0.009s / -0.001 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.013s / +0.002 | +0.005s / +0.000 | +0.006s / -0.003 | -0.027 / +0.001 | +0.016s / -0.000 | -0.008s / +0.000 | -0.023 / +0.034 | -0.000s / +0.000 | +0.002s / +0.000 | -0.011 / +0.016 | -0.033 / +0.034 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.010s / -0.000 | +0.009s / -0.000 | +0.004s / -0.000 | +0.001s / -0.000 | -0.009s / -0.011 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | +0.000s / -0.001 | +0.000s / -0.000 | +0.002s / +0.002 | +0.021 / +0.002 | +0.045s / -0.000 | +0.007s / +0.000 | +0.016 / +0.030 | -0.010s / -0.001 | -0.008s / -0.018 | +0.012 / +0.021 | +0.003s / +0.001 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.022s / -0.003 | -0.026s / -0.001 | -0.025s / -0.038 | -0.030s / +0.000 | -0.066 / +0.001 | +0.010s / -0.000 | +0.005s / -0.004 | -0.003s / -0.000 | +0.000s / +0.001 | +0.008s / -0.000 | -0.009s / -0.001 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.005s / -0.001 | -0.003s / -0.001 | -0.003s / -0.005 | +0.018s / +0.000 | -0.005s / -0.000 | +0.005s / +0.000 | -0.003 / -0.008 | -0.002s / +0.000 | -0.005s / -0.004 | -0.002 / -0.006 | +0.001 / +0.001 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.008s / +0.000 | -0.009s / +0.000 | -0.015 / +0.040 | -0.010s / -0.000 | -0.032s / -0.000 | +0.019 / +0.003 | +0.020 / +0.029 | -0.002s / -0.000 | +0.000s / -0.000 | +0.013s / -0.004 | -0.006s / +0.001 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.013c / +0.000 | +0.010c / +0.000 | +0.011c / +0.000 | -0.016c / +0.000 | -0.020c / +0.000 | -0.015c / +0.000 | -0.034c / +0.000 | +0.016c / +0.000 | +0.012c / +0.000 | -0.030c / +0.000 | -0.004c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.017s / -0.000 | +0.020s / +0.001 | +0.011s / -0.011 | +0.046s / +0.000 | -0.008 / +0.000 | +0.009 / +0.002 | +0.006s / -0.002 | +0.011s / +0.000 | +0.003s / +0.001 | +0.001s / +0.002 | +0.013 / +0.008 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.010s / -0.003 | -0.009s / +0.001 | -0.008s / +0.001 | -0.008s / -0.000 | -0.059s / +0.000 | +0.002s / -0.000 | +0.003s / -0.004 | -0.014s / +0.000 | -0.016s / -0.000 | -0.001s / -0.000 | -0.005s / -0.001 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.005s / -0.001 | +0.010s / -0.000 | +0.002s / -0.009 | +0.004s / -0.000 | +0.048s / -0.000 | +0.005s / -0.001 | +0.008 / -0.009 | -0.007s / -0.000 | -0.018s / -0.004 | -0.006 / -0.034 | -0.032 / +0.026 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | -0.000s / -0.003 | -0.014s / -0.000 | -0.007s / -0.003 | -0.008s / -0.000 | +0.000s / -0.000 | +0.014s / -0.000 | +0.029s / +0.005 | +0.019s / -0.001 | +0.021 / +0.017 | +0.026s / +0.002 | +0.010 / +0.003 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.004s / -0.001 | +0.010s / -0.002 | +0.001s / +0.002 | -0.028s / +0.000 | +0.032s / -0.000 | -0.005s / -0.000 | -0.009s / -0.001 | +0.007s / +0.000 | +0.021s / +0.001 | +0.002s / +0.001 | +0.018s / -0.002 |
| Head-to-head vs this opponent | h2h | pbp | -0.000s / -0.001 | +0.004s / -0.001 | +0.007s / -0.006 | -0.032s / -0.001 | -0.006s / -0.000 | -0.003s / -0.000 | -0.025s / +0.000 | -0.006s / +0.000 | -0.010s / +0.001 | -0.026 / +0.030 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.001s / +0.000 | -0.005s / -0.000 | +0.005s / -0.003 | -0.009s / -0.000 | -0.015s / +0.000 | -0.002s / -0.000 | -0.003s / -0.000 | -0.000s / -0.000 | +0.008s / -0.000 | -0.006s / -0.010 | -0.003 / +0.005 |
| Situational spots | lookahead | pbp | -0.003s / -0.000 | -0.007s / +0.000 | -0.005s / -0.004 | -0.003s / -0.000 | -0.011s / -0.000 | -0.010s / -0.000 | -0.004s / -0.001 | -0.007s / -0.000 | -0.000s / -0.000 | -0.001s / -0.001 | -0.009 / -0.004 |
| Situational spots | revenge | pbp | -0.008 / +0.000 | -0.009 / -0.003 | -0.012s / -0.007 | -0.020s / -0.000 | +0.011s / +0.000 | -0.001s / -0.001 | +0.011s / -0.000 | +0.003s / -0.000 | -0.002s / -0.001 | +0.005 / +0.001 | +0.009s / +0.001 |
| Situational spots | hotseat | pbp | -0.008s / +0.001 | -0.006s / +0.000 | -0.006s / +0.001 | -0.011s / -0.000 | -0.010s / -0.000 | +0.002s / +0.000 | -0.002 / +0.012 | -0.002s / -0.000 | +0.001s / -0.000 | +0.000 / +0.021 | -0.006s / -0.001 |
| Stadium kicking factor | kick_stadium | pbp | +0.003s / -0.001 | +0.004s / -0.000 | +0.013 / +0.094 | +0.028s / -0.000 | +0.001s / -0.000 | -0.014s / -0.002 | -0.014s / -0.005 | +0.000s / -0.000 | +0.012s / -0.000 | -0.010 / -0.008 | +0.021 / +0.013 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.001s / -0.000 | +0.005s / +0.001 | -0.038 / +0.004 | -0.042 / +0.062 | -0.017s / -0.001 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.018 / -0.007 | +0.018s / -0.001 | +0.024s / +0.000 | +0.026s / +0.000 | +0.025s / -0.000 | -0.007s / +0.000 | -0.010s / -0.000 | +0.001 / +0.000 | +0.001 / +0.000 | -0.008 / +0.006 | +0.009s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.001s / -0.002 | -0.001s / -0.001 | +0.002s / -0.003 | -0.028s / +0.000 | -0.019s / -0.000 | -0.008 / -0.001 | -0.002s / -0.002 | -0.001s / +0.000 | +0.004s / -0.000 | -0.002s / -0.001 | +0.004 / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.002s / -0.001 | -0.001s / -0.000 | +0.001s / -0.029 | +0.021s / +0.000 | +0.010s / -0.000 | +0.006s / -0.000 | -0.001s / -0.006 | +0.007s / -0.000 | +0.010 / +0.008 | -0.010s / -0.042 | -0.000s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | +0.000s / -0.000 | +0.002s / +0.000 | +0.002s / +0.002 | -0.024s / -0.000 | -0.006s / -0.000 | +0.004s / -0.001 | +0.007s / -0.006 | -0.004 / -0.000 | -0.012s / -0.004 | +0.004 / -0.003 | -0.000s / -0.002 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.005s / -0.000 | +0.008 / -0.002 | +0.008 / +0.017 | +0.017s / -0.000 | +0.029 / +0.000 | +0.004s / -0.000 | +0.006s / -0.002 | +0.006s / -0.000 | +0.008 / -0.000 | +0.006s / -0.006 | -0.010s / +0.001 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.019 / +0.010 | -0.011s / -0.000 | -0.002s / -0.006 | +0.038 / +0.000 | -0.041 / +0.001 | +0.005s / -0.000 | -0.021s / -0.010 | -0.011 / +0.000 | -0.004 / +0.012 | -0.020s / -0.023 | +0.011s / -0.000 |
| Precipitation | precip | pbp | -0.001c / +0.000 | -0.014c / +0.000 | -0.019c / +0.000 | -0.029c / +0.000 | -0.004c / +0.000 | +0.005c / +0.000 | +0.002c / +0.000 | -0.025c / +0.000 | -0.031c / +0.000 | -0.000c / +0.000 | -0.032c / +0.000 |
| NGS rushing and receiving tracking | ngs_ryoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.030 / +0.002 | -0.013 / +0.009 | +0.003s / -0.000 | +0.005s / -0.001 | -0.008 / -0.010 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_box8 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.003s / -0.000 | -0.005s / -0.006 | +0.002s / -0.000 | +0.005s / -0.000 | +0.001s / -0.004 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_ttlos | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.017s / +0.000 | -0.013s / +0.005 | -0.000s / -0.000 | +0.001s / -0.001 | -0.016 / +0.025 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_sep | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.015 / +0.002 | +0.014 / +0.010 | -0.003s / +0.000 | -0.004s / -0.000 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_cush | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.013 / +0.002 | +0.013 / +0.009 | -0.006s / -0.000 | +0.001s / -0.000 | +0.003s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_yacoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.033s / -0.001 | +0.031s / -0.007 | +0.023 / +0.000 | +0.004s / -0.002 | +0.016 / -0.021 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_aysh | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002 / +0.001 | -0.002 / +0.002 | +0.002s / -0.000 | -0.000s / -0.001 | +0.003s / -0.002 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_pbwr | partial-data | +0.002s / -0.002 | +0.000 / +0.001 | -0.002s / -0.011 | -0.004s / -0.000 | +0.028s / -0.000 | +0.008s / -0.000 | +0.012s / -0.002 | -0.002 / +0.000 | -0.002 / +0.002 | +0.002s / -0.003 | +0.007s / -0.001 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_rbwr | partial-data | -0.009s / -0.003 | -0.012s / -0.001 | -0.017 / +0.088 | -0.020 / +0.000 | -0.002s / -0.000 | -0.001s / -0.005 | -0.000s / -0.011 | -0.005 / +0.000 | -0.008 / +0.001 | -0.004s / -0.010 | -0.003s / -0.005 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_prwr | partial-data | +0.005s / -0.002 | +0.004s / -0.001 | -0.005s / -0.002 | +0.008 / +0.000 | +0.023 / +0.000 | -0.017s / -0.000 | -0.028s / -0.001 | -0.004s / -0.000 | -0.008s / -0.001 | -0.020s / -0.012 | -0.013s / -0.001 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_rswr | partial-data | +0.003s / -0.001 | +0.005s / -0.002 | +0.010s / +0.001 | -0.035 / +0.001 | -0.021 / +0.000 | -0.001s / -0.003 | -0.008 / +0.011 | -0.007 / +0.000 | -0.001s / -0.001 | -0.016 / +0.021 | -0.004 / +0.001 |
| Havoc, NGS pass rush, base front and situational splits | opp_havoc | partial-data | -0.010s / -0.003 | -0.014s / -0.000 | -0.004 / +0.002 | -0.018s / +0.000 | +0.017s / -0.000 | +0.013s / +0.000 | +0.033s / -0.003 | -0.010 / +0.000 | -0.011s / -0.001 | +0.019s / -0.001 | -0.009s / -0.002 |
| Havoc, NGS pass rush, base front and situational splits | opp_blitz_ngs | partial-data | +0.016 / -0.001 | +0.020s / -0.003 | +0.021 / +0.095 | +0.028s / -0.000 | +0.007s / +0.000 | -0.017s / -0.000 | -0.015s / -0.002 | +0.018 / +0.002 | +0.016 / +0.003 | -0.008s / -0.002 | +0.006 / +0.003 |
| Havoc, NGS pass rush, base front and situational splits | opp_qbsep | partial-data | +0.006s / -0.002 | +0.006s / -0.000 | +0.006s / +0.002 | -0.010s / -0.000 | -0.019s / +0.000 | +0.009s / -0.001 | +0.015 / +0.019 | +0.008s / -0.000 | -0.001s / -0.000 | +0.008s / +0.003 | +0.005 / +0.009 |
| Havoc, NGS pass rush, base front and situational splits | opp_front34 | partial-data | -0.003s / -0.005 | -0.005 / -0.000 | -0.008s / -0.012 | -0.003s / -0.000 | +0.027s / -0.000 | -0.000s / -0.007 | +0.001s / -0.023 | -0.007 / +0.000 | -0.006s / -0.003 | +0.002s / -0.020 | +0.006 / +0.001 |
| Havoc, NGS pass rush, base front and situational splits | sit_third | partial-data | +0.000s / +0.000 | -0.006s / +0.002 | -0.005s / +0.009 | -0.045s / +0.000 | -0.012s / +0.000 | -0.038s / -0.003 | -0.050s / -0.005 | -0.006s / +0.000 | -0.001 / +0.000 | -0.037 / +0.004 | -0.020 / +0.029 |
| Havoc, NGS pass rush, base front and situational splits | sit_rz | partial-data | +0.002s / -0.002 | -0.006s / +0.000 | -0.000s / -0.008 | -0.007s / -0.000 | +0.014s / +0.000 | -0.001 / +0.000 | +0.005 / +0.002 | +0.002s / -0.000 | +0.007s / -0.002 | +0.014s / +0.004 | -0.008 / +0.002 |
| Havoc, NGS pass rush, base front and situational splits | pu_3d_oe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.019s / +0.001 | +0.027 / +0.008 | +0.006s / -0.000 | -0.003s / +0.001 | +0.022 / +0.006 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_rz_td | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.009 / +0.001 | +0.007s / -0.000 | +0.006s / -0.001 | +0.005s / -0.011 | +0.010 / +0.003 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers11 | partial-data | -0.008s / -0.002 | -0.009 / +0.001 | +0.002s / -0.054 | +0.025 / +0.000 | -0.036s / -0.000 | +0.005s / -0.000 | +0.000s / -0.011 | -0.011s / -0.000 | -0.009s / -0.004 | +0.001s / -0.015 | +0.026 / +0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers12 | partial-data | -0.010s / -0.001 | -0.009s / -0.000 | -0.001s / -0.039 | +0.007s / -0.000 | -0.037s / -0.000 | -0.005s / -0.002 | -0.003s / -0.011 | -0.010s / -0.000 | -0.008s / -0.005 | -0.002s / -0.012 | +0.021s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers21 | partial-data | -0.011s / -0.004 | -0.005s / -0.003 | +0.002s / -0.010 | +0.012 / +0.000 | -0.036s / -0.000 | +0.009s / -0.003 | +0.000s / -0.001 | -0.010s / -0.000 | -0.015s / -0.008 | +0.006s / -0.004 | +0.022 / +0.009 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_man | partial-data | +0.001s / -0.002 | -0.006s / +0.000 | +0.009s / +0.004 | +0.016s / -0.000 | -0.051s / +0.000 | -0.017s / -0.001 | -0.010s / -0.001 | -0.011s / +0.000 | +0.002s / -0.001 | -0.018s / -0.005 | +0.010s / -0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov3 | partial-data | -0.002s / -0.000 | -0.002s / -0.001 | +0.010s / -0.002 | +0.008s / -0.000 | -0.042s / -0.000 | +0.004 / +0.000 | +0.008s / -0.002 | -0.005s / -0.000 | +0.001s / +0.000 | +0.000s / -0.008 | +0.022 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov4 | partial-data | -0.009s / +0.001 | -0.015 / +0.005 | -0.020 / +0.227 | -0.003s / -0.000 | -0.021s / -0.000 | -0.009s / +0.000 | -0.005 / +0.003 | -0.010s / -0.000 | -0.018 / +0.009 | -0.012 / +0.007 | -0.007s / -0.007 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_rush5 | partial-data | +0.007 / +0.007 | +0.003 / -0.002 | +0.005 / -0.023 | -0.019 / +0.000 | +0.001s / -0.000 | -0.018 / +0.008 | -0.019 / +0.038 | +0.006s / +0.000 | +0.000s / -0.001 | -0.015 / +0.054 | -0.019 / +0.014 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers13 | partial-data | +0.000s / -0.002 | +0.000s / -0.002 | -0.001s / -0.007 | -0.007s / -0.000 | -0.002s / -0.000 | -0.011s / -0.001 | -0.009s / -0.010 | -0.005 / +0.000 | -0.008s / -0.001 | -0.007s / -0.003 | +0.009s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers22 | partial-data | +0.001s / -0.002 | -0.007s / -0.004 | -0.001s / -0.038 | -0.029s / -0.000 | -0.032 / +0.000 | -0.020 / +0.008 | -0.038 / +0.045 | -0.004s / -0.000 | +0.001s / -0.002 | -0.039 / +0.023 | -0.010s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2te | partial-data | -0.001s / -0.003 | +0.001s / -0.001 | -0.003 / +0.042 | -0.018s / -0.001 | +0.008 / +0.000 | +0.000s / -0.000 | +0.006s / -0.002 | -0.002s / -0.000 | -0.003 / +0.012 | -0.005s / -0.004 | -0.010s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2rb | partial-data | +0.001s / -0.001 | -0.001 / +0.003 | -0.002s / -0.026 | +0.030 / +0.000 | +0.022s / -0.000 | -0.009 / +0.001 | -0.006s / -0.001 | -0.006s / -0.000 | -0.006s / -0.004 | +0.001s / -0.005 | +0.007s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_3wr | partial-data | +0.005s / -0.003 | -0.001s / -0.001 | -0.015s / -0.048 | -0.038s / -0.000 | +0.025 / +0.000 | -0.028s / -0.001 | -0.026 / +0.011 | -0.007 / +0.000 | -0.018 / +0.020 | -0.034s / -0.003 | -0.011s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_zone | partial-data | +0.018s / -0.005 | +0.022 / -0.000 | +0.018s / -0.024 | +0.004s / -0.000 | -0.025s / -0.000 | -0.024 / +0.002 | -0.030 / -0.000 | +0.006 / +0.000 | +0.006 / +0.003 | -0.022s / -0.003 | +0.011 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_closed | partial-data | +0.011s / -0.000 | +0.012 / +0.001 | +0.005 / +0.020 | -0.009 / +0.000 | +0.063s / -0.000 | -0.007 / +0.004 | -0.006 / +0.015 | +0.017 / +0.000 | +0.015 / +0.001 | +0.002 / +0.005 | -0.000s / -0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_open | partial-data | +0.001 / +0.003 | -0.000 / +0.002 | -0.004 / +0.078 | -0.017s / -0.000 | +0.040s / -0.000 | +0.006s / -0.000 | +0.005s / -0.007 | +0.014 / +0.001 | +0.011 / +0.003 | -0.003s / -0.030 | -0.006s / -0.001 |

## Band quantiles (fixed, never refit)

- every stat: floor q 0.1, ceiling q 0.9

## Source probes (stage 2 inputs)

- ngs_passing: available ([2023, 2024, 2025, 2026])
- pbp_participation_2021: available (2949474)
- pfr_advstats_rush_2021: available (45640)
- pbp_participation_2022: available (2941018)
- pfr_advstats_rush_2022: available (45757)
- pbp_participation_2023: available (4700238)
- pfr_advstats_rush_2023: available (45384)
- pbp_participation_2024: available (4644767)
- pfr_advstats_rush_2024: available (42939)
- pbp_participation_2025: available (4741443)
- pfr_advstats_rush_2025: available (43492)
- pbp_participation_2026: NOT available (HTTP Error 404: Not Found)
- pfr_advstats_rush_2026: available (31662)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (501910)
- ftn_charting_2023: available (567781)
- ftn_charting_2024: available (563180)
- ftn_charting_2025: available (556492)
- ftn_charting_2026: available (368359)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (23182)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (111964)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (3849425)
- free:nflverse_ngs_rush: available (None)
- free:nflverse_ngs_rec: available (None)
- free:sdv_adv_defensive_2021: available (None)
- free:sdv_adv_defensive_2022: available (None)
- free:sdv_adv_defensive_2023: available (None)
- free:sdv_adv_defensive_2024: available (None)
- free:sdv_adv_defensive_2025: available (None)
- free:sdv_adv_defensive_2026: available (None)
- free:sdv_adv_situational_2021: available (None)
- free:sdv_adv_situational_2022: available (None)
- free:sdv_adv_situational_2023: available (None)
- free:sdv_adv_situational_2024: available (None)
- free:sdv_adv_situational_2025: available (None)
- free:sdv_adv_situational_2026: available (None)
- free:sdv_pass_rushers_2021: available (None)
- free:sdv_pass_rushers_2022: available (None)
- free:sdv_pass_rushers_2023: available (None)
- free:sdv_pass_rushers_2024: available (None)
- free:sdv_pass_rushers_2025: available (None)
- free:sdv_pass_rushers_2026: available (None)
- free:sdv_adv_player_usage_2021: available (None)
- free:sdv_adv_player_usage_2022: available (None)
- free:sdv_adv_player_usage_2023: available (None)
- free:sdv_adv_player_usage_2024: available (None)
- free:sdv_adv_player_usage_2025: available (None)
- free:sdv_adv_player_usage_2026: available (None)
- free:sdv_depthcharts_2026: available (None)
- free:sdv_team_tendencies_2026: available (None)
- free:nflverse_participation_2020: available (None)
- free:nflverse_participation_2021: available (None)
- free:nflverse_participation_2022: available (None)
- free:nflverse_participation_2023: available (None)
- free:nflverse_participation_2024: available (None)
- free:nflverse_participation_2025: available (None)
- free:wayback_espn_trench: available (None)
- free:espn_trench_live: available (have a snapshot through the previous week)
- free:espn_trench_history: available ({'2026': [6, 12]})
- free:wayback_sharp: available (None)
- free:sharp_personnel_live: available (have a snapshot through the previous week)
- free:sharp_coverage_live: available (have a snapshot through the previous week)
- free:sleeper_players: available (None)
- free:sleeper_projections: available (None)
- officials_csv: available (2068251)
- ftn_rush5: available (None)
- injuries_2021: available (126242)
- injuries_2022: available (129611)
- injuries_2023: available (126566)
- injuries_2024: available (139253)
- injuries_2025: available (97472)
- injuries_2026: available (77839)
- injury_report_live: available (None)

## Stage 3 free sources (football only; walk-forward; 0 when unavailable)

Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed's own active window (from its first
data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.

| feature | coverage in active window | rows with data | window start | active |
|---|---|---|---|---|
| ol_pbwr | 100% | 174/174 (min 160) | 202607 | yes |
| ol_rbwr | 100% | 174/174 (min 160) | 202607 | yes |
| opp_dl_prwr | 100% | 174/174 (min 160) | 202607 | yes |
| opp_dl_rswr | 100% | 174/174 (min 160) | 202607 | yes |
| opp_havoc | 99% | 3029/3046 (min 160) | 202102 | yes |
| opp_blitz_ngs | 100% | 3046/3046 (min 160) | 202102 | yes |
| opp_qbsep | 100% | 3046/3046 (min 160) | 202102 | yes |
| opp_front34 | 100% | 360/360 (min 160) | 202601 | yes |
| sit_third | 99% | 3029/3046 (min 160) | 202102 | yes |
| sit_rz | 99% | 3029/3046 (min 160) | 202102 | yes |
| pers11 | 100% | 3078/3078 (min 160) | 202101 | yes |
| pers12 | 100% | 3078/3078 (min 160) | 202101 | yes |
| pers21 | 100% | 3078/3078 (min 160) | 202101 | yes |
| opp_man | 100% | 3078/3078 (min 160) | 202101 | yes |
| opp_cov3 | 100% | 3078/3078 (min 160) | 202101 | yes |
| opp_cov4 | 100% | 3078/3078 (min 160) | 202101 | yes |
| opp_rush5 | 100% | 3078/3078 (min 160) | 202101 | yes |
| pers13 | 100% | 328/328 (min 160) | 202602 | yes |
| pers22 | 100% | 328/328 (min 160) | 202602 | yes |
| pers_2te | 100% | 328/328 (min 160) | 202602 | yes |
| pers_2rb | 100% | 328/328 (min 160) | 202602 | yes |
| pers_3wr | 100% | 328/328 (min 160) | 202602 | yes |
| opp_zone | 100% | 296/296 (min 160) | 202603 | yes |
| opp_mid_closed | 100% | 296/296 (min 160) | 202603 | yes |
| opp_mid_open | 100% | 296/296 (min 160) | 202603 | yes |
| ngs_ryoe | 79% | 5929/7537 (min 200) | 202101 | yes |
| ngs_box8 | 79% | 5988/7537 (min 200) | 202101 | yes |
| ngs_ttlos | 79% | 5988/7537 (min 200) | 202101 | yes |
| ngs_sep | 60% | 17038/28432 (min 200) | 202101 | yes |
| ngs_cush | 60% | 17038/28432 (min 200) | 202101 | yes |
| ngs_yacoe | 60% | 17024/28432 (min 200) | 202101 | yes |
| ngs_aysh | 60% | 17038/28432 (min 200) | 202101 | yes |
| pu_3d_oe | 91% | 25589/28137 (min 200) | 202102 | yes |
| pu_rz_td | 86% | 24188/28137 (min 200) | 202102 | yes |

Source health: nflverse_ngs_rush=ok; nflverse_ngs_rec=ok; sdv_adv_defensive_2021=ok; sdv_adv_defensive_2022=ok; sdv_adv_defensive_2023=ok; sdv_adv_defensive_2024=ok; sdv_adv_defensive_2025=ok; sdv_adv_defensive_2026=ok; sdv_adv_situational_2021=ok; sdv_adv_situational_2022=ok; sdv_adv_situational_2023=ok; sdv_adv_situational_2024=ok; sdv_adv_situational_2025=ok; sdv_adv_situational_2026=ok; sdv_pass_rushers_2021=ok; sdv_pass_rushers_2022=ok; sdv_pass_rushers_2023=ok; sdv_pass_rushers_2024=ok; sdv_pass_rushers_2025=ok; sdv_pass_rushers_2026=ok; sdv_adv_player_usage_2021=ok; sdv_adv_player_usage_2022=ok; sdv_adv_player_usage_2023=ok; sdv_adv_player_usage_2024=ok; sdv_adv_player_usage_2025=ok; sdv_adv_player_usage_2026=ok; sdv_depthcharts_2026=ok; sdv_team_tendencies_2026=ok; nflverse_participation_2020=ok; nflverse_participation_2021=ok; nflverse_participation_2022=ok; nflverse_participation_2023=ok; nflverse_participation_2024=ok; nflverse_participation_2025=ok; wayback_espn_trench=ok; espn_trench_live=ok; espn_trench_history=ok; wayback_sharp=ok; sharp_personnel_live=ok; sharp_coverage_live=ok; sleeper_players=ok; sleeper_projections=ok

State rows for the upcoming week (2026, 13): 230
