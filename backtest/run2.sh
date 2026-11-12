#!/bin/bash
cd /workspace/football/backtest; source ../.venv/bin/activate
python abl.py final '["pace","rest"]' > abl/final.log 2>&1 &
python abl.py final_pts_k6 '["pace","rest","pts"]' '{"opp_k":6}' > abl/f2.log 2>&1 &
python abl.py final_pass_k6 '["pace","rest","pass"]' '{"opp_k":6}' > abl/f3.log 2>&1 &
python abl.py all_k6 '["rush","pass","pace","sack","pts","expl","rest","wx"]' '{"opp_k":6}' > abl/f4.log 2>&1 &
wait; echo ALLDONE
