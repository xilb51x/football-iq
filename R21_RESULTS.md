# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-01 12:42 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 351 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.6% | 1.36 | 0.875 | 0.903 |
| pass att (held-out) | 1946 | 0.0% | 21 / 30.8 / 41 | 0.64 | 0.6% | 1.36 | 0.874 | 0.896 |
| completions (2026) | 351 | 0.0% | 13 / 20.0 / 27 | 0.61 | 0.3% | 1.39 | 0.875 | 0.895 |
| completions (held-out) | 1946 | 0.0% | 13 / 20.0 / 27 | 0.61 | 0.5% | 1.39 | 0.877 | 0.902 |
| pass yds (2026) | 351 | 0.0% | 140 / 229.3 / 320 | 0.57 | 0.9% | 1.43 | 0.869 | 0.877 |
| pass yds (held-out) | 1946 | 0.0% | 140 / 229.3 / 320 | 0.57 | 0.9% | 1.43 | 0.862 | 0.892 |
| pass TDs (2026) | 351 | 0.0% | 0 / 1.4 / 3 | 0.05 | 92.9% | 2.08 | 0.991 | 0.949 |
| pass TDs (held-out) | 1946 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.5% | 2.11 | 0.994 | 0.943 |
| INTs (2026) | 351 | 0.0% | 0 / 0.6 / 2 | 0.00 | 100.0% | 2.65 | 1.000 | 0.949 |
| INTs (held-out) | 1946 | 0.0% | 0 / 0.6 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.927 |
| rush att (2026) | 592 | 0.0% | 5 / 11.1 / 18 | 0.47 | 10.1% | 1.54 | 0.900 | 0.875 |
| rush att (held-out) | 3267 | 0.0% | 5 / 11.1 / 18 | 0.46 | 9.9% | 1.55 | 0.906 | 0.886 |
| rush yds (2026) | 592 | 0.0% | 10 / 47.5 / 85 | 0.29 | 27.7% | 1.75 | 0.882 | 0.872 |
| rush yds (held-out) | 3267 | 0.0% | 10 / 47.5 / 85 | 0.27 | 31.8% | 1.77 | 0.903 | 0.880 |
| receptions (2026) | 1733 | 0.0% | 1 / 3.1 / 6 | 0.24 | 46.1% | 1.78 | 0.956 | 0.917 |
| receptions (held-out) | 9760 | 0.0% | 1 / 3.1 / 6 | 0.25 | 44.3% | 1.77 | 0.955 | 0.925 |
| rec yds (2026) | 1733 | 0.0% | 0 / 33.5 / 65 | 0.17 | 53.6% | 1.91 | 0.917 | 0.861 |
| rec yds (held-out) | 9760 | 0.0% | 0 / 33.5 / 65 | 0.19 | 52.6% | 1.90 | 0.917 | 0.876 |
| rush+rec yds (2026) | 592 | 0.0% | 20 / 59.5 / 105 | 0.35 | 19.8% | 1.67 | 0.894 | 0.853 |
| rush+rec yds (held-out) | 3267 | 0.0% | 20 / 59.5 / 105 | 0.34 | 20.7% | 1.68 | 0.895 | 0.878 |
| team points (2026) | 358 | 0.0% | 11.5 / 23.0 / 35 | 0.49 | 0.0% | 1.51 | 0.902 | 0.908 |
| team points (held-out) | 1990 | 0.0% | 11.5 / 23.0 / 35 | 0.49 | 1.4% | 1.51 | 0.887 | 0.886 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 351 | 7.56 -> 7.64 | 0.858 -> 0.872 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.499 -> 0.507 | 0.849 -> 0.875 | 1.28 -> 1.33 |
| pass att (held-out) | 1946 | 7.55 -> 7.61 | 0.843 -> 0.860 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.503 -> 0.502 | 0.861 -> 0.879 | 1.28 -> 1.33 |
| completions (2026) | 351 | 5.25 -> 5.29 | 0.880 -> 0.880 | 0.67 -> 0.63 | 0.0% -> 0.0% | 0.527 -> 0.530 | 0.849 -> 0.875 | 1.29 -> 1.35 |
| completions (held-out) | 1946 | 5.29 -> 5.30 | 0.861 -> 0.865 | 0.66 -> 0.63 | 0.0% -> 0.0% | 0.529 -> 0.529 | 0.853 -> 0.881 | 1.29 -> 1.35 |
| pass yds (2026) | 351 | 63.45 -> 63.69 | 0.872 -> 0.863 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.510 -> 0.504 | 0.923 -> 0.880 | 1.52 -> 1.42 |
| pass yds (held-out) | 1946 | 64.93 -> 64.98 | 0.860 -> 0.850 | 0.59 -> 0.60 | 0.0% -> 0.0% | 0.492 -> 0.485 | 0.932 -> 0.873 | 1.52 -> 1.41 |
| pass TDs (2026) | 351 | 0.91 -> 0.90 | 0.917 -> 0.977 | 0.34 -> 0.09 | 51.9% -> 86.6% | 0.621 -> 0.627 | 0.869 -> 0.943 | 1.61 -> 2.05 |
| pass TDs (held-out) | 1946 | 0.92 -> 0.92 | 0.917 -> 0.974 | 0.33 -> 0.12 | 54.7% -> 83.8% | 0.613 -> 0.624 | 0.870 -> 0.931 | 1.61 -> 2.03 |
| INTs (2026) | 351 | 0.64 -> 0.64 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.9% -> 100.0% | 0.715 -> 0.687 | 0.903 -> 0.952 | 1.89 -> 2.73 |
| INTs (held-out) | 1946 | 0.69 -> 0.69 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.8% -> 100.0% | 0.684 -> 0.643 | 0.876 -> 0.937 | 1.87 -> 2.82 |
| rush att (2026) | 592 | 4.42 -> 4.43 | 0.900 -> 0.897 | 0.47 -> 0.49 | 0.0% -> 0.0% | 0.486 -> 0.500 | 0.872 -> 0.880 | 1.53 -> 1.56 |
| rush att (held-out) | 3267 | 4.34 -> 4.33 | 0.877 -> 0.890 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.478 -> 0.487 | 0.889 -> 0.891 | 1.53 -> 1.58 |
| rush yds (2026) | 592 | 26.13 -> 26.18 | 0.718 -> 0.846 | 0.50 -> 0.35 | 0.0% -> 2.5% | 0.416 -> 0.410 | 0.882 -> 0.880 | 1.77 -> 1.85 |
| rush yds (held-out) | 3267 | 25.71 -> 25.60 | 0.736 -> 0.862 | 0.50 -> 0.32 | 0.0% -> 2.9% | 0.423 -> 0.422 | 0.885 -> 0.884 | 1.77 -> 1.82 |
| receptions (2026) | 1733 | 1.68 -> 1.68 | 0.940 -> 0.941 | 0.29 -> 0.26 | 34.1% -> 34.0% | 0.530 -> 0.534 | 0.919 -> 0.904 | 1.80 -> 1.73 |
| receptions (held-out) | 9760 | 1.69 -> 1.69 | 0.939 -> 0.946 | 0.30 -> 0.26 | 32.0% -> 33.8% | 0.514 -> 0.517 | 0.926 -> 0.916 | 1.80 -> 1.75 |
| rec yds (2026) | 1733 | 23.56 -> 23.55 | 0.826 -> 0.912 | 0.34 -> 0.17 | 28.0% -> 40.9% | 0.412 -> 0.420 | 0.929 -> 0.867 | 2.33 -> 1.95 |
| rec yds (held-out) | 9760 | 23.27 -> 23.25 | 0.828 -> 0.918 | 0.34 -> 0.18 | 27.6% -> 39.7% | 0.407 -> 0.409 | 0.940 -> 0.877 | 2.32 -> 1.95 |
| rush+rec yds (2026) | 592 | 29.80 -> 29.64 | 0.654 -> 0.863 | 0.69 -> 0.40 | 0.0% -> 0.2% | 0.448 -> 0.456 | 0.870 -> 0.860 | 1.67 -> 1.72 |
| rush+rec yds (held-out) | 3267 | 29.69 -> 29.62 | 0.648 -> 0.866 | 0.69 -> 0.39 | 0.0% -> 0.2% | 0.433 -> 0.433 | 0.882 -> 0.878 | 1.67 -> 1.71 |
| team points (2026) | 358 | 8.04 -> 7.79 | 0.894 -> 0.891 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.534 -> 0.517 | 0.841 -> 0.897 | 1.45 -> 1.55 |
| team points (held-out) | 1990 | 7.86 -> 7.77 | 0.889 -> 0.884 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.514 -> 0.517 | 0.849 -> 0.876 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.002c / +0.000 | -0.002c / +0.000 | -0.009c / +0.000 | -0.003c / +0.000 | -0.005c / +0.000 | +0.011c / +0.000 | +0.014c / +0.000 | +0.000c / +0.000 | -0.008c / +0.000 | +0.012c / +0.000 | -0.005c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.003c / +0.000 | +0.002c / +0.000 | -0.002c / +0.000 | -0.004c / +0.000 | -0.044c / +0.000 | +0.004c / +0.000 | +0.001c / +0.000 | -0.008c / +0.000 | -0.004c / +0.000 | -0.000c / +0.000 | -0.001c / +0.000 |
| QB career wind split | wind_split | pbp | +0.004c / +0.000 | +0.008c / +0.000 | +0.007c / +0.000 | +0.005c / +0.000 | +0.011c / +0.000 | -0.005c / +0.000 | -0.008c / +0.000 | +0.008c / +0.000 | +0.009c / +0.000 | -0.009c / +0.000 | +0.002c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.009s / +0.001 | +0.009s / +0.000 | -0.011s / -0.013 | +0.017s / -0.000 | +0.018 / -0.000 | -0.010s / -0.002 | -0.020s / -0.003 | +0.015 / +0.000 | -0.008s / -0.000 | -0.015s / +0.000 | -0.006c / +0.000 |
| Lead/trail role split | state_split | pbp | +0.001c / +0.000 | -0.001c / +0.000 | -0.008c / +0.000 | +0.008c / +0.000 | +0.023c / +0.000 | +0.011c / +0.000 | +0.019c / +0.000 | -0.005c / +0.000 | -0.008c / +0.000 | +0.015c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | +0.002s / -0.015 | -0.005s / -0.006 | -0.021 / +0.099 | -0.082s / -0.001 | +0.022s / -0.002 | -0.013s / +0.000 | -0.029s / -0.002 | +0.012s / -0.000 | -0.003s / -0.000 | -0.022s / +0.005 | -0.102c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.001 / -0.001 | +0.000s / -0.001 | -0.002s / -0.005 | +0.012s / -0.000 | -0.012s / +0.000 | -0.005s / +0.000 | -0.003s / +0.001 | -0.003s / -0.000 | +0.001 / -0.001 | -0.002s / -0.001 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.006s / +0.000 | +0.011s / -0.001 | +0.009 / -0.004 | +0.000s / -0.000 | +0.000s / -0.000 | -0.004s / +0.000 | -0.003s / +0.002 | +0.016s / -0.000 | +0.008s / +0.001 | -0.003 / +0.013 | -0.004s / +0.001 |
| Referee crew tendencies | ref_plays | pbp | +0.000s / -0.001 | -0.000s / +0.001 | -0.007s / -0.003 | -0.011s / -0.000 | -0.043s / -0.000 | -0.013s / -0.001 | -0.021s / -0.010 | +0.003 / +0.001 | +0.003 / +0.008 | -0.012s / -0.007 | -0.015 / +0.005 |
| Seconds per play (pace) | pace | pbp | +0.002c / +0.000 | -0.005c / +0.000 | -0.002c / +0.000 | +0.003c / +0.000 | +0.001c / +0.000 | +0.008c / +0.000 | +0.011c / +0.000 | -0.007c / +0.000 | -0.001c / +0.000 | +0.014c / +0.000 | +0.008c / +0.000 |
| OL continuity | ol_cont | pbp | +0.001s / -0.001 | -0.003s / -0.001 | -0.002s / -0.002 | +0.013s / -0.000 | +0.002s / +0.000 | +0.022 / +0.003 | +0.024s / -0.002 | +0.007s / -0.000 | +0.013s / -0.003 | +0.024s / -0.004 | +0.010s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.003s / -0.001 | -0.000s / -0.001 | -0.001s / -0.013 | +0.012s / -0.001 | -0.015 / +0.000 | +0.009s / -0.000 | +0.013s / +0.001 | -0.004 / +0.000 | -0.008 / +0.017 | +0.011s / -0.003 | +0.003s / -0.001 |
| Pass rate over expected (PROE) | proe | pbp | -0.026c / +0.000 | -0.027c / +0.000 | -0.031c / +0.000 | -0.031c / +0.000 | +0.005c / +0.000 | +0.032c / +0.000 | +0.046c / +0.000 | -0.022c / +0.000 | -0.019c / +0.000 | +0.027c / +0.000 | +0.002c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.001s / -0.001 | +0.007s / -0.000 | +0.029 / +0.187 | +0.015 / +0.001 | -0.005s / +0.000 | -0.010s / -0.000 | +0.011 / +0.004 | +0.017 / -0.000 | +0.037s / -0.012 | +0.019s / +0.002 | +0.042 / +0.029 |
| Opponent pass/run defense | opp_run | pbp | +0.006s / -0.000 | -0.002 / -0.003 | +0.009 / -0.033 | +0.024 / +0.000 | -0.003s / -0.000 | +0.012 / +0.006 | +0.040 / +0.138 | -0.010s / -0.000 | -0.005s / -0.004 | +0.030 / +0.085 | +0.017s / +0.001 |
| Opponent points allowed | opp_pts | pbp | -0.006 / +0.005 | -0.000 / -0.000 | +0.002 / +0.019 | +0.017s / +0.000 | -0.076 / +0.003 | +0.017s / -0.001 | +0.025 / +0.015 | -0.011 / +0.001 | -0.002 / +0.001 | +0.017 / +0.014 | +0.052c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.002s / -0.001 | +0.006s / -0.001 | +0.002s / -0.009 | +0.005s / -0.000 | -0.018s / -0.000 | +0.011s / -0.000 | +0.026s / +0.005 | -0.000s / -0.000 | +0.001s / -0.002 | +0.032 / -0.004 | +0.007s / -0.001 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.016s / -0.000 | +0.009s / +0.000 | +0.011s / -0.001 | -0.023 / +0.002 | +0.018s / -0.000 | -0.011s / +0.000 | -0.026s / +0.002 | +0.003s / +0.000 | +0.006s / +0.001 | -0.012s / +0.000 | -0.032 / +0.028 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.006s / +0.000 | +0.002s / -0.002 | +0.004s / -0.000 | +0.001s / -0.001 | -0.010s / -0.005 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | +0.002s / -0.001 | +0.001s / -0.001 | +0.003s / -0.008 | +0.015 / +0.001 | +0.046s / +0.000 | +0.001s / +0.000 | +0.009s / +0.008 | -0.008s / -0.001 | -0.005s / -0.018 | +0.008 / +0.006 | +0.000s / -0.001 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.024s / +0.001 | -0.027s / +0.000 | -0.025s / -0.043 | -0.028s / +0.000 | -0.071 / +0.001 | +0.007s / -0.002 | +0.002s / -0.003 | -0.005s / -0.000 | -0.004s / +0.001 | +0.006s / -0.003 | -0.009s / -0.000 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.004s / -0.001 | -0.002s / -0.000 | -0.001s / -0.007 | +0.018s / -0.000 | -0.010s / -0.000 | -0.002s / -0.000 | -0.009 / -0.023 | -0.004s / -0.000 | -0.005s / -0.002 | -0.006s / -0.021 | +0.000 / +0.001 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.009s / +0.000 | -0.011s / +0.001 | -0.018 / +0.009 | -0.011s / -0.000 | -0.032s / -0.000 | +0.018 / +0.004 | +0.020 / +0.034 | -0.002s / -0.000 | -0.001s / -0.001 | +0.012s / -0.006 | -0.007s / -0.002 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.008c / +0.000 | +0.003c / +0.000 | +0.005c / +0.000 | -0.022c / +0.000 | -0.017c / +0.000 | -0.017c / +0.000 | -0.035c / +0.000 | +0.010c / +0.000 | +0.009c / +0.000 | -0.030c / +0.000 | -0.010c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.020s / -0.007 | +0.025 / +0.003 | +0.013s / -0.017 | +0.053 / +0.002 | -0.006s / -0.000 | +0.009 / +0.002 | +0.003s / -0.005 | +0.015 / +0.000 | +0.005 / +0.001 | -0.000s / +0.002 | +0.017 / +0.013 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.008s / -0.005 | -0.008s / -0.000 | -0.007s / +0.003 | -0.005s / -0.000 | -0.059s / +0.000 | -0.005s / +0.000 | -0.003s / +0.002 | -0.013 / +0.000 | -0.016s / +0.002 | -0.005s / +0.003 | -0.005s / -0.000 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.006s / -0.001 | +0.011s / -0.000 | +0.002s / -0.021 | +0.007s / -0.000 | +0.047 / +0.000 | +0.004s / -0.001 | +0.004 / -0.018 | -0.007s / -0.000 | -0.019s / -0.002 | -0.007s / -0.014 | -0.032 / +0.012 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | -0.001s / -0.003 | -0.016 / +0.008 | -0.008s / -0.000 | -0.008s / -0.000 | -0.001s / -0.000 | +0.012s / -0.000 | +0.024s / +0.001 | +0.018s / -0.001 | +0.022 / +0.004 | +0.023s / -0.003 | +0.009s / +0.001 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.003 / -0.001 | +0.008s / -0.000 | +0.000s / +0.001 | -0.028s / +0.000 | +0.028s / -0.000 | -0.000s / +0.000 | -0.008s / -0.001 | +0.006s / +0.000 | +0.021s / +0.002 | +0.001s / -0.001 | +0.018s / -0.004 |
| Head-to-head vs this opponent | h2h | pbp | +0.002s / -0.001 | +0.006s / +0.000 | +0.009s / +0.004 | -0.032s / -0.000 | -0.006s / -0.000 | -0.003s / -0.000 | -0.024 / +0.005 | -0.006s / +0.000 | -0.009s / -0.000 | -0.025 / +0.035 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.001s / +0.000 | -0.005s / -0.000 | +0.004s / -0.002 | -0.010s / +0.000 | -0.015s / -0.000 | -0.002s / -0.001 | -0.004s / -0.001 | -0.000s / -0.000 | +0.008s / -0.000 | -0.007s / -0.008 | -0.004 / +0.002 |
| Situational spots | lookahead | pbp | -0.003s / -0.000 | -0.007s / +0.000 | -0.005s / -0.005 | -0.005s / -0.000 | -0.009s / -0.000 | -0.010s / +0.000 | -0.002s / -0.002 | -0.007s / -0.000 | -0.001s / -0.001 | -0.000s / -0.001 | -0.009s / -0.005 |
| Situational spots | revenge | pbp | -0.008s / -0.003 | -0.009s / -0.004 | -0.012s / -0.013 | -0.019s / -0.000 | +0.009s / -0.000 | -0.000s / -0.000 | +0.011s / +0.000 | +0.003s / -0.000 | -0.003s / -0.001 | +0.006 / +0.007 | +0.010s / -0.001 |
| Situational spots | hotseat | pbp | -0.008s / +0.001 | -0.006s / -0.000 | -0.006s / +0.012 | -0.012s / -0.000 | -0.010s / -0.000 | +0.004s / -0.000 | -0.001 / +0.011 | -0.002s / -0.000 | +0.001s / -0.000 | +0.001 / +0.012 | -0.006s / -0.001 |
| Stadium kicking factor | kick_stadium | pbp | +0.004s / -0.001 | +0.006s / +0.000 | +0.014 / +0.030 | +0.026s / -0.000 | +0.002s / -0.000 | -0.014s / -0.001 | -0.013s / +0.000 | +0.001s / -0.000 | +0.012s / -0.002 | -0.009s / -0.010 | +0.020 / +0.008 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.004s / -0.000 | +0.004s / -0.000 | -0.034 / +0.004 | -0.043 / +0.040 | -0.018s / +0.004 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.018s / -0.007 | +0.019s / -0.001 | +0.022s / -0.022 | +0.028s / -0.000 | +0.030s / +0.000 | -0.004s / +0.000 | -0.005s / +0.001 | +0.001 / -0.000 | +0.000 / -0.001 | -0.005s / +0.001 | +0.011s / -0.002 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.001s / -0.002 | -0.001s / -0.001 | +0.001s / -0.007 | -0.025s / +0.000 | -0.019 / -0.000 | -0.006s / -0.001 | -0.002s / -0.001 | -0.001s / +0.000 | +0.005s / -0.002 | -0.003s / -0.003 | +0.006 / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.001s / -0.001 | -0.002s / -0.001 | +0.000s / -0.011 | +0.021s / +0.000 | +0.013s / -0.000 | +0.007s / -0.000 | +0.002s / -0.005 | +0.007 / +0.000 | +0.011 / +0.008 | -0.006s / -0.011 | -0.001s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | +0.001s / +0.000 | +0.003s / +0.001 | +0.002s / +0.007 | -0.019s / -0.000 | -0.007s / -0.000 | +0.005s / -0.000 | +0.008s / +0.000 | -0.004s / -0.000 | -0.013s / -0.008 | +0.005s / +0.000 | +0.002s / -0.000 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.015 / -0.002 | +0.016 / +0.005 | +0.018 / +0.104 | +0.011 / -0.001 | +0.023 / -0.000 | -0.007 / +0.003 | -0.004s / +0.001 | +0.015s / -0.001 | +0.012s / -0.007 | -0.003s / +0.001 | -0.014s / +0.001 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.017s / +0.000 | -0.011s / -0.000 | -0.003s / -0.003 | +0.035s / -0.000 | -0.034 / +0.001 | +0.010s / -0.000 | -0.021s / -0.014 | -0.009s / +0.000 | -0.003 / +0.007 | -0.019s / -0.009 | +0.010s / -0.003 |
| Precipitation | precip | pbp | -0.002c / +0.000 | -0.015c / +0.000 | -0.020c / +0.000 | -0.032c / +0.000 | -0.004c / +0.000 | +0.006c / +0.000 | +0.002c / +0.000 | -0.025c / +0.000 | -0.031c / +0.000 | -0.002c / +0.000 | -0.032c / +0.000 |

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
- pfr_advstats_rush_2026: available (30430)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (501910)
- ftn_charting_2023: available (567781)
- ftn_charting_2024: available (563180)
- ftn_charting_2025: available (556492)
- ftn_charting_2026: available (346382)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (22564)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (106254)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (3846051)
- officials_csv: available (2068251)
- injuries_2021: available (126242)
- injuries_2022: available (129611)
- injuries_2023: available (126566)
- injuries_2024: available (139253)
- injuries_2025: available (97472)
- injuries_2026: available (73743)

State rows for the upcoming week (2026, 13): 248
