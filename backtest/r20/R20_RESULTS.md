# Round 20 backtest results (GitHub Actions)

Built 2026-11-26 18:42 UTC. Proxy prediction: trailing 8-game mean, >=3 prior active games. Tuning: weekly walk-forward on all earlier weeks (2021 warm-up rows included), min 300 rows.
Keep rule: PASS per stat if on every held-out season (2023, 2024, 2025, 2026 W1-11): hit >= control hit - 0.005 AND floor tighter (higher floor/prediction); ceilings: coverage >= control - 0.005 AND lower ceiling/prediction. Trials: {"A": {"control_k": 96, "A1_z": 81, "A2_q": 26, "ceil_z": 81, "A2_qhi": 26}, "B": {"R15_06": 7, "R15_07": 7, "R15_12": 7}}.

## A. Floors (hit = actual >= floor; ratio = sum floor / sum prediction, higher = tighter)

### pass att (rows 2502; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.923 / 0.63 | 0.897 / 0.61 | 0.905 / 0.59 | 0.904 / 0.58 | 0.936 / 0.58 |
| A1 own spread (method b, shrunk CV) | 0.927 / 0.61 | 0.894 / 0.61 | 0.904 / 0.56 | 0.912 / 0.58 | 0.926 / 0.57 |
| A2 own game-log quantile | 0.935 / 0.56 | 0.899 / 0.55 | 0.920 / 0.51 | 0.921 / 0.50 | 0.914 / 0.47 |

### completions (rows 2502; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.907 / 0.61 | 0.886 / 0.60 | 0.905 / 0.59 | 0.887 / 0.60 | 0.908 / 0.59 |
| A1 own spread (method b, shrunk CV) | 0.915 / 0.60 | 0.882 / 0.60 | 0.900 / 0.57 | 0.893 / 0.57 | 0.914 / 0.57 |
| A2 own game-log quantile | 0.937 / 0.51 | 0.911 / 0.50 | 0.931 / 0.47 | 0.919 / 0.48 | 0.933 / 0.49 |

### pass yds (rows 2502; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.935 / 0.53 | 0.880 / 0.51 | 0.918 / 0.48 | 0.908 / 0.48 | 0.926 / 0.47 |
| A1 own spread (method b, shrunk CV) | 0.958 / 0.47 | 0.890 / 0.48 | 0.920 / 0.46 | 0.914 / 0.46 | 0.948 / 0.46 |
| A2 own game-log quantile | 0.927 / 0.49 | 0.884 / 0.46 | 0.931 / 0.43 | 0.929 / 0.40 | 0.939 / 0.39 |

### rush att (rows 4414; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.924 / 0.38 | 0.912 / 0.38 | 0.919 / 0.38 | 0.925 / 0.38 | 0.930 / 0.38 |
| A1 own spread (method b, shrunk CV) | 0.916 / 0.42 | 0.925 / 0.39 | 0.921 / 0.42 | 0.929 / 0.41 | 0.924 / 0.42 |
| A2 own game-log quantile | 0.927 / 0.37 | 0.926 / 0.35 | 0.918 / 0.39 | 0.938 / 0.38 | 0.930 / 0.41 |

### rush yds (rows 4414; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.743 / 0.48 | 0.756 / 0.47 | 0.751 / 0.48 | 0.779 / 0.48 | 0.737 / 0.48 |
| A1 own spread (method b, shrunk CV) | 0.752 / 0.48 | 0.766 / 0.46 | 0.760 / 0.48 | 0.797 / 0.47 | 0.751 / 0.48 |
| A2 own game-log quantile | 0.764 / 0.46 | 0.768 / 0.46 | 0.776 / 0.46 | 0.807 / 0.47 | 0.757 / 0.48 |

### receptions (rows 14185; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.855 / 0.40 | 0.869 / 0.39 | 0.874 / 0.39 | 0.881 / 0.39 | 0.872 / 0.39 |
| A1 own spread (method b, shrunk CV) | 0.859 / 0.40 | 0.871 / 0.39 | 0.874 / 0.39 | 0.881 / 0.39 | 0.868 / 0.39 |
| A2 own game-log quantile | 0.870 / 0.35 | 0.875 / 0.35 | 0.884 / 0.35 | 0.887 / 0.36 | 0.877 / 0.36 |

