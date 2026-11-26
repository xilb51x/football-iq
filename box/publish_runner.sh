#!/bin/bash
# Football IQ publish runner (Nov 20 2026, migration t768u). Executes one publish request from the Notte
# football-publish-dispatch function. Same steps whether it runs in the staged GitHub Actions workflow
# (.github/workflows/football-publish.yml) or on the box as the interim fallback.
# Usage: box/publish_runner.sh full [WEEK]          full-week pre-inactives publish  (./run.sh --pub weekN)
#        box/publish_runner.sh push                 export + push only (no rebuild, no freeze)
#        box/publish_runner.sh window WINDOW [WEEK] post-inactives rebuild + freeze (box/refreeze_post_inactives.sh -> postinactives.py)
# Then: push_slate_netlify.py --force (dashboard slate) unless NO_PUSH=1. DRY=1: print only.
# Football metrics only. No betting data is read or written here; both no-market guards run.
set -uo pipefail
ROOT=${FOOTBALL_ROOT:-/workspace/football}; PY=${PY:-/usr/bin/python3}; REPO=$(cd "$(dirname "$0")/.." && pwd)
PUSH=${SLATE_PUSH:-/workspace/dashboard/football-deploy/push_slate_netlify.py}
ACT=${1:?usage: publish_runner.sh full|window [WINDOW] [WEEK]}; shift
run() { echo "+ $*"; [ -n "${DRY:-}" ] || "$@"; }
# Nov 26 2026 (Week 12 outage): the Actions runner restores week.json from the inputs bundle, which was still week 11 on Wed 9 PM and
# Thu 11:30 AM, so every full/window request failed "week 12 requested, week.json is 11" and nothing reached the dashboard. Advance week.json
# from the schedule (week_check.py --fix, same rule run.sh uses) and pull fresh nflverse data BEFORE the week check. NO_DATA_REFRESH=1 skips the pull.
if [ -z "${DRY:-}" ] && [ "$ACT" != push ]; then
  (cd "$ROOT" && TZ=America/New_York $PY week_check.py --fix) || { echo "FAIL week_check.py"; exit 1; }
  [ -n "${NO_DATA_REFRESH:-}" ] || (cd "$ROOT" && TZ=America/New_York $PY data_refresh.py) || { echo "FAIL data_refresh.py (nflverse pull)"; exit 1; }
fi
CUR=$($PY -c "import json;print(json.load(open('$ROOT/week.json'))['week'])")
case "$ACT" in
  full)
    [ $# -gt 0 ] && [ "$1" != "$CUR" ] && { echo "FAIL week $1 requested, week.json is $CUR"; exit 1; }
    [ -f "$ROOT/notes/week$CUR.json" ] || echo "WARN no notes/week$CUR.json: stale_qb_check --strict will stop the build if any QB drifted"
    [ -n "${DRY:-}" ] || mkdir -p "$ROOT/week$CUR"   # Nov 26 2026: a new week folder does not exist on the Actions runner (run.sh copies into it)
    (cd "$ROOT" && run ./run.sh --pub "week$CUR") || { echo "FAIL full publish week $CUR (see gate/QB lines above; nothing half-published: run.sh archives first)"; exit 1; } ;;
  window)
    W=${1:?window name}; shift
    # 103b cross-publisher dedup: the box job and this runner both serve each window; whoever froze + pushed first wins.
    if [ -z "${DRY:-}" ] && [ -z "${NO_PUSH:-}" ] && $PY "$REPO/box/window_frozen_live.py" "$W"; then echo "PUBLISH OK window $W week $CUR (already post-inactives frozen on the live slate; nothing rebuilt)"; exit 0; fi
    run bash "$REPO/box/refreeze_post_inactives.sh" "$W" "$@" || exit 1 ;;
  push) echo "push only: export the current slate and push it (frozen-game protection keeps every live-frozen game)" ;;   # 103b live-path check
  *) echo "unknown action $ACT"; exit 2 ;;
esac
run /usr/bin/python3 /workspace/football-db/no_market_guard.py /workspace/football-db/football.duckdb || exit 1
[ -n "${NO_PUSH:-}" ] || run python3 "$PUSH" --force || { echo "FAIL slate push"; exit 1; }
echo "PUBLISH OK $ACT week $CUR"
