#!/bin/bash
# usage: r2run.sh label 'json'  (runs ev2 in background, logs to r2/log_<label>.txt)
mkdir -p /workspace/football/backtest/r2
cd /workspace/football/backtest && PYTHONHASHSEED=0 ../.venv/bin/python /workspace/football/backtest/ev2.py "$1" "$2" > r2/log_$1.txt 2>&1
