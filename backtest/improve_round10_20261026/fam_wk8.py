import pandas as pd,numpy as np
G=pd.read_parquet('/workspace/r10data/games.parquet');FIX={'OAK':'LV','SD':'LAC','STL':'LA','LAR':'LA'}
for c in ['home_team','away_team']: G[c]=G[c].replace(FIX)
W=G[(G.season==2026)&((G.week==8)|(G.gameday=='2026-10-26'))][['game_id','gameday','gametime','weekday','away_team','home_team','away_coach','home_coach','away_score','home_score']]
print(W.to_string())
P=pd.read_pickle('PWR.pkl')
cur=P[P.season==2026].sort_values(['week']).groupby('player_id').tail(1)[['player_id','player_display_name','position','team','week','E_receptions','E_receiving_yards','E_rushing_yards','E_passing_yards','E_carries']]
cur=cur[cur.week>=6]
hist=P.groupby(['player_id','team']).agg(g=('game_id','size'),last=('gameday','max'),first=('gameday','min')).reset_index()
coach=P.groupby(['player_id','coach']).size().reset_index(name='gc')
rows=[]
for r in W.itertuples():
    for side,tm,opp,oc in (('away',r.away_team,r.home_team,r.home_coach),('home',r.home_team,r.away_team,r.away_coach)):
        C=cur[cur.team==tm]
        for p in C.itertuples():
            h=hist[(hist.player_id==p.player_id)&(hist.team==opp)]
            ch=coach[(coach.player_id==p.player_id)&(coach.coach==oc)]
            # games vs opp since leaving
            if len(h) or len(ch):
                vs=P[(P.player_id==p.player_id)&(P.opp==opp)&(P.team!=opp)]
                since=vs[vs.gameday>h['last'].max()].shape[0] if len(h) else None
                rel=(p.position=='QB' and (p.E_passing_yards or 0)>=150) or (p.E_receptions or 0)>=2 or (p.E_carries or 0)>=7
                rows.append(dict(game=f'{r.away_team}@{r.home_team}',when=f'{r.weekday} {r.gameday} {r.gametime}',player=p.player_display_name,pos=p.position,team=tm,
                  former_team=opp if len(h) else '',games_for_former=int(h.g.sum()) if len(h) else 0,last_game_for_former=h['last'].max() if len(h) else '',
                  first_meeting_since_leaving=(since==0) if since is not None else '',played_under_opp_HC=oc if len(ch) and oc!=p.player_id else '',
                  games_under_opp_HC=int(ch.gc.sum()) if len(ch) else 0,relevant_role=rel))
R=pd.DataFrame(rows)
R=R[~((R.former_team=='')&(R.games_under_opp_HC<17))]  # require meaningful coach overlap
R=R.sort_values(['game','relevant_role','games_for_former'],ascending=[True,False,False])
R.to_csv('familiarity_wk8.csv',index=False);pd.set_option('display.width',250);print(R[R.relevant_role].to_string(index=False))
