#!/bin/bash
# ROUND 8 one-command apply (prepared Oct 26 2026). Run ONLY after MNF DAL@PHI is final (~11:30 PM ET):
#   bash /workspace/football/backtest/round8_prepared/apply_after_mnf.sh        (FORCE=1 skips the ESPN final check)
# Applies: (a) team total yards conservative k 0.70 -> 0.65; (b) 15% Elo blend for published winner/margin only (elo_pick.py).
# Backs up every touched file to audit_bak/round8_<stamp>/ first; does NOT run ./run.sh and writes nothing in week7/. Undo: revert_r8.sh <stamp>.
set -euo pipefail
FB=${R8_FB:-/workspace/football}; HERE=/workspace/football/backtest/round8_prepared; PY=/workspace/football/.venv/bin/python; cd $FB
if [ "${FORCE:-0}" != 1 ]; then
  ST=$(curl -s --max-time 20 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates=20261026' | $PY -c "
import sys,json
try: E=json.load(sys.stdin)['events']
except Exception: print('UNKNOWN');sys.exit()
s=[e['status']['type']['name'] for e in E if 'DAL' in e.get('shortName','') and 'PHI' in e.get('shortName','')];print(s[0] if s else 'UNKNOWN')")
  echo "MNF DAL@PHI status: $ST"
  [ "$ST" = STATUS_FINAL ] || { echo "ABORT: MNF not final (rerun after the game, or FORCE=1 if you have confirmed it is final)"; exit 1; }
fi
STAMP=$(date +%Y%m%d_%H%M%S); B=$FB/audit_bak/round8_$STAMP; mkdir -p $B
cp -p model_flags.json thresholds.py user_stats.py slate.py $B/; [ -f elo_pick.py ] && cp -p elo_pick.py $B/ || true
echo "backup -> $B"
$PY $HERE/apply_r8.py $FB || { echo "PATCH FAILED - restoring backup"; cp -p $B/model_flags.json $B/thresholds.py $B/user_stats.py $B/slate.py $FB/; exit 1; }
$PY -m py_compile thresholds.py user_stats.py slate.py elo_pick.py || { echo "COMPILE FAILED - restoring"; cp -p $B/model_flags.json $B/thresholds.py $B/user_stats.py $B/slate.py $FB/; rm -f elo_pick.py; exit 1; }
echo "--- stale schedule check (Elo needs final scores; run data_refresh.py before the week-8 build if any rows show) ---"
$PY -c "import elo_pick as E;s=E.stale_games();print(s.to_string(index=False) if len(s) else 'none')"
echo "--- dry run: published winner/margin for games in R.pkl (no outputs written) ---"
$PY -c "
import pickle,elo_pick as E
print('ON',E.ON,'w',E.W)
for r in pickle.load(open('R.pkl','rb')):
    f,m,b,em=E.pub(r);print(f\"{r['a']}@{r['h']}: model {r['fav']} by {abs(r['margin']):.1f} | Elo home {em if em is None else round(em,1)} | published {f} by {m:.1f}\"+('  <-- pick flips' if f!=r['fav'] else ''))"
cat >> backtest/LOG.md <<LOGEOF

## $(date '+%Y-%m-%d %H:%M %Z') round 8 APPLIED (apply_after_mnf.sh)
- (a) model_flags publish_conservative team total yards k 0.70 -> 0.65 (tau label 0.96); backtest hit .933 -> .967, every set >= .948.
- (b) winner_elo_blend w 0.15 + elo_pick.py: published winner/winning margin (thresholds.py, user_stats.py, slate.py) = 0.85 model + 0.15 walk-forward Elo; player stats/score/script unchanged. Backtest winners 56 -> 60 of 89.
- Backup: audit_bak/round8_$STAMP/ ; undo: bash backtest/round8_prepared/revert_r8.sh $STAMP . Notes: backtest/IMPROVE_ROUND8_20261026.md. Takes effect on the next ./run.sh.
LOGEOF
echo "DONE. Applied; nothing rebuilt. Next ./run.sh (week 8) will use it. Undo: bash $HERE/revert_r8.sh $STAMP"
