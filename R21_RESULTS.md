# Round 21 results: every audit metric wired, fitted walk-forward (GitHub Actions)

Built 2026-12-14 02:32 UTC. Seasons 2021-2026 (2021 warm-up). Held-out for OOS effects: [2023, 2024, 2025, 2026]. Proxy prediction: trailing 8-game mean, >=3 prior active games.
Ridge lambda 0.05 x n on standardized features; shrink x0.25 for a feature whose OOS ablation on earlier weeks hurt; layer move capped +-10% (live: also inside the shared +-25% 11.4 cap with volume.py). Features the volume/game model already uses are fit as controls only (marked c, never applied).
Stand-ins: starting QB: games.csv *_qb_id (nflverse pre-fills projected starters); OL out: official pre-kickoff injury report (Out/Doubtful), and for the upcoming week the current Out/Doubtful report plus suspensions when nflverse has no rows yet; not game snaps; MODEL RANGE (live method) on the proxy: normal = adjusted pred +- 1.2816 x the player own last-16 game SD (floor of sqrt(pred) for counts, 0.25 x pred for yards, like volume.py); Poisson P10/P90 for pass TDs / INTs; team points = own last-16 SD (the live drive simulation is not re-run here); WEATHER FLAG: wind and precipitation are OBSERVED game weather (forecasts are not archived), so the backtest is slightly optimistic for them; both are volume-overlap features fit as controls only and never applied live
Football data only (BAN regex asserted on every frame). Before = the RETIRED hit-fit formula (k fit through week 7, Poisson tau, A2 rec yds, sqrt ceiling) on the same proxy, shown only for comparison.

## MODEL RANGE floors and ceilings (live method: fixed 10th / 90th percentile of the model's own range; not tuned to a hit rate)

Reached / covered shares are INFORMATION ONLY. Nothing targets them and nothing is blocked on them.

| stat | n | no range (blank) | median floor / pred / ceiling | floor/pred | zero floors | ceiling/pred | info: actual >= floor | info: actual <= ceiling |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 380 | 0.0% | 21 / 31.1 / 42 | 0.64 | 0.5% | 1.36 | 0.858 | 0.918 |
| pass att (held-out) | 1975 | 0.0% | 21 / 31.1 / 42 | 0.64 | 0.5% | 1.36 | 0.869 | 0.902 |
| completions (2026) | 380 | 0.0% | 13 / 19.8 / 27 | 0.62 | 0.3% | 1.38 | 0.861 | 0.908 |
| completions (held-out) | 1975 | 0.0% | 13 / 19.8 / 27 | 0.61 | 0.5% | 1.39 | 0.872 | 0.900 |
| pass yds (2026) | 380 | 0.0% | 135 / 223.9 / 317.5 | 0.57 | 1.3% | 1.43 | 0.871 | 0.882 |
| pass yds (held-out) | 1975 | 0.0% | 135 / 223.9 / 317.5 | 0.57 | 1.1% | 1.43 | 0.863 | 0.894 |
| pass TDs (2026) | 380 | 0.0% | 0 / 1.4 / 3 | 0.06 | 91.6% | 2.07 | 0.989 | 0.945 |
| pass TDs (held-out) | 1975 | 0.0% | 0 / 1.4 / 3 | 0.04 | 94.3% | 2.11 | 0.993 | 0.943 |
| INTs (2026) | 380 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.63 | 1.000 | 0.945 |
| INTs (held-out) | 1975 | 0.0% | 0 / 0.7 / 2 | 0.00 | 100.0% | 2.60 | 1.000 | 0.926 |
| rush att (2026) | 639 | 0.0% | 5 / 11.4 / 18 | 0.48 | 10.0% | 1.53 | 0.900 | 0.876 |
| rush att (held-out) | 3314 | 0.0% | 5 / 11.4 / 18 | 0.46 | 9.9% | 1.55 | 0.904 | 0.888 |
| rush yds (2026) | 639 | 0.0% | 10 / 46.8 / 85 | 0.29 | 29.0% | 1.75 | 0.881 | 0.867 |
| rush yds (held-out) | 3314 | 0.0% | 10 / 46.8 / 85 | 0.27 | 32.7% | 1.78 | 0.903 | 0.877 |
| receptions (2026) | 1885 | 0.0% | 1 / 3.0 / 6 | 0.24 | 46.5% | 1.78 | 0.957 | 0.923 |
| receptions (held-out) | 9912 | 0.0% | 1 / 3.0 / 6 | 0.25 | 44.6% | 1.77 | 0.956 | 0.926 |
| rec yds (2026) | 1885 | 0.0% | 0 / 33.6 / 65 | 0.18 | 54.2% | 1.91 | 0.920 | 0.861 |
| rec yds (held-out) | 9912 | 0.0% | 0 / 33.6 / 65 | 0.19 | 52.9% | 1.90 | 0.918 | 0.876 |
| rush+rec yds (2026) | 639 | 0.0% | 20 / 58.4 / 100 | 0.35 | 18.9% | 1.67 | 0.901 | 0.851 |
| rush+rec yds (held-out) | 3314 | 0.0% | 20 / 58.4 / 100 | 0.34 | 20.5% | 1.68 | 0.899 | 0.877 |
| team points (2026) | 412 | 0.0% | 12 / 23.2 / 35 | 0.49 | 0.5% | 1.51 | 0.893 | 0.891 |
| team points (held-out) | 2044 | 0.0% | 12 / 23.2 / 35 | 0.49 | 1.6% | 1.51 | 0.888 | 0.883 |

## MAE and the fixed-quantile per-player band (comparison), retired formula -> metric layer + fixed q (latest season, then held-out pooled)