### rec yds (rows 14185; verdict {'A1 own spread (method b, shrunk CV)': 'PASS', 'A2 own game-log quantile': 'PASS'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.802 / 0.25 | 0.814 / 0.25 | 0.815 / 0.25 | 0.810 / 0.25 | 0.813 / 0.25 |
| A1 own spread (method b, shrunk CV) | 0.802 / 0.34 | 0.812 / 0.34 | 0.820 / 0.32 | 0.823 / 0.32 | 0.835 / 0.30 |
| A2 own game-log quantile | 0.848 / 0.29 | 0.820 / 0.36 | 0.844 / 0.31 | 0.821 / 0.35 | 0.827 / 0.34 |

### rush+rec yds (rows 4414; verdict {'A1 own spread (method b, shrunk CV)': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.734 / 0.56 | 0.748 / 0.54 | 0.759 / 0.54 | 0.767 / 0.54 | 0.755 / 0.55 |
| A1 own spread (method b, shrunk CV) | 0.735 / 0.57 | 0.746 / 0.55 | 0.772 / 0.55 | 0.777 / 0.54 | 0.783 / 0.54 |
| A2 own game-log quantile | 0.784 / 0.53 | 0.765 / 0.53 | 0.767 / 0.54 | 0.796 / 0.54 | 0.759 / 0.55 |

## A. Ceilings (coverage = actual <= ceiling; ratio = sum ceiling / sum prediction, lower = tighter)

### pass att (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.881 / 1.26 | 0.865 / 1.24 | 0.809 / 1.25 | 0.855 / 1.27 | 0.825 / 1.27 |
| A1 own spread | 0.887 / 1.29 | 0.888 / 1.29 | 0.838 / 1.29 | 0.846 / 1.28 | 0.847 / 1.28 |
| A2 own game-log quantile | 0.923 / 1.38 | 0.892 / 1.34 | 0.867 / 1.36 | 0.859 / 1.32 | 0.877 / 1.34 |

### completions (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.857 / 1.27 | 0.855 / 1.27 | 0.804 / 1.28 | 0.876 / 1.29 | 0.844 / 1.29 |
| A1 own spread | 0.863 / 1.28 | 0.867 / 1.28 | 0.813 / 1.29 | 0.867 / 1.28 | 0.840 / 1.29 |
| A2 own game-log quantile | 0.877 / 1.31 | 0.874 / 1.33 | 0.835 / 1.33 | 0.861 / 1.30 | 0.844 / 1.32 |

### pass yds (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.877 / 1.37 | 0.876 / 1.38 | 0.862 / 1.39 | 0.878 / 1.40 | 0.874 / 1.39 |
| A1 own spread | 0.895 / 1.43 | 0.897 / 1.42 | 0.875 / 1.42 | 0.883 / 1.42 | 0.871 / 1.41 |
| A2 own game-log quantile | 0.923 / 1.52 | 0.913 / 1.48 | 0.900 / 1.47 | 0.906 / 1.49 | 0.902 / 1.50 |

### rush att (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.920 / 1.64 | 0.912 / 1.63 | 0.919 / 1.60 | 0.912 / 1.59 | 0.886 / 1.58 |
| A1 own spread | 0.942 / 1.73 | 0.920 / 1.68 | 0.926 / 1.66 | 0.916 / 1.66 | 0.906 / 1.64 |
| A2 own game-log quantile | 0.933 / 1.80 | 0.939 / 1.86 | 0.937 / 1.83 | 0.922 / 1.78 | 0.917 / 1.74 |

### rush yds (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.900 / 1.89 | 0.913 / 1.86 | 0.901 / 1.80 | 0.873 / 1.78 | 0.890 / 1.80 |
| A1 own spread | 0.929 / 2.15 | 0.939 / 2.08 | 0.926 / 1.97 | 0.896 / 1.96 | 0.893 / 1.93 |
| A2 own game-log quantile | 0.917 / 2.24 | 0.943 / 2.28 | 0.929 / 2.20 | 0.910 / 2.15 | 0.921 / 2.17 |

### receptions (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.850 / 1.49 | 0.866 / 1.49 | 0.841 / 1.49 | 0.877 / 1.49 | 0.854 / 1.50 |
| A1 own spread | 0.851 / 1.49 | 0.871 / 1.50 | 0.852 / 1.51 | 0.885 / 1.49 | 0.863 / 1.50 |
| A2 own game-log quantile | 0.863 / 1.54 | 0.869 / 1.52 | 0.850 / 1.54 | 0.881 / 1.51 | 0.845 / 1.51 |

