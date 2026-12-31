# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-31 18:34 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), and for the upcoming week the current Out/Doubtful report plus suspensions when nflverse has no rows yet; not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 469 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.4% | 1.36 | 0.878 | 0.913 |
| pass att (held-out) | 2064 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.5% | 1.36 | 0.874 | 0.899 |
| completions (2026) | 469 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.4% | 1.39 | 0.868 | 0.906 |
| completions (held-out) | 2064 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.4% | 1.39 | 0.873 | 0.901 |
| pass yds (2026) | 469 | 0.0% | 135 / 223.8 / 315 | 0.57 | 0.9% | 1.43 | 0.866 | 0.883 |
| pass yds (held-out) | 2064 | 0.0% | 135 / 223.8 / 315 | 0.57 | 0.9% | 1.43 | 0.861 | 0.894 |
| pass TDs (2026) | 469 | 0.0% | 0 / 1.4 / 3 | 0.06 | 91.5% | 2.07 | 0.987 | 0.934 |
| pass TDs (held-out) | 2064 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.1% | 2.11 | 0.993 | 0.940 |
| INTs (2026) | 469 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.947 |
| INTs (held-out) | 2064 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.928 |
| rush att (2026) | 798 | 0.0% | 5 / 11.5 / 18 | 0.47 | 11.2% | 1.54 | 0.906 | 0.881 |
| rush att (held-out) | 3473 | 0.0% | 5 / 11.5 / 18 | 0.46 | 10.3% | 1.55 | 0.906 | 0.888 |
| rush yds (2026) | 798 | 0.0% | 10 / 46.8 / 85 | 0.29 | 28.8% | 1.75 | 0.887 | 0.871 |
| rush yds (held-out) | 3473 | 0.0% | 10 / 46.8 / 85 | 0.27 | 32.5% | 1.78 | 0.903 | 0.878 |
| receptions (2026) | 2357 | 0.0% | 1 / 3.0 / 6 | 0.24 | 47.2% | 1.79 | 0.959 | 0.918 |
| receptions (held-out) | 10384 | 0.0% | 1 / 3.0 / 6 | 0.25 | 45.0% | 1.77 | 0.956 | 0.925 |
| rec yds (2026) | 2357 | 0.0% | 0 / 33.3 / 65 | 0.18 | 53.6% | 1.91 | 0.922 | 0.866 |
| rec yds (held-out) | 10384 | 0.0% | 0 / 33.3 / 65 | 0.19 | 52.7% | 1.90 | 0.918 | 0.877 |
| rush+rec yds (2026) | 798 | 0.0% | 20 / 60.1 / 105 | 0.35 | 18.3% | 1.67 | 0.897 | 0.866 |
| rush+rec yds (held-out) | 3473 | 0.0% | 20 / 60.1 / 105 | 0.34 | 20.4% | 1.68 | 0.896 | 0.880 |
| team points (2026) | 480 | 0.0% | 12 / 23.5 / 35 | 0.49 | 0.6% | 1.51 | 0.904 | 0.896 |
| team points (held-out) | 2112 | 0.0% | 12 / 23.5 / 35 | 0.49 | 1.5% | 1.51 | 0.888 | 0.884 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 469 | 7.49 -> 7.63 | 0.859 -> 0.876 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.518 -> 0.533 | 0.849 -> 0.891 | 1.28 -> 1.34 |
| pass att (held-out) | 2064 | 7.54 -> 7.60 | 0.844 -> 0.862 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.507 -> 0.510 | 0.860 -> 0.879 | 1.28 -> 1.33 |
| completions (2026) | 469 | 5.26 -> 5.28 | 0.878 -> 0.883 | 0.67 -> 0.64 | 0.0% -> 0.0% | 0.533 -> 0.535 | 0.851 -> 0.889 | 1.29 -> 1.36 |
| completions (held-out) | 2064 | 5.29 -> 5.30 | 0.861 -> 0.868 | 0.66 -> 0.64 | 0.0% -> 0.0% | 0.531 -> 0.531 | 0.853 -> 0.882 | 1.29 -> 1.36 |
| pass yds (2026) | 469 | 64.09 -> 65.05 | 0.864 -> 0.866 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.510 -> 0.527 | 0.921 -> 0.870 | 1.52 -> 1.41 |
| pass yds (held-out) | 2064 | 64.99 -> 65.06 | 0.859 -> 0.849 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.493 -> 0.495 | 0.931 -> 0.872 | 1.52 -> 1.40 |
| pass TDs (2026) | 469 | 0.94 -> 0.93 | 0.910 -> 0.970 | 0.34 -> 0.10 | 52.9% -> 85.1% | 0.620 -> 0.648 | 0.859 -> 0.928 | 1.62 -> 2.03 |
| pass TDs (held-out) | 2064 | 0.92 -> 0.93 | 0.915 -> 0.970 | 0.33 -> 0.12 | 54.8% -> 83.7% | 0.613 -> 0.628 | 0.868 -> 0.930 | 1.62 -> 2.02 |
| INTs (2026) | 469 | 0.67 -> 0.67 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.9% -> 100.0% | 0.693 -> 0.659 | 0.891 -> 0.951 | 1.87 -> 2.72 |
| INTs (held-out) | 2064 | 0.70 -> 0.70 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.8% -> 100.0% | 0.681 -> 0.647 | 0.875 -> 0.938 | 1.87 -> 2.79 |
| rush att (2026) | 798 | 4.41 -> 4.48 | 0.897 -> 0.895 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.484 -> 0.480 | 0.877 -> 0.888 | 1.53 -> 1.56 |
| rush att (held-out) | 3473 | 4.34 -> 4.35 | 0.877 -> 0.886 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.478 -> 0.487 | 0.889 -> 0.895 | 1.53 -> 1.57 |
| rush yds (2026) | 798 | 25.77 -> 25.80 | 0.731 -> 0.853 | 0.50 -> 0.34 | 0.0% -> 2.6% | 0.419 -> 0.415 | 0.886 -> 0.883 | 1.77 -> 1.84 |
| rush yds (held-out) | 3473 | 25.66 -> 25.58 | 0.738 -> 0.864 | 0.50 -> 0.32 | 0.0% -> 2.9% | 0.424 -> 0.427 | 0.885 -> 0.882 | 1.77 -> 1.81 |
| receptions (2026) | 2357 | 1.66 -> 1.66 | 0.944 -> 0.943 | 0.28 -> 0.26 | 35.0% -> 35.0% | 0.533 -> 0.536 | 0.920 -> 0.905 | 1.81 -> 1.74 |
| receptions (held-out) | 10384 | 1.68 -> 1.68 | 0.940 -> 0.947 | 0.30 -> 0.26 | 32.4% -> 34.1% | 0.516 -> 0.519 | 0.926 -> 0.916 | 1.80 -> 1.75 |
| rec yds (2026) | 2357 | 23.43 -> 23.40 | 0.832 -> 0.913 | 0.33 -> 0.17 | 28.8% -> 41.5% | 0.417 -> 0.422 | 0.932 -> 0.867 | 2.33 -> 1.95 |
| rec yds (held-out) | 10384 | 23.26 -> 23.23 | 0.829 -> 0.918 | 0.34 -> 0.18 | 27.8% -> 39.9% | 0.409 -> 0.412 | 0.940 -> 0.875 | 2.32 -> 1.94 |
| rush+rec yds (2026) | 798 | 28.94 -> 28.86 | 0.654 -> 0.863 | 0.69 -> 0.39 | 0.0% -> 0.5% | 0.435 -> 0.446 | 0.882 -> 0.873 | 1.67 -> 1.74 |
| rush+rec yds (held-out) | 3473 | 29.50 -> 29.48 | 0.648 -> 0.865 | 0.69 -> 0.39 | 0.0% -> 0.2% | 0.431 -> 0.433 | 0.884 -> 0.881 | 1.67 -> 1.72 |
| team points (2026) | 480 | 8.14 -> 7.90 | 0.887 -> 0.885 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.508 -> 0.500 | 0.844 -> 0.887 | 1.45 -> 1.54 |
| team points (held-out) | 2112 | 7.89 -> 7.80 | 0.888 -> 0.885 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.509 -> 0.510 | 0.849 -> 0.874 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.002c / +0.000 | -0.003c / +0.000 | -0.011c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 | +0.013c / +0.000 | +0.015c / +0.000 | +0.002c / +0.000 | -0.008c / +0.000 | +0.013c / +0.000 | -0.005c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.005c / +0.000 | -0.002c / +0.000 | -0.009c / +0.000 | -0.013c / +0.000 | -0.041c / +0.000 | +0.007c / +0.000 | +0.006c / +0.000 | -0.013c / +0.000 | -0.012c / +0.000 | +0.003c / +0.000 | -0.002c / +0.000 |
| QB career wind split | wind_split | pbp | +0.005c / +0.000 | +0.009c / +0.000 | +0.007c / +0.000 | +0.006c / +0.000 | +0.012c / +0.000 | -0.007c / +0.000 | -0.009c / +0.000 | +0.008c / +0.000 | +0.009c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.009s / +0.000 | +0.010s / -0.000 | -0.012s / -0.000 | +0.017s / -0.000 | +0.011 / +0.000 | -0.011s / -0.007 | -0.023s / -0.011 | +0.013s / +0.000 | -0.009 / +0.001 | -0.016s / -0.008 | -0.007c / +0.000 |
| Lead/trail role split | state_split | pbp | +0.001c / +0.000 | -0.003c / +0.000 | -0.008c / +0.000 | -0.003c / +0.000 | +0.018c / +0.000 | +0.010c / +0.000 | +0.014c / +0.000 | -0.005c / +0.000 | -0.008c / +0.000 | +0.013c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | -0.002s / -0.016 | -0.004s / -0.008 | -0.020s / +0.015 | -0.061s / +0.000 | +0.030s / -0.001 | +0.010s / -0.000 | +0.003 / -0.006 | +0.007s / -0.000 | -0.009s / -0.001 | -0.009s / -0.005 | -0.089c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.005 / +0.000 | +0.005 / +0.000 | +0.003s / -0.003 | +0.024s / -0.000 | -0.008s / -0.000 | -0.007s / +0.001 | -0.007s / +0.001 | +0.001s / -0.000 | +0.003 / -0.001 | -0.006s / -0.001 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.009s / -0.000 | +0.013s / -0.001 | +0.012 / -0.012 | -0.000 / -0.000 | -0.004s / -0.000 | -0.002s / +0.000 | -0.003s / +0.002 | +0.015s / -0.000 | +0.008s / +0.000 | -0.002 / +0.004 | -0.006s / +0.000 |
| Referee crew tendencies | ref_plays | pbp | -0.001s / -0.001 | -0.001s / -0.000 | -0.008s / -0.004 | -0.013s / -0.000 | -0.040s / -0.000 | -0.013s / -0.001 | -0.020s / -0.004 | +0.003 / +0.000 | +0.003 / +0.010 | -0.011s / -0.007 | -0.014 / +0.002 |
| Seconds per play (pace) | pace | pbp | +0.005c / +0.000 | -0.002c / +0.000 | +0.002c / +0.000 | +0.005c / +0.000 | +0.003c / +0.000 | +0.003c / +0.000 | +0.008c / +0.000 | -0.007c / +0.000 | +0.000c / +0.000 | +0.011c / +0.000 | +0.006c / +0.000 |
| OL continuity | ol_cont | pbp | -0.000s / -0.001 | -0.004s / -0.002 | -0.003s / +0.009 | +0.014s / -0.000 | +0.004s / +0.000 | +0.023s / -0.001 | +0.025s / -0.003 | +0.007s / -0.000 | +0.012s / -0.003 | +0.024s / -0.010 | +0.009s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.001s / -0.002 | +0.002s / -0.001 | +0.000s / -0.011 | +0.014s / -0.000 | -0.022s / +0.000 | +0.004s / +0.000 | +0.007s / -0.001 | +0.000 / +0.000 | -0.005 / +0.008 | +0.006s / -0.004 | +0.001s / -0.001 |
| Pass rate over expected (PROE) | proe | pbp | -0.027c / +0.000 | -0.028c / +0.000 | -0.032c / +0.000 | -0.030c / +0.000 | +0.012c / +0.000 | +0.036c / +0.000 | +0.050c / +0.000 | -0.023c / +0.000 | -0.018c / +0.000 | +0.032c / +0.000 | +0.003c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.002s / -0.000 | +0.006s / +0.000 | +0.028 / +0.261 | +0.004s / +0.000 | -0.004s / -0.000 | -0.014s / +0.000 | +0.008 / +0.009 | +0.015s / -0.000 | +0.032s / -0.005 | +0.016 / +0.009 | +0.037 / +0.029 |
| Opponent pass/run defense | opp_run | pbp | +0.007 / +0.001 | -0.001 / -0.005 | +0.011 / -0.002 | +0.025s / +0.000 | -0.001 / +0.000 | +0.009 / +0.010 | +0.037 / +0.112 | -0.009s / -0.001 | -0.004s / -0.003 | +0.028 / +0.097 | +0.020 / +0.003 |
| Opponent points allowed | opp_pts | pbp | -0.004s / +0.000 | -0.001 / -0.000 | +0.002 / +0.023 | +0.008s / -0.000 | -0.069 / +0.001 | +0.012s / -0.001 | +0.019 / +0.020 | -0.012 / +0.001 | -0.002s / +0.001 | +0.017 / +0.032 | +0.044c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.005s / -0.001 | +0.007s / -0.001 | +0.004s / -0.007 | +0.003s / -0.001 | -0.011s / -0.000 | +0.005s / +0.000 | +0.020s / -0.003 | -0.001s / -0.000 | +0.002s / -0.001 | +0.025 / +0.029 | +0.008s / -0.000 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.011s / +0.001 | +0.003s / -0.000 | +0.004s / -0.002 | -0.032 / +0.000 | +0.015s / -0.000 | -0.008s / +0.000 | -0.022 / +0.017 | -0.002s / +0.000 | -0.000s / +0.000 | -0.010 / +0.013 | -0.032 / +0.036 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.011s / -0.000 | +0.007s / -0.000 | +0.002s / -0.000 | +0.001s / -0.000 | -0.011s / -0.009 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | +0.001s / -0.001 | +0.001s / -0.000 | +0.003s / +0.005 | +0.024 / +0.002 | +0.049s / +0.000 | +0.006s / +0.001 | +0.013 / +0.038 | -0.009s / -0.001 | -0.005s / -0.014 | +0.010 / +0.017 | +0.003s / +0.001 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.021s / -0.003 | -0.025s / -0.002 | -0.024s / -0.054 | -0.034s / -0.000 | -0.064 / +0.001 | +0.011s / -0.001 | +0.005s / -0.004 | -0.003s / -0.000 | -0.000s / +0.001 | +0.009s / +0.003 | -0.010s / -0.000 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.008s / -0.001 | -0.006s / -0.001 | -0.006s / -0.002 | +0.008s / +0.000 | -0.004s / -0.000 | +0.006s / +0.001 | -0.001 / -0.004 | -0.003s / +0.000 | -0.007 / -0.003 | -0.001 / -0.008 | +0.001 / +0.002 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.008s / +0.000 | -0.011s / +0.000 | -0.015 / +0.029 | -0.012s / -0.000 | -0.035s / -0.000 | +0.019 / +0.005 | +0.020 / +0.012 | -0.002s / -0.000 | +0.001s / -0.000 | +0.014s / -0.006 | -0.006s / +0.002 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.011c / +0.000 | +0.009c / +0.000 | +0.010c / +0.000 | -0.016c / +0.000 | -0.018c / +0.000 | -0.018c / +0.000 | -0.039c / +0.000 | +0.016c / +0.000 | +0.014c / +0.000 | -0.031c / +0.000 | -0.005c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.014s / -0.000 | +0.016s / +0.000 | +0.011s / -0.003 | +0.039 / +0.001 | -0.000s / -0.000 | +0.008s / +0.001 | +0.007s / -0.001 | +0.007 / +0.000 | -0.001s / +0.000 | +0.001s / +0.001 | +0.012 / +0.009 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.010s / -0.002 | -0.008s / +0.001 | -0.008s / +0.001 | -0.011s / -0.000 | -0.063s / +0.000 | +0.003s / -0.000 | +0.003s / -0.000 | -0.013 / +0.000 | -0.016s / +0.000 | -0.003s / +0.000 | -0.004s / -0.000 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.005s / -0.001 | +0.011s / -0.001 | +0.001s / -0.014 | +0.004s / -0.000 | +0.044 / -0.000 | +0.005s / -0.002 | +0.008 / -0.005 | -0.007s / +0.000 | -0.017 / +0.002 | -0.006 / -0.026 | -0.034 / +0.023 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | +0.000s / -0.003 | -0.014 / +0.008 | -0.006s / -0.006 | -0.017 / +0.000 | -0.002s / -0.000 | +0.014s / -0.000 | +0.025s / +0.004 | +0.017s / -0.001 | +0.020 / +0.018 | +0.023s / -0.001 | +0.010s / +0.001 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.005 / -0.001 | +0.009 / +0.001 | -0.001s / +0.003 | -0.024s / +0.000 | +0.041s / -0.000 | -0.009s / +0.000 | -0.012s / -0.000 | +0.010s / +0.000 | +0.023s / +0.000 | +0.001s / +0.000 | +0.016s / -0.003 |
| Head-to-head vs this opponent | h2h | pbp | -0.003s / -0.001 | +0.001s / -0.001 | +0.003s / -0.006 | -0.035s / -0.001 | -0.005s / -0.000 | -0.006s / -0.000 | -0.026s / -0.009 | -0.007s / +0.000 | -0.008s / -0.000 | -0.028 / +0.029 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.001s / +0.000 | -0.004s / -0.000 | +0.005s / -0.002 | -0.009s / -0.000 | -0.014s / -0.000 | -0.000s / -0.001 | -0.000s / -0.003 | +0.001s / -0.000 | +0.009s / -0.000 | -0.004s / -0.004 | -0.002 / +0.002 |
| Situational spots | lookahead | pbp | -0.001s / -0.001 | -0.005s / -0.001 | -0.003s / -0.006 | -0.001s / -0.000 | -0.012 / -0.000 | -0.008s / -0.000 | -0.004s / -0.002 | -0.005s / -0.000 | +0.001s / -0.000 | -0.002s / -0.002 | -0.008s / -0.012 |
| Situational spots | revenge | pbp | -0.009 / +0.002 | -0.010 / -0.002 | -0.012s / -0.007 | -0.022s / +0.000 | +0.012s / +0.000 | +0.001s / +0.000 | +0.014s / -0.001 | +0.002s / -0.000 | -0.003s / -0.001 | +0.007 / +0.007 | +0.008s / +0.001 |
| Situational spots | hotseat | pbp | -0.006s / +0.000 | -0.003s / +0.000 | -0.002s / -0.002 | +0.000s / -0.000 | -0.007s / -0.000 | +0.003s / +0.000 | -0.002 / +0.012 | -0.001s / -0.000 | +0.004s / +0.000 | -0.001 / +0.014 | -0.002s / -0.001 |
| Stadium kicking factor | kick_stadium | pbp | +0.003s / -0.001 | +0.005s / -0.000 | +0.014 / +0.061 | +0.028 / +0.000 | +0.005s / -0.000 | -0.013s / -0.001 | -0.015 / -0.000 | +0.001s / -0.000 | +0.012s / -0.001 | -0.011s / -0.004 | +0.021 / +0.017 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.003s / +0.000 | +0.003s / +0.000 | -0.038 / +0.004 | -0.044 / +0.059 | -0.018s / -0.002 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.017s / -0.008 | +0.018s / +0.000 | +0.023s / +0.012 | +0.023s / -0.000 | +0.026s / -0.000 | -0.009s / +0.001 | -0.011s / +0.000 | +0.004 / +0.000 | +0.003 / +0.000 | -0.008s / +0.001 | +0.010s / -0.002 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.001s / -0.002 | -0.000s / -0.001 | +0.003s / -0.005 | -0.021s / -0.000 | -0.022s / -0.000 | -0.007 / +0.000 | -0.001s / -0.002 | -0.001s / +0.000 | +0.005s / -0.001 | -0.002s / -0.001 | +0.006 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.006s / -0.000 | +0.004s / -0.000 | +0.006s / -0.028 | +0.019s / -0.000 | +0.014s / -0.000 | +0.004s / -0.000 | -0.006s / -0.005 | +0.007 / +0.000 | +0.009 / +0.005 | -0.014s / -0.010 | -0.002s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | +0.001s / +0.000 | +0.002s / +0.001 | +0.002s / +0.001 | -0.014s / -0.000 | -0.011s / -0.000 | +0.004s / -0.001 | +0.007s / -0.005 | -0.005s / -0.000 | -0.013s / -0.004 | +0.003s / -0.002 | +0.001s / -0.002 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.007s / -0.001 | +0.009 / -0.000 | +0.009 / +0.021 | +0.019s / -0.000 | +0.027 / -0.000 | +0.006s / -0.001 | +0.008s / -0.003 | +0.006s / -0.000 | +0.008 / -0.001 | +0.006s / -0.004 | -0.009s / +0.001 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.017 / +0.013 | -0.011s / +0.001 | +0.000s / -0.006 | +0.034s / +0.000 | -0.040 / +0.001 | +0.004s / -0.000 | -0.023s / -0.007 | -0.009s / -0.000 | -0.003 / +0.008 | -0.021s / -0.023 | +0.008s / -0.000 |
| Precipitation | precip | pbp | -0.003c / +0.000 | -0.017c / +0.000 | -0.020c / +0.000 | -0.029c / +0.000 | -0.009c / +0.000 | +0.006c / +0.000 | +0.003c / +0.000 | -0.026c / +0.000 | -0.030c / +0.000 | -0.001c / +0.000 | -0.033c / +0.000 |
| NGS rushing and receiving tracking | ngs_ryoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.030s / +0.000 | -0.015 / +0.016 | +0.002s / -0.000 | +0.005s / -0.001 | -0.008s / -0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_box8 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.005s / -0.001 | -0.004s / -0.004 | +0.002s / -0.000 | +0.006s / -0.000 | +0.003s / -0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_ttlos | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.013s / -0.001 | -0.011s / +0.001 | +0.000s / -0.000 | +0.002s / -0.000 | -0.014 / +0.011 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_sep | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.015 / +0.002 | +0.014 / +0.007 | -0.005s / +0.000 | -0.003s / -0.000 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_cush | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.013 / +0.002 | +0.013 / +0.006 | -0.006s / -0.000 | +0.000s / -0.001 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_yacoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.032s / -0.001 | +0.031s / -0.004 | +0.026 / +0.001 | +0.006s / -0.001 | +0.016s / -0.018 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_aysh | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002 / +0.001 | -0.002s / +0.001 | +0.001s / -0.000 | -0.001s / -0.001 | +0.003s / -0.001 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_pbwr | partial-data | -0.004s / -0.002 | -0.005 / +0.001 | -0.011s / -0.010 | -0.013s / -0.000 | +0.023s / -0.000 | +0.008s / -0.001 | +0.019s / -0.007 | -0.008s / -0.000 | -0.009 / +0.002 | +0.008 / +0.003 | -0.001s / -0.002 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_rbwr | partial-data | -0.001s / -0.004 | -0.001s / -0.001 | -0.011 / +0.008 | -0.005s / -0.000 | +0.012s / -0.000 | -0.005s / -0.004 | -0.009s / -0.010 | -0.000 / +0.000 | -0.005s / -0.000 | -0.008s / -0.007 | -0.007s / -0.005 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_prwr | partial-data | +0.003s / -0.002 | +0.003s / -0.002 | -0.003s / -0.009 | +0.010 / +0.000 | +0.029 / +0.000 | -0.015s / -0.002 | -0.031 / +0.006 | -0.005s / -0.000 | -0.010s / -0.003 | -0.022 / +0.005 | -0.015 / +0.003 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_rswr | partial-data | +0.005s / -0.003 | +0.006s / -0.003 | +0.009s / -0.005 | -0.043 / +0.001 | -0.028s / -0.000 | +0.001s / -0.003 | -0.002 / +0.015 | -0.006 / +0.000 | -0.002s / -0.001 | -0.010 / +0.024 | -0.005 / +0.002 |
| Havoc, NGS pass rush, base front and situational splits | opp_havoc | partial-data | -0.011s / -0.002 | -0.014s / +0.001 | -0.006s / -0.017 | -0.020 / +0.000 | +0.005s / -0.000 | +0.015s / -0.001 | +0.033s / -0.015 | -0.015 / +0.000 | -0.017 / +0.004 | +0.015s / -0.015 | -0.011s / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | opp_blitz_ngs | partial-data | +0.019 / +0.017 | +0.022 / +0.008 | +0.023 / +0.072 | +0.031s / -0.001 | +0.008 / +0.000 | -0.018s / -0.000 | -0.015s / +0.000 | +0.020 / +0.002 | +0.018 / +0.013 | -0.008s / -0.004 | +0.004 / -0.001 |
| Havoc, NGS pass rush, base front and situational splits | opp_qbsep | partial-data | +0.005s / -0.003 | +0.005s / +0.000 | +0.005s / +0.006 | -0.010s / -0.000 | -0.016s / +0.000 | +0.008s / -0.000 | +0.015 / +0.008 | +0.007s / -0.000 | -0.001s / -0.001 | +0.007s / +0.004 | +0.004 / +0.008 |
| Havoc, NGS pass rush, base front and situational splits | opp_front34 | partial-data | -0.004s / -0.004 | -0.004s / -0.001 | -0.008s / -0.011 | +0.005s / -0.000 | +0.017s / -0.000 | +0.004s / -0.006 | +0.002s / -0.024 | -0.006s / -0.000 | -0.006s / -0.003 | +0.006s / -0.025 | +0.009 / +0.002 |
| Havoc, NGS pass rush, base front and situational splits | sit_third | partial-data | +0.002s / +0.001 | -0.003s / +0.002 | -0.004s / +0.008 | -0.036 / +0.001 | -0.030s / +0.000 | -0.035 / +0.007 | -0.048s / -0.001 | -0.008s / +0.000 | -0.006 / +0.003 | -0.035 / +0.005 | -0.015 / +0.021 |
| Havoc, NGS pass rush, base front and situational splits | sit_rz | partial-data | +0.000s / -0.002 | -0.009s / +0.001 | -0.003s / -0.013 | -0.008s / -0.000 | +0.021s / -0.000 | +0.000 / +0.000 | +0.008 / +0.003 | +0.001s / -0.000 | +0.006s / -0.003 | +0.017s / +0.010 | -0.005s / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_3d_oe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.020s / +0.001 | +0.028 / -0.001 | +0.007s / -0.000 | -0.002 / +0.003 | +0.022 / +0.010 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_rz_td | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.008 / +0.000 | +0.006 / +0.001 | +0.006s / -0.001 | +0.006s / -0.008 | +0.009 / +0.010 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers11 | partial-data | -0.007s / -0.001 | -0.008 / +0.001 | +0.003s / -0.052 | +0.023s / -0.000 | -0.035s / -0.000 | +0.006s / -0.001 | +0.000s / -0.010 | -0.012s / -0.000 | -0.009s / -0.004 | +0.001s / -0.008 | +0.027 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers12 | partial-data | -0.009 / +0.001 | -0.007 / +0.003 | -0.000s / -0.038 | +0.009s / -0.000 | -0.038s / -0.000 | -0.004s / -0.003 | -0.003s / -0.007 | -0.010s / -0.000 | -0.007s / -0.004 | -0.001s / -0.002 | +0.022s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers21 | partial-data | -0.011s / -0.006 | -0.004s / -0.003 | +0.003s / -0.018 | +0.014 / +0.001 | -0.037s / -0.000 | +0.011s / -0.003 | +0.003s / -0.000 | -0.011s / -0.000 | -0.015s / -0.008 | +0.008s / -0.005 | +0.024 / +0.007 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_man | partial-data | +0.004s / -0.006 | -0.004s / +0.001 | +0.011 / +0.003 | +0.022s / -0.000 | -0.048s / +0.000 | -0.019 / +0.001 | -0.012s / -0.000 | -0.011 / +0.000 | +0.000 / -0.002 | -0.019s / -0.004 | +0.009s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov3 | partial-data | -0.000s / -0.000 | -0.000s / -0.002 | +0.011s / +0.000 | +0.011s / -0.000 | -0.036s / -0.000 | +0.003 / -0.001 | +0.008s / -0.001 | -0.005s / -0.000 | -0.000s / +0.000 | -0.001s / -0.003 | +0.021 / +0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov4 | partial-data | -0.007s / +0.000 | -0.013 / +0.004 | -0.018 / +0.221 | -0.002 / -0.000 | -0.019s / -0.000 | -0.009s / -0.000 | -0.005 / -0.003 | -0.010s / -0.000 | -0.019 / +0.008 | -0.011 / +0.002 | -0.006s / -0.007 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_rush5 | partial-data | +0.009 / +0.006 | +0.005 / -0.001 | +0.008 / -0.013 | -0.017 / +0.000 | -0.005s / -0.000 | -0.017 / +0.008 | -0.018 / +0.045 | +0.007s / -0.000 | +0.001s / -0.001 | -0.013 / +0.043 | -0.018 / +0.012 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers13 | partial-data | -0.000s / -0.001 | -0.000s / -0.002 | +0.001s / -0.008 | -0.002s / -0.000 | -0.003s / -0.000 | -0.012s / -0.001 | -0.005s / -0.010 | +0.002s / -0.000 | -0.002s / -0.002 | -0.004s / -0.001 | +0.012s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers22 | partial-data | +0.002s / -0.002 | -0.002s / -0.005 | +0.000s / -0.037 | -0.013s / -0.000 | -0.018 / +0.000 | -0.015 / +0.010 | -0.027 / +0.026 | -0.009s / -0.000 | -0.006s / -0.001 | -0.032s / -0.002 | -0.007s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2te | partial-data | -0.001s / -0.004 | -0.000s / -0.001 | -0.003 / +0.037 | -0.003s / -0.001 | -0.012 / +0.000 | -0.000 / +0.001 | +0.002s / -0.002 | -0.006s / -0.000 | -0.005 / +0.011 | -0.005s / -0.008 | -0.006s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2rb | partial-data | +0.002s / -0.002 | -0.002s / -0.001 | +0.002s / -0.020 | +0.035 / +0.000 | +0.009s / -0.000 | -0.013s / -0.000 | -0.009s / -0.001 | +0.001s / -0.000 | +0.002s / -0.003 | +0.003s / -0.004 | +0.007s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_3wr | partial-data | +0.001s / -0.003 | -0.004s / -0.002 | -0.015s / -0.030 | -0.026 / +0.001 | +0.016 / +0.000 | -0.028s / -0.001 | -0.025s / -0.003 | -0.006 / +0.001 | -0.018 / +0.020 | -0.031s / -0.001 | -0.012s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_zone | partial-data | +0.018s / -0.003 | +0.020s / -0.002 | +0.020s / -0.002 | +0.007s / -0.000 | -0.019s / -0.000 | -0.028s / -0.001 | -0.030s / -0.004 | +0.006s / -0.000 | +0.008 / +0.001 | -0.024 / +0.013 | +0.012 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_closed | partial-data | +0.014s / -0.001 | +0.012 / +0.000 | +0.007 / +0.032 | -0.000 / +0.001 | +0.064s / -0.000 | -0.012 / +0.003 | -0.008 / +0.013 | +0.014 / +0.000 | +0.010s / -0.000 | -0.001 / +0.008 | -0.006s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_open | partial-data | +0.004 / +0.001 | -0.000 / +0.002 | -0.005 / +0.079 | -0.018s / -0.000 | +0.030s / -0.000 | -0.003 / +0.002 | -0.001s / -0.006 | +0.009 / +0.000 | +0.003 / +0.003 | -0.009s / -0.025 | -0.017 / +0.004 |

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
- pfr_advstats_rush_2026: available (37990)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (503176)
- ftn_charting_2023: available (573286)
- ftn_charting_2024: available (569644)
- ftn_charting_2025: available (561526)
- ftn_charting_2026: available (486746)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (26309)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (139084)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (4301138)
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
- free:espn_trench_history: available ({'2026': [6, 12, 13, 15, 16]})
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
- injuries_2026: available (91721)
- injury_report_live: available (None)

