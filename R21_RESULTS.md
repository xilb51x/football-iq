# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-02 22:37 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 351 | 0.0% | 21 / 30.7 / 41 | 0.64 | 0.6% | 1.36 | 0.886 | 0.903 |
| pass att (held-out) | 1946 | 0.0% | 21 / 30.7 / 41 | 0.64 | 0.6% | 1.36 | 0.875 | 0.894 |
| completions (2026) | 351 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.6% | 1.39 | 0.875 | 0.895 |
| completions (held-out) | 1946 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.5% | 1.39 | 0.877 | 0.898 |
| pass yds (2026) | 351 | 0.0% | 135 / 226.2 / 315 | 0.57 | 0.9% | 1.43 | 0.872 | 0.880 |
| pass yds (held-out) | 1946 | 0.0% | 135 / 226.2 / 315 | 0.57 | 0.9% | 1.43 | 0.862 | 0.893 |
| pass TDs (2026) | 351 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.6% | 2.09 | 0.989 | 0.957 |
| pass TDs (held-out) | 1946 | 0.0% | 0 / 1.4 / 3 | 0.03 | 95.4% | 2.12 | 0.994 | 0.946 |
| INTs (2026) | 351 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.64 | 1.000 | 0.949 |
| INTs (held-out) | 1946 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.927 |
| rush att (2026) | 592 | 0.0% | 5 / 11.2 / 18 | 0.48 | 10.6% | 1.53 | 0.902 | 0.873 |
| rush att (held-out) | 3267 | 0.0% | 5 / 11.2 / 18 | 0.46 | 10.4% | 1.55 | 0.905 | 0.887 |
| rush yds (2026) | 592 | 0.0% | 10 / 47.0 / 85 | 0.29 | 27.0% | 1.75 | 0.880 | 0.872 |
| rush yds (held-out) | 3267 | 0.0% | 10 / 47.0 / 85 | 0.27 | 32.8% | 1.78 | 0.906 | 0.877 |
| receptions (2026) | 1733 | 0.0% | 1 / 3.0 / 6 | 0.25 | 44.5% | 1.78 | 0.955 | 0.919 |
| receptions (held-out) | 9760 | 0.0% | 1 / 3.0 / 6 | 0.25 | 44.2% | 1.77 | 0.955 | 0.926 |
| rec yds (2026) | 1733 | 0.0% | 0 / 33.6 / 65 | 0.18 | 53.4% | 1.91 | 0.919 | 0.860 |
| rec yds (held-out) | 9760 | 0.0% | 0 / 33.6 / 65 | 0.19 | 52.8% | 1.90 | 0.919 | 0.876 |
| rush+rec yds (2026) | 592 | 0.0% | 20 / 59.0 / 105 | 0.35 | 18.6% | 1.67 | 0.895 | 0.848 |
| rush+rec yds (held-out) | 3267 | 0.0% | 20 / 59.0 / 105 | 0.34 | 20.7% | 1.68 | 0.898 | 0.876 |
| team points (2026) | 358 | 0.0% | 12 / 23.2 / 35 | 0.50 | 0.0% | 1.50 | 0.902 | 0.908 |
| team points (held-out) | 1990 | 0.0% | 12 / 23.2 / 35 | 0.49 | 1.4% | 1.51 | 0.890 | 0.882 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 351 | 7.56 -> 7.65 | 0.858 -> 0.875 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.499 -> 0.499 | 0.849 -> 0.875 | 1.28 -> 1.34 |
| pass att (held-out) | 1946 | 7.55 -> 7.61 | 0.843 -> 0.863 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.503 -> 0.500 | 0.861 -> 0.871 | 1.28 -> 1.32 |
| completions (2026) | 351 | 5.25 -> 5.29 | 0.880 -> 0.889 | 0.67 -> 0.63 | 0.0% -> 0.0% | 0.527 -> 0.530 | 0.849 -> 0.880 | 1.29 -> 1.35 |
| completions (held-out) | 1946 | 5.29 -> 5.31 | 0.861 -> 0.871 | 0.66 -> 0.63 | 0.0% -> 0.0% | 0.529 -> 0.533 | 0.853 -> 0.881 | 1.29 -> 1.35 |
| pass yds (2026) | 351 | 63.45 -> 63.89 | 0.872 -> 0.863 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.510 -> 0.521 | 0.923 -> 0.880 | 1.52 -> 1.41 |
| pass yds (held-out) | 1946 | 64.93 -> 64.84 | 0.860 -> 0.849 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.492 -> 0.490 | 0.932 -> 0.876 | 1.52 -> 1.40 |
| pass TDs (2026) | 351 | 0.91 -> 0.91 | 0.917 -> 0.974 | 0.34 -> 0.09 | 51.9% -> 86.3% | 0.621 -> 0.638 | 0.869 -> 0.943 | 1.61 -> 2.03 |
| pass TDs (held-out) | 1946 | 0.92 -> 0.92 | 0.917 -> 0.972 | 0.33 -> 0.11 | 54.7% -> 84.1% | 0.613 -> 0.633 | 0.870 -> 0.932 | 1.61 -> 2.01 |
| INTs (2026) | 351 | 0.64 -> 0.64 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.9% -> 100.0% | 0.715 -> 0.687 | 0.903 -> 0.954 | 1.89 -> 2.74 |
| INTs (held-out) | 1946 | 0.69 -> 0.69 | 0.994 -> 0.999 | 0.02 -> 0.00 | 98.8% -> 99.9% | 0.684 -> 0.652 | 0.876 -> 0.937 | 1.87 -> 2.80 |
| rush att (2026) | 592 | 4.42 -> 4.46 | 0.900 -> 0.894 | 0.47 -> 0.49 | 0.0% -> 0.0% | 0.486 -> 0.493 | 0.872 -> 0.885 | 1.53 -> 1.57 |
| rush att (held-out) | 3267 | 4.34 -> 4.34 | 0.877 -> 0.888 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.478 -> 0.486 | 0.889 -> 0.894 | 1.53 -> 1.58 |
| rush yds (2026) | 592 | 26.13 -> 26.33 | 0.718 -> 0.846 | 0.50 -> 0.34 | 0.0% -> 2.2% | 0.416 -> 0.409 | 0.882 -> 0.882 | 1.77 -> 1.86 |
| rush yds (held-out) | 3267 | 25.71 -> 25.66 | 0.736 -> 0.863 | 0.50 -> 0.32 | 0.0% -> 2.9% | 0.423 -> 0.433 | 0.885 -> 0.882 | 1.77 -> 1.81 |
| receptions (2026) | 1733 | 1.68 -> 1.69 | 0.940 -> 0.941 | 0.29 -> 0.26 | 34.1% -> 34.0% | 0.530 -> 0.530 | 0.919 -> 0.905 | 1.80 -> 1.74 |
| receptions (held-out) | 9760 | 1.69 -> 1.69 | 0.939 -> 0.947 | 0.30 -> 0.26 | 32.0% -> 33.9% | 0.514 -> 0.515 | 0.926 -> 0.917 | 1.80 -> 1.75 |
| rec yds (2026) | 1733 | 23.56 -> 23.61 | 0.826 -> 0.910 | 0.34 -> 0.17 | 28.0% -> 40.7% | 0.412 -> 0.421 | 0.929 -> 0.863 | 2.33 -> 1.95 |
| rec yds (held-out) | 9760 | 23.27 -> 23.24 | 0.828 -> 0.918 | 0.34 -> 0.18 | 27.6% -> 39.6% | 0.407 -> 0.413 | 0.940 -> 0.875 | 2.32 -> 1.94 |
| rush+rec yds (2026) | 592 | 29.80 -> 29.71 | 0.654 -> 0.868 | 0.69 -> 0.40 | 0.0% -> 0.0% | 0.448 -> 0.449 | 0.870 -> 0.861 | 1.67 -> 1.73 |
| rush+rec yds (held-out) | 3267 | 29.69 -> 29.67 | 0.648 -> 0.866 | 0.69 -> 0.39 | 0.0% -> 0.1% | 0.433 -> 0.436 | 0.882 -> 0.874 | 1.67 -> 1.71 |
| team points (2026) | 358 | 8.04 -> 7.76 | 0.894 -> 0.888 | 0.50 -> 0.52 | 0.0% -> 0.0% | 0.534 -> 0.514 | 0.841 -> 0.897 | 1.45 -> 1.56 |
| team points (held-out) | 1990 | 7.86 -> 7.77 | 0.889 -> 0.886 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.514 -> 0.517 | 0.849 -> 0.874 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.002c / +0.000 | -0.003c / +0.000 | -0.010c / +0.000 | -0.005c / +0.000 | -0.004c / +0.000 | +0.012c / +0.000 | +0.014c / +0.000 | +0.001c / +0.000 | -0.008c / +0.000 | +0.013c / +0.000 | -0.006c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.003c / +0.000 | +0.001c / +0.000 | -0.004c / +0.000 | -0.007c / +0.000 | -0.042c / +0.000 | +0.005c / +0.000 | +0.000c / +0.000 | -0.009c / +0.000 | -0.005c / +0.000 | +0.002c / +0.000 | -0.005c / +0.000 |
| QB career wind split | wind_split | pbp | +0.005c / +0.000 | +0.009c / +0.000 | +0.007c / +0.000 | +0.005c / +0.000 | +0.013c / +0.000 | -0.007c / +0.000 | -0.009c / +0.000 | +0.008c / +0.000 | +0.009c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.009s / +0.000 | +0.010s / -0.000 | -0.013s / -0.001 | +0.015s / -0.000 | +0.015 / +0.000 | -0.010s / -0.006 | -0.024s / -0.026 | +0.015s / +0.000 | -0.008 / +0.005 | -0.018s / -0.012 | -0.005c / +0.000 |
| Lead/trail role split | state_split | pbp | -0.001c / +0.000 | -0.005c / +0.000 | -0.011c / +0.000 | -0.003c / +0.000 | +0.014c / +0.000 | +0.009c / +0.000 | +0.018c / +0.000 | -0.006c / +0.000 | -0.009c / +0.000 | +0.015c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | -0.001s / -0.012 | -0.003s / -0.010 | -0.017s / +0.008 | -0.058s / -0.000 | +0.027s / -0.002 | +0.010s / -0.001 | +0.002 / -0.015 | +0.011s / -0.000 | -0.006s / -0.001 | -0.006s / +0.002 | -0.089c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.001 / -0.001 | +0.001 / +0.000 | -0.002s / -0.005 | +0.014s / -0.000 | -0.014s / -0.000 | -0.008s / +0.000 | -0.005s / +0.000 | -0.001s / -0.000 | +0.002 / -0.000 | -0.003s / +0.001 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.006s / -0.000 | +0.011s / -0.001 | +0.010 / +0.007 | +0.001 / -0.000 | -0.000s / -0.000 | -0.004s / +0.000 | -0.003s / +0.002 | +0.016s / -0.000 | +0.008s / +0.000 | -0.003s / +0.002 | -0.004s / +0.000 |
| Referee crew tendencies | ref_plays | pbp | +0.000s / -0.001 | +0.000s / +0.000 | -0.007s / -0.003 | -0.010s / -0.000 | -0.042s / -0.000 | -0.013s / -0.001 | -0.021s / -0.006 | +0.004s / +0.000 | +0.003 / +0.013 | -0.012s / -0.008 | -0.014 / +0.006 |
| Seconds per play (pace) | pace | pbp | +0.002c / +0.000 | -0.005c / +0.000 | -0.001c / +0.000 | +0.002c / +0.000 | +0.002c / +0.000 | +0.004c / +0.000 | +0.009c / +0.000 | -0.008c / +0.000 | -0.001c / +0.000 | +0.012c / +0.000 | +0.005c / +0.000 |
| OL continuity | ol_cont | pbp | +0.001s / -0.001 | -0.003s / -0.001 | -0.002s / +0.009 | +0.014s / -0.000 | +0.005 / +0.000 | +0.022s / -0.000 | +0.024s / -0.005 | +0.008s / -0.000 | +0.013s / -0.007 | +0.024s / -0.009 | +0.009s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.002s / -0.001 | +0.001s / -0.001 | +0.000s / -0.012 | +0.012s / -0.000 | -0.013 / +0.000 | +0.007s / +0.000 | +0.012s / -0.001 | -0.003 / +0.000 | -0.007 / +0.014 | +0.011s / -0.004 | +0.003s / -0.000 |
| Pass rate over expected (PROE) | proe | pbp | -0.027c / +0.000 | -0.027c / +0.000 | -0.030c / +0.000 | -0.027c / +0.000 | +0.004c / +0.000 | +0.038c / +0.000 | +0.052c / +0.000 | -0.022c / +0.000 | -0.019c / +0.000 | +0.033c / +0.000 | +0.005c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.003s / -0.000 | +0.004s / -0.000 | +0.027 / +0.169 | +0.004 / +0.000 | +0.005s / -0.000 | -0.014s / -0.000 | +0.009 / +0.005 | +0.015s / -0.000 | +0.035s / -0.001 | +0.018s / +0.004 | +0.036 / +0.032 |
| Opponent pass/run defense | opp_run | pbp | +0.009 / +0.002 | +0.000 / -0.007 | +0.012 / +0.007 | +0.024 / +0.000 | +0.003 / +0.000 | +0.008 / +0.009 | +0.035 / +0.116 | -0.008s / -0.001 | -0.003s / -0.003 | +0.027 / +0.085 | +0.015s / -0.000 |
| Opponent points allowed | opp_pts | pbp | -0.008s / +0.002 | -0.006 / +0.000 | -0.003 / +0.013 | +0.003s / -0.000 | -0.072 / +0.002 | +0.013s / -0.001 | +0.022 / +0.026 | -0.013 / +0.001 | -0.004 / +0.005 | +0.018 / +0.038 | +0.044c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.004s / -0.001 | +0.008s / -0.000 | +0.004s / -0.006 | +0.011s / -0.000 | -0.019s / -0.000 | +0.009s / +0.000 | +0.024s / +0.000 | -0.001s / -0.000 | +0.001s / -0.001 | +0.029 / +0.025 | +0.010s / -0.001 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.014s / +0.001 | +0.006s / -0.000 | +0.007s / -0.001 | -0.026s / +0.000 | +0.015s / -0.000 | -0.009s / +0.000 | -0.024 / +0.002 | +0.000s / +0.000 | +0.002s / +0.001 | -0.011 / +0.013 | -0.033 / +0.029 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.012s / -0.000 | +0.004s / -0.001 | +0.004s / -0.000 | +0.001s / -0.001 | -0.011s / -0.004 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | +0.000s / -0.001 | +0.000s / -0.001 | +0.002s / +0.008 | +0.022 / +0.002 | +0.044s / -0.000 | +0.007s / +0.001 | +0.016 / +0.042 | -0.010s / -0.001 | -0.008s / -0.020 | +0.012 / +0.022 | +0.003s / +0.000 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.021s / -0.001 | -0.026s / +0.001 | -0.025s / -0.015 | -0.031s / -0.000 | -0.066 / +0.001 | +0.010s / -0.001 | +0.004s / -0.004 | -0.002s / -0.000 | +0.001s / +0.001 | +0.007s / +0.000 | -0.009s / +0.000 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.004s / -0.001 | -0.002s / -0.000 | -0.002s / -0.004 | +0.018s / +0.000 | -0.006s / -0.000 | +0.004s / +0.000 | -0.005 / -0.013 | -0.002s / +0.000 | -0.004s / -0.003 | -0.003 / -0.011 | +0.001 / +0.002 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.008s / +0.000 | -0.010s / +0.001 | -0.016 / +0.056 | -0.010s / -0.000 | -0.032s / -0.000 | +0.018 / +0.003 | +0.018s / -0.001 | -0.002s / -0.000 | -0.001s / -0.000 | +0.012s / -0.001 | -0.006s / -0.000 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.013c / +0.000 | +0.010c / +0.000 | +0.010c / +0.000 | -0.016c / +0.000 | -0.018c / +0.000 | -0.014c / +0.000 | -0.034c / +0.000 | +0.016c / +0.000 | +0.012c / +0.000 | -0.029c / +0.000 | -0.004c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.020s / +0.001 | +0.022s / +0.001 | +0.013s / -0.011 | +0.045 / +0.001 | -0.008s / -0.000 | +0.007s / +0.001 | +0.002s / -0.001 | +0.011 / +0.000 | +0.004s / +0.001 | -0.003s / +0.003 | +0.012s / +0.002 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.008s / -0.002 | -0.008s / +0.000 | -0.006s / -0.000 | -0.003s / -0.000 | -0.058s / +0.000 | +0.002s / -0.000 | +0.001 / -0.001 | -0.014s / +0.000 | -0.016s / +0.001 | -0.002s / -0.001 | -0.003s / -0.000 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.006s / -0.001 | +0.010s / -0.001 | +0.002s / -0.009 | +0.006s / -0.000 | +0.047 / +0.000 | +0.004 / -0.001 | +0.005 / -0.016 | -0.007s / -0.000 | -0.018s / -0.003 | -0.006s / -0.057 | -0.032 / +0.023 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | -0.000s / -0.003 | -0.014 / +0.009 | -0.007s / -0.002 | -0.006 / +0.000 | -0.000s / -0.000 | +0.014s / +0.000 | +0.028s / +0.005 | +0.018 / -0.001 | +0.021 / +0.018 | +0.025s / +0.002 | +0.011s / -0.001 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.003s / -0.003 | +0.009 / +0.001 | +0.000s / +0.000 | -0.030s / +0.000 | +0.031s / -0.000 | -0.004s / -0.000 | -0.008s / +0.000 | +0.007s / +0.000 | +0.022s / +0.001 | +0.002s / +0.001 | +0.017s / -0.003 |
| Head-to-head vs this opponent | h2h | pbp | +0.001s / -0.001 | +0.005s / -0.000 | +0.008s / -0.002 | -0.033s / -0.001 | -0.005s / -0.000 | -0.003s / -0.000 | -0.025s / -0.003 | -0.006s / +0.000 | -0.010s / +0.002 | -0.026 / +0.024 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.000s / +0.000 | -0.005s / -0.001 | +0.004s / +0.002 | -0.010s / -0.000 | -0.015s / +0.000 | -0.001s / -0.001 | -0.001s / -0.002 | -0.000s / -0.000 | +0.008s / -0.000 | -0.005s / -0.009 | -0.003 / +0.003 |
| Situational spots | lookahead | pbp | -0.003s / -0.001 | -0.007s / +0.000 | -0.004s / -0.002 | -0.004s / -0.000 | -0.011s / +0.000 | -0.010s / -0.000 | -0.004s / -0.003 | -0.007 / -0.000 | -0.000s / -0.000 | -0.001s / -0.001 | -0.009 / -0.007 |
| Situational spots | revenge | pbp | -0.008s / -0.003 | -0.009 / -0.004 | -0.012s / -0.002 | -0.020s / -0.000 | +0.010s / +0.000 | -0.001s / +0.000 | +0.011s / -0.001 | +0.003s / -0.000 | -0.002s / -0.001 | +0.005s / +0.000 | +0.009s / +0.000 |
| Situational spots | hotseat | pbp | -0.009s / -0.001 | -0.006s / +0.000 | -0.005s / -0.025 | -0.011s / -0.000 | -0.012s / +0.000 | +0.003s / +0.000 | -0.001 / +0.011 | -0.003s / -0.000 | +0.001s / +0.000 | +0.001 / +0.008 | -0.005s / -0.001 |
| Stadium kicking factor | kick_stadium | pbp | +0.003s / -0.001 | +0.006s / -0.000 | +0.014 / +0.019 | +0.027s / -0.000 | -0.001s / -0.000 | -0.013s / -0.003 | -0.013 / +0.002 | +0.000s / -0.000 | +0.011s / -0.001 | -0.010s / -0.008 | +0.022 / +0.015 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002s / +0.000 | +0.004s / -0.001 | -0.037 / +0.004 | -0.042 / +0.048 | -0.018s / +0.000 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.018s / -0.006 | +0.019s / -0.004 | +0.023s / +0.000 | +0.028s / -0.000 | +0.028s / +0.000 | -0.006s / +0.000 | -0.007s / +0.000 | +0.002 / +0.000 | +0.001 / -0.000 | -0.006 / +0.001 | +0.010s / -0.002 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.001s / -0.002 | -0.002s / -0.001 | +0.001s / -0.007 | -0.028s / +0.000 | -0.020s / -0.000 | -0.009s / -0.000 | -0.004s / -0.002 | -0.001s / +0.000 | +0.005 / -0.001 | -0.003s / -0.002 | +0.004 / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.001s / -0.001 | -0.002s / -0.001 | +0.000s / -0.021 | +0.023s / +0.000 | +0.010s / -0.000 | +0.007s / -0.001 | -0.001s / -0.007 | +0.006 / +0.000 | +0.009 / +0.008 | -0.010s / -0.012 | +0.001s / -0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | -0.000s / -0.000 | +0.001 / +0.003 | +0.001 / +0.018 | -0.024s / -0.000 | -0.006s / -0.000 | +0.003s / -0.001 | +0.006s / -0.004 | -0.004s / -0.000 | -0.013s / -0.005 | +0.003s / -0.001 | -0.001s / -0.001 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.013s / -0.000 | +0.012s / -0.001 | +0.011s / -0.004 | +0.001s / -0.000 | +0.041 / +0.000 | -0.005s / +0.000 | -0.008 / +0.012 | +0.009s / -0.000 | +0.009 / -0.000 | -0.006s / +0.001 | -0.021s / +0.003 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.018 / +0.011 | -0.011s / -0.001 | -0.002s / -0.006 | +0.034 / +0.000 | -0.037 / +0.001 | +0.005s / +0.000 | -0.021s / -0.010 | -0.011s / -0.000 | -0.005 / +0.012 | -0.021s / -0.021 | +0.012s / -0.001 |
| Precipitation | precip | pbp | -0.001c / +0.000 | -0.014c / +0.000 | -0.020c / +0.000 | -0.032c / +0.000 | -0.003c / +0.000 | +0.006c / +0.000 | +0.002c / +0.000 | -0.025c / +0.000 | -0.031c / +0.000 | -0.000c / +0.000 | -0.032c / +0.000 |
| NGS rushing and receiving tracking | ngs_ryoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.031s / -0.000 | -0.011 / +0.007 | +0.003s / -0.000 | +0.004s / -0.001 | -0.007s / -0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_box8 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.004s / -0.000 | -0.006s / -0.006 | +0.002s / -0.000 | +0.006s / -0.000 | +0.001s / -0.008 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_ttlos | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.018s / +0.000 | -0.015s / +0.004 | +0.000s / +0.000 | +0.001s / -0.000 | -0.017 / +0.010 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_sep | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.016 / +0.002 | +0.015 / +0.011 | -0.003s / +0.000 | -0.004s / +0.000 | +0.005s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_cush | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.014 / +0.002 | +0.014 / +0.011 | -0.006s / -0.000 | +0.002s / -0.000 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_yacoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.034s / -0.001 | +0.033s / -0.008 | +0.023 / +0.000 | +0.004s / -0.001 | +0.018s / -0.019 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_aysh | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002 / +0.001 | -0.003 / +0.003 | +0.002s / -0.000 | +0.000s / -0.001 | +0.003s / -0.001 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_pbwr | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_rbwr | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_prwr | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_rswr | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | opp_havoc | partial-data | -0.007s / -0.004 | -0.011s / +0.001 | -0.002 / -0.014 | -0.024s / +0.000 | +0.021s / -0.000 | +0.010s / +0.001 | +0.028s / -0.004 | -0.009 / +0.000 | -0.010s / -0.001 | +0.014s / +0.002 | -0.011s / -0.002 |
| Havoc, NGS pass rush, base front and situational splits | opp_blitz_ngs | partial-data | +0.017 / +0.019 | +0.020 / +0.008 | +0.022 / +0.096 | +0.024s / -0.001 | +0.011 / +0.000 | -0.020s / -0.000 | -0.018s / -0.000 | +0.019 / +0.001 | +0.017 / +0.009 | -0.010s / -0.003 | +0.003 / +0.003 |
| Havoc, NGS pass rush, base front and situational splits | opp_qbsep | partial-data | +0.008s / -0.004 | +0.008s / -0.000 | +0.006s / -0.020 | -0.011s / -0.000 | -0.014 / +0.000 | +0.006s / -0.001 | +0.012s / +0.003 | +0.010s / -0.000 | -0.001s / -0.000 | +0.007s / +0.004 | +0.004 / +0.008 |
| Havoc, NGS pass rush, base front and situational splits | opp_front34 | partial-data | +0.001s / -0.005 | -0.000s / -0.001 | -0.005s / -0.031 | -0.012s / -0.000 | +0.021s / -0.000 | -0.003s / -0.008 | -0.005s / -0.030 | -0.006s / -0.000 | -0.006s / -0.003 | -0.005s / -0.026 | +0.003s / -0.002 |
| Havoc, NGS pass rush, base front and situational splits | sit_third | partial-data | -0.000s / +0.000 | -0.007s / +0.003 | -0.006s / +0.005 | -0.045 / +0.001 | -0.014s / +0.000 | -0.038 / +0.003 | -0.052s / -0.002 | -0.007s / +0.000 | -0.001 / +0.000 | -0.038 / +0.026 | -0.020 / +0.032 |
| Havoc, NGS pass rush, base front and situational splits | sit_rz | partial-data | +0.002s / -0.002 | -0.006s / +0.000 | -0.001s / -0.021 | -0.009s / -0.000 | +0.015s / +0.000 | -0.002 / -0.001 | +0.007 / +0.005 | +0.002s / -0.000 | +0.006s / -0.002 | +0.016s / +0.008 | -0.008 / +0.004 |
| Havoc, NGS pass rush, base front and situational splits | pu_3d_oe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.020s / +0.001 | +0.028 / +0.004 | +0.006s / +0.000 | -0.003 / +0.002 | +0.023 / +0.008 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_rz_td | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.010 / +0.002 | +0.008 / +0.004 | +0.006s / -0.001 | +0.005s / -0.010 | +0.010 / +0.001 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers11 | partial-data | -0.002s / -0.001 | -0.003 / +0.001 | +0.010s / -0.050 | +0.018s / -0.000 | -0.043s / -0.000 | -0.003s / -0.000 | -0.010s / -0.011 | -0.012s / -0.000 | -0.010s / -0.003 | -0.008s / -0.018 | +0.030s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers12 | partial-data | -0.006s / -0.002 | -0.004s / -0.001 | +0.008s / -0.005 | -0.003s / -0.000 | -0.047s / -0.000 | -0.009s / -0.002 | -0.010s / -0.009 | -0.010s / -0.000 | -0.005s / -0.004 | -0.008s / -0.011 | +0.020s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers21 | partial-data | -0.008s / -0.005 | -0.003s / -0.003 | +0.009s / -0.005 | +0.017 / +0.000 | -0.049s / -0.000 | +0.003s / -0.003 | -0.009s / -0.004 | -0.012s / -0.000 | -0.012s / -0.007 | -0.000s / -0.003 | +0.024 / +0.005 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_man | partial-data | +0.008s / -0.001 | -0.001s / +0.001 | +0.013s / +0.001 | +0.010s / -0.000 | -0.063 / +0.000 | -0.010s / -0.000 | -0.014s / +0.000 | -0.009s / +0.000 | +0.005s / -0.001 | -0.019s / -0.005 | +0.005 / +0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov3 | partial-data | +0.001s / -0.000 | +0.000s / -0.001 | +0.013s / -0.004 | +0.008s / -0.000 | -0.053s / -0.000 | +0.005 / -0.001 | +0.006s / -0.004 | -0.005s / -0.000 | +0.002s / +0.000 | -0.001s / -0.008 | +0.021 / +0.006 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov4 | partial-data | -0.006s / +0.001 | -0.012 / +0.001 | -0.017 / +0.192 | -0.002s / -0.000 | -0.030s / -0.000 | -0.009s / -0.000 | -0.009 / -0.017 | -0.009s / -0.000 | -0.017 / +0.010 | -0.014 / -0.017 | -0.007s / -0.005 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_rush5 | partial-data | -0.009 / -0.003 | -0.007 / -0.004 | -0.002 / -0.007 | +0.017s / -0.001 | -0.022s / -0.000 | -0.003 / +0.000 | +0.006s / -0.010 | +0.000s / -0.000 | -0.002s / -0.001 | +0.005s / -0.005 | +0.001s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers13 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers22 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2te | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2rb | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_3wr | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_zone | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_closed | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_open | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 |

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
- pfr_advstats_rush_2026: available (31518)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (501910)
- ftn_charting_2023: available (567781)
- ftn_charting_2024: available (563180)
- ftn_charting_2025: available (556492)
- ftn_charting_2026: available (366589)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (23039)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (111016)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (3796578)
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
- free:espn_trench_live: available (have a snapshot through the previous week)
- free:espn_trench_history: available ({'2026': [12]})
- free:sharp_personnel_live: available (None)
- free:sharp_personnel_live_saved: available (None)
- free:sharp_coverage_live: available (None)
- free:sharp_coverage_live_saved: available (None)
- free:sleeper_players: available (None)
- free:sleeper_projections: available (None)
- officials_csv: available (2068251)
- injuries_2021: available (126242)
- injuries_2022: available (129611)
- injuries_2023: available (126566)
- injuries_2024: available (139253)
- injuries_2025: available (97472)
- injuries_2026: available (74063)

