#!/bin/bash
# Pipeline: gate -> gen -> volume -> slate -> verify -> publish. Any failure stops before the published folder is touched.
#   ./run.sh                                   full slate build (all not-final games), publish to week7/
#   ./run.sh --window 1pm|late|snf|mnf|early|tnf|sat [--file inactives/manual_<w>.csv]
#                                              PROCESS Oct 20: run ~90 min before that window's kickoff. Refreshes the official inactives for that
#                                              window's games only, re-projects those games from scratch (whole game script), splices them into
#                                              the published slate, and leaves every other game's published block/file untouched.
# Options (testing): --no-fetch (skip refresh.py/order.py fetch; reuse current inputs), --pub DIR (published folder, default week7),
#                    --include-final (select window games even if Final; test only).
export PYTHONHASHSEED=0
set -euo pipefail
cd /workspace/football && source .venv/bin/activate
# ROUND 13 (Oct 27 2026): anytime-TD model probabilities for the display-only label (model_flags display_r13.anytime_td_model). Needs /usr/bin/python3 (scikit-learn); a failure only drops the label.
td13() { if python -c "import json,sys;d=json.load(open('model_flags.json')).get('display_r13') or {};sys.exit(0 if d.get('enabled') and (d.get('anytime_td_model') or {}).get('enabled') else 1)"; then
  /usr/bin/python3 td_live.py $(python -c "import json;w=json.load(open('week.json'));print(w['season'],w['week'])") td_model_probs.csv > /dev/null 2>&1 || { echo "TD MODEL SKIPPED (td_live.py failed; no TD labels)"; rm -f td_model_probs.csv; }; fi; }
# INJURY-FIRST Oct 22: the box clock may be UTC; every 'ET' label and the injury/practice-report clocks assume America/New_York. Hash seed pinned
# (volume.py share ordering was seed-dependent).
export TZ=America/New_York PYTHONHASHSEED=0
WINDOW="";FILE="";NOFETCH=0;PUB=week7;INCF=""
while [ $# -gt 0 ]; do case "$1" in
  --window) WINDOW="$2";shift 2;; --file) FILE="$2";shift 2;; --no-fetch) NOFETCH=1;shift;; --pub) PUB="$2";shift 2;; --include-final) INCF="--include-final";shift;;
  *) echo "unknown option $1";exit 2;; esac; done
