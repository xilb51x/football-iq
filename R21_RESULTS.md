# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-27 17:28 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), and for the upcoming week the current Out/Doubtful report plus suspensions when nflverse has no rows yet; not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 451 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.4% | 1.36 | 0.878 | 0.911 |
| pass att (held-out) | 2046 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.5% | 1.36 | 0.874 | 0.898 |
| completions (2026) | 451 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.4% | 1.39 | 0.874 | 0.905 |
| completions (held-out) | 2046 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.4% | 1.39 | 0.876 | 0.902 |
| pass yds (2026) | 451 | 0.0% | 135 / 224.0 / 315 | 0.57 | 0.9% | 1.43 | 0.867 | 0.880 |
| pass yds (held-out) | 2046 | 0.0% | 135 / 224.0 / 315 | 0.57 | 0.9% | 1.43 | 0.861 | 0.892 |
| pass TDs (2026) | 451 | 0.0% | 0 / 1.4 / 3 | 0.06 | 92.0% | 2.07 | 0.991 | 0.931 |
| pass TDs (held-out) | 2046 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.0% | 2.11 | 0.995 | 0.940 |
| INTs (2026) | 451 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.947 |
| INTs (held-out) | 2046 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.928 |
| rush att (2026) | 759 | 0.0% | 5 / 11.5 / 18 | 0.47 | 10.4% | 1.54 | 0.909 | 0.881 |
| rush att (held-out) | 3434 | 0.0% | 5 / 11.5 / 18 | 0.46 | 10.3% | 1.55 | 0.908 | 0.887 |
| rush yds (2026) | 759 | 0.0% | 10 / 46.8 / 85 | 0.29 | 28.7% | 1.75 | 0.884 | 0.871 |
| rush yds (held-out) | 3434 | 0.0% | 10 / 46.8 / 85 | 0.27 | 32.5% | 1.78 | 0.904 | 0.877 |
| receptions (2026) | 2250 | 0.0% | 1 / 3.0 / 6 | 0.24 | 47.0% | 1.78 | 0.958 | 0.919 |
| receptions (held-out) | 10277 | 0.0% | 1 / 3.0 / 6 | 0.25 | 44.8% | 1.77 | 0.957 | 0.925 |
| rec yds (2026) | 2250 | 0.0% | 0 / 33.4 / 65 | 0.18 | 53.6% | 1.91 | 0.920 | 0.865 |
| rec yds (held-out) | 10277 | 0.0% | 0 / 33.4 / 65 | 0.19 | 52.8% | 1.90 | 0.919 | 0.877 |
| rush+rec yds (2026) | 759 | 0.0% | 20 / 59.9 / 105 | 0.35 | 18.7% | 1.67 | 0.899 | 0.866 |
| rush+rec yds (held-out) | 3434 | 0.0% | 20 / 59.9 / 105 | 0.34 | 20.6% | 1.68 | 0.899 | 0.880 |
| team points (2026) | 460 | 0.0% | 12 / 23.3 / 35 | 0.49 | 0.7% | 1.51 | 0.898 | 0.891 |
| team points (held-out) | 2092 | 0.0% | 12 / 23.3 / 35 | 0.49 | 1.5% | 1.51 | 0.889 | 0.883 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 451 | 7.59 -> 7.72 | 0.858 -> 0.871 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.512 -> 0.537 | 0.849 -> 0.885 | 1.28 -> 1.34 |
| pass att (held-out) | 2046 | 7.56 -> 7.62 | 0.844 -> 0.862 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.505 -> 0.511 | 0.860 -> 0.880 | 1.28 -> 1.33 |
| completions (2026) | 451 | 5.29 -> 5.31 | 0.878 -> 0.885 | 0.67 -> 0.63 | 0.0% -> 0.0% | 0.532 -> 0.532 | 0.847 -> 0.889 | 1.29 -> 1.36 |
| completions (held-out) | 2046 | 5.29 -> 5.31 | 0.861 -> 0.869 | 0.66 -> 0.63 | 0.0% -> 0.0% | 0.530 -> 0.533 | 0.852 -> 0.883 | 1.29 -> 1.36 |
| pass yds (2026) | 451 | 64.29 -> 65.33 | 0.865 -> 0.869 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.510 -> 0.525 | 0.918 -> 0.865 | 1.52 -> 1.41 |
| pass yds (held-out) | 2046 | 65.04 -> 65.12 | 0.859 -> 0.850 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.493 -> 0.494 | 0.931 -> 0.870 | 1.52 -> 1.40 |
| pass TDs (2026) | 451 | 0.95 -> 0.94 | 0.911 -> 0.971 | 0.34 -> 0.11 | 52.5% -> 84.7% | 0.621 -> 0.641 | 0.856 -> 0.927 | 1.62 -> 2.04 |
| pass TDs (held-out) | 2046 | 0.93 -> 0.93 | 0.915 -> 0.972 | 0.33 -> 0.12 | 54.7% -> 83.7% | 0.613 -> 0.625 | 0.867 -> 0.930 | 1.62 -> 2.02 |
| INTs (2026) | 451 | 0.67 -> 0.67 | 0.993 -> 1.000 | 0.02 -> 0.00 | 98.9% -> 100.0% | 0.694 -> 0.659 | 0.894 -> 0.951 | 1.87 -> 2.74 |
| INTs (held-out) | 2046 | 0.70 -> 0.70 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.8% -> 100.0% | 0.681 -> 0.645 | 0.875 -> 0.936 | 1.87 -> 2.79 |
| rush att (2026) | 759 | 4.42 -> 4.48 | 0.900 -> 0.897 | 0.47 -> 0.49 | 0.0% -> 0.0% | 0.480 -> 0.474 | 0.875 -> 0.892 | 1.53 -> 1.57 |
| rush att (held-out) | 3434 | 4.34 -> 4.34 | 0.878 -> 0.890 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.477 -> 0.484 | 0.888 -> 0.896 | 1.53 -> 1.57 |
| rush yds (2026) | 759 | 25.85 -> 25.97 | 0.729 -> 0.851 | 0.50 -> 0.34 | 0.0% -> 2.6% | 0.418 -> 0.415 | 0.885 -> 0.880 | 1.77 -> 1.84 |
| rush yds (held-out) | 3434 | 25.67 -> 25.61 | 0.737 -> 0.865 | 0.50 -> 0.32 | 0.0% -> 3.0% | 0.423 -> 0.431 | 0.885 -> 0.880 | 1.77 -> 1.81 |
| receptions (2026) | 2250 | 1.66 -> 1.66 | 0.943 -> 0.943 | 0.28 -> 0.26 | 34.8% -> 34.9% | 0.536 -> 0.543 | 0.919 -> 0.905 | 1.80 -> 1.74 |
| receptions (held-out) | 10277 | 1.68 -> 1.68 | 0.940 -> 0.947 | 0.30 -> 0.26 | 32.3% -> 34.0% | 0.516 -> 0.520 | 0.926 -> 0.917 | 1.80 -> 1.75 |
| rec yds (2026) | 2250 | 23.48 -> 23.44 | 0.832 -> 0.913 | 0.33 -> 0.17 | 28.6% -> 41.5% | 0.420 -> 0.425 | 0.932 -> 0.867 | 2.33 -> 1.95 |
| rec yds (held-out) | 10277 | 23.27 -> 23.23 | 0.829 -> 0.918 | 0.34 -> 0.18 | 27.8% -> 39.9% | 0.409 -> 0.413 | 0.940 -> 0.875 | 2.32 -> 1.94 |
| rush+rec yds (2026) | 759 | 28.92 -> 28.95 | 0.660 -> 0.864 | 0.69 -> 0.39 | 0.0% -> 0.5% | 0.443 -> 0.449 | 0.881 -> 0.874 | 1.67 -> 1.74 |
| rush+rec yds (held-out) | 3434 | 29.50 -> 29.51 | 0.650 -> 0.866 | 0.69 -> 0.39 | 0.0% -> 0.2% | 0.432 -> 0.435 | 0.884 -> 0.880 | 1.67 -> 1.72 |
| team points (2026) | 460 | 8.10 -> 7.87 | 0.893 -> 0.889 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.513 -> 0.511 | 0.839 -> 0.885 | 1.45 -> 1.54 |
| team points (held-out) | 2092 | 7.88 -> 7.79 | 0.890 -> 0.886 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.510 -> 0.512 | 0.848 -> 0.873 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.002c / +0.000 | -0.003c / +0.000 | -0.010c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 | +0.014c / +0.000 | +0.015c / +0.000 | +0.002c / +0.000 | -0.008c / +0.000 | +0.013c / +0.000 | -0.006c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.005c / +0.000 | -0.002c / +0.000 | -0.008c / +0.000 | -0.014c / +0.000 | -0.041c / +0.000 | +0.007c / +0.000 | +0.007c / +0.000 | -0.012c / +0.000 | -0.010c / +0.000 | +0.004c / +0.000 | -0.002c / +0.000 |
| QB career wind split | wind_split | pbp | +0.005c / +0.000 | +0.009c / +0.000 | +0.007c / +0.000 | +0.006c / +0.000 | +0.012c / +0.000 | -0.007c / +0.000 | -0.010c / +0.000 | +0.008c / +0.000 | +0.010c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.009s / +0.000 | +0.009s / -0.000 | -0.013s / -0.001 | +0.017s / -0.000 | +0.013 / +0.000 | -0.010s / -0.007 | -0.024s / -0.009 | +0.014 / +0.000 | -0.008s / +0.000 | -0.017s / -0.008 | -0.006c / +0.000 |
| Lead/trail role split | state_split | pbp | +0.001c / +0.000 | -0.004c / +0.000 | -0.008c / +0.000 | +0.000c / +0.000 | +0.009c / +0.000 | +0.008c / +0.000 | +0.014c / +0.000 | -0.006c / +0.000 | -0.008c / +0.000 | +0.012c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | -0.002s / -0.012 | -0.004s / -0.007 | -0.019s / +0.006 | -0.062s / +0.000 | +0.030s / -0.001 | +0.010s / -0.000 | +0.006s / -0.004 | +0.008s / -0.000 | -0.008s / -0.000 | -0.005s / -0.002 | -0.089c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.004 / -0.000 | +0.004 / +0.000 | +0.002s / -0.003 | +0.024s / -0.000 | -0.014s / -0.000 | -0.006s / +0.000 | -0.006s / -0.000 | +0.000s / -0.000 | +0.002 / +0.000 | -0.005s / -0.001 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.009s / +0.000 | +0.013s / -0.000 | +0.012 / -0.018 | +0.002s / -0.000 | +0.003s / -0.000 | -0.004s / +0.000 | -0.005s / +0.002 | +0.015s / -0.000 | +0.007s / +0.000 | -0.004 / +0.009 | -0.005s / -0.000 |
| Referee crew tendencies | ref_plays | pbp | -0.001s / -0.001 | -0.001s / -0.000 | -0.008s / -0.005 | -0.013s / -0.000 | -0.043s / -0.000 | -0.012s / -0.001 | -0.019s / -0.004 | +0.003 / +0.001 | +0.003 / +0.010 | -0.011s / -0.007 | -0.015 / +0.000 |
| Seconds per play (pace) | pace | pbp | +0.005c / +0.000 | -0.002c / +0.000 | +0.002c / +0.000 | +0.004c / +0.000 | +0.007c / +0.000 | +0.002c / +0.000 | +0.006c / +0.000 | -0.007c / +0.000 | -0.000c / +0.000 | +0.010c / +0.000 | +0.006c / +0.000 |
| OL continuity | ol_cont | pbp | +0.000s / -0.001 | -0.004s / -0.002 | -0.002s / +0.008 | +0.014s / -0.000 | +0.006s / +0.000 | +0.022s / -0.001 | +0.023s / -0.002 | +0.007s / -0.000 | +0.012s / -0.003 | +0.024s / -0.008 | +0.008s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.001s / -0.002 | +0.001s / -0.001 | +0.002s / -0.011 | +0.016s / -0.000 | -0.026s / +0.000 | +0.006s / +0.000 | +0.009s / -0.001 | +0.001 / +0.000 | -0.002 / +0.012 | +0.009s / -0.003 | +0.003s / -0.001 |
| Pass rate over expected (PROE) | proe | pbp | -0.027c / +0.000 | -0.028c / +0.000 | -0.032c / +0.000 | -0.030c / +0.000 | +0.010c / +0.000 | +0.037c / +0.000 | +0.051c / +0.000 | -0.023c / +0.000 | -0.018c / +0.000 | +0.033c / +0.000 | +0.003c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.001s / -0.001 | +0.006s / +0.000 | +0.028 / +0.246 | +0.008 / +0.000 | -0.005s / -0.000 | -0.014s / +0.000 | +0.007 / +0.004 | +0.013s / -0.000 | +0.032s / -0.001 | +0.015 / +0.009 | +0.038 / +0.036 |
| Opponent pass/run defense | opp_run | pbp | +0.007 / +0.001 | -0.001 / -0.005 | +0.011 / -0.007 | +0.023 / +0.000 | +0.000 / +0.000 | +0.008 / +0.010 | +0.036 / +0.105 | -0.009s / -0.000 | -0.004s / -0.003 | +0.027 / +0.082 | +0.019 / +0.004 |
| Opponent points allowed | opp_pts | pbp | -0.004s / -0.000 | -0.001 / -0.000 | +0.002 / +0.017 | +0.006s / -0.000 | -0.067 / +0.002 | +0.012s / -0.001 | +0.018 / +0.017 | -0.011 / +0.000 | -0.002s / +0.000 | +0.016 / +0.018 | +0.044c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.005s / -0.001 | +0.007s / -0.001 | +0.004s / -0.006 | +0.003s / -0.001 | -0.018s / -0.000 | +0.006s / +0.000 | +0.021s / -0.002 | -0.002s / -0.000 | +0.001s / -0.001 | +0.026 / +0.016 | +0.007s / -0.001 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.011s / +0.001 | +0.003s / -0.000 | +0.004s / -0.002 | -0.034 / +0.000 | +0.015s / -0.000 | -0.008s / +0.000 | -0.022 / +0.020 | -0.002s / +0.000 | -0.001s / +0.001 | -0.011 / +0.013 | -0.033 / +0.034 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.011s / -0.000 | +0.008s / -0.001 | +0.003s / -0.000 | +0.002s / -0.001 | -0.010s / -0.010 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | +0.000s / -0.001 | +0.000s / -0.001 | +0.003s / +0.004 | +0.025 / +0.002 | +0.046s / +0.000 | +0.007s / +0.000 | +0.014 / +0.029 | -0.009s / -0.001 | -0.005s / -0.016 | +0.011 / +0.016 | +0.004s / +0.000 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.021s / -0.003 | -0.025s / -0.001 | -0.024s / -0.053 | -0.035s / -0.000 | -0.062 / +0.001 | +0.011s / -0.000 | +0.006s / -0.004 | -0.003s / -0.000 | -0.001s / +0.000 | +0.009s / +0.001 | -0.011s / -0.000 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.007s / -0.000 | -0.005s / -0.001 | -0.006s / -0.002 | +0.007s / +0.000 | +0.001 / -0.000 | +0.006s / +0.001 | -0.002 / -0.003 | -0.003s / +0.000 | -0.006s / -0.005 | -0.001 / -0.006 | -0.000 / +0.001 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.008s / +0.000 | -0.010s / +0.000 | -0.016 / +0.022 | -0.011s / -0.000 | -0.036s / -0.000 | +0.019 / +0.006 | +0.020 / +0.031 | -0.002s / -0.000 | +0.000s / -0.000 | +0.014s / -0.006 | -0.006s / +0.001 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.011c / +0.000 | +0.009c / +0.000 | +0.010c / +0.000 | -0.016c / +0.000 | -0.018c / +0.000 | -0.017c / +0.000 | -0.038c / +0.000 | +0.016c / +0.000 | +0.013c / +0.000 | -0.032c / +0.000 | -0.004c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.015s / -0.000 | +0.016s / -0.001 | +0.009s / -0.007 | +0.037 / +0.001 | -0.004 / -0.000 | +0.008s / +0.001 | +0.006s / -0.002 | +0.006s / +0.000 | -0.002s / +0.000 | +0.000s / +0.002 | +0.010 / +0.008 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.011s / -0.002 | -0.009s / +0.001 | -0.008s / +0.001 | -0.009s / -0.000 | -0.060s / +0.000 | +0.003s / -0.000 | +0.004s / +0.000 | -0.013 / +0.000 | -0.015s / -0.000 | -0.001s / -0.000 | -0.003s / -0.000 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.004s / -0.001 | +0.009s / -0.000 | +0.001s / -0.012 | +0.005s / -0.000 | +0.042 / -0.000 | +0.004s / -0.001 | +0.008 / -0.006 | -0.008s / -0.000 | -0.018s / -0.000 | -0.005 / -0.028 | -0.033 / +0.021 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | +0.001s / -0.003 | -0.013 / +0.007 | -0.005s / -0.006 | -0.017 / +0.000 | +0.003s / -0.000 | +0.013s / -0.000 | +0.024s / +0.004 | +0.018s / -0.000 | +0.020 / +0.013 | +0.022s / +0.001 | +0.010s / +0.001 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.005 / -0.001 | +0.010 / +0.001 | -0.002s / +0.002 | -0.026s / +0.000 | +0.034s / -0.000 | -0.009s / -0.000 | -0.013s / -0.001 | +0.009s / +0.000 | +0.022s / +0.000 | -0.001s / +0.000 | +0.015s / -0.004 |
| Head-to-head vs this opponent | h2h | pbp | -0.003s / -0.000 | +0.001s / -0.000 | +0.004s / -0.006 | -0.035s / -0.001 | -0.008s / -0.000 | -0.003s / -0.000 | -0.025s / -0.000 | -0.006s / +0.000 | -0.009s / -0.000 | -0.027s / +0.002 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.002s / +0.000 | -0.003s / -0.001 | +0.006s / -0.002 | -0.009s / -0.000 | -0.014s / -0.000 | -0.001s / -0.001 | -0.001s / -0.000 | +0.001s / -0.000 | +0.009s / -0.000 | -0.005s / -0.004 | -0.002 / +0.003 |
| Situational spots | lookahead | pbp | -0.002s / -0.001 | -0.006s / -0.000 | -0.003s / -0.010 | -0.003s / -0.000 | -0.012 / -0.000 | -0.008s / +0.000 | -0.003s / -0.003 | -0.006s / -0.000 | +0.001s / -0.001 | -0.001s / -0.001 | -0.009s / -0.013 |
| Situational spots | revenge | pbp | -0.008 / +0.001 | -0.009 / -0.002 | -0.012s / -0.007 | -0.021s / -0.000 | +0.015s / +0.000 | +0.001s / +0.000 | +0.013s / +0.001 | +0.002s / -0.000 | -0.004s / -0.001 | +0.007 / +0.009 | +0.008s / +0.000 |
| Situational spots | hotseat | pbp | -0.006s / +0.000 | -0.003s / +0.000 | -0.003s / -0.003 | -0.002s / -0.000 | -0.006s / -0.000 | +0.003s / +0.000 | -0.002 / +0.010 | -0.000s / -0.000 | +0.003s / +0.000 | -0.001 / +0.019 | -0.003s / -0.000 |
| Stadium kicking factor | kick_stadium | pbp | +0.003s / -0.001 | +0.005s / -0.000 | +0.014 / +0.061 | +0.029 / +0.000 | +0.005s / -0.000 | -0.014s / -0.001 | -0.015 / -0.001 | +0.001s / -0.000 | +0.013s / -0.000 | -0.011s / -0.003 | +0.022 / +0.014 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002s / +0.000 | +0.004s / +0.000 | -0.039 / +0.004 | -0.045 / +0.053 | -0.017s / -0.003 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.016s / -0.007 | +0.018s / -0.000 | +0.023s / +0.008 | +0.024s / +0.000 | +0.024s / -0.000 | -0.008s / +0.001 | -0.012s / -0.000 | +0.003s / +0.000 | +0.003s / -0.001 | -0.009s / +0.001 | +0.010s / -0.002 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.002s / -0.002 | +0.000s / -0.001 | +0.004s / -0.005 | -0.021s / -0.000 | -0.022s / -0.000 | -0.008 / -0.002 | -0.002s / -0.001 | +0.000s / +0.000 | +0.005s / -0.000 | -0.003s / +0.000 | +0.007 / +0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.006s / -0.000 | +0.003s / -0.000 | +0.006s / -0.029 | +0.021s / -0.000 | +0.013s / -0.000 | +0.005s / -0.000 | -0.005s / -0.005 | +0.006 / +0.000 | +0.010 / +0.005 | -0.013s / -0.010 | -0.001s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | +0.002s / +0.000 | +0.002s / +0.000 | +0.003s / +0.002 | -0.015s / -0.000 | -0.009s / -0.000 | +0.003s / -0.001 | +0.006s / -0.004 | -0.005s / -0.000 | -0.013s / -0.004 | +0.003s / -0.001 | +0.001s / -0.002 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.007s / -0.001 | +0.009 / -0.001 | +0.009 / +0.020 | +0.019s / -0.000 | +0.029 / +0.000 | +0.005s / -0.001 | +0.007s / -0.003 | +0.006s / -0.000 | +0.008 / +0.000 | +0.006s / -0.005 | -0.009s / +0.001 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.017 / +0.013 | -0.010s / +0.001 | -0.000s / -0.007 | +0.036s / +0.000 | -0.043 / +0.001 | +0.005s / -0.000 | -0.022s / -0.019 | -0.010 / +0.000 | -0.004 / +0.012 | -0.021s / -0.022 | +0.008s / +0.000 |
| Precipitation | precip | pbp | -0.003c / +0.000 | -0.016c / +0.000 | -0.019c / +0.000 | -0.029c / +0.000 | -0.006c / +0.000 | +0.005c / +0.000 | +0.002c / +0.000 | -0.026c / +0.000 | -0.029c / +0.000 | -0.001c / +0.000 | -0.033c / +0.000 |
| NGS rushing and receiving tracking | ngs_ryoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.031 / +0.001 | -0.014 / +0.016 | +0.003s / -0.000 | +0.005s / -0.001 | -0.008s / -0.000 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_box8 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.003s / -0.001 | -0.003s / -0.004 | +0.003s / -0.000 | +0.007s / -0.000 | +0.004s / -0.000 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_ttlos | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.014s / -0.001 | -0.012 / +0.000 | +0.001s / -0.000 | +0.003s / -0.000 | -0.014 / +0.006 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_sep | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.015 / +0.002 | +0.014 / +0.010 | -0.006s / +0.000 | -0.006s / +0.000 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_cush | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.013 / +0.002 | +0.013 / +0.009 | -0.006s / -0.000 | +0.001s / -0.001 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_yacoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.033s / -0.001 | +0.031s / -0.006 | +0.026 / +0.000 | +0.006s / -0.001 | +0.016s / -0.019 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_aysh | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002 / +0.001 | -0.002 / +0.002 | -0.001s / -0.000 | -0.003s / -0.002 | +0.003s / -0.001 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_pbwr | partial-data | -0.004s / -0.001 | -0.006 / +0.001 | -0.011s / -0.012 | -0.013s / -0.000 | +0.029s / -0.000 | +0.006s / -0.001 | +0.015s / -0.005 | -0.007s / -0.000 | -0.009 / +0.002 | +0.006 / +0.002 | -0.002s / -0.002 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_rbwr | partial-data | -0.003s / -0.004 | -0.003s / -0.001 | -0.012 / +0.014 | -0.006 / +0.000 | +0.014s / -0.000 | -0.001s / -0.005 | -0.003s / -0.011 | -0.001 / +0.000 | -0.007 / -0.000 | -0.005s / -0.006 | -0.006s / -0.005 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_prwr | partial-data | +0.005s / -0.002 | +0.004s / -0.002 | -0.004s / -0.003 | +0.008 / +0.000 | +0.030 / +0.000 | -0.018s / -0.001 | -0.032s / -0.000 | -0.006s / -0.000 | -0.013s / -0.002 | -0.025 / +0.009 | -0.014 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_rswr | partial-data | +0.002s / -0.002 | +0.003s / -0.002 | +0.006s / -0.008 | -0.042 / +0.001 | -0.031s / -0.000 | -0.002s / -0.002 | -0.005 / +0.016 | -0.010s / -0.000 | -0.003s / -0.001 | -0.011 / +0.033 | -0.008 / +0.003 |
| Havoc, NGS pass rush, base front and situational splits | opp_havoc | partial-data | -0.010s / -0.003 | -0.012s / +0.001 | -0.005s / -0.017 | -0.020 / +0.000 | +0.009 / -0.000 | +0.014s / -0.001 | +0.035s / -0.016 | -0.015 / +0.000 | -0.017 / -0.005 | +0.017s / -0.015 | -0.010s / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | opp_blitz_ngs | partial-data | +0.018 / +0.017 | +0.022 / +0.009 | +0.024 / +0.083 | +0.032s / -0.001 | +0.006 / +0.000 | -0.017s / +0.000 | -0.015s / -0.000 | +0.020 / +0.002 | +0.019 / +0.015 | -0.007s / -0.005 | +0.006 / -0.000 |
| Havoc, NGS pass rush, base front and situational splits | opp_qbsep | partial-data | +0.004s / -0.004 | +0.004s / +0.000 | +0.005s / +0.007 | -0.007s / -0.000 | -0.020 / +0.000 | +0.010s / -0.000 | +0.017 / +0.008 | +0.007s / -0.000 | -0.000s / -0.001 | +0.009s / +0.004 | +0.006 / +0.006 |
| Havoc, NGS pass rush, base front and situational splits | opp_front34 | partial-data | -0.002s / -0.004 | -0.001s / -0.001 | -0.007s / -0.010 | +0.008s / -0.000 | +0.028s / -0.000 | +0.005s / -0.006 | +0.002s / -0.021 | -0.006s / -0.000 | -0.005s / -0.002 | +0.003s / -0.025 | +0.012 / +0.002 |
| Havoc, NGS pass rush, base front and situational splits | sit_third | partial-data | +0.003s / +0.000 | -0.003s / +0.002 | -0.003s / +0.003 | -0.037 / +0.000 | -0.028s / +0.000 | -0.036 / +0.007 | -0.050s / -0.000 | -0.007 / +0.000 | -0.005 / +0.002 | -0.036 / +0.001 | -0.016 / +0.019 |
| Havoc, NGS pass rush, base front and situational splits | sit_rz | partial-data | -0.000s / -0.002 | -0.009s / +0.001 | -0.004s / -0.006 | -0.011s / -0.000 | +0.022s / -0.000 | -0.000 / -0.000 | +0.008s / -0.003 | +0.001s / -0.000 | +0.006s / -0.003 | +0.017s / +0.009 | -0.006s / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_3d_oe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.020s / +0.001 | +0.028 / +0.002 | +0.007s / -0.000 | -0.002s / +0.001 | +0.022 / +0.009 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_rz_td | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.008 / -0.000 | +0.006 / -0.000 | +0.007s / -0.001 | +0.005s / -0.008 | +0.009 / +0.009 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers11 | partial-data | -0.007s / -0.001 | -0.008s / +0.000 | +0.003s / -0.054 | +0.023s / -0.000 | -0.037s / -0.000 | +0.007s / -0.001 | +0.001s / -0.012 | -0.012s / -0.000 | -0.009s / -0.004 | +0.002s / -0.011 | +0.027 / +0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers12 | partial-data | -0.009 / +0.001 | -0.008 / +0.001 | -0.000s / -0.038 | +0.009s / -0.000 | -0.041s / -0.000 | -0.004s / -0.002 | -0.002s / -0.013 | -0.010s / -0.000 | -0.007s / -0.003 | -0.000s / -0.016 | +0.022 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers21 | partial-data | -0.011s / -0.006 | -0.004s / -0.004 | +0.003s / -0.010 | +0.016 / +0.001 | -0.041s / -0.000 | +0.011s / -0.003 | +0.004s / -0.002 | -0.010s / -0.000 | -0.014s / -0.007 | +0.009s / -0.003 | +0.025 / +0.005 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_man | partial-data | +0.004s / -0.005 | -0.004s / -0.000 | +0.011s / +0.001 | +0.019s / -0.000 | -0.050s / -0.000 | -0.020s / +0.000 | -0.012s / +0.001 | -0.012 / +0.001 | -0.000 / -0.002 | -0.019s / -0.001 | +0.008s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov3 | partial-data | -0.001s / -0.000 | -0.001s / -0.001 | +0.011s / -0.001 | +0.010s / -0.000 | -0.039s / -0.000 | +0.003 / -0.001 | +0.009s / -0.001 | -0.006s / -0.000 | -0.000s / +0.000 | +0.000s / -0.003 | +0.021s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov4 | partial-data | -0.007s / +0.001 | -0.013 / +0.004 | -0.018 / +0.220 | -0.002 / -0.000 | -0.020s / -0.000 | -0.010s / -0.000 | -0.005 / +0.008 | -0.010 / -0.000 | -0.019 / +0.008 | -0.011 / +0.002 | -0.006s / -0.009 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_rush5 | partial-data | +0.009 / +0.006 | +0.005 / -0.001 | +0.008 / -0.015 | -0.018 / +0.000 | -0.002s / -0.000 | -0.018 / +0.008 | -0.020 / +0.024 | +0.007 / -0.000 | +0.000s / -0.001 | -0.015 / +0.054 | -0.019 / +0.009 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers13 | partial-data | -0.002s / -0.001 | -0.001s / -0.002 | -0.001s / -0.007 | -0.003s / -0.000 | -0.008s / -0.000 | -0.011s / -0.001 | -0.006s / -0.009 | -0.001s / -0.000 | -0.006s / -0.002 | -0.007s / -0.003 | +0.011s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers22 | partial-data | +0.001s / -0.003 | -0.003s / -0.003 | -0.001s / -0.038 | -0.016s / -0.000 | -0.007 / +0.000 | -0.014 / +0.006 | -0.027 / +0.019 | -0.008s / -0.000 | -0.007s / -0.001 | -0.032s / -0.003 | -0.005s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2te | partial-data | +0.000s / -0.004 | -0.001s / -0.001 | -0.001 / +0.035 | -0.005s / -0.001 | +0.003 / +0.000 | -0.002 / +0.001 | +0.002s / -0.002 | -0.006s / -0.000 | -0.003 / +0.012 | -0.006s / -0.005 | -0.006s / -0.004 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2rb | partial-data | +0.001s / -0.003 | -0.003 / +0.004 | +0.002s / -0.021 | +0.040 / +0.000 | -0.000s / -0.000 | -0.012s / -0.001 | -0.008s / -0.001 | -0.002s / -0.000 | +0.002s / -0.003 | +0.003s / -0.003 | +0.006s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_3wr | partial-data | +0.001s / -0.003 | -0.004s / -0.001 | -0.017s / -0.027 | -0.030 / +0.000 | +0.029 / +0.000 | -0.029s / -0.002 | -0.027s / -0.008 | -0.008 / +0.001 | -0.021 / +0.022 | -0.034s / -0.009 | -0.012s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_zone | partial-data | +0.016s / -0.004 | +0.018s / -0.004 | +0.018s / -0.001 | +0.006s / -0.000 | -0.017s / -0.000 | -0.025 / +0.000 | -0.029s / -0.004 | +0.006s / -0.000 | +0.008 / +0.002 | -0.023 / +0.010 | +0.012 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_closed | partial-data | +0.013 / +0.002 | +0.012s / -0.001 | +0.006 / +0.032 | +0.001 / +0.000 | +0.062 / +0.000 | -0.010 / +0.002 | -0.006 / +0.014 | +0.012 / +0.001 | +0.008 / +0.003 | +0.000 / +0.010 | -0.005s / -0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_open | partial-data | +0.003 / +0.001 | -0.001 / +0.004 | -0.006 / +0.082 | -0.017s / -0.000 | +0.026s / -0.000 | +0.000 / +0.002 | +0.002s / -0.007 | +0.007 / +0.000 | -0.000 / +0.003 | -0.006s / -0.025 | -0.018 / +0.004 |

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
- pfr_advstats_rush_2026: available (36509)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (503176)
- ftn_charting_2023: available (573286)
- ftn_charting_2024: available (569644)
- ftn_charting_2025: available (560966)
- ftn_charting_2026: available (454478)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (25519)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (132507)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (4224697)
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
- free:espn_trench_live: available (None)
- free:espn_trench_history: available ({'2026': [6, 12, 13, 15]})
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
- injuries_2026: available (88536)
- injury_report_live: available (None)

