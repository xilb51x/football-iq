"""PROCESS Oct 20: per-window official 90-minute inactives refresh.
python inactives_fetch.py --window early|1pm|late|snf|mnf|tnf|thu_early|thu_late|fri|fri_early|fri_late|sat|sat_early|sat_late|wed [--file inactives/manual_<window>.csv] [--min 3] [--include-final]
- Selects the not-yet-final games of that kickoff window from order.json (ET): tnf = Thu 7 PM+ (thu_early < 4 PM, thu_late 4-6:59 PM), Fri/Sat split the same way (fri_early < 4 PM, fri_late 4-6:59 PM, fri 7 PM+; sat_early/sat_late/sat), wed = Wed, early = Sun before noon (London/intl),
  1pm = Sun 12:00-3:59 PM, late = Sun 4:00-6:59 PM, snf = Sun 7 PM+, mnf = Mon.
- Source 1 (automatic): ESPN game roster (sports.core.api.espn.com .../events/{eid}/competitions/{eid}/competitors/{team}/roster): players with
  didNotPlay=true are the inactives. Names from the ESPN team roster API. A team's list counts as RELEASED only with >= --min (default 3) names.
- Source 2 (optional): --file CSV (team,name,pos,sources) compiled from team/beat-writer posts; teams in it count as released; union with ESPN.
- Fails (exit 1, nothing written) if any window team has no released list. Writes inactives/official_inactives.csv (rows for these teams/week replaced
  by the union), inactives/released.json, inactives/espn_window_<window>_<stamp>.json (raw) and inactives/last_window.json (games, teams, sources)."""
from zoneinfo import ZoneInfo
import json,sys,time,argparse,urllib.request,datetime as dt,pandas as pd,os
ap=argparse.ArgumentParser();ap.add_argument('--window',required=True,choices=['early','1pm','late','snf','mnf','tnf','thu_early','thu_late','fri','fri_early','fri_late','sat','sat_early','sat_late','wed']);ap.add_argument('--file');ap.add_argument('--min',type=int,default=3)
ap.add_argument('--include-final',action='store_true',help='test only: also select games already Final');A=ap.parse_args()
E2N={'LAR':'LA','WSH':'WAS'};N2E={v:k for k,v in E2N.items()}
WK=json.load(open('week.json'));now=dt.datetime.now(ZoneInfo('America/New_York')).replace(tzinfo=None)
def get(u):
    err=None
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except Exception as e: err=e;time.sleep(2)
    raise SystemExit(f'INACTIVES FAIL: cannot fetch {u}: {err}')
def ko(e): return dt.datetime.fromisoformat(e['date'].replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)  # ET, DST-aware (EDT until Nov 1, EST after)
def win(k):
    d=k.strftime('%a');h=k.hour
    if d=='Thu': return 'thu_early' if h<16 else 'thu_late' if h<19 else 'tnf'  # R19 review: Thanksgiving triple-header split by kickoff
    if d=='Fri': return 'fri_early' if h<16 else 'fri_late' if h<19 else 'fri'  # Black Friday 3:00 / Christmas 1:00, 4:30, 8:15 split by kickoff
    if d=='Sat': return 'sat_early' if h<16 else 'sat_late' if h<19 else 'sat'  # Dec 19 5:00 / 8:20 split by kickoff
    if d=='Wed': return 'wed'  # W12 Wed Nov 25 GB@LA 8:00 PM
    if d=='Mon': return 'mnf'
    if d=='Sun': return 'early' if h<12 else '1pm' if h<16 else 'late' if h<19 else 'snf'
    return d.lower()
ev=json.load(open('order.json'))['events']
G=[e for e in ev if win(ko(e))==A.window and (A.include_final or not e['final'])]
if not G: raise SystemExit(f'INACTIVES FAIL: no {"" if A.include_final else "not-final "}games in window {A.window} (order.json pulled {json.load(open("order.json")).get("pulled")})')
for e in G:
    m=(ko(e)-now).total_seconds()/60
    print(f"  {e['a']}@{e['h']} kickoff {ko(e):%a %I:%M %p} ET ({m:+.0f} min){'  WARNING: more than 100 min before kickoff, lists are normally out ~90 min before' if m>100 else ''}{'  NOTE: game already started/final' if m<0 else ''}")
