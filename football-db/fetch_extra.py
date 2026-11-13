#!/usr/bin/env python3
"""ROUND 19 (Nov 13 2026) data-gap fetch step (football metrics only; NO betting/line data).
Usage: /usr/bin/python3 fetch_extra.py [--season 2026] [--dnp-weeks 8,9,10] [--skip-ftn] [--skip-dnp]
  1. FTN charting: nflverse ftn_charting/ftn_charting_<season>.parquet -> /workspace/r11data/ftn_<season>.parquet (the file update.py loads),
     banned (market) columns stripped with no_market_guard.banned(); previous copy kept in raw/backup/. Refused if the new file has fewer rows.
  2. Post-game inactives backfill: for FINAL games of the given weeks, ESPN core game roster entries with didNotPlay=true ->
     /workspace/football/inactives/postgame_dnp.csv (team,name,pos,sources,season,week). These are the game-day inactives plus any healthy
     DNP, recorded AFTER the game; they are data for backtests/grading only and are loaded as inactives.window='postgame_dnp'
     (never used to freeze or to rebuild a past projection).
  3. Availability probe (no download): pbp_participation_<season> (known 404), snap counts / PFR max week in raw/nflverse.
Writes logs/fetch_extra_<stamp>.json with what was fetched and what is still missing. Run before update.py --week N (update.py calls it)."""
import os,sys,json,time,argparse,subprocess,tempfile,shutil,urllib.request,datetime as dt
import duckdb,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
from no_market_guard import banned
B='https://github.com/nflverse/nflverse-data/releases/download/'
R='/workspace/r11data';F='/workspace/football';N=f'{H}/raw/nflverse'
E2N={'LAR':'LA','WSH':'WAS'}
def now(): return dt.datetime.now().strftime('%Y-%m-%d %H:%M')
def jget(u):
    err=None
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))
        except Exception as e: err=e;time.sleep(2)
    raise RuntimeError(f'cannot fetch {u}: {err}')
def ftn(season,rep):
    tmp=tempfile.NamedTemporaryFile(suffix='.parquet',delete=False).name;out=f'{R}/ftn_{season}.parquet'
    r=subprocess.run(['curl','-sSfL','--retry','3','-o',tmp,B+f'ftn_charting/ftn_charting_{season}.parquet'],capture_output=True)
    if r.returncode: rep['ftn']=f'MISSING ({r.stderr.decode()[:80]})';return
    c=duckdb.connect();cols=[x[0] for x in c.execute(f"describe select * from read_parquet('{tmp}')").fetchall()]
    keep=[x for x in cols if not banned(x)];new=c.execute(f"select count(*), max(week) from read_parquet('{tmp}')").fetchone()
    old=c.execute(f"select count(*), max(week) from read_parquet('{out}')").fetchone() if os.path.exists(out) else (0,None)
    if new[0]<old[0]: rep['ftn']=f'REFUSED: new {new[0]} rows < current {old[0]}';os.remove(tmp);return
    os.makedirs(f'{H}/raw/backup',exist_ok=True)
    if os.path.exists(out): shutil.copy2(out,f"{H}/raw/backup/ftn_{season}_{dt.datetime.now():%Y%m%d_%H%M}.parquet")
    c.execute(f"copy (select {','.join(chr(34)+x+chr(34) for x in keep)} from read_parquet('{tmp}')) to '{out}' (format parquet)");os.remove(tmp)
    rep['ftn']=dict(rows_before=old[0],max_week_before=old[1],rows=new[0],max_week=new[1],stripped=[x for x in cols if banned(x)])
