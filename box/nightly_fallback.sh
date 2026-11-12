#!/bin/bash
# Box fallback for the football nightly cycle (Notte first; the box does what Notte cannot: the 1.3 GB DuckDB warehouse).
# No LLM. Same chain the CTO's box scheduler runs today (ops/box-scheduler/), minus anything betting-side:
#   1) update.py --week N        (nflverse download + upsert + derived tables + no-market guard)   [skip with NO_UPDATE=1]
#   2) grade.py --week N         (frozen predictions vs actuals -> prediction_grades)
#   3) game_script.py --week N   (pbp -> game_script)
#   4) review.py                 (Tuesdays, or REVIEW=1)
#   5) box/sync_duckdb_to_ncb.py --apply   (only when NOCODEBACKEND_API_KEY and NCB_INSTANCE are set; else dry run)
# Usage: box/nightly_fallback.sh [WEEK]     (WEEK defaults to "week" in $FOOTBALL_ROOT/week.json)
# Env (all optional): FOOTBALL_ROOT=/workspace/football  FOOTBALL_DB_DIR=/workspace/football-db  FDB=<db file>  PY=/usr/bin/python3
#                     UPDATE_TIMEOUT=1200  NO_UPDATE=1  REVIEW=1   DRY=1 (print the plan, run nothing)
# Exit: 0 ok / SKIP; 1 any step failed (later steps still attempted where safe). Logs go to $FOOTBALL_DB_DIR/logs/ via the scripts.
# Note: the scripts themselves still read /workspace/football for model files (pred_lib.F, update.F); FDB overrides the DB path.
set -uo pipefail
ROOT=${FOOTBALL_ROOT:-/workspace/football}; D=${FOOTBALL_DB_DIR:-/workspace/football-db}; PY=${PY:-/usr/bin/python3}
REPO=$(cd "$(dirname "$0")/.." && pwd); export FDB=${FDB:-$D/football.duckdb}
mo=$(date +%-m); if [ "$mo" -ge 3 ] && [ "$mo" -le 8 ]; then echo "SKIP off-season month $mo"; exit 0; fi
WK=${1:-$($PY -c "import json;print(json.load(open('$ROOT/week.json'))['week'])" 2>/dev/null)}
[ -n "$WK" ] || { echo "FAIL week.json unreadable ($ROOT/week.json)"; exit 1; }
run() { echo "+ $*"; [ -n "${DRY:-}" ] && return 0; "$@"; }
RC=0
if [ -z "${NO_UPDATE:-}" ]; then
  run timeout "${UPDATE_TIMEOUT:-1200}" $PY "$D/update.py" --week "$WK" || { echo "FAIL update.py --week $WK"; RC=1; }
  run $PY "$D/no_market_guard.py" "$FDB" || { echo "FAIL no_market_guard"; exit 1; }   # never grade/sync on a DB that fails the guard
fi
run $PY "$D/grade.py" --week "$WK" || { echo "FAIL grade.py --week $WK"; RC=1; }
run $PY "$D/game_script.py" --week "$WK" || { echo "FAIL game_script.py --week $WK"; RC=1; }
if [ "$(date +%a)" = Tue ] || [ -n "${REVIEW:-}" ]; then run $PY "$D/review.py" || { echo "FAIL review.py"; RC=1; }; fi
if [ -n "${NOCODEBACKEND_API_KEY:-}" ] && [ -n "${NCB_INSTANCE:-}" ]; then
  run $PY "$REPO/box/sync_duckdb_to_ncb.py" --apply || { echo "FAIL ncb sync"; RC=1; }
else
  run $PY "$REPO/box/sync_duckdb_to_ncb.py" || true; echo "NOTE ncb sync dry-run only (NCB env not set)"
fi
echo "football nightly fallback week $WK rc=$RC"; exit $RC
