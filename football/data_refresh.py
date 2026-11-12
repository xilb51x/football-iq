"""WEEK SETUP (Oct 20 2026): pull the weekly nflverse data the generators read, then rebuild the stats pickles (stats.py).
Files: pbp.csv.gz, snaps.csv, depth.csv.gz, sched.csv, players.csv. Old copies go to audit_bak/data_<stamp>/. Usage: python data_refresh.py"""
import urllib.request,os,shutil,datetime as dt,subprocess,sys,gzip
from zoneinfo import ZoneInfo
B='https://github.com/nflverse/nflverse-data/releases/download/'
SRC={'pbp.csv.gz':B+'pbp/play_by_play_2026.csv.gz','snaps.csv':B+'snap_counts/snap_counts_2026.csv','depth.csv.gz':B+'depth_charts/depth_charts_2026.csv',
     'sched.csv':'https://github.com/nflverse/nfldata/raw/master/data/games.csv','players.csv':B+'players/players.csv'}
st=dt.datetime.now(ZoneInfo('America/New_York')).strftime('%Y%m%d_%H%M');bk=f'audit_bak/data_{st}';os.makedirs(bk,exist_ok=True)
def _strip(raw,f):
    import pandas as pd,io,market_guard as MG
    gz=f.endswith('.gz');df=pd.read_csv(io.BytesIO(raw),compression='gzip' if gz else None,low_memory=False);df=MG.strip_df(df)
    b=df.to_csv(index=False).encode();return gzip.compress(b) if gz else b
for f,u in SRC.items():
    raw=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'agentj-football'}),timeout=120).read()
    if f=='depth.csv.gz' and not u.endswith('.gz'): raw=gzip.compress(raw)
    if os.path.exists(f): shutil.copy2(f,bk)
    if f in ('sched.csv','pbp.csv.gz'): raw=_strip(raw,f)  # NO BETTING DATA (James, Oct 27 2026): drop moneyline/spread/total/odds/vegas columns before saving
    open(f,'wb').write(raw);print(f'{f}: {len(raw)/1e6:.1f} MB from {u}')
r=subprocess.run([sys.executable,'stats.py'],capture_output=True,text=True);print(r.stdout[-400:],r.stderr[-400:]);import market_guard as _MG;_MG.check(espn_dir=None);print('DATA REFRESH OK' if r.returncode==0 else 'STATS FAIL')