| stat | n | MAE | floor reached (info) | floor/pred | zero floors | pred reached (info) | ceiling covered (info) | ceiling/pred |
|---|---|---|---|---|---|---|---|---|
| pass att (2026) | 380 | 7.65 -> 7.85 | 0.853 -> 0.861 | 0.72 -> 0.68 | 0.0% -> 0.0% | 0.500 -> 0.516 | 0.853 -> 0.892 | 1.28 -> 1.34 |
| pass att (held-out) | 1975 | 7.57 -> 7.65 | 0.842 -> 0.858 | 0.72 -> 0.67 | 0.0% -> 0.0% | 0.503 -> 0.503 | 0.861 -> 0.880 | 1.28 -> 1.33 |
| completions (2026) | 380 | 5.28 -> 5.30 | 0.874 -> 0.871 | 0.67 -> 0.64 | 0.0% -> 0.0% | 0.524 -> 0.513 | 0.855 -> 0.887 | 1.29 -> 1.36 |
| completions (held-out) | 1975 | 5.29 -> 5.32 | 0.860 -> 0.866 | 0.66 -> 0.63 | 0.0% -> 0.0% | 0.529 -> 0.527 | 0.854 -> 0.884 | 1.29 -> 1.36 |
| pass yds (2026) | 380 | 63.96 -> 65.16 | 0.863 -> 0.868 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.511 -> 0.524 | 0.924 -> 0.868 | 1.52 -> 1.41 |
| pass yds (held-out) | 1975 | 65.01 -> 65.05 | 0.859 -> 0.849 | 0.59 -> 0.59 | 0.0% -> 0.0% | 0.493 -> 0.492 | 0.932 -> 0.871 | 1.52 -> 1.40 |
| pass TDs (2026) | 380 | 0.92 -> 0.92 | 0.911 -> 0.971 | 0.34 -> 0.10 | 51.8% -> 85.5% | 0.616 -> 0.642 | 0.868 -> 0.937 | 1.61 -> 2.05 |
| pass TDs (held-out) | 1975 | 0.92 -> 0.92 | 0.915 -> 0.972 | 0.33 -> 0.11 | 54.7% -> 84.0% | 0.612 -> 0.630 | 0.870 -> 0.932 | 1.61 -> 2.02 |
| INTs (2026) | 380 | 0.66 -> 0.65 | 0.992 -> 1.000 | 0.02 -> 0.00 | 98.7% -> 100.0% | 0.711 -> 0.674 | 0.900 -> 0.947 | 1.88 -> 2.75 |
| INTs (held-out) | 1975 | 0.69 -> 0.70 | 0.994 -> 1.000 | 0.02 -> 0.00 | 98.8% -> 100.0% | 0.684 -> 0.648 | 0.876 -> 0.936 | 1.87 -> 2.81 |
| rush att (2026) | 639 | 4.43 -> 4.50 | 0.901 -> 0.898 | 0.47 -> 0.49 | 0.0% -> 0.0% | 0.490 -> 0.480 | 0.872 -> 0.889 | 1.53 -> 1.57 |
| rush att (held-out) | 3314 | 4.34 -> 4.35 | 0.877 -> 0.887 | 0.47 -> 0.48 | 0.0% -> 0.0% | 0.479 -> 0.483 | 0.888 -> 0.893 | 1.53 -> 1.58 |
| rush yds (2026) | 639 | 26.35 -> 26.39 | 0.720 -> 0.851 | 0.50 -> 0.34 | 0.0% -> 2.3% | 0.418 -> 0.410 | 0.881 -> 0.883 | 1.77 -> 1.85 |
| rush yds (held-out) | 3314 | 25.76 -> 25.64 | 0.736 -> 0.865 | 0.50 -> 0.32 | 0.0% -> 2.8% | 0.424 -> 0.429 | 0.884 -> 0.883 | 1.77 -> 1.81 |
| receptions (2026) | 1885 | 1.67 -> 1.67 | 0.941 -> 0.940 | 0.29 -> 0.26 | 34.3% -> 34.3% | 0.529 -> 0.539 | 0.921 -> 0.906 | 1.80 -> 1.74 |
| receptions (held-out) | 9912 | 1.69 -> 1.69 | 0.939 -> 0.947 | 0.30 -> 0.26 | 32.1% -> 33.9% | 0.514 -> 0.518 | 0.927 -> 0.916 | 1.80 -> 1.75 |
| rec yds (2026) | 1885 | 23.57 -> 23.51 | 0.829 -> 0.912 | 0.34 -> 0.17 | 28.2% -> 41.2% | 0.414 -> 0.422 | 0.929 -> 0.866 | 2.33 -> 1.95 |
| rec yds (held-out) | 9912 | 23.28 -> 23.23 | 0.828 -> 0.918 | 0.34 -> 0.18 | 27.7% -> 39.8% | 0.407 -> 0.411 | 0.939 -> 0.876 | 2.32 -> 1.94 |
| rush+rec yds (2026) | 639 | 29.60 -> 29.45 | 0.657 -> 0.865 | 0.69 -> 0.40 | 0.0% -> 0.5% | 0.446 -> 0.446 | 0.873 -> 0.870 | 1.67 -> 1.73 |
| rush+rec yds (held-out) | 3314 | 29.65 -> 29.64 | 0.649 -> 0.867 | 0.69 -> 0.39 | 0.0% -> 0.2% | 0.433 -> 0.435 | 0.882 -> 0.877 | 1.67 -> 1.72 |
| team points (2026) | 412 | 8.26 -> 8.02 | 0.888 -> 0.886 | 0.50 -> 0.52 | 0.0% -> 0.0% | 0.527 -> 0.522 | 0.835 -> 0.874 | 1.45 -> 1.54 |
| team points (held-out) | 2044 | 7.91 -> 7.80 | 0.888 -> 0.886 | 0.50 -> 0.51 | 0.0% -> 0.0% | 0.513 -> 0.517 | 0.848 -> 0.870 | 1.45 -> 1.53 |

