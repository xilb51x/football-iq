"""Refresh all gate inputs live (run first by run.sh). Fails loudly on any fetch failure."""
import json,re,urllib.request,datetime as dt,os,shutil,html as H,pandas as pd
UA={'User-Agent':'Mozilla/5.0'}
def raw(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
stamp=dt.datetime.now().strftime('%Y%m%d_%H%M')
for f in ['nfl_inj.csv','espn_inj_all.csv','gate_src/rw.csv','gate_src/sleeper.json']:
    if os.path.exists(f): shutil.copy(f,f'src_hist/{os.path.basename(f)}.{stamp}')
E2N={'LAR':'LA','WSH':'WAS'}
tl=json.loads(raw('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams'))['sports'][0]['leagues'][0]['teams']
nick={t['team']['name']:E2N.get(t['team']['abbreviation'],t['team']['abbreviation']) for t in tl}
full={t['team']['displayName']:E2N.get(t['team']['abbreviation'],t['team']['abbreviation']) for t in tl}
# NFL.com official injury report
WK=json.load(open('week.json'))
h=raw(f"https://www.nfl.com/injuries/league/{WK['season']}/reg{WK['week']}").decode();open('nflinj.html','w').write(h)
_tw=re.search(r'<title>[^<]*Week (\d+)',h);NFL_STALE=bool(_tw) and int(_tw.group(1))!=WK['week']  # WEEK SETUP Oct 20: NFL.com serves last week's page until the new report posts
# INJURY-FIRST Oct 22: the title alone is not trusted (the reg<N> URL served stale content before). Every matchup strip on the page must be a game
# of THIS week in the nflverse schedule, otherwise the page is treated as stale.
_S=pd.read_csv('sched.csv');_S=_S[(_S.season==WK['season'])&(_S.week==WK['week'])];_PAIRS={(r.away_team,r.home_team) for r in _S.itertuples()}
_ab=[a.strip() for a in re.findall(r'nfl-c-matchup-strip__team-abbreviation">\s*([A-Z]{2,3})\s*<',h)];_ab=[{'LAR':'LA','WSH':'WAS','JAC':'JAX','AZ':'ARI'}.get(a,a) for a in _ab]
NFL_PAIRS=[(_ab[i],_ab[i+1]) for i in range(0,len(_ab)-1,2)]
_bad=[p for p in NFL_PAIRS if p not in _PAIRS]
if _bad or not NFL_PAIRS: print(f"NFL.com page week check FAILED: matchups {_bad or 'none found'} are not week {WK['week']} games -> treated as stale");NFL_STALE=True
rows=[]
for m in re.finditer(r'd3-o-section-sub-title"><span>([^<]+)</span>(?:(?!d3-o-section-sub-title).)*?<tbody>(.*?)</tbody>',h,re.S):  # FIX Oct 29: a 'No Injuries Reported' team no longer takes the next team's table
    t=nick.get(m.group(1).strip())
    if not t: raise SystemExit(f'REFRESH FAIL: unknown NFL.com team {m.group(1)}')
    for tr in re.findall(r'<tr>(.*?)</tr>',m.group(2),re.S):
        td=[H.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',tr,re.S)]
        if len(td)>=5: rows.append(dict(team=t,name=td[0],pos=td[1],inj=td[2],practice=td[3],game_status=td[4]))
n=pd.DataFrame(rows)
NOINJ={nick.get(t.strip()) for t in re.findall(r'd3-o-section-sub-title"><span>([^<]+)</span>(?:(?!d3-o-section-sub-title).)*?No Injuries Reported',h,re.S)}-{None}  # FIX Oct 29: teams that posted 'No Injuries Reported' count as reported
if NFL_STALE:
    print(f"NFL.com WEEK {WK['week']} INJURY REPORT NOT POSTED YET (page shows Week {_tw.group(1)}): nfl_inj.csv written EMPTY, practice log skipped");n=pd.DataFrame(columns=['team','name','pos','inj','practice','game_status'])
elif len(n)<5*n.team.nunique() or len(set(n.team)|NOINJ)<2*len(NFL_PAIRS)-2: raise SystemExit(f'REFRESH FAIL: NFL.com injury rows {len(n)} for {n.team.nunique()} teams / {len(NFL_PAIRS)} matchups (parse problem?)')  # INJURY-FIRST Oct 22: was a flat 300 (fails early in the week when MNF teams have not reported yet)
n.to_csv('nfl_inj.csv',index=False)
# ESPN league injuries
j=json.loads(raw('https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries'));json.dump(j,open('espn_allinj2.json','w'))
er=[]
for tm in j['injuries']:
    t=full.get(tm['displayName'])
    for i in tm['injuries']:
        er.append(dict(team=t,name=i['athlete']['displayName'],pos=i['athlete'].get('position',{}).get('abbreviation'),status=i.get('status'),inj=(i.get('details') or {}).get('type'),ret=(i.get('details') or {}).get('returnDate'),date=i.get('date','')[:16],comment=i.get('shortComment','')))
pd.DataFrame(er).to_csv('espn_inj_all.csv',index=False)
# nflverse weekly rosters + Sleeper
open('gate_src/rw.csv','wb').write(raw('https://github.com/nflverse/nflverse-data/releases/download/weekly_rosters/roster_weekly_2026.csv'))
open('gate_src/sleeper.json','wb').write(raw('https://api.sleeper.app/v1/players/nfl'))
from zoneinfo import ZoneInfo
_now=dt.datetime.now(ZoneInfo('America/New_York'));now=_now.strftime('%b %d %H:%M ET')
_rd=lambda t:((t-dt.timedelta(days=1)) if t.hour<15 else t).date().isoformat()  # same rule as practice_log.report_day (NFL.com posts mid/late afternoon ET)
# INJURY-FIRST Oct 22: machine-readable freshness fields (checked by injury_fresh.py before any projection)
json.dump(dict(pulled=now,pulled_iso=_now.isoformat(),nfl_rows=len(n),espn_rows=len(er),nfl_week=WK['week'],nfl_week_verified=not NFL_STALE,
               nfl_matchups=[f'{a}@{b}' for a,b in NFL_PAIRS],nfl_teams=sorted(n.team.unique().tolist()) if len(n) else [],
               nfl_report_day=_rd(_now.replace(tzinfo=None)) if not NFL_STALE else None),open('gate_src/refresh.json','w'),indent=1)
import subprocess,sys
if not NFL_STALE: subprocess.run([sys.executable,'practice_log.py'],check=True)  # PROCESS Oct 20: log every NFL.com pull for the DNP-all-week rule
print('REFRESH OK',now,len(n),len(er))
