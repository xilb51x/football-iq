"""WEEK SETUP (Oct 20 2026): pull the weekly nflverse data the generators read, then rebuild the stats pickles (stats.py).
Files: pbp.csv.gz, snaps.csv, depth.csv.gz, sched.csv, players.csv. Old copies go to audit_bak/data_<stamp>/. Usage: python data_refresh.py"""
import urllib.request,os,shutil,datetime as dt,subprocess,sys,gzip,time
from zoneinfo import ZoneInfo
B='https://github.com/nflverse/nflverse-data/releases/download/'
SRC={'pbp.csv.gz':B+'pbp/play_by_play_2026.csv.gz','snaps.csv':B+'snap_counts/snap_counts_2026.csv','depth.csv.gz':B+'depth_charts/depth_charts_2026.csv',
     'sched.csv':'https://github.com/nflverse/nfldata/raw/master/data/games.csv','players.csv':B+'players/players.csv'}
import argparse
_ap=argparse.ArgumentParser(description=__doc__);_ap.add_argument('--files',help='comma-separated subset of SRC keys (e.g. depth.csv.gz,snaps.csv); skips the stats rebuild unless pbp.csv.gz is included')
_A=_ap.parse_args();_FILES=None
if _A.files:
    _FILES=[x.strip() for x in _A.files.split(',') if x.strip()]
    miss=[x for x in _FILES if x not in SRC]
    if miss: raise SystemExit(f'data_refresh.py: unknown file(s) {miss}; known: {sorted(SRC)}')
st=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y%m%d_%H%M');bk=f'audit_bak/data_{st}';os.makedirs(bk,exist_ok=True)
def _strip(raw,f):
    import pandas as pd,io,market_guard as MG
    gz=f.endswith('.gz');df=pd.read_csv(io.BytesIO(raw),compression='gzip' if gz else None,low_memory=False);df=MG.strip_df(df)
    b=df.to_csv(index=False).encode();return gzip.compress(b) if gz else b
def _fetch(url, attempts=3, timeout=120):
    """GET bytes with 2-3 retries and linear backoff (2s, 4s)."""
    err=None
    for i in range(attempts):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'agentj-football'}),timeout=timeout).read()
        except Exception as e:
            err=e
            if i+1<attempts: time.sleep(2*(i+1))
    raise err
for f,u in (SRC.items() if not _FILES else ((k,SRC[k]) for k in _FILES)):
    raw=_fetch(u)
    if f=='depth.csv.gz' and not u.endswith('.gz'): raw=gzip.compress(raw)
    if os.path.exists(f): shutil.copy2(f,bk)
    if f in ('sched.csv','pbp.csv.gz'): raw=_strip(raw,f)  # NO BETTING DATA (James, Oct 27 2026): drop moneyline/spread/total/odds/vegas columns before saving
    open(f,'wb').write(raw);print(f'{f}: {len(raw)/1e6:.1f} MB from {u}')
if _FILES and 'pbp.csv.gz' not in _FILES:
    import market_guard as _MG;_MG.check(espn_dir=None);print('DATA REFRESH OK (files only, stats unchanged:', ','.join(_FILES)+')')
else:
    r=subprocess.run([sys.executable,'stats.py'],capture_output=True,text=True);print(r.stdout[-400:],r.stderr[-400:]);import market_guard as _MG;_MG.check(espn_dir=None);print('DATA REFRESH OK' if r.returncode==0 else 'STATS FAIL')