### rec yds (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.859 / 1.73 | 0.843 / 1.72 | 0.853 / 1.73 | 0.858 / 1.72 | 0.838 / 1.73 |
| A1 own spread | 0.877 / 1.86 | 0.857 / 1.81 | 0.862 / 1.82 | 0.865 / 1.78 | 0.837 / 1.78 |
| A2 own game-log quantile | 0.893 / 2.00 | 0.865 / 1.91 | 0.873 / 1.96 | 0.870 / 1.84 | 0.851 / 1.87 |

### rush+rec yds (verdict {'A1 own spread': 'FAIL', 'A2 own game-log quantile': 'FAIL'})
| Method | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| control (live formula, refit) | 0.872 / 1.63 | 0.872 / 1.61 | 0.874 / 1.58 | 0.853 / 1.56 | 0.840 / 1.58 |
| A1 own spread | 0.897 / 1.79 | 0.893 / 1.72 | 0.893 / 1.68 | 0.872 / 1.67 | 0.849 / 1.67 |
| A2 own game-log quantile | 0.914 / 1.98 | 0.916 / 1.88 | 0.913 / 1.83 | 0.876 / 1.78 | 0.884 / 1.80 |

## B. Opponent-defense adjustments (MAE control -> adjusted; floor hit control -> adjusted; floor ratio control -> adjusted)

### R15-06 receiver depth/location vs opponent allowed
- rec yds: **FAIL**
  - 2022 (n 2753): MAE 23.20 -> 23.18; hit 0.802 -> 0.805; ratio 0.25 -> 0.25; mult sd 0.056; w 0.5
  - 2023 (n 2738): MAE 23.41 -> 23.35; hit 0.814 -> 0.815; ratio 0.25 -> 0.25; mult sd 0.054; w 0.75
  - 2024 (n 2725): MAE 23.08 -> 23.14; hit 0.815 -> 0.815; ratio 0.25 -> 0.25; mult sd 0.056; w 0.5
  - 2025 (n 2564): MAE 23.12 -> 23.15; hit 0.810 -> 0.808; ratio 0.25 -> 0.25; mult sd 0.058; w 0.25
  - 2026 (n 1572): MAE 23.75 -> 23.75; hit 0.813 -> 0.813; ratio 0.25 -> 0.25; mult sd 0.064; w 0.25
- receptions: **FAIL**
  - 2022 (n 2753): MAE 1.74 -> 1.74; hit 0.855 -> 0.858; ratio 0.40 -> 0.40; mult sd 0.033; w 1.0
  - 2023 (n 2738): MAE 1.69 -> 1.68; hit 0.869 -> 0.870; ratio 0.39 -> 0.40; mult sd 0.037; w 1.0
  - 2024 (n 2725): MAE 1.70 -> 1.71; hit 0.874 -> 0.873; ratio 0.39 -> 0.40; mult sd 0.033; w 1.0
  - 2025 (n 2564): MAE 1.68 -> 1.69; hit 0.881 -> 0.878; ratio 0.39 -> 0.39; mult sd 0.034; w 0.75
  - 2026 (n 1572): MAE 1.69 -> 1.69; hit 0.872 -> 0.873; ratio 0.39 -> 0.39; mult sd 0.038; w 0.5

### R15-07 RB run direction vs opponent YPC by gap
- rush yds: **FAIL**
  - 2022 (n 860): MAE 27.45 -> 27.44; hit 0.743 -> 0.737; ratio 0.48 -> 0.49; mult sd 0.056; w 1.0
  - 2023 (n 896): MAE 24.88 -> 24.56; hit 0.756 -> 0.768; ratio 0.47 -> 0.47; mult sd 0.053; w 1.5
  - 2024 (n 903): MAE 25.73 -> 25.64; hit 0.751 -> 0.753; ratio 0.48 -> 0.48; mult sd 0.045; w 1.5
  - 2025 (n 876): MAE 26.27 -> 26.33; hit 0.779 -> 0.776; ratio 0.48 -> 0.48; mult sd 0.055; w 1.0
  - 2026 (n 543): MAE 26.08 -> 25.87; hit 0.737 -> 0.748; ratio 0.48 -> 0.47; mult sd 0.049; w 1.5

