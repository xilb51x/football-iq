#!/bin/bash
cd /workspace/football/backtest; source ../.venv/bin/activate; export PYTHONHASHSEED=0
r(){ python abl2.py "$1" "$2" > abl2/$1.log 2>&1; }
r c1_pass_k6 '{"adj":["pace","rest","pass"],"opp_k":6}' & r c1b_teamk4 '{"team_k":4}' & r c2_rbredis '{"rb_redis":true}' & r c3_home10 '{"home":1.0}' & r c3b_home15 '{"home":1.5}' & r c4_trail3 '{"trail_x":0.003}' & r c4b_trail5 '{"trail_x":0.005}' & wait
r c4c_script10 '{"script":0.010}' & r c5_rb1s '{"rb1_script":0.01}' & r c6_smalln1 '{"smalln_k":1}' & r c9_recy '{"recy":true}' & r c10_qbrun '{"qbrun_trail":0.04}' & r c1c_pass_k6_tk4 '{"adj":["pace","rest","pass"],"opp_k":6,"team_k":4}' & r base0 '{}' & wait
echo ALLDONE
