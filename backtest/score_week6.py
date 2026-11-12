"""Clean-holdout scorer for the PUBLISHED week-6 projections (frozen snapshot in backtest/week6_published/).
Run after the Week 6 Sunday/Monday games are final:  ../.venv/bin/python score_week6.py
- Downloads fresh nflverse 2026 pbp (play_by_play_2026) and scores every published line in THRESHOLDS.md (rounded, user-facing) against week-6 actuals,
  with the same accuracy definitions/tolerances as LOG.md. Only games marked final (END GAME) are scored; SEA@DEN (TNF) is not in the snapshot.
  Blanked lines are not scored (VP.pkl/US.pkl are frozen alongside for later blank analysis).
- Nothing here feeds back into the model; results go to backtest/WEEK6_SCORE.md. Do not change the model before this has been run."""
import pandas as pd,numpy as np,re,pickle,json,os,io,urllib.request,datetime as dt
B='/workspace/football/backtest';SNAP=os.environ.get('SNAP',f'{B}/week6_published');OUTP=os.environ.get('OUTP',B)
TOL={'pass yds':30,'rush yds':15,'rec yds':15,'pass att':4,'completions':3,'rush att':3,'receptions':1,'team sacks':1,'team total yards':40,'team points':4,'margin':7,'total':7}
TN={'ARI':'Arizona','ATL':'Atlanta','BAL':'Baltimore','BUF':'Buffalo','CAR':'Carolina','CHI':'Chicago','CLE':'Cleveland','DAL':'Dallas','GB':'Green Bay','HOU':'Houston','IND':'Indianapolis','JAX':'Jacksonville','KC':'Kansas City','LV':'Las Vegas','LAC':'LA Chargers','LA':'LA Rams','NE':'New England','NO':'New Orleans','NYG':'NY Giants','NYJ':'NY Jets','PHI':'Philadelphia','PIT':'Pittsburgh','SF':'San Francisco','TB':'Tampa Bay','TEN':'Tennessee','WAS':'Washington','SEA':'Seattle','DEN':'Denver','DET':'Detroit','MIA':'Miami','MIN':'Minnesota','CIN':'Cincinnati'}
N2T={v:k for k,v in TN.items()}
try: FULL2T={e[k]:e[k[0]] for e in json.load(open('/workspace/football/order.json'))['events'] for k in ('away','home')}
except Exception: FULL2T={}
url='https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_2026.csv.gz'
raw=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
P=pd.read_csv(io.BytesIO(raw),compression='gzip',low_memory=False);P=P[(P.season_type=='REG')&(P.week==6)]
PL=pd.read_csv('/workspace/football/players.csv',low_memory=False);n2g={}
for r in PL[['display_name','gsis_id']].dropna().itertuples(): n2g.setdefault(r.display_name,r.gsis_id)
games=P.groupby('game_id').agg(a=('away_team','first'),h=('home_team','first'),asc=('total_away_score','max'),hsc=('total_home_score','max'),done=('desc',lambda d:d.astype(str).str.contains('END GAME').any()))
A={}
pa=P[(P.pass_attempt==1)&(P.sack!=1)]
for (t,q),x in pa.groupby(['posteam','passer_player_id']): A[(t,q,'pass att')]=len(x);A[(t,q,'completions')]=x.complete_pass.sum();A[(t,q,'pass yds')]=x.passing_yards.fillna(0).sum()
for (t,q),x in P[P.rush_attempt==1].groupby(['posteam','rusher_player_id']): A[(t,q,'rush att')]=len(x);A[(t,q,'rush yds')]=x.rushing_yards.fillna(0).sum()
for (t,q),x in P[(P.pass_attempt==1)&P.receiver_player_id.notna()].groupby(['posteam','receiver_player_id']): A[(t,q,'receptions')]=x.complete_pass.sum();A[(t,q,'rec yds')]=x.receiving_yards.fillna(0).sum()
for t,x in P[P.play_type.isin(['pass','run'])].groupby('posteam'): A[(t,'team total yards')]=x.yards_gained.fillna(0).sum()
for t,x in P.groupby('defteam'): A[(t,'team sacks')]=x.sack.fillna(0).sum()
played={(t,g) for c in ('passer_player_id','rusher_player_id','receiver_player_id') for t,g in zip(P.posteam,P[c]) if isinstance(g,str)}
SM={'pass att':'pass att','completions':'completions','pass yds':'pass yds','rush att':'rush att','rush yds':'rush yds','receptions':'receptions','rec yds':'rec yds'}
rows=[];g=None;team=None
for l in open(f'{SNAP}/THRESHOLDS.md'):
    m=re.match(r'## (\w+) @ (\w+)',l) or re.match(r'## .*?\| (.+) at (.+)$',l.rstrip())  # frozen snapshot uses 'AAA @ HHH'; newer files use 'time | Away Full at Home Full'
    if m:
        g=tuple(FULL2T.get(x,x) for x in m.groups());team=None;continue
    m=re.match(r'\*\*(.+)\*\*$',l.strip())
    if m and m.group(1) in N2T: team=N2T[m.group(1)];continue
    if not l.startswith('- ') or not g: continue
    b=l[2:].strip();gr=games[(games.a==g[0])&(games.h==g[1])]
    if not len(gr) or not gr.iloc[0].done: continue
    gr=gr.iloc[0];act={g[0]:gr.asc,g[1]:gr.hsc}
    if team is None:
        m=re.match(r'Winning margin: (.+) by ([\d.]+)',b)
        if m:
            w=N2T[m.group(1)];pm=float(m.group(2))*(1 if w==g[1] else -1);am=act[g[1]]-act[g[0]]
            rows.append(dict(cat='margin',pred=pm,act=am));rows.append(dict(cat='winner',pred=np.sign(pm),act=np.sign(am),hit=float(np.sign(pm)==np.sign(am)) if am else np.nan))
        m=re.match(r'Total points: ([\d.]+)',b)
        if m: rows.append(dict(cat='total',pred=float(m.group(1)),act=act[g[0]]+act[g[1]]))
        continue
    m=re.match(rf"{re.escape(TN[team])} ([\d.]+) team (points|sacks?|total yards)",b)
    if m:
        st={'points':'team points','sacks':'team sacks','sack':'team sacks','total yards':'team total yards'}[m.group(2)]
        a_=act[team] if st=='team points' else A.get((team,st),0);rows.append(dict(cat=st,pred=float(m.group(1)),act=a_,who=team));continue
    m=re.match(r"(.+?) ([\d.]+) (pass att|completions|pass yds|rush att|rush yds|receptions|reception|rec yds)$",b.replace(" 1 reception"," 1 receptions") if b.endswith(" 1 reception") else b)
    if m:
        nm,v,st=m.groups();gid=n2g.get(nm)
        if gid is None or (team,gid) not in played: rows.append(dict(cat='DNP/unmatched',pred=float(v),act=np.nan,who=nm));continue
        rows.append(dict(cat=st,pred=float(v),act=A.get((team,gid,st),0),who=nm))
