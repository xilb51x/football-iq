#!/bin/bash
# Undo round 8: bash revert_r8.sh <stamp>   (restores audit_bak/round8_<stamp>/ and removes elo_pick.py if it was not there before)
set -euo pipefail; FB=${R8_FB:-/workspace/football}; B=$FB/audit_bak/round8_${1:?stamp}; [ -d $B ] || { echo "no $B"; exit 1; }
cp -p $B/model_flags.json $B/thresholds.py $B/user_stats.py $B/slate.py $FB/
if [ -f $B/elo_pick.py ]; then cp -p $B/elo_pick.py $FB/; else rm -f $FB/elo_pick.py; fi
echo "## $(date '+%Y-%m-%d %H:%M %Z') round 8 REVERTED from $B" >> $FB/backtest/LOG.md; echo reverted