### R15-12 defensive starters out (position-weighted)
- pass yds: **FAIL**
  - 2022 (n 495): MAE 58.20 -> 58.20; hit 0.935 -> 0.935; ratio 0.53 -> 0.53; mult sd 0.027; w 0.0
  - 2023 (n 517): MAE 65.03 -> 65.03; hit 0.880 -> 0.880; ratio 0.51 -> 0.51; mult sd 0.026; w 0.0
  - 2024 (n 550): MAE 65.63 -> 65.63; hit 0.918 -> 0.918; ratio 0.48 -> 0.48; mult sd 0.025; w 0.0
  - 2025 (n 532): MAE 65.27 -> 65.27; hit 0.908 -> 0.908; ratio 0.48 -> 0.48; mult sd 0.026; w 0.0
  - 2026 (n 326): MAE 63.92 -> 63.92; hit 0.926 -> 0.926; ratio 0.47 -> 0.47; mult sd 0.027; w 0.0
- completions: **FAIL**
  - 2022 (n 495): MAE 4.88 -> 4.88; hit 0.907 -> 0.907; ratio 0.61 -> 0.61; mult sd 0.027; w 0.0
  - 2023 (n 517): MAE 5.22 -> 5.22; hit 0.886 -> 0.886; ratio 0.60 -> 0.60; mult sd 0.026; w 0.0
  - 2024 (n 550): MAE 5.30 -> 5.30; hit 0.905 -> 0.905; ratio 0.59 -> 0.59; mult sd 0.025; w 0.0
  - 2025 (n 532): MAE 5.37 -> 5.37; hit 0.887 -> 0.887; ratio 0.60 -> 0.60; mult sd 0.026; w 0.0
  - 2026 (n 326): MAE 5.23 -> 5.23; hit 0.908 -> 0.908; ratio 0.59 -> 0.59; mult sd 0.027; w 0.0
- rec yds: **FAIL**
  - 2022 (n 2753): MAE 23.20 -> 23.20; hit 0.802 -> 0.802; ratio 0.25 -> 0.25; mult sd 0.027; w 0.0
  - 2023 (n 2738): MAE 23.41 -> 23.41; hit 0.814 -> 0.814; ratio 0.25 -> 0.25; mult sd 0.026; w 0.0
  - 2024 (n 2725): MAE 23.08 -> 23.08; hit 0.815 -> 0.815; ratio 0.25 -> 0.25; mult sd 0.025; w 0.0
  - 2025 (n 2564): MAE 23.12 -> 23.12; hit 0.810 -> 0.810; ratio 0.25 -> 0.25; mult sd 0.026; w 0.0
  - 2026 (n 1572): MAE 23.75 -> 23.75; hit 0.813 -> 0.813; ratio 0.25 -> 0.25; mult sd 0.026; w 0.0
- receptions: **FAIL**
  - 2022 (n 2753): MAE 1.74 -> 1.74; hit 0.855 -> 0.855; ratio 0.40 -> 0.40; mult sd 0.027; w 0.0
  - 2023 (n 2738): MAE 1.69 -> 1.69; hit 0.869 -> 0.869; ratio 0.39 -> 0.39; mult sd 0.026; w 0.0
  - 2024 (n 2725): MAE 1.70 -> 1.70; hit 0.874 -> 0.874; ratio 0.39 -> 0.39; mult sd 0.025; w 0.0
  - 2025 (n 2564): MAE 1.68 -> 1.68; hit 0.881 -> 0.881; ratio 0.39 -> 0.39; mult sd 0.026; w 0.0
  - 2026 (n 1572): MAE 1.69 -> 1.69; hit 0.872 -> 0.872; ratio 0.39 -> 0.39; mult sd 0.026; w 0.0
- rush yds: **FAIL**
  - 2022 (n 860): MAE 27.45 -> 27.45; hit 0.743 -> 0.743; ratio 0.48 -> 0.48; mult sd 0.023; w 0.0
  - 2023 (n 896): MAE 24.88 -> 24.88; hit 0.756 -> 0.756; ratio 0.47 -> 0.47; mult sd 0.022; w 0.0
  - 2024 (n 903): MAE 25.73 -> 25.73; hit 0.751 -> 0.751; ratio 0.48 -> 0.48; mult sd 0.023; w 0.0
  - 2025 (n 876): MAE 26.27 -> 26.27; hit 0.779 -> 0.779; ratio 0.48 -> 0.48; mult sd 0.021; w 0.0
  - 2026 (n 543): MAE 26.08 -> 26.08; hit 0.737 -> 0.737; ratio 0.48 -> 0.48; mult sd 0.024; w 0.0