## Per-metric fitted weights (latest fit) and out-of-sample effect

Weight = ridge coefficient per 1 SD of the feature, as a fraction of the prediction (0.01 = +1% per SD). OOS = mean drop in absolute error per line on held-out seasons when the feature is included (positive helps, negative hurts). Shrunk = x0.25 because its OOS ablation on earlier weeks hurt.

| metric | feature | source status | pass att | completions | pass yds | pass TDs | INTs | rush att | rush yds | receptions | rec yds | rush+rec yds | team points |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OL starters out (depth chart) | ol_out | pbp | -0.001c / +0.000 | -0.002c / +0.000 | -0.009c / +0.000 | -0.009c / +0.000 | +0.001c / +0.000 | +0.013c / +0.000 | +0.013c / +0.000 | +0.001c / +0.000 | -0.008c / +0.000 | +0.011c / +0.000 | -0.006c / +0.000 |
| Line health (pressure allowed) | line_health | pbp | -0.003c / +0.000 | +0.001c / +0.000 | -0.005c / +0.000 | -0.010c / +0.000 | -0.039c / +0.000 | +0.004c / +0.000 | +0.003c / +0.000 | -0.010c / +0.000 | -0.006c / +0.000 | +0.003c / +0.000 | -0.003c / +0.000 |
| QB career wind split | wind_split | pbp | +0.005c / +0.000 | +0.008c / +0.000 | +0.007c / +0.000 | +0.006c / +0.000 | +0.012c / +0.000 | -0.007c / +0.000 | -0.009c / +0.000 | +0.008c / +0.000 | +0.010c / +0.000 | -0.011c / +0.000 | +0.001c / +0.000 |
| Explosive-play matchup | explosive | pbp | +0.010s / +0.001 | +0.010s / +0.000 | -0.012s / -0.005 | +0.017s / +0.000 | +0.014 / +0.000 | -0.011s / -0.006 | -0.027s / -0.027 | +0.015s / +0.000 | -0.007s / -0.001 | -0.019s / -0.006 | -0.005c / +0.000 |
| Lead/trail role split | state_split | pbp | -0.001c / +0.000 | -0.005c / +0.000 | -0.009c / +0.000 | -0.004c / +0.000 | +0.015c / +0.000 | +0.009c / +0.000 | +0.018c / +0.000 | -0.007c / +0.000 | -0.010c / +0.000 | +0.016c / +0.000 | +0.000c / +0.000 |
| Unit matchup (EPA) | matchup | pbp | -0.002s / -0.013 | -0.005s / -0.008 | -0.019s / +0.008 | -0.059s / +0.000 | +0.028s / -0.001 | +0.007s / -0.001 | +0.001 / -0.006 | +0.010s / -0.000 | -0.006s / -0.000 | -0.007s / -0.008 | -0.090c / +0.000 |
| Red-zone opportunity share | rz_share | pbp | +0.002 / -0.001 | +0.002 / -0.000 | -0.000s / -0.003 | +0.018s / -0.000 | -0.014s / +0.000 | -0.009s / +0.000 | -0.006s / +0.001 | -0.001s / -0.000 | +0.002 / -0.001 | -0.005s / -0.001 | +0.000 / +0.000 |
| Referee crew tendencies | ref_pen | pbp | +0.006s / -0.001 | +0.010s / -0.001 | +0.010 / -0.008 | -0.002 / +0.000 | -0.000s / -0.000 | -0.004s / +0.000 | -0.003s / +0.001 | +0.015s / -0.000 | +0.008s / +0.000 | -0.004 / +0.017 | -0.005s / -0.000 |
| Referee crew tendencies | ref_plays | pbp | +0.001s / -0.001 | +0.001s / -0.000 | -0.007s / -0.004 | -0.010s / -0.000 | -0.043s / -0.000 | -0.013s / -0.001 | -0.022s / -0.003 | +0.004 / +0.000 | +0.003 / +0.011 | -0.012s / -0.007 | -0.014 / +0.001 |
| Seconds per play (pace) | pace | pbp | +0.006c / +0.000 | -0.002c / +0.000 | +0.001c / +0.000 | -0.000c / +0.000 | +0.006c / +0.000 | +0.003c / +0.000 | +0.009c / +0.000 | -0.007c / +0.000 | -0.000c / +0.000 | +0.012c / +0.000 | +0.005c / +0.000 |
| OL continuity | ol_cont | pbp | +0.000s / -0.001 | -0.005s / -0.001 | -0.003s / +0.010 | +0.016s / -0.000 | +0.005s / +0.000 | +0.022s / -0.000 | +0.024s / -0.004 | +0.007s / -0.000 | +0.013s / -0.005 | +0.024s / -0.008 | +0.009s / -0.000 |
| Special-teams penalty yards | st_pen | pbp | -0.002s / -0.002 | +0.000s / -0.001 | +0.001s / -0.011 | +0.015s / -0.000 | -0.018s / +0.000 | +0.006s / -0.000 | +0.010s / -0.002 | -0.003 / +0.000 | -0.005 / +0.012 | +0.010s / -0.005 | +0.003s / -0.001 |
| Pass rate over expected (PROE) | proe | pbp | -0.025c / +0.000 | -0.026c / +0.000 | -0.030c / +0.000 | -0.025c / +0.000 | +0.008c / +0.000 | +0.038c / +0.000 | +0.053c / +0.000 | -0.022c / +0.000 | -0.018c / +0.000 | +0.034c / +0.000 | +0.005c / +0.000 |
| Opponent pass/run defense | opp_pass | pbp | -0.002s / -0.001 | +0.005s / -0.000 | +0.028 / +0.234 | +0.005s / -0.000 | +0.004s / -0.000 | -0.015s / -0.000 | +0.006s / +0.001 | +0.014s / -0.000 | +0.034s / -0.000 | +0.015 / +0.018 | +0.036 / +0.031 |
| Opponent pass/run defense | opp_run | pbp | +0.010 / -0.001 | +0.001 / -0.005 | +0.011 / -0.018 | +0.024 / +0.000 | -0.002 / +0.000 | +0.008 / +0.011 | +0.035 / +0.096 | -0.007s / -0.001 | -0.004s / -0.003 | +0.026 / +0.102 | +0.017 / +0.006 |
| Opponent points allowed | opp_pts | pbp | -0.007 / +0.004 | -0.005 / +0.001 | -0.001 / +0.015 | -0.002s / -0.000 | -0.070 / +0.002 | +0.013s / -0.001 | +0.023 / +0.023 | -0.014 / +0.000 | -0.003s / -0.001 | +0.019 / +0.042 | +0.043c / +0.000 |
| Play-caller and coordinator tenure | hc_ten | pbp | +0.005s / -0.001 | +0.009s / -0.001 | +0.006s / -0.005 | +0.010s / -0.000 | -0.021s / -0.000 | +0.008s / +0.000 | +0.022s / -0.002 | +0.000s / -0.000 | +0.002s / -0.001 | +0.027 / +0.034 | +0.009s / -0.001 |
| Play-caller and coordinator tenure | opp_hc_ten | pbp | +0.013s / +0.002 | +0.004s / +0.000 | +0.005s / -0.003 | -0.030s / +0.000 | +0.013s / +0.000 | -0.009s / -0.000 | -0.023 / +0.038 | -0.001s / +0.000 | +0.000s / +0.001 | -0.011 / +0.023 | -0.033 / +0.030 |
| Personnel usage (same-position players on field) | personnel | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.011s / -0.000 | +0.009s / -0.001 | +0.003s / -0.000 | +0.001s / -0.000 | -0.009s / -0.014 | +0.000 / +0.000 |
| Personnel usage (same-position players on field) | ftn_box | partial-data | -0.001s / -0.001 | -0.001s / -0.000 | +0.002s / +0.002 | +0.021 / +0.002 | +0.045s / +0.000 | +0.007s / +0.000 | +0.016 / +0.036 | -0.010s / -0.001 | -0.007s / -0.016 | +0.012 / +0.020 | +0.003s / +0.001 |
| Personnel usage (same-position players on field) | ftn_back | partial-data | -0.021s / -0.003 | -0.025s / -0.000 | -0.024s / -0.039 | -0.030s / -0.000 | -0.065 / +0.000 | +0.010s / -0.001 | +0.004s / -0.004 | -0.003s / -0.000 | +0.000s / +0.001 | +0.007s / +0.002 | -0.010s / -0.000 |
| Personnel usage (same-position players on field) | shotgun | partial-data | -0.005s / -0.001 | -0.003s / -0.001 | -0.004s / -0.005 | +0.015s / +0.000 | -0.005s / -0.000 | +0.004s / +0.000 | -0.003 / -0.005 | -0.002s / +0.000 | -0.006s / -0.004 | -0.002 / -0.004 | +0.001 / +0.001 |
| Personnel usage (same-position players on field) | no_huddle | partial-data | -0.008s / +0.000 | -0.009s / +0.000 | -0.015 / +0.034 | -0.009s / -0.000 | -0.033s / -0.000 | +0.020 / +0.004 | +0.021 / +0.034 | -0.002s / -0.000 | -0.000s / -0.000 | +0.014s / -0.003 | -0.006s / +0.000 |
| Pressure, coverage and time to throw | opp_pressure | partial-data | +0.010c / +0.000 | +0.008c / +0.000 | +0.009c / +0.000 | -0.018c / +0.000 | -0.026c / +0.000 | -0.015c / +0.000 | -0.035c / +0.000 | +0.015c / +0.000 | +0.012c / +0.000 | -0.029c / +0.000 | -0.004c / +0.000 |
| Pressure, coverage and time to throw | opp_cov | partial-data | +0.016s / -0.000 | +0.020s / +0.001 | +0.010s / -0.009 | +0.047s / +0.000 | -0.012 / +0.000 | +0.008s / +0.001 | +0.005s / -0.002 | +0.010 / +0.000 | +0.001s / +0.001 | +0.000s / +0.002 | +0.013 / +0.009 |
| Pressure, coverage and time to throw | qb_ttt | partial-data | -0.010s / -0.002 | -0.008s / +0.001 | -0.007s / +0.001 | -0.005s / -0.000 | -0.062s / -0.000 | +0.001s / -0.000 | +0.003s / -0.003 | -0.014s / +0.000 | -0.016s / -0.000 | -0.002s / -0.001 | -0.003s / -0.001 |
| Pressure, coverage and time to throw | qb_agg | partial-data | +0.005s / -0.001 | +0.010s / -0.000 | +0.001s / -0.008 | +0.005s / -0.000 | +0.046s / -0.000 | +0.004s / -0.001 | +0.007 / -0.011 | -0.008s / -0.000 | -0.018s / -0.004 | -0.006 / -0.034 | -0.033 / +0.025 |
| Pressure, coverage and time to throw | qb_cpoe | partial-data | +0.000s / -0.003 | -0.013s / -0.001 | -0.006s / -0.002 | -0.012s / -0.000 | -0.001s / -0.000 | +0.014s / -0.000 | +0.028s / +0.006 | +0.019s / -0.001 | +0.021 / +0.016 | +0.026s / +0.004 | +0.010 / +0.002 |
| Pressure, coverage and time to throw | qb_acay | partial-data | +0.006s / -0.001 | +0.011s / -0.002 | +0.001s / +0.002 | -0.028s / +0.000 | +0.038s / -0.000 | -0.005 / -0.000 | -0.009s / -0.001 | +0.007s / +0.000 | +0.022s / +0.001 | +0.003s / +0.001 | +0.017s / -0.002 |
| Head-to-head vs this opponent | h2h | pbp | -0.001s / -0.001 | +0.003s / -0.001 | +0.006s / -0.004 | -0.032s / -0.001 | -0.007s / -0.000 | -0.003s / -0.000 | -0.024s / +0.001 | -0.007s / +0.000 | -0.010s / +0.001 | -0.026 / +0.031 | +0.000 / +0.000 |
| Situational spots | letdown | pbp | +0.002s / +0.000 | -0.004s / -0.000 | +0.005s / -0.003 | -0.010s / -0.000 | -0.013s / +0.000 | -0.001s / -0.001 | -0.002s / -0.000 | -0.000s / -0.000 | +0.007s / -0.000 | -0.006s / -0.009 | -0.003 / +0.004 |
| Situational spots | lookahead | pbp | -0.003s / -0.000 | -0.007s / +0.000 | -0.005s / -0.010 | -0.003s / -0.000 | -0.013s / -0.000 | -0.010s / +0.000 | -0.003s / -0.001 | -0.007s / -0.000 | -0.001s / -0.000 | -0.001s / -0.001 | -0.010 / -0.006 |
| Situational spots | revenge | pbp | -0.008 / +0.000 | -0.009 / -0.003 | -0.012s / -0.008 | -0.020s / -0.000 | +0.011s / +0.000 | +0.001s / -0.000 | +0.013s / -0.001 | +0.003s / -0.000 | -0.003s / -0.001 | +0.006 / +0.002 | +0.009s / +0.001 |
| Situational spots | hotseat | pbp | -0.008s / +0.001 | -0.006s / +0.001 | -0.006s / -0.001 | -0.010s / -0.000 | -0.007s / +0.000 | +0.004s / +0.000 | +0.000 / +0.017 | -0.002s / -0.000 | +0.000s / -0.000 | +0.001 / +0.022 | -0.007s / -0.002 |
| Stadium kicking factor | kick_stadium | pbp | +0.003s / -0.001 | +0.004s / -0.000 | +0.013 / +0.101 | +0.026 / -0.000 | +0.001s / -0.000 | -0.014s / -0.003 | -0.014s / -0.004 | +0.000s / -0.000 | +0.012s / -0.001 | -0.010 / -0.009 | +0.021 / +0.012 |
| QB-receiver chemistry | chem | pbp | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002s / -0.000 | +0.004s / +0.000 | -0.038 / +0.005 | -0.044 / +0.061 | -0.017s / -0.002 | +0.000 / +0.000 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_pa | partial-data | +0.017s / -0.010 | +0.018s / -0.001 | +0.024s / +0.001 | +0.024s / -0.000 | +0.024s / -0.000 | -0.008s / +0.001 | -0.012s / +0.000 | +0.002 / +0.000 | +0.001 / -0.001 | -0.009 / +0.009 | +0.010s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_rpo | partial-data | +0.001s / -0.002 | -0.001s / -0.001 | +0.003s / -0.003 | -0.026s / +0.000 | -0.020s / +0.000 | -0.009s / -0.002 | -0.003s / -0.001 | -0.001s / +0.000 | +0.005s / +0.000 | -0.002s / -0.000 | +0.005 / -0.002 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_screen | partial-data | +0.003s / -0.001 | +0.000s / -0.000 | +0.003s / -0.028 | +0.020s / +0.000 | +0.012s / -0.000 | +0.005s / -0.000 | -0.003s / -0.005 | +0.007s / +0.000 | +0.011 / +0.009 | -0.011s / -0.023 | -0.000s / -0.001 |
| FTN play-action, RPO, screen and INT-worthy rates | ftn_intw | partial-data | +0.001s / -0.000 | +0.002s / +0.000 | +0.002s / +0.003 | -0.024s / -0.000 | -0.004s / -0.000 | +0.005s / -0.001 | +0.008s / -0.005 | -0.004 / -0.000 | -0.012s / -0.005 | +0.005s / -0.006 | -0.001s / -0.001 |
| Blitz rate (3.8) | opp_blitz | partial-data | +0.006s / +0.000 | +0.008s / -0.003 | +0.009 / +0.020 | +0.017s / -0.000 | +0.031 / +0.000 | +0.005s / -0.000 | +0.007s / -0.003 | +0.006s / -0.000 | +0.008 / -0.001 | +0.005s / -0.005 | -0.010s / +0.001 |
| Rush-EPA matchup (3.9) | rush_epa | pbp | -0.018 / +0.004 | -0.010s / -0.000 | -0.001s / -0.006 | +0.036s / -0.000 | -0.038 / +0.001 | +0.005s / -0.001 | -0.023s / -0.010 | -0.010s / +0.000 | -0.004 / +0.012 | -0.021s / -0.025 | +0.010s / -0.000 |
| Precipitation | precip | pbp | -0.001c / +0.000 | -0.015c / +0.000 | -0.019c / +0.000 | -0.033c / +0.000 | -0.005c / +0.000 | +0.006c / +0.000 | +0.001c / +0.000 | -0.025c / +0.000 | -0.030c / +0.000 | -0.001c / +0.000 | -0.033c / +0.000 |
| NGS rushing and receiving tracking | ngs_ryoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.030 / +0.001 | -0.013 / +0.006 | +0.004s / -0.000 | +0.006s / -0.002 | -0.007 / -0.006 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_box8 | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.003s / -0.000 | -0.004s / -0.004 | +0.002s / -0.000 | +0.005s / -0.000 | +0.002s / -0.004 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_ttlos | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.016s / +0.000 | -0.012s / +0.005 | +0.000s / -0.000 | +0.002s / -0.000 | -0.014 / +0.024 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_sep | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.015 / +0.002 | +0.014 / +0.010 | -0.003s / +0.000 | -0.004s / +0.000 | +0.004s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_cush | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.013 / +0.002 | +0.013 / +0.009 | -0.006s / -0.000 | +0.001s / -0.000 | +0.003s / +0.001 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_yacoe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.033s / -0.001 | +0.031s / -0.007 | +0.023 / +0.000 | +0.005s / -0.001 | +0.016 / -0.020 | +0.000 / +0.000 |
| NGS rushing and receiving tracking | ngs_aysh | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | -0.002 / +0.001 | -0.002 / +0.002 | +0.002s / -0.000 | -0.000s / -0.001 | +0.003s / -0.002 | +0.000 / +0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_pbwr | partial-data | +0.001s / -0.001 | -0.001 / +0.001 | -0.006s / -0.002 | -0.009s / -0.000 | +0.020s / -0.000 | +0.004s / -0.002 | +0.009s / -0.009 | -0.003 / +0.000 | -0.003 / +0.002 | +0.000s / -0.000 | +0.001s / -0.001 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | ol_rbwr | partial-data | -0.006s / -0.003 | -0.009s / -0.002 | -0.015 / +0.050 | -0.009s / -0.000 | +0.009s / -0.000 | +0.000s / -0.005 | +0.000s / -0.011 | -0.004 / +0.000 | -0.007 / +0.001 | -0.004s / -0.008 | -0.005s / -0.006 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_prwr | partial-data | +0.007s / -0.001 | +0.005s / -0.001 | -0.004s / -0.002 | +0.014 / +0.000 | +0.022 / +0.000 | -0.020s / -0.000 | -0.032s / -0.001 | -0.004s / -0.000 | -0.008s / -0.001 | -0.024s / -0.002 | -0.016s / -0.000 |
| ESPN trench win rates (free OL / DL line-grade stand-in) | opp_dl_rswr | partial-data | +0.003s / -0.002 | +0.005s / -0.002 | +0.012s / -0.002 | -0.042 / +0.001 | -0.014 / +0.000 | -0.005s / -0.002 | -0.014 / +0.011 | -0.005 / +0.000 | +0.003s / -0.000 | -0.018 / +0.023 | -0.008 / +0.003 |
| Havoc, NGS pass rush, base front and situational splits | opp_havoc | partial-data | -0.009s / -0.004 | -0.013s / -0.000 | -0.004 / +0.007 | -0.020s / +0.000 | +0.022s / -0.000 | +0.012s / +0.000 | +0.032s / -0.004 | -0.009 / +0.000 | -0.011s / -0.001 | +0.018s / +0.001 | -0.011 / -0.000 |
| Havoc, NGS pass rush, base front and situational splits | opp_blitz_ngs | partial-data | +0.017 / +0.001 | +0.020s / -0.003 | +0.022 / +0.110 | +0.029s / -0.000 | +0.007s / +0.000 | -0.017s / -0.000 | -0.015s / -0.002 | +0.019 / +0.001 | +0.018 / +0.018 | -0.008s / -0.001 | +0.005 / +0.005 |
| Havoc, NGS pass rush, base front and situational splits | opp_qbsep | partial-data | +0.004s / -0.003 | +0.004s / -0.000 | +0.005s / -0.041 | -0.011s / -0.000 | -0.022s / +0.000 | +0.009s / -0.001 | +0.016 / +0.017 | +0.008s / -0.000 | -0.001s / -0.000 | +0.008s / +0.003 | +0.006 / +0.010 |
| Havoc, NGS pass rush, base front and situational splits | opp_front34 | partial-data | -0.003s / -0.005 | -0.004 / -0.000 | -0.008s / -0.013 | -0.003s / -0.000 | +0.025s / -0.000 | +0.001s / -0.007 | +0.002s / -0.024 | -0.006 / +0.000 | -0.006s / -0.003 | +0.003s / -0.022 | +0.007s / -0.000 |
| Havoc, NGS pass rush, base front and situational splits | sit_third | partial-data | +0.001s / +0.000 | -0.006s / +0.002 | -0.005s / +0.010 | -0.047 / +0.000 | -0.014s / +0.000 | -0.037 / +0.002 | -0.049s / -0.004 | -0.007s / +0.000 | -0.002 / +0.001 | -0.036s / -0.010 | -0.020 / +0.029 |
| Havoc, NGS pass rush, base front and situational splits | sit_rz | partial-data | +0.001s / -0.002 | -0.007s / +0.000 | -0.002s / -0.008 | -0.007s / -0.000 | +0.012s / -0.000 | +0.000 / +0.000 | +0.008s / -0.001 | +0.001s / -0.000 | +0.006s / -0.002 | +0.016s / +0.005 | -0.007s / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_3d_oe | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.020s / +0.001 | +0.027 / +0.003 | +0.006s / -0.000 | -0.004s / +0.001 | +0.021 / +0.011 | +0.000 / +0.000 |
| Havoc, NGS pass rush, base front and situational splits | pu_rz_td | partial-data | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.000 / +0.000 | +0.007 / +0.001 | +0.005 / +0.001 | +0.006s / -0.001 | +0.005s / -0.009 | +0.009 / +0.005 | +0.000 / +0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers11 | partial-data | -0.008s / -0.002 | -0.009 / +0.002 | +0.002s / -0.053 | +0.025s / -0.000 | -0.037s / -0.000 | +0.006s / -0.001 | +0.002s / -0.014 | -0.012 / +0.000 | -0.009s / -0.004 | +0.002s / -0.009 | +0.027 / +0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers12 | partial-data | -0.010s / -0.002 | -0.009s / -0.000 | -0.001s / -0.039 | +0.007s / -0.000 | -0.037s / -0.000 | -0.004s / -0.003 | -0.002s / -0.013 | -0.010s / -0.000 | -0.008s / -0.005 | -0.001s / -0.005 | +0.021s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers21 | partial-data | -0.012s / -0.004 | -0.005s / -0.003 | +0.002s / -0.009 | +0.013 / +0.001 | -0.038 / +0.000 | +0.009s / -0.003 | +0.002s / -0.001 | -0.011s / -0.000 | -0.015s / -0.008 | +0.007s / -0.003 | +0.023 / +0.005 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_man | partial-data | +0.004s / -0.002 | -0.004s / +0.000 | +0.011s / +0.002 | +0.019s / -0.000 | -0.052s / +0.000 | -0.020s / +0.000 | -0.012s / -0.001 | -0.011s / +0.000 | +0.002s / -0.001 | -0.019s / -0.010 | +0.008s / -0.003 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov3 | partial-data | -0.001s / -0.000 | -0.001s / -0.001 | +0.011s / -0.002 | +0.010s / -0.000 | -0.041s / -0.000 | +0.002 / -0.001 | +0.007s / -0.002 | -0.005s / -0.000 | +0.001s / +0.000 | -0.001s / -0.007 | +0.021 / +0.007 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_cov4 | partial-data | -0.008s / +0.002 | -0.014 / +0.005 | -0.019 / +0.222 | -0.001s / -0.000 | -0.022s / -0.000 | -0.011s / -0.000 | -0.006 / -0.007 | -0.010s / -0.000 | -0.018 / +0.010 | -0.013 / -0.003 | -0.007s / -0.009 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_rush5 | partial-data | +0.009 / +0.009 | +0.004 / -0.003 | +0.006 / -0.020 | -0.018 / +0.000 | +0.001s / -0.000 | -0.018 / +0.008 | -0.020 / +0.043 | +0.007s / -0.000 | -0.000s / -0.001 | -0.016 / +0.057 | -0.019 / +0.013 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers13 | partial-data | -0.002s / -0.001 | -0.002s / -0.001 | -0.004s / -0.006 | -0.006s / -0.000 | -0.014s / -0.000 | -0.009s / -0.002 | -0.006s / -0.010 | -0.005 / +0.000 | -0.008s / -0.001 | -0.007 / +0.008 | +0.011s / -0.000 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers22 | partial-data | +0.000s / -0.002 | -0.007s / -0.004 | -0.002s / -0.038 | -0.013s / -0.001 | -0.018 / +0.000 | -0.016 / +0.007 | -0.029 / +0.034 | -0.006s / -0.000 | -0.002s / -0.001 | -0.033 / +0.017 | -0.005s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2te | partial-data | +0.003s / -0.003 | +0.003s / -0.001 | +0.001 / +0.044 | -0.015s / -0.001 | +0.012 / +0.000 | -0.000s / -0.000 | +0.004s / -0.002 | -0.001s / -0.000 | -0.002 / +0.011 | -0.004s / -0.006 | -0.009s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_2rb | partial-data | +0.002s / -0.001 | -0.001 / +0.003 | -0.000s / -0.028 | +0.029s / -0.000 | +0.009 / +0.000 | -0.011s / -0.000 | -0.011s / -0.001 | -0.004s / -0.000 | -0.003s / -0.004 | -0.003s / -0.002 | +0.005s / -0.001 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | pers_3wr | partial-data | +0.005s / -0.004 | -0.002s / -0.001 | -0.013s / -0.046 | -0.027s / -0.000 | +0.026 / +0.000 | -0.027s / -0.002 | -0.024 / +0.005 | -0.007 / +0.001 | -0.018 / +0.022 | -0.032s / -0.002 | -0.009s / -0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_zone | partial-data | +0.017s / -0.002 | +0.021 / +0.002 | +0.019s / -0.014 | +0.007s / -0.000 | -0.025s / -0.000 | -0.025s / -0.001 | -0.030 / +0.002 | +0.006 / +0.000 | +0.006 / +0.001 | -0.022 / +0.002 | +0.012 / +0.002 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_closed | partial-data | +0.014 / +0.000 | +0.013 / +0.001 | +0.007 / +0.027 | -0.003 / +0.000 | +0.065 / +0.000 | -0.009 / +0.002 | -0.008 / +0.014 | +0.015 / +0.001 | +0.012 / +0.002 | -0.000 / +0.010 | -0.007s / -0.004 |
| Personnel and coverage (Sharp Football 2026, 2025 priors as fallback) | opp_mid_open | partial-data | +0.003s / -0.000 | -0.000 / +0.003 | -0.003 / +0.079 | -0.012s / -0.000 | +0.043s / -0.000 | +0.001 / +0.001 | +0.001s / -0.007 | +0.011 / +0.001 | +0.006 / +0.003 | -0.006s / -0.029 | -0.015s / -0.001 |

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
- pfr_advstats_rush_2026: available (33470)
- ftn_charting_2021: NOT available (HTTP Error 404: Not Found)
- ftn_charting_2022: available (501910)
- ftn_charting_2023: available (567781)
- ftn_charting_2024: available (563180)
- ftn_charting_2025: available (556492)
- ftn_charting_2026: available (395240)
- pfr_advstats_pass_2021: available (31021)
- pfr_advstats_pass_2022: available (30328)
- pfr_advstats_pass_2023: available (30594)
- pfr_advstats_pass_2024: available (27663)
- pfr_advstats_pass_2025: available (28520)
- pfr_advstats_pass_2026: available (23931)
- pfr_advstats_def_2021: available (166280)
- pfr_advstats_def_2022: available (157000)
- pfr_advstats_def_2023: available (157972)
- pfr_advstats_def_2024: available (156075)
- pfr_advstats_def_2025: available (155798)
- pfr_advstats_def_2026: available (118742)
- depth_charts_2021: available (485823)
- depth_charts_2022: available (493072)
- depth_charts_2023: available (485941)
- depth_charts_2024: available (482923)
- depth_charts_2025: available (2584724)
- depth_charts_2026: available (3875679)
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
- free:espn_trench_history: available ({'2026': [6, 12, 13]})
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
- injuries_2026: available (81360)
- injury_report_live: available (None)

