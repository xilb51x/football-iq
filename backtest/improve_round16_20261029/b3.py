"""R16 test-3 features: opponent tendency cards (trailing 8 prior games, by defense) + player tendency shares. Read-only DB, football only."""
import duckdb,pandas as pd,numpy as np
con=duckdb.connect('/workspace/football-db/football.duckdb',read_only=True)
P="(select p.*,pl.position from pbp p left join players pl on pl.gsis_id=coalesce(p.receiver_player_id,p.rusher_player_id) where season_type='REG' and season>=2017 and coalesce(two_point_attempt,0)=0)"
# defense allowed by receiver position: targets, rec yds, air yards
DR=con.execute(f"""select game_id,min(game_date) gd,defteam team,position,count(*) tgt,sum(coalesce(receiving_yards,0)) ry,sum(coalesce(air_yards,0)) ay
 from {P} where pass_attempt=1 and sack=0 and receiver_player_id is not null and position in ('WR','TE','RB') group by all""").df()
# defense rush allowed by direction (run_location x run_gap)
DU=con.execute(f"""select game_id,min(game_date) gd,defteam team,coalesce(run_location,'middle')||'_'||coalesce(run_gap,'center') dir,count(*) car,sum(coalesce(rushing_yards,0)) yd
 from {P} where rush_attempt=1 and qb_scramble=0 and rusher_player_id is not null group by all""").df()
# player direction shares + aDOT
PU=con.execute(f"""select game_id,min(game_date) gd,rusher_player_id pid,coalesce(run_location,'middle')||'_'||coalesce(run_gap,'center') dir,count(*) car
 from {P} where rush_attempt=1 and qb_scramble=0 and rusher_player_id is not null group by all""").df()
def roll_def(X,keys,vals):
    X=X.sort_values('gd');W=X.pivot_table(index=['game_id','gd','team'],columns=keys,values=vals,aggfunc='sum',fill_value=0)
    W.columns=[f'{a}|{b}' for a,b in W.columns];W=W.reset_index().sort_values('gd')
    cols=[c for c in W.columns if '|' in c]
    R=W.groupby('team')[cols].transform(lambda x:x.shift().rolling(8,min_periods=3).sum());R[['game_id','team']]=W[['game_id','team']]
    return R
roll_def(DR,'position',['tgt','ry','ay']).to_pickle('DEF_REC.pkl')
roll_def(DU,'dir',['car','yd']).to_pickle('DEF_RUSH.pkl')
W=PU.pivot_table(index=['game_id','gd','pid'],columns='dir',values='car',aggfunc='sum',fill_value=0).reset_index().sort_values('gd')
cols=[c for c in W.columns if c not in ('game_id','gd','pid')]
R=W.groupby('pid')[cols].transform(lambda x:x.shift().rolling(8,min_periods=1).sum());R[['game_id','pid']]=W[['game_id','pid']]
R.to_pickle('PL_DIR.pkl')
# league per-season constants (for shrink targets)
DR.groupby([DR.game_id.str[:4],'position'])[['tgt','ry','ay']].sum().to_pickle('LG_REC.pkl')
DU.groupby([DU.game_id.str[:4],'dir'])[['car','yd']].sum().to_pickle('LG_RUSH.pkl')
print('ok',len(DR),len(DU),len(PU))