tl=get('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']
tid={E2N.get(t['team']['abbreviation'],t['team']['abbreviation']):t['team']['id'] for t in tl}
man=pd.read_csv(A.file) if A.file else pd.DataFrame(columns=['team','name','pos','sources'])
raw={};rows=[];rel={};miss=[]
stamp=now.strftime('%Y%m%d_%H%M');pulled=now.strftime('%Y-%m-%d %H:%M')
for e in G:
    for t in (e['a'],e['h']):
        r=get(f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{e['eid']}/competitions/{e['eid']}/competitors/{tid[t]}/roster?limit=200")
        ent=r.get('entries',[]);dnp=[x for x in ent if x.get('didNotPlay')]
        if os.environ.get('INACT_NO_ESPN')=='1': dnp=[]  # Oct 22 TNF: ESPN didNotPlay carried stale wk6 names (Stevenson, Elliott, Crownover, Arkin); use beat-writer/team file only
        names={}
        if dnp:
            ro=get(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{tid[t]}/roster')
            names={str(x['id']):(x['fullName'],x.get('position',{}).get('abbreviation')) for g in ro['athletes'] for x in g['items']}
        auto=[]
        for x in dnp:
            nm,pos=names.get(str(x['playerId']),(None,None))
            if nm is None:
                a=get(x['athlete']['$ref'].replace('http://','https://'));nm=a.get('fullName') or x.get('displayName');pos=(a.get('position') or {}).get('abbreviation')
            auto.append((nm,pos))
        raw[t]=dict(event=e['eid'],entries=len(ent),inactive=[n for n,_ in auto])
        mt=man[man.team==t]
        ok_auto=len(auto)>=A.min;ok_man=len(mt)>0
        if not (ok_auto or ok_man): miss.append(f"{t} (ESPN game roster: {len(auto)} inactive of {len(ent)} entries)");continue
        src=[]
        for nm,pos in auto: rows.append(dict(team=t,name=nm,pos=pos,sources=f'ESPN game roster didNotPlay (core API, pulled {pulled} ET)',season=WK['season'],week=WK['week']))
        for x in mt.itertuples(): rows.append(dict(team=t,name=x.name,pos=x.pos,sources=str(x.sources),season=WK['season'],week=WK['week']))
        if ok_auto: src.append(f'ESPN game roster ({len(auto)})')
        if ok_man: src.append(f'manual file {os.path.basename(A.file)} ({len(mt)})')
        an={n for n,_ in auto};mn=set(mt.name)
        if ok_auto and ok_man and an!=mn: print(f"  {t} source disagreement (union applied): ESPN only {sorted(an-mn)}; file only {sorted(mn-an)}")
        rel[t]=dict(season=WK['season'],week=WK['week'],released_at=pulled,source=' + '.join(src),n=len(an|mn),window=A.window)
json.dump(raw,open(f'inactives/espn_window_{A.window}_{stamp}.json','w'),indent=1)
if miss: raise SystemExit('INACTIVES FAIL: official inactives not released yet for '+'; '.join(miss)+' -> nothing written; rerun closer to kickoff (about 90 min before) or pass --file with a compiled list')
O=pd.read_csv('inactives/official_inactives.csv') if os.path.exists('inactives/official_inactives.csv') else pd.DataFrame(columns=['team','name','pos','sources','season','week'])
cur=(O.season==WK['season'])&(O.week==WK['week'])&O.team.isin(rel.keys())
prev_manual=O[cur&~O.sources.astype(str).str.startswith('ESPN game roster')]  # earlier hand-compiled rows for these teams are kept (union); earlier auto rows are replaced
keep=O[~cur];rows+=prev_manual.to_dict('records')
N=pd.DataFrame(rows).groupby(['team','name','season','week'],as_index=False).agg(pos=('pos','first'),sources=('sources','; '.join))
pd.concat([keep,N[['team','name','pos','sources','season','week']]],ignore_index=True).to_csv('inactives/official_inactives.csv',index=False)
R=json.load(open('inactives/released.json')) if os.path.exists('inactives/released.json') else {'teams':{}}
R['teams'].update(rel);json.dump(R,open('inactives/released.json','w'),indent=1)
json.dump(dict(window=A.window,pulled=pulled,games=[[e['a'],e['h']] for e in G],teams=sorted(rel),sources={t:v['source'] for t,v in rel.items()}),open('inactives/last_window.json','w'),indent=1)
print(f"INACTIVES OK window {A.window}: "+', '.join(f"{t} {rel[t]['n']} ({rel[t]['source']})" for t in sorted(rel)))