## Stage 3 free sources (football only; walk-forward; 0 when unavailable)

Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed's own active window (from its first
data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.

| feature | coverage in active window | rows with data | window start | active |
|---|---|---|---|---|
| ol_pbwr | 100% | 294/294 (min 160) | 202607 | yes |
| ol_rbwr | 100% | 294/294 (min 160) | 202607 | yes |
| opp_dl_prwr | 100% | 294/294 (min 160) | 202607 | yes |
| opp_dl_rswr | 100% | 294/294 (min 160) | 202607 | yes |
| opp_havoc | 100% | 3149/3166 (min 160) | 202102 | yes |
| opp_blitz_ngs | 100% | 3166/3166 (min 160) | 202102 | yes |
| opp_qbsep | 100% | 3166/3166 (min 160) | 202102 | yes |
| opp_front34 | 100% | 480/480 (min 160) | 202601 | yes |
| sit_third | 100% | 3149/3166 (min 160) | 202102 | yes |
| sit_rz | 100% | 3149/3166 (min 160) | 202102 | yes |
| pers11 | 100% | 3198/3198 (min 160) | 202101 | yes |
| pers12 | 100% | 3198/3198 (min 160) | 202101 | yes |
| pers21 | 100% | 3198/3198 (min 160) | 202101 | yes |
| opp_man | 100% | 3198/3198 (min 160) | 202101 | yes |
| opp_cov3 | 100% | 3198/3198 (min 160) | 202101 | yes |
| opp_cov4 | 100% | 3198/3198 (min 160) | 202101 | yes |
| opp_rush5 | 100% | 3198/3198 (min 160) | 202101 | yes |
| pers13 | 100% | 448/448 (min 160) | 202602 | yes |
| pers22 | 100% | 448/448 (min 160) | 202602 | yes |
| pers_2te | 100% | 448/448 (min 160) | 202602 | yes |
| pers_2rb | 100% | 448/448 (min 160) | 202602 | yes |
| pers_3wr | 100% | 448/448 (min 160) | 202602 | yes |
| opp_zone | 100% | 416/416 (min 160) | 202603 | yes |
| opp_mid_closed | 100% | 416/416 (min 160) | 202603 | yes |
| opp_mid_open | 100% | 416/416 (min 160) | 202603 | yes |
| ngs_ryoe | 79% | 6156/7820 (min 200) | 202101 | yes |
| ngs_box8 | 80% | 6215/7820 (min 200) | 202101 | yes |
| ngs_ttlos | 80% | 6215/7820 (min 200) | 202101 | yes |
| ngs_sep | 60% | 17720/29565 (min 200) | 202101 | yes |
| ngs_cush | 60% | 17720/29565 (min 200) | 202101 | yes |
| ngs_yacoe | 60% | 17706/29565 (min 200) | 202101 | yes |
| ngs_aysh | 60% | 17720/29565 (min 200) | 202101 | yes |
| pu_3d_oe | 91% | 26660/29270 (min 200) | 202102 | yes |
| pu_rz_td | 86% | 25201/29270 (min 200) | 202102 | yes |

