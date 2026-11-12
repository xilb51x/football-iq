#!/bin/bash
# ROUND 8: render the DAL@PHI scenario block from the CURRENT /workspace/football/R.pkl (read-only). Run AFTER the ~6:50 PM ET MNF rebuild.
# Writes only backtest/round8_prepared/MNF_DAL_at_PHI_scenarios.md; touches no live file or week7/. Append the block to the game message by hand.
set -euo pipefail; cd "$(dirname "$0")"
ls -l --time-style=+'%Y-%m-%d %H:%M %Z' /workspace/football/R.pkl
python3 scenarios.py rpkl DAL@PHI > MNF_DAL_at_PHI_scenarios.md
cat MNF_DAL_at_PHI_scenarios.md
