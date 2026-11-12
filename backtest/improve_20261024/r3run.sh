#!/bin/bash
# usage: r3run.sh label 'json-changes-on-top-of-LIVE'
cd /workspace/fb_improve/backtest
LIVE='{"pr_off":true,"neutral":true,"home_div":0.5,"pl_k":2,"ypa_w":0.5,"cp_prior":300,"cp_lg":true,"inact_pts":true,"lead_k":0.5,"ypt_k":40,"ovl":true,"ovl_cap":0.15,"ovl_dec_cut":0.03}'
J=$(../.venv/bin/python -c "import json,sys;a=json.loads(sys.argv[1]);a.update(json.loads(sys.argv[2]));print(json.dumps(a))" "$LIVE" "${2:-{\}}")
PYTHONHASHSEED=0 ../.venv/bin/python ev2.py "$1" "$J" > r3/log_$1.txt 2>&1