## Stage 3 free sources (football only; walk-forward; 0 when unavailable)

Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed's own active window (from its first
data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.

| feature | coverage in active window | rows with data | window start | active |
|---|---|---|---|---|
| ol_pbwr | 100% | 274/274 (min 160) | 202607 | yes |
| ol_rbwr | 100% | 274/274 (min 160) | 202607 | yes |
| opp_dl_prwr | 100% | 274/274 (min 160) | 202607 | yes |
| opp_dl_rswr | 100% | 274/274 (min 160) | 202607 | yes |
| opp_havoc | 100% | 3129/3146 (min 160) | 202102 | yes |
| opp_blitz_ngs | 100% | 3146/3146 (min 160) | 202102 | yes |
| opp_qbsep | 100% | 3146/3146 (min 160) | 202102 | yes |
| opp_front34 | 100% | 460/460 (min 160) | 202601 | yes |
| sit_third | 100% | 3129/3146 (min 160) | 202102 | yes |
| sit_rz | 100% | 3129/3146 (min 160) | 202102 | yes |
| pers11 | 100% | 3178/3178 (min 160) | 202101 | yes |
| pers12 | 100% | 3178/3178 (min 160) | 202101 | yes |
| pers21 | 100% | 3178/3178 (min 160) | 202101 | yes |
| opp_man | 100% | 3178/3178 (min 160) | 202101 | yes |
| opp_cov3 | 100% | 3178/3178 (min 160) | 202101 | yes |
| opp_cov4 | 100% | 3178/3178 (min 160) | 202101 | yes |
| opp_rush5 | 100% | 3178/3178 (min 160) | 202101 | yes |
| pers13 | 100% | 428/428 (min 160) | 202602 | yes |
| pers22 | 100% | 428/428 (min 160) | 202602 | yes |
| pers_2te | 100% | 428/428 (min 160) | 202602 | yes |
| pers_2rb | 100% | 428/428 (min 160) | 202602 | yes |
| pers_3wr | 100% | 428/428 (min 160) | 202602 | yes |
| opp_zone | 100% | 396/396 (min 160) | 202603 | yes |
| opp_mid_closed | 100% | 396/396 (min 160) | 202603 | yes |
| opp_mid_open | 100% | 396/396 (min 160) | 202603 | yes |
| ngs_ryoe | 79% | 6115/7771 (min 200) | 202101 | yes |
| ngs_box8 | 79% | 6174/7771 (min 200) | 202101 | yes |
| ngs_ttlos | 79% | 6174/7771 (min 200) | 202101 | yes |
| ngs_sep | 60% | 17608/29383 (min 200) | 202101 | yes |
| ngs_cush | 60% | 17608/29383 (min 200) | 202101 | yes |
| ngs_yacoe | 60% | 17594/29383 (min 200) | 202101 | yes |
| ngs_aysh | 60% | 17608/29383 (min 200) | 202101 | yes |
| pu_3d_oe | 91% | 26486/29088 (min 200) | 202102 | yes |
| pu_rz_td | 86% | 25034/29088 (min 200) | 202102 | yes |

