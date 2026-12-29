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
# NCB sync failure marker (refreeze_post_inactives.sh writes it; checked after the slate push). Start each request clean.
NCB_FAIL_MARK=${NCB_FAIL_MARK:-/tmp/out/ncb_sync_failed}; export NCB_FAIL_MARK
mkdir -p "$(dirname "$NCB_FAIL_MARK")" && : > "$NCB_FAIL_MARK"
rm -f /tmp/out/lineup_check.json   # Dec 28 2026: only this run's window check may be pushed
# Dropped-game list (football/game_isolate.py) is per request too: a retry must not repeat an earlier try's drops.
[ -n "${DRY:-}" ] || rm -f /tmp/out/dropped_games.txt /tmp/out/dropped_games.json
# Nov 26 2026 (Week 12 outage): the Actions runner restores week.json from the inputs bundle, which was still week 11 on Wed 9 PM and
# Thu 11:30 AM, so every full/window request failed "week 12 requested, week.json is 11" and nothing reached the dashboard. Advance week.json
# from the schedule (week_check.py --fix, same rule run.sh uses) and pull fresh nflverse data BEFORE the week check. NO_DATA_REFRESH=1 skips the pull.
if [ -z "${DRY:-}" ] && [ "$ACT" != push ]; then
  (cd "$ROOT" && TZ=America/New_York $PY week_check.py --fix) || { echo "FAIL week_check.py"; exit 1; }
  [ -n "${NO_DATA_REFRESH:-}" ] || (cd "$ROOT" && TZ=America/New_York $PY data_refresh.py) || { echo "FAIL data_refresh.py (nflverse pull)"; exit 1; }
  # Dec 11 2026 (P0, KC@CIN Week 14): data_refresh.py re-downloads sched.csv from nflverse, which lags flex moves.
  # Re-apply kickoff_overrides.json (committed entries + this run's ESPN kickoff_sync.py entries) after every pull.
  KO=${FOOTBALL_DB:-/workspace/football-db}/apply_kickoff_overrides.py
  if [ -f "$KO" ]; then $PY "$KO" || { echo "FAIL apply_kickoff_overrides.py after data_refresh"; exit 1; }
  else echo "WARN $KO missing: kickoff overrides not applied"; fi
