#!/bin/bash
# Post-inactives RE-FREEZE on the box (any kickoff window). Fallback trigger: the Notte load_log request
# (tbl notte:refreeze-request from football-sunday-inactives, or notte:postinactives-request from football-post-inactives-gate),
# or by hand ~75-90 min before a kickoff window.
# Usage: box/refreeze_post_inactives.sh WINDOW [WEEK]
#   WINDOW = early|1pm|late|snf|mnf|tnf|thu_early|thu_late|fri|sat   WEEK (optional) must equal week.json (safety check only)
# ROUND 19 (Nov 13 2026, CTO review item 3): delegates to football/postinactives.py --window WINDOW (was run.sh --window + predict.py here):
#   refresh + order, window-only scratch rebuild (count guard relaxed only there), official inactives (inactives_fetch.py),
#   gate/gen/.../verify/window_merge, fatal copy-back to weekN/post_inactives/WINDOW/, then per game (own kickoff re-checked)
#   predict.py --model-version <live-sha12>_post_inactives. NEVER --force-late; games already kicked off are skipped, never frozen.
#   Already-frozen pred_ids are skipped by predict.py (never overwritten), so a re-run is safe. Both no-market guards run at the end.
# Then (optional) box/sync_duckdb_to_ncb.py --apply --tables predictions_frozen,predictions_frozen_lines,inactives when NCB env is set.
# Env: FOOTBALL_ROOT=/workspace/football PY=/usr/bin/python3 DRY=1 (-> --dry-run, writes nothing) MANUAL=<csv> (-> --file)
set -uo pipefail
W=${1:?usage: refreeze_post_inactives.sh WINDOW [WEEK]}; shift
ROOT=${FOOTBALL_ROOT:-/workspace/football}; PY=${PY:-/usr/bin/python3}
REPO=$(cd "$(dirname "$0")/.." && pwd)
[ -n "${DRY:-}" ] || (cd "$ROOT" && TZ=America/New_York $PY week_check.py --fix) || { echo "FAIL week_check.py"; exit 1; }   # Nov 26 2026: advance week.json from the schedule before the week check
CUR=$($PY -c "import json;print(json.load(open('$ROOT/week.json'))['week'])")
if [ $# -gt 0 ] && [ "$1" != "$CUR" ]; then echo "FAIL week $1 requested but $ROOT/week.json is week $CUR (postinactives.py builds week.json's week only)"; exit 1; fi
echo "+ $PY $ROOT/postinactives.py --window $W ${MANUAL:+--file $MANUAL} ${DRY:+--dry-run}"
TZ=America/New_York PYTHONHASHSEED=0 $PY "$ROOT/postinactives.py" --window "$W" ${MANUAL:+--file "$MANUAL"} ${DRY:+--dry-run} \
  || { echo "FAIL postinactives.py --window $W (nothing frozen for the failed step). If inactives are not out yet, wait and rerun."; exit 1; }
if [ -z "${DRY:-}" ] && [ -n "${NOCODEBACKEND_API_KEY:-}" ] && [ -n "${NCB_INSTANCE:-}" ]; then
  SEASON=$($PY -c "import json;d=json.load(open('$ROOT/week.json'));print(d.get('season') or 2026)")
  echo "+ sync_duckdb_to_ncb.py --apply --tables predictions_frozen,predictions_frozen_lines,inactives --season $SEASON --week $CUR --max-seconds 240"
  # Dec 28 2026 (MNF): this step re-sent every week's rows (34 min) and held the next pre-kickoff QB/lineup re-check until
  # 7 min before kickoff. Current week only, 4-minute budget; the nightly sync still sends everything.
  # Dec 11 2026 (P0): the exit code was ignored, so 1,334 NCB write errors (run 48675341551) ended green. The freeze itself is
  # done and the slate must still go out, so mark the failure; publish_runner.sh pushes the slate and then exits red (alert fires).
  if ! NCB_APPLY_CONFIRMED=1 timeout 300 $PY "$REPO/box/sync_duckdb_to_ncb.py" --apply --tables predictions_frozen,predictions_frozen_lines,inactives --season "$SEASON" --week "$CUR" --max-seconds 240; then
    echo "FOOTBALL ALERT: NCB sync failed after the $W freeze (window $W week $CUR); frozen locally, NCB copy incomplete"
    MARK=${NCB_FAIL_MARK:-/tmp/out/ncb_sync_failed}; mkdir -p "$(dirname "$MARK")"
    echo "window $W week $CUR $(date '+%F %T %Z')" >> "$MARK"
  fi
fi
echo "REFREEZE OK window $W week $CUR (postinactives.py)"
