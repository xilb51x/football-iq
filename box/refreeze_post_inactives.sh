#!/bin/bash
# Sunday (any window) official-inactives RE-FREEZE on the box. Triggered by the Notte football-sunday-inactives
# load_log request (tbl notte:refreeze-request) or by hand ~85-90 min before a kickoff window.
# Usage: box/refreeze_post_inactives.sh WINDOW [WEEK] [GAME_ID ...]
#   WINDOW = early|1pm|late|snf|mnf|tnf|sat     WEEK defaults to week.json     GAME_IDs default to that window's games in order.json
# Steps (all existing scripts; nothing new in the model):
#   1) cd $FOOTBALL_ROOT && ./run.sh --window WINDOW --pub weekN [--file inactives/manual_WINDOW.csv]
#        refreshes official inactives (inactives_fetch.py), re-projects ONLY that window's games from scratch, gate + verify,
#        splices them into weekN/ (PUBLISHED.json). Optional manual CSV: MANUAL=inactives/manual_<window>.csv
#   2) checks weekN/PUBLISHED.json has the top-level 'triplet' key (pred_lib.parse_game: present -> floor/prediction/ceiling, absent -> medians)
#   3) football-db/predict.py --game ID ... --model-version <live-sha12>_post_inactives --source <ROOT>/weekN/PUBLISHED.json
#        NEVER --force-late: predict.py refuses after kickoff, which is the point (no post-kickoff freezes).
#        Already-frozen pred_ids are skipped (never overwritten), so a re-run is safe.
#   4) optional: box/sync_duckdb_to_ncb.py --apply --tables predictions_frozen,predictions_frozen_lines,inactives
# Env: FOOTBALL_ROOT=/workspace/football FOOTBALL_DB_DIR=/workspace/football-db PY=/usr/bin/python3 DRY=1 MANUAL=<csv>
set -uo pipefail
W=${1:?usage: refreeze_post_inactives.sh WINDOW [WEEK] [GAME_ID ...]}; shift
ROOT=${FOOTBALL_ROOT:-/workspace/football}; D=${FOOTBALL_DB_DIR:-/workspace/football-db}; PY=${PY:-/usr/bin/python3}
REPO=$(cd "$(dirname "$0")/.." && pwd)
WK=${1:-$($PY -c "import json;print(json.load(open('$ROOT/week.json'))['week'])")}; [ $# -gt 0 ] && shift
run() { echo "+ $*"; [ -n "${DRY:-}" ] && return 0; "$@"; }
cd "$ROOT" || exit 1
run ./run.sh --window "$W" --pub "week$WK" ${MANUAL:+--file "$MANUAL"} || { echo "FAIL run.sh --window $W (week$WK left as published). If inactives are not out yet, wait and rerun."; exit 1; }
PUB="$ROOT/week$WK/PUBLISHED.json"
$PY -c "import json,sys;sys.exit(0 if 'triplet' in json.load(open('$PUB')) else 1)" || echo "WARN $PUB has no triplet marker: lines will freeze as medians (no floor/ceiling)"
if [ $# -gt 0 ]; then GAMES=("$@"); else
  mapfile -t GAMES < <($PY - "$W" "$WK" <<'PY'
import json,sys,datetime as dt
from zoneinfo import ZoneInfo
w,wk=sys.argv[1],int(sys.argv[2]);ET=ZoneInfo('America/New_York');o=json.load(open('order.json'));season=json.load(open('week.json')).get('season',2026)
def win(k):
    d=k.strftime('%a');h=k.hour
    return {'Thu':'tnf','Sat':'sat','Mon':'mnf'}.get(d) or ('early' if h<12 else '1pm' if h<16 else 'late' if h<19 else 'snf')
for e in o['events']:
    k=dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ET)
    if win(k)==w and not e.get('final'): print(f"{season}_{wk:02d}_{e['a']}_{e['h']}")
PY
)
fi
[ ${#GAMES[@]} -gt 0 ] || { echo "FAIL no not-final games for window $W"; exit 1; }
MV="$($PY -c "import hashlib;print('live-'+hashlib.sha256(open('$ROOT/model_flags.json','rb').read()).hexdigest()[:12])")_post_inactives"
ARGS=(); for g in "${GAMES[@]}"; do ARGS+=(--game "$g"); done
run $PY "$D/predict.py" "${ARGS[@]}" --model-version "$MV" --source "$PUB" || { echo "FAIL predict.py re-freeze"; exit 1; }
if [ -n "${NOCODEBACKEND_API_KEY:-}" ] && [ -n "${NCB_INSTANCE:-}" ]; then
  run $PY "$REPO/box/sync_duckdb_to_ncb.py" --apply --tables predictions_frozen,predictions_frozen_lines,inactives
fi
echo "REFREEZE OK window $W week $WK model_version $MV games ${GAMES[*]}"