## Stage 3 free sources (football only; walk-forward; 0 when unavailable)

Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed's own active window (from its first
data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.

| feature | coverage in active window | rows with data | window start | active |
|---|---|---|---|---|
| ol_pbwr | 0% | 0/0 (min 160) | - | no (held at 0) |
| ol_rbwr | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_dl_prwr | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_dl_rswr | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_havoc | 99% | 3027/3044 (min 160) | 202102 | yes |
| opp_blitz_ngs | 100% | 3044/3044 (min 160) | 202102 | yes |
| opp_qbsep | 100% | 3044/3044 (min 160) | 202102 | yes |
| opp_front34 | 100% | 358/358 (min 160) | 202601 | yes |
| sit_third | 99% | 3027/3044 (min 160) | 202102 | yes |
| sit_rz | 99% | 3027/3044 (min 160) | 202102 | yes |
| pers11 | 100% | 3076/3076 (min 160) | 202101 | yes |
| pers12 | 100% | 3076/3076 (min 160) | 202101 | yes |
| pers21 | 100% | 3076/3076 (min 160) | 202101 | yes |
| opp_man | 100% | 3076/3076 (min 160) | 202101 | yes |
| opp_cov3 | 100% | 3076/3076 (min 160) | 202101 | yes |
| opp_cov4 | 100% | 3076/3076 (min 160) | 202101 | yes |
| opp_rush5 | 100% | 3076/3076 (min 160) | 202101 | yes |
| pers13 | 0% | 0/0 (min 160) | - | no (held at 0) |
| pers22 | 0% | 0/0 (min 160) | - | no (held at 0) |
| pers_2te | 0% | 0/0 (min 160) | - | no (held at 0) |
| pers_2rb | 0% | 0/0 (min 160) | - | no (held at 0) |
| pers_3wr | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_zone | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_mid_closed | 0% | 0/0 (min 160) | - | no (held at 0) |
| opp_mid_open | 0% | 0/0 (min 160) | - | no (held at 0) |
| ngs_ryoe | 79% | 5925/7533 (min 200) | 202101 | yes |
| ngs_box8 | 79% | 5984/7533 (min 200) | 202101 | yes |
| ngs_ttlos | 79% | 5984/7533 (min 200) | 202101 | yes |
| ngs_sep | 60% | 17029/28414 (min 200) | 202101 | yes |
| ngs_cush | 60% | 17029/28414 (min 200) | 202101 | yes |
| ngs_yacoe | 60% | 17015/28414 (min 200) | 202101 | yes |
| ngs_aysh | 60% | 17029/28414 (min 200) | 202101 | yes |
| pu_3d_oe | 91% | 25572/28119 (min 200) | 202102 | yes |
| pu_rz_td | 86% | 24174/28119 (min 200) | 202102 | yes |

