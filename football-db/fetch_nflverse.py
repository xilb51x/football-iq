#!/usr/bin/env python3
"""Download nflverse release files for the football DB, STRIPPING betting/line columns before anything is kept on disk.
Usage: /usr/bin/python3 fetch_nflverse.py [--seasons 2005-2026] [--only stats_player,rosters,...] [--current]   (--current = 2026 + season-independent files only)
Writes raw/nflverse/<kind>_<yr>.parquet (stripped). Temp downloads are deleted. Column filter = no_market_guard.banned()."""
import os,sys,argparse,subprocess,tempfile,duckdb
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from no_market_guard import banned
B='https://github.com/nflverse/nflverse-data/releases/download/'
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'raw','nflverse')
PER={'stats_player':('stats_player/stats_player_week_{y}.parquet',1999),
     'rosters':('weekly_rosters/roster_weekly_{y}.parquet',2002),
     'snaps':('snap_counts/snap_counts_{y}.parquet',2012),
     'injuries':('injuries/injuries_{y}.parquet',2009),
     'depth_charts':('depth_charts/depth_charts_{y}.parquet',2001),
     'pfr_pass':('pfr_advstats/advstats_week_pass_{y}.parquet',2018),
     'pfr_def':('pfr_advstats/advstats_week_def_{y}.parquet',2018),
     'participation':('pbp_participation/pbp_participation_{y}.parquet',2026)}   # 2018-2025 are local in /workspace/r11data
ONE={'schedules':'schedules/games.parquet','officials':'officials/officials.parquet','teams':'teams/teams_colors_logos.parquet',
     'ngs_passing':'nextgen_stats/ngs_passing.parquet','ngs_rushing':'nextgen_stats/ngs_rushing.parquet','ngs_receiving':'nextgen_stats/ngs_receiving.parquet'}
def get(url,out):
    tmp=tempfile.NamedTemporaryFile(suffix='.parquet',delete=False).name
    r=subprocess.run(['curl','-sSfL','--retry','3','-o',tmp,url],capture_output=True)
    if r.returncode: os.remove(tmp); return f'MISSING {url} ({r.stderr.decode().strip()[:80]})'
    con=duckdb.connect()
    cols=[c[0] for c in con.execute(f"describe select * from read_parquet('{tmp}')").fetchall()]
    keep=[c for c in cols if not banned(c)];drop=[c for c in cols if banned(c)]
    n=con.execute(f"copy (select {','.join(chr(34)+c+chr(34) for c in keep)} from read_parquet('{tmp}')) to '{out}' (format parquet)").fetchone()
    os.remove(tmp)
    return f'OK {os.path.basename(out)} cols={len(keep)} stripped={len(drop)}'
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--seasons',default='2005-2026');ap.add_argument('--only');ap.add_argument('--current',action='store_true')
    a=ap.parse_args();os.makedirs(D,exist_ok=True)
    lo,hi=map(int,a.seasons.split('-'));kinds=a.only.split(',') if a.only else list(PER)+list(ONE)
    if a.current: lo=hi
    for k in kinds:
        if k in ONE: print(get(B+ONE[k],f'{D}/{k}.parquet'),flush=True);continue
        pat,first=PER[k]
        for y in range(max(lo,first),hi+1):
            out=f'{D}/{k}_{y}.parquet'
            if os.path.exists(out) and y<hi and not a.current: continue   # past seasons are cached
            print(get(B+pat.format(y=y),out),flush=True)