## Stage 3 free sources (football only; walk-forward; 0 when unavailable)

Features without enough real data are held at 0 (inactive). Coverage is measured inside the feed's own active window (from its first
data week); player features count only rows with real earlier history. Context-only Sleeper data is never fitted.

| feature | coverage in active window | rows with data | window start | active |
|---|---|---|---|---|
| ol_pbwr | 100% | 226/226 (min 160) | 202607 | yes |
| ol_rbwr | 100% | 226/226 (min 160) | 202607 | yes |
| opp_dl_prwr | 100% | 226/226 (min 160) | 202607 | yes |
| opp_dl_rswr | 100% | 226/226 (min 160) | 202607 | yes |
| opp_havoc | 100% | 3081/3098 (min 160) | 202102 | yes |
| opp_blitz_ngs | 100% | 3098/3098 (min 160) | 202102 | yes |
| opp_qbsep | 100% | 3098/3098 (min 160) | 202102 | yes |
| opp_front34 | 100% | 412/412 (min 160) | 202601 | yes |
| sit_third | 100% | 3081/3098 (min 160) | 202102 | yes |
| sit_rz | 100% | 3081/3098 (min 160) | 202102 | yes |
| pers11 | 100% | 3130/3130 (min 160) | 202101 | yes |
| pers12 | 100% | 3130/3130 (min 160) | 202101 | yes |
| pers21 | 100% | 3130/3130 (min 160) | 202101 | yes |
| opp_man | 100% | 3130/3130 (min 160) | 202101 | yes |
| opp_cov3 | 100% | 3130/3130 (min 160) | 202101 | yes |
| opp_cov4 | 100% | 3130/3130 (min 160) | 202101 | yes |
| opp_rush5 | 100% | 3130/3130 (min 160) | 202101 | yes |
| pers13 | 100% | 380/380 (min 160) | 202602 | yes |
| pers22 | 100% | 380/380 (min 160) | 202602 | yes |
| pers_2te | 100% | 380/380 (min 160) | 202602 | yes |
| pers_2rb | 100% | 380/380 (min 160) | 202602 | yes |
| pers_3wr | 100% | 380/380 (min 160) | 202602 | yes |
| opp_zone | 100% | 348/348 (min 160) | 202603 | yes |
| opp_mid_closed | 100% | 348/348 (min 160) | 202603 | yes |
| opp_mid_open | 100% | 348/348 (min 160) | 202603 | yes |
| ngs_ryoe | 79% | 5978/7607 (min 200) | 202101 | yes |
| ngs_box8 | 79% | 6037/7607 (min 200) | 202101 | yes |
| ngs_ttlos | 79% | 6037/7607 (min 200) | 202101 | yes |
| ngs_sep | 60% | 17198/28720 (min 200) | 202101 | yes |
| ngs_cush | 60% | 17198/28720 (min 200) | 202101 | yes |
| ngs_yacoe | 60% | 17184/28720 (min 200) | 202101 | yes |
| ngs_aysh | 60% | 17198/28720 (min 200) | 202101 | yes |
| pu_3d_oe | 91% | 25856/28425 (min 200) | 202102 | yes |
| pu_rz_td | 86% | 24430/28425 (min 200) | 202102 | yes |