STAMP=$(date +%Y%m%d_%H%M%S); export PUB
# PROCESS Oct 20: back up GATE_LOG.md before every run (gate.py overwrites it)
mkdir -p audit_bak/gate_logs; [ -f GATE_LOG.md ] && cp -p GATE_LOG.md audit_bak/gate_logs/GATE_LOG_$STAMP.md
# PROCESS Oct 20 r2: week.json self-check (auto-advances the day after MNF; backs up the old file). Set NO_WEEK_CHECK=1 to skip.
[ "${NO_WEEK_CHECK:-0}" = 1 ] || .venv/bin/python week_check.py --fix
if [ "$NOFETCH" = 0 ]; then python refresh.py; python order.py; python data_refresh.py --files depth.csv.gz,snaps.csv; python wx.py; else python order.py --no-fetch; python practice_log.py; fi
# --no-fetch skips network pulls (offline tests). Live pre/post-inactives rebuilds always leave NOFETCH=0 so wx.py and depth refresh run.
if [ "$NOFETCH" != 0 ] && [ "${FORCE_WX:-0}" = 1 ]; then python wx.py; fi
# INJURY-FIRST Oct 22 (standing rule): stop before any projection if injury data is stale or a QB is stale/drifting without a dated note.
# qb_notes_auto fills missing/stale notes from the ESPN depth chart first. A fresh dated manual note is left as-is.
# The gate still fails if those feeds cannot be fetched.
python injury_fresh.py
python qb_notes_auto.py
if [ -z "$WINDOW" ]; then
  export OUT=week7_build; rm -rf $OUT; mkdir -p $OUT
  # Dec 21 2026 (game_isolate.py v1.1): one team's stale QB note or roster-gate failure no longer stops the whole weekly
  # build. The stale-QB gate, gate.py and gen.py run for every game; if that fails, each game is tried alone and only
  # the games that fail alone are left off (order.json cut, alert in /tmp/out/dropped_games.*). They are missing from
  # the input fingerprint, so the next injury refresh (refresh_changed.py) builds them and adds them to the slate.
  # A failure that only happens with all games together still stops the build (nothing published), as before.
  python game_isolate.py --label "full $PUB" --step "rm -rf $OUT && mkdir -p $OUT" --step "python stale_qb_check.py --strict" --step "python gate.py" --step "python gen.py"
  python volume.py > /dev/null; python user_stats.py; td13; python thresholds.py; python slate.py; python published_sync.py; python verify.py
  python input_audit.py || echo "INPUT AUDIT SKIPPED (report only; build unaffected)"   # QA Nov 26 2026: INPUT_AUDIT.md (inputs used / missing / stale, how floors were made)
  # Oct 19: publish slate-level files plus game files of games not yet Final (Final games' published analysis stays as it was; archive in audit_bak/)
  # INJURY-FIRST Oct 22: archive the currently published files before overwriting (was: copied over without an archive)
  mkdir -p audit_bak/publish_$STAMP && cp -p $PUB/* audit_bak/publish_$STAMP/ 2>/dev/null || true
  python - <<'PY'
import json,shutil,glob,os
fin={f"{e['a']}_at_{e['h']}" for e in json.load(open('order.json'))['events'] if e['final']}
for f in glob.glob(os.environ['OUT']+'/*'):
    b=os.path.basename(f)
    if any(b.startswith(g) or b=='VOLUME_'+g+'.md' for g in fin): continue
    if os.path.isdir(f): shutil.copytree(f,os.environ.get('PUB','week7')+'/'+b,dirs_exist_ok=True); continue  # Dec 18 2026: OUT/audit/ (gate log copy) is a folder; shutil.copy crashed the Week 15 publish
    shutil.copy(f,os.environ.get('PUB','week7')+'/'+b)
# INJURY-FIRST Oct 22: files in PUB that this build did not produce (e.g. last week's games) are removed - they are in the audit_bak/publish_<stamp>/ archive
_P=os.environ.get('PUB','week7');_built={os.path.basename(f) for f in glob.glob(os.environ['OUT']+'/*')}
for f in glob.glob(_P+'/*'):
    b=os.path.basename(f)
    if os.path.isdir(f): continue  # Nov 20 2026: keep post_inactives/ and pre_inactives/ subfolders (os.remove crashed on them)
    if b in _built or any(b.startswith(g) or b=='VOLUME_'+g+'.md' for g in fin): continue
    os.remove(f);print('  retired (archived):',b)
PY
  echo "PUBLISHED to $PUB/ (previous files archived in audit_bak/publish_$STAMP/)"; exit 0
fi
# ---------------- per-window inactives rebuild
python stale_qb_check.py --strict   # window mode (legacy run.sh --window): unchanged, stops on any team
python inactives_fetch.py --window "$WINDOW" ${FILE:+--file "$FILE"} $INCF --min "${INACT_MIN:-3}"
export OUT=week7_build_$WINDOW; rm -rf $OUT; mkdir -p $OUT
python gate.py; python gen.py; python volume.py > /dev/null; python user_stats.py; td13; python thresholds.py; python slate.py; python published_sync.py
python verify.py                                   # the fresh full build must pass on its own
python input_audit.py || echo "INPUT AUDIT SKIPPED (report only; build unaffected)"
MERGED=week7_window_$WINDOW; rm -rf $MERGED
NEW=$OUT PUB=$PUB MERGED=$MERGED python window_merge.py
OUT=$MERGED python published_sync.py               # INDEX.md / MESSAGE.md / USER_STATS sync from the merged PUBLISHED.json
VT=$(python -c "import json;print(','.join(json.load(open('inactives/last_window.json'))['teams']))")
OUT=$MERGED VERIFY_TEAMS=$VT python verify.py      # merged slate: window games strict, other games STALE warnings only
mkdir -p audit_bak/window_$STAMP && cp -p $PUB/* audit_bak/window_$STAMP/ 2>/dev/null || true
cp $MERGED/* $PUB/
echo "PUBLISHED window $WINDOW to $PUB/ (previous files archived in audit_bak/window_$STAMP/)"
