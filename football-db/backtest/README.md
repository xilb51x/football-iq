# Baseline football game model (walk-forward)
Rerun (about 70 s, no model calls):
    cd /workspace/football-db/backtest
    /workspace/analysis_env/bin/python baseline.py && /workspace/analysis_env/bin/python make_report.py
    python3 /workspace/football-db/no_market_guard.py baseline.duckdb   # must exit 0
Inputs (read-only): /workspace/football/sched.csv (football columns only), /workspace/r11data/inj_*.parquet,
/workspace/football/elo_pick.py (imported for EP comparison), /workspace/football/backtest/triplet_backtest_picks_20261026.csv (89-game live comparison).
Outputs: predictions.parquet/.csv, metrics.csv, bootstrap.csv, calibration.csv, live_89.csv, run_info.json, baseline.duckdb, baseline_report.md.
After data_refresh.py adds new scores to sched.csv and a new inj_2026.parquet, rerun; 2026 rows update automatically.
Nothing here writes to /workspace/football or the gate.