Source health: nflverse_ngs_rush=ok; nflverse_ngs_rec=ok; sdv_adv_defensive_2021=ok; sdv_adv_defensive_2022=ok; sdv_adv_defensive_2023=ok; sdv_adv_defensive_2024=ok; sdv_adv_defensive_2025=ok; sdv_adv_defensive_2026=ok; sdv_adv_situational_2021=ok; sdv_adv_situational_2022=ok; sdv_adv_situational_2023=ok; sdv_adv_situational_2024=ok; sdv_adv_situational_2025=ok; sdv_adv_situational_2026=ok; sdv_pass_rushers_2021=ok; sdv_pass_rushers_2022=ok; sdv_pass_rushers_2023=ok; sdv_pass_rushers_2024=ok; sdv_pass_rushers_2025=ok; sdv_pass_rushers_2026=ok; sdv_adv_player_usage_2021=ok; sdv_adv_player_usage_2022=ok; sdv_adv_player_usage_2023=ok; sdv_adv_player_usage_2024=ok; sdv_adv_player_usage_2025=ok; sdv_adv_player_usage_2026=ok; sdv_depthcharts_2026=ok; sdv_team_tendencies_2026=ok; nflverse_participation_2020=ok; nflverse_participation_2021=ok; nflverse_participation_2022=ok; nflverse_participation_2023=ok; nflverse_participation_2024=ok; nflverse_participation_2025=ok; espn_trench_live=ok; espn_trench_history=ok; sharp_personnel_live=ok; sharp_coverage_live=ok; sleeper_players=ok; sleeper_projections=ok

## FIX G: added lines (players outside the core fit set), same walk-forward weights, MAE without -> with the layer

| stat | group | n (held-out) | MAE without layer | MAE with layer | change | mean move |
|---|---|---|---|---|---|---|

State rows for the upcoming week (2026, 14): 39