fi
CUR=$($PY -c "import json;print(json.load(open('$ROOT/week.json'))['week'])")
# Live runs read the last published input fingerprint (Netlify Blobs, football/input_fingerprint.json)
# so a later refresh can diff injury/QB/weather/inactives. A missing blob is fine for the first full.
# A read error is not: we do not rebuild or push blind. The token file is never printed.
fetch_fp() {
  [ -n "${DRY:-}" ] && return 4
  [ -n "${NETLIFY_TOKEN_FILE:-}" ] || return 4
  [ -n "${BLOBS:-}" ] || return 4
  command -v node >/dev/null 2>&1 || return 4
  mkdir -p "$ROOT/week$CUR"
  dest="$ROOT/week$CUR/input_fingerprint.json"
  node "$BLOBS" get football input_fingerprint.json "$dest"
  rc=$?
  if [ "$rc" -eq 0 ]; then echo "fingerprint restored from Netlify Blobs"; return 0; fi
  if [ "$rc" -eq 4 ]; then echo "no input_fingerprint.json blob yet"; return 4; fi
  echo "FAIL could not read input_fingerprint.json (previous slate kept; nothing pushed)"
  return 1
}
write_fp() {
  [ -n "${DRY:-}" ] && return 0
  $PY "$REPO/football/changed_games.py" write --root "$ROOT" --week "$CUR" "$@" || { echo "FAIL fingerprint write (previous slate kept)"; return 1; }
}
restore_week() {
  [ -f "$ROOT/week$CUR/THRESHOLDS.md" ] && return 0
  [ -n "${DRY:-}" ] && return 0
  echo "week$CUR/ published slate missing (inputs bundle is still the previous week); restoring from the latest full-publish snapshot"
  snapdir=$(mktemp -d)
  for rid in $(gh run list -R "${GITHUB_REPOSITORY:-xilb51x/football-iq}" -w football-publish.yml --status success -L 20 --json databaseId,displayTitle,name --jq '.[] | select(.displayTitle=="football-publish" or .name=="football-publish") | .databaseId'); do
    if gh run download "$rid" -R "${GITHUB_REPOSITORY:-xilb51x/football-iq}" -n "football-publish-full--$rid" -D "$snapdir" 2>/dev/null; then
      if [ -f "$snapdir/week${CUR}_published.tar.gz" ]; then
        tar -xzf "$snapdir/week${CUR}_published.tar.gz" -C "$ROOT"
        echo "restored week$CUR/ from run $rid snapshot"
        break
      fi
    fi
    rm -rf "$snapdir"/*
  done
  rm -rf "$snapdir"
  if [ ! -f "$ROOT/week$CUR/THRESHOLDS.md" ]; then
    echo "FAIL week$CUR/ has no published slate (THRESHOLDS.md missing). Run action=full first so a week${CUR}_published.tar.gz snapshot is in the full-publish artifact. Not retrying."
    return 2
  fi
}
case "$ACT" in
  full)
    [ $# -gt 0 ] && [ "$1" != "$CUR" ] && { echo "FAIL week $1 requested, week.json is $CUR"; exit 1; }
    [ -f "$ROOT/notes/week$CUR.json" ] || echo "NOTE no notes/week$CUR.json in git: qb_notes_auto.py will fill starters from the ESPN depth chart before the stale-QB gate (a fresh manual note still wins)"
    [ -n "${DRY:-}" ] || mkdir -p "$ROOT/week$CUR"   # Nov 26 2026: a new week folder does not exist on the Actions runner (run.sh copies into it)
    mkdir -p /tmp/out
    # A blob read error must not block the weekly full build. The previous slate stays up until this build pushes.
    fetch_fp || echo "WARN fingerprint blob not read; build continues and nothing is pushed until the build succeeds"
    # run.sh retires published files it did not just build, including this fingerprint. Keep a copy.
    [ -f "$ROOT/week$CUR/input_fingerprint.json" ] && cp -p "$ROOT/week$CUR/input_fingerprint.json" /tmp/out/fp.prev.json
    (cd "$ROOT" && run ./run.sh --pub "week$CUR") || { echo "FAIL full publish week $CUR (see gate/QB lines above; nothing half-published: run.sh archives first)"; exit 1; }
    # Persist the published slate so later window runs (fresh runner + week-11 inputs bundle) can merge into it.
    if [ -z "${DRY:-}" ]; then
      if [ -f /tmp/out/fp.prev.json ]; then cp -p /tmp/out/fp.prev.json "$ROOT/week$CUR/input_fingerprint.json"; fi
      write_fp || echo "WARN fingerprint write failed; slate push still runs and the previous fingerprint blob is left in place"
      mkdir -p /tmp/out
      tar -czf "/tmp/out/week${CUR}_published.tar.gz" -C "$ROOT" "week$CUR" week.json
      echo "snapshot /tmp/out/week${CUR}_published.tar.gz"
    fi ;;
  window)
    W=${1:?window name}; shift
    # 103b cross-publisher dedup: the box job and this runner both serve each window; whoever froze + pushed first wins.
    # The weekly schedule sets FIQ_CHANGED_ONLY=1 and must not take this shortcut: every game in the window still
    # gets a fresh forecast and a QB re-confirm. A game is rebuilt when its official inactives or its material
    # weather changed, including after it was already frozen. After kickoff it stays locked.
    if [ "${FIQ_CHANGED_ONLY:-}" != 1 ] && [ -z "${DRY:-}" ] && [ -z "${NO_PUSH:-}" ] && $PY "$REPO/box/window_frozen_live.py" "$W"; then echo "PUBLISH OK window $W week $CUR (already post-inactives frozen on the live slate; nothing rebuilt)"; exit 0; fi
    restore_week; rc=$?; [ "$rc" -eq 0 ] || exit "$rc"
    if [ "${FIQ_CHANGED_ONLY:-}" = 1 ]; then
      # A blob miss rebuilds games that have no stored inactive list. It does not skip the forecast or the QB check.
      fetch_fp || echo "WARN fingerprint blob not read; games with no stored inactive list are rebuilt"
      export FIQ_CHANGED_ONLY=1 FIQ_FINGERPRINT="$ROOT/week$CUR/input_fingerprint.json"
    fi
    run bash "$REPO/box/refreeze_post_inactives.sh" "$W" "$@" || exit 1
    if [ -z "${DRY:-}" ] && [ ! -f /tmp/out/skip_push ] && [ -f "$ROOT/week$CUR/input_fingerprint.json" ]; then
      rev="$ROOT/week$CUR/freeze_revisions.json"
      if [ -f "$rev" ]; then write_fp --inactives-only --revisions "$rev" || echo "WARN fingerprint not updated; slate push still runs"
      else write_fp --inactives-only || echo "WARN inactive fingerprint not updated; slate push still runs"; fi
      rm -f "$rev"
    fi ;;
  refresh)
    KIND=${FIQ_REFRESH_KIND:?refresh kind (injury|final)}
    [ "$KIND" = injury ] || [ "$KIND" = final ] || { echo "FAIL refresh kind $KIND"; exit 2; }
    [ $# -gt 0 ] && [ "$1" != "$CUR" ] && { echo "FAIL week $1 requested, week.json is $CUR"; exit 1; }
    restore_week; rc=$?; [ "$rc" -eq 0 ] || exit "$rc"
    fetch_fp; frc=$?
    [ "$frc" -eq 1 ] && exit 1
    [ -f "$ROOT/week$CUR/input_fingerprint.json" ] || { echo "FAIL refresh has no published fingerprint; previous slate kept"; exit 1; }
    run "$PY" "$REPO/football/refresh_changed.py" --kind "$KIND" --root "$ROOT" --fingerprint "$ROOT/week$CUR/input_fingerprint.json" || exit 1 ;;
  push) echo "push only: export the current slate and push it (frozen-game protection keeps every live-frozen game)" ;;   # 103b live-path check
  *) echo "unknown action $ACT"; exit 2 ;;
esac
# Dec 21 2026 (game_isolate.py v1.0): games dropped from this run (one game's QB note, inactive list or roster gate
# failed on its own) keep their previous numbers. The rest of the slate is pushed; the workflow's alert step reads this file.
report_drops() { if [ -s /tmp/out/dropped_games.txt ]; then while IFS= read -r l; do echo "::warning title=Game not refreshed::$l"; echo "FOOTBALL ALERT: $l"; done < /tmp/out/dropped_games.txt; fi; }
# Dec 28 2026 (MNF NYG@DET): push the window's starters/inactives check stamp every run, changed or not. The dashboard refuses
# slips in the last 45 min before kickoff without a stamp under 20 min old. A failed push only alerts (slips then wait).
if [ -z "${DRY:-}" ] && [ -z "${NO_PUSH:-}" ] && [ -f /tmp/out/lineup_check.json ]; then
  SLATE_PUSH="$PUSH" python3 "$REPO/box/push_lineup_check.py" || echo "FOOTBALL ALERT: lineup check stamp not pushed"
fi
if [ -f /tmp/out/skip_push ]; then report_drops; echo "UNCHANGED: previous published slate kept (no push)"; echo "PUBLISH OK $ACT week $CUR (unchanged)"; exit 0; fi
run /usr/bin/python3 /workspace/football-db/no_market_guard.py /workspace/football-db/football.duckdb || exit 1
[ -n "${NO_PUSH:-}" ] || run python3 "$PUSH" --force || { echo "FAIL slate push"; exit 1; }
if [ -s "${NCB_FAIL_MARK:-/tmp/out/ncb_sync_failed}" ]; then
  echo "FAIL NCB sync (slate pushed; NCB copy incomplete): $(cat "${NCB_FAIL_MARK:-/tmp/out/ncb_sync_failed}")"; exit 1
fi
report_drops
echo "PUBLISH OK $ACT week $CUR$([ -s /tmp/out/dropped_games.txt ] && echo " (some games not refreshed; see FOOTBALL ALERT lines)")"
