#!/bin/bash
# usage: football_update_gate.sh weekly|nightly|daily   (no LLM; Football IQ owns /workspace/football-db/update.py)
#   weekly : update.py --week <week.json week - 1>   (last completed week, with fetch)
#   nightly: update.py --week <week.json week>       (current week, with fetch, NOT --light: games finished last night get pbp/box)
#   daily  : update.py --week <week> --light         (legacy, unused since Oct 29 cycle)
# Holds flock state/football_update.lock during update+guard (football_cycle.py postgame waits on it).
# DRY=1 env: print what would run, run nothing. UPDATE_TIMEOUT env (default 1200 s). Oct 29 cycle: nightly mode, lock, timeout 1500->1200 (bak: .bak_20261029_cycle).
mode=${1:-weekly}; D=/workspace/football-db; PY=/workspace/analysis_env/bin/python
TO=${UPDATE_TIMEOUT:-1200}; LOCKF=/workspace/knowledge/technology/state/football_update.lock
mo=$(date +%-m); if [ "$mo" -ge 3 ] && [ "$mo" -le 8 ]; then echo "SKIP off-season month $mo"; exit 0; fi
[ -f $D/update.py ] || { echo "SKIP update.py not present yet (Football IQ owns it)"; exit 0; }
wk=$($PY -c "import json;print(json.load(open('/workspace/football/week.json'))['week'])" 2>/dev/null)
[ -n "$wk" ] || { echo "FAIL week.json unreadable"; exit 1; }
case "$mode" in
  daily) $PY $D/update.py --help 2>&1 | grep -q -- "--light" || { echo "SKIP update.py has no --light mode"; exit 0; }
         args="--week $wk --light";;
  nightly) args="--week $wk";;
  weekly) args="--week $((wk-1))";;  # N = last completed week (Football IQ)
  *) echo "FAIL unknown mode $mode"; exit 1;;
esac
[ -n "$DRY" ] && { echo "DRY-RUN would run (lock $LOCKF): timeout $TO $PY $D/update.py $args; then no_market_guard.py on newest $D/*.duckdb"; exit 0; }
exec 9>"$LOCKF"
flock -w 600 9 || { echo "FAIL football update lock busy 600s (postgame grading or another update)"; exit 1; }
timeout $TO $PY $D/update.py $args; rc=$?
[ $rc -eq 0 ] || { echo "FAIL update.py $args rc=$rc"; exit 1; }
# Nov 20 2026 (t768u migration): re-apply NFL flex kickoff corrections that nflverse lags on (football-db/kickoff_overrides.json)
[ -f $D/apply_kickoff_overrides.py ] && { /usr/bin/python3 $D/apply_kickoff_overrides.py || echo "WARN kickoff overrides not applied"; }
db=$(ls -t $D/*.duckdb 2>/dev/null | head -1)
[ -n "$db" ] || { echo "FAIL no duckdb found after load"; exit 1; }
$PY $D/no_market_guard.py "$db" || { echo "FAIL no_market_guard exit nonzero on $db"; exit 1; }
echo "football update ok week $wk mode $mode ($args) guard ok"
