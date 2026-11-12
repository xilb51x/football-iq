#!/bin/bash
cd /workspace/football/backtest; source ../.venv/bin/activate
run(){ python abl.py "$1" "$2" > abl/$1.log 2>&1; }
run R16_repro null & run core '[]' & run rush '["rush"]' & run pass '["pass"]' & wait
run pace '["pace"]' & run sack '["sack"]' & run pts '["pts"]' & run expl '["expl"]' & wait
run rest '["rest"]' & run wx '["wx"]' & run all '["rush","pass","pace","sack","pts","expl","rest","wx"]' & wait
echo ALLDONE