def dnp(season,weeks,rep):
    tl=jget('https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams')['sports'][0]['leagues'][0]['teams']
    tid={E2N.get(t['team']['abbreviation'],t['team']['abbreviation']):t['team']['id'] for t in tl};rows=[];per={}
    names={}
    for w in weeks:
        sb=jget(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week={w}&dates={season}')
        for ev in sb.get('events',[]):
            comp=ev['competitions'][0]
            if not comp['status']['type'].get('completed'): continue
            for cp in comp['competitors']:
                t=E2N.get(cp['team']['abbreviation'],cp['team']['abbreviation'])
                r=jget(f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/events/{ev['id']}/competitions/{ev['id']}/competitors/{tid[t]}/roster?limit=200")
                d=[x for x in r.get('entries',[]) if x.get('didNotPlay')]
                if t not in names:
                    ro=jget(f'https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{tid[t]}/roster')
                    names[t]={str(x['id']):(x['fullName'],(x.get('position') or {}).get('abbreviation')) for g in ro['athletes'] for x in g['items']}
                for x in d:
                    nm,pos=names[t].get(str(x['playerId']),(None,None))
                    if nm is None:
                        try: a=jget(x['athlete']['$ref'].replace('http://','https://'));nm=a.get('fullName');pos=(a.get('position') or {}).get('abbreviation')
                        except Exception: nm=x.get('displayName') or f"espn:{x['playerId']}"
                    rows.append(dict(team=t,name=nm,pos=pos,sources=f"ESPN game roster didNotPlay, post-game backfill (event {ev['id']}, espn_id {x['playerId']}, pulled {now()} ET)",season=season,week=w))
                per[f'{w}:{t}']=len(d)
    p=f'{F}/inactives/postgame_dnp.csv';O=pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['team','name','pos','sources','season','week'])
    done={(int(k.split(':')[0]),k.split(':')[1]) for k in per}
    O=O[~O.apply(lambda r:(int(r.week),r.team) in done,axis=1)] if len(O) else O
    N_=pd.concat([O,pd.DataFrame(rows)],ignore_index=True);N_.to_csv(p,index=False)
    rep['postgame_dnp']=dict(file=p,rows_written=len(rows),teams=len(per),by_week={w:sum(v for k,v in per.items() if k.startswith(f'{w}:')) for w in weeks},teams_zero=[k for k,v in per.items() if v==0])
def probe(season,rep):
    r=subprocess.run(['curl','-sSIL','-o','/dev/null','-w','%{http_code}',B+f'pbp_participation/pbp_participation_{season}.parquet'],capture_output=True,text=True)
    rep['participation']=f'HTTP {r.stdout.strip()[-3:]}'+(' (not published by nflverse; known gap)' if r.stdout.strip().endswith('404') else '')
    c=duckdb.connect()
    for k in ['snaps','pfr_pass','pfr_def','injuries','depth_charts','stats_player']:
        f=f'{N}/{k}_{season}.parquet'
        try: rep[f'max_week_{k}']=c.execute(f"select max(week) from read_parquet('{f}')").fetchone()[0]
        except Exception as e: rep[f'max_week_{k}']=f'n/a ({str(e)[:60]})'
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--season',type=int,default=2026);ap.add_argument('--dnp-weeks',default='');ap.add_argument('--skip-ftn',action='store_true');ap.add_argument('--skip-dnp',action='store_true')
    a=ap.parse_args();rep={'run_et':now()}
    for nm,fn in [('ftn',None if a.skip_ftn else lambda:ftn(a.season,rep)),('dnp',None if (a.skip_dnp or not a.dnp_weeks) else lambda:dnp(a.season,[int(x) for x in a.dnp_weeks.split(',')],rep)),('probe',lambda:probe(a.season,rep))]:
        if fn is None: continue
        try: fn()
        except Exception as e: rep[nm+'_error']=str(e)[:200]
    os.makedirs(f'{H}/logs',exist_ok=True);p=f"{H}/logs/fetch_extra_{dt.datetime.now():%Y%m%d_%H%M}.json";json.dump(rep,open(p,'w'),indent=1,default=str)
    print(json.dumps(rep,indent=1,default=str));print('FETCH_EXTRA DONE',p)