Source health: nflverse_ngs_rush=ok; nflverse_ngs_rec=ok; sdv_adv_defensive_2021=ok; sdv_adv_defensive_2022=ok; sdv_adv_defensive_2023=ok; sdv_adv_defensive_2024=ok; sdv_adv_defensive_2025=ok; sdv_adv_defensive_2026=ok; sdv_adv_situational_2021=ok; sdv_adv_situational_2022=ok; sdv_adv_situational_2023=ok; sdv_adv_situational_2024=ok; sdv_adv_situational_2025=ok; sdv_adv_situational_2026=ok; sdv_pass_rushers_2021=ok; sdv_pass_rushers_2022=ok; sdv_pass_rushers_2023=ok; sdv_pass_rushers_2024=ok; sdv_pass_rushers_2025=ok; sdv_pass_rushers_2026=ok; sdv_adv_player_usage_2021=ok; sdv_adv_player_usage_2022=ok; sdv_adv_player_usage_2023=ok; sdv_adv_player_usage_2024=ok; sdv_adv_player_usage_2025=ok; sdv_adv_player_usage_2026=ok; sdv_depthcharts_2026=ok; sdv_team_tendencies_2026=ok; nflverse_participation_2020=ok; nflverse_participation_2021=ok; nflverse_participation_2022=ok; nflverse_participation_2023=ok; nflverse_participation_2024=ok; nflverse_participation_2025=ok; espn_trench_live=ok; espn_trench_history=ok; sharp_personnel_live=ok; sharp_coverage_live=ok; sleeper_players=ok; sleeper_projections=ok

## FIX G: added lines (players outside the core fit set), same walk-forward weights, MAE without -> with the layer

| stat | group | n (held-out) | MAE without layer | MAE with layer | change | mean move |
|---|---|---|---|---|---|---|

State rows for the upcoming week (2026, 16): 187