D=pd.DataFrame(rows,columns=['cat','pred','act','who','hit'])
if not len(D): raise SystemExit(f'No finished Week 6 Sun/Mon games in nflverse pbp yet ({int(games.done.sum())} finished game(s) in week-6 pbp incl. TNF). Re-run after the games (nflverse pbp usually updates overnight).')
D['err']=D.pred-D.act
m=D.cat.isin(TOL)&(D.cat!='winner');D.loc[m,'hit']=(D.loc[m,'err'].abs()<=D.loc[m,'cat'].map(TOL)).astype(float)
S=D[D.cat!='DNP/unmatched'].groupby('cat').agg(n=('err','size'),hit=('hit','mean'),mae=('err',lambda e:e.abs().mean()),bias=('err','mean'))
done=games.done.sum()
L=[f"# Week 6 clean-holdout score (published THRESHOLDS.md snapshot, frozen {open(f'{SNAP}/FROZEN_AT.txt').read().strip()})",f"Scored {dt.datetime.now():%b %d %H:%M} ET; games final in pbp: {done}/{len(games)}. Same tolerances as LOG.md. Lines on players who did not play: {(D.cat=='DNP/unmatched').sum()}.","",S.round(3).to_string()]
open(f'{OUTP}/WEEK6_SCORE.md','w').write('\n'.join(L)+'\n');D.to_csv(f'{OUTP}/week6_scored_lines.csv',index=False)
print('\n'.join(L))