Source health: nflverse_ngs_rush=ok; nflverse_ngs_rec=ok; sdv_adv_defensive_2021=ok; sdv_adv_defensive_2022=ok; sdv_adv_defensive_2023=ok; sdv_adv_defensive_2024=ok; sdv_adv_defensive_2025=ok; sdv_adv_defensive_2026=ok; sdv_adv_situational_2021=ok; sdv_adv_situational_2022=ok; sdv_adv_situational_2023=ok; sdv_adv_situational_2024=ok; sdv_adv_situational_2025=ok; sdv_adv_situational_2026=ok; sdv_pass_rushers_2021=ok; sdv_pass_rushers_2022=ok; sdv_pass_rushers_2023=ok; sdv_pass_rushers_2024=ok; sdv_pass_rushers_2025=ok; sdv_pass_rushers_2026=ok; sdv_adv_player_usage_2021=ok; sdv_adv_player_usage_2022=ok; sdv_adv_player_usage_2023=ok; sdv_adv_player_usage_2024=ok; sdv_adv_player_usage_2025=ok; sdv_adv_player_usage_2026=ok; sdv_depthcharts_2026=ok; sdv_team_tendencies_2026=ok; nflverse_participation_2020=ok; nflverse_participation_2021=ok; nflverse_participation_2022=ok; nflverse_participation_2023=ok; nflverse_participation_2024=ok; nflverse_participation_2025=ok; espn_trench_live=ok; espn_trench_history=ok; sharp_personnel_live=ok; sharp_personnel_live_saved=ok; sharp_coverage_live=ok; sharp_coverage_live_saved=ok; sleeper_players=ok; sleeper_projections=ok

State rows for the upcoming week (2026, 13): 248