Source health: nflverse_ngs_rush=ok; nflverse_ngs_rec=ok; sdv_adv_defensive_2021=ok; sdv_adv_defensive_2022=ok; sdv_adv_defensive_2023=ok; sdv_adv_defensive_2024=ok; sdv_adv_defensive_2025=ok; sdv_adv_defensive_2026=ok; sdv_adv_situational_2021=ok; sdv_adv_situational_2022=ok; sdv_adv_situational_2023=ok; sdv_adv_situational_2024=ok; sdv_adv_situational_2025=ok; sdv_adv_situational_2026=ok; sdv_pass_rushers_2021=ok; sdv_pass_rushers_2022=ok; sdv_pass_rushers_2023=ok; sdv_pass_rushers_2024=ok; sdv_pass_rushers_2025=ok; sdv_pass_rushers_2026=ok; sdv_adv_player_usage_2021=ok; sdv_adv_player_usage_2022=ok; sdv_adv_player_usage_2023=ok; sdv_adv_player_usage_2024=ok; sdv_adv_player_usage_2025=ok; sdv_adv_player_usage_2026=ok; sdv_depthcharts_2026=ok; sdv_team_tendencies_2026=ok; nflverse_participation_2020=ok; nflverse_participation_2021=ok; nflverse_participation_2022=ok; nflverse_participation_2023=ok; nflverse_participation_2024=ok; nflverse_participation_2025=ok; wayback_espn_trench=ok; espn_trench_live=ok; espn_trench_history=ok; wayback_sharp=ok; sharp_personnel_live=ok; sharp_coverage_live=ok; sleeper_players=ok; sleeper_projections=ok

## FIX G: added lines (players outside the core fit set), same walk-forward weights, MAE without -> with the layer

| stat | group | n (held-out) | MAE without layer | MAE with layer | change | mean move |
|---|---|---|---|---|---|---|

State rows for the upcoming week (2026, 17): 287
