#!/bin/bash
# Week 8 TNF (CAR@GB) official-inactives rebuild. Run after the 90-minute inactives post (~6:45 PM ET Thu Oct 29 2026).
# Usage: ./run_tnf_window_w8.sh [inactives/manual_tnf.csv]   (optional CSV: team,name,pos,sources from beat writers)
# Same flow as the Week 7 TNF window (run_tnf.log). Touches no model file/flag and nothing in week7/.
# The publish step can retire files it did not build, so FINAL_TNF.md / SURVIVOR.md are kept in week8_extras/ and restored.
set -uo pipefail; cd /workspace/football; export TZ=America/New_York
STAMP=$(date +%Y%m%d_%H%M); mkdir -p week8_extras audit_bak/w8_extras_$STAMP
cp -p week8/FINAL_TNF.md week8/SURVIVOR.md week8_extras/ 2>/dev/null; cp -p week8_extras/* audit_bak/w8_extras_$STAMP/ 2>/dev/null
./run.sh --window tnf --pub week8 ${1:+--file "$1"} 2>&1 | tee run_w8_tnf.log; RC=${PIPESTATUS[0]}
for f in FINAL_TNF.md SURVIVOR.md; do [ -f week8/$f ] || cp -p week8_extras/$f week8/; done
if [ $RC -ne 0 ]; then echo "WINDOW BUILD FAILED rc=$RC (week8 left as published; see run_w8_tnf.log). If inactives not released yet, wait and rerun."; exit $RC; fi
grep -q "NO-MARKET CHECK OK" run_w8_tnf.log || { echo "NO-MARKET CHECK line missing - do not publish"; exit 3; }
rg -il "vegas_wp|overUnder|moneyline" week7_build_tnf week8 && { echo "MARKET WORD FOUND - stop"; exit 4; }
awk '/^## Thu 8:15 PM ET \| Carolina/{f=1;print;next} /^## /{f=0} f' week8/THRESHOLDS.md > week8_extras/tnf_block_post_inactives.md
(cd backtest/round8_prepared && python3 scenarios.py rpkl CAR@GB) > week8_extras/tnf_scenarios_post.md
echo "=== CAR@GB changes after official inactives (pre vs post) ==="
diff week8_extras/tnf_block_pre_inactives.md week8_extras/tnf_block_post_inactives.md && echo "(no changes)"
echo "NEXT: update week8/FINAL_TNF.md header to 'rebuilt with official inactives (pulled <time> ET)', apply the diff lines above, refresh Key inactives and scenarios (week8_extras/tnf_scenarios_post.md)."
