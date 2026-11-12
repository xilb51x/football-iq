#!/usr/bin/env python3
"""Inventory of every source the football DB loads: path, rows, columns, seasons, mtime (ET), and banned (market) columns found.
Usage: /usr/bin/python3 inventory.py  -> writes INVENTORY.md (read-only on sources; never opens quarantine/betting folders)."""
import os,glob,json,datetime,duckdb,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from no_market_guard import banned
H=os.path.dirname(os.path.abspath(__file__));F='/workspace/football';R='/workspace/r11data'
NEVER=('QUARANTINE','Sports-Betting','/workspace/betting','grading_bak_market','betting-db')
SRC=[('pbp 2005-2020',f'{R}/pbp_20[0-2][0-9].parquet'),('pbp 2021-2025',f'{F}/pbp_202[1-5].parquet'),('pbp 2026 (data_refresh)',f'{F}/pbp.csv.gz'),
 ('ftn charting',f'{R}/ftn_*.parquet'),('participation/pressure',f'{R}/part_*.parquet'),('injuries nflverse (r11data)',f'{R}/inj_*.parquet'),
 ('nflverse downloads',f'{H}/raw/nflverse/*.parquet'),('schedule (stripped)',f'{F}/sched.csv'),('players',f'{F}/players.csv'),
 ('snaps 2026',f'{F}/snaps.csv'),('depth ESPN',f'{F}/depth.csv.gz'),('ESPN injuries',f'{F}/espn_inj_all.csv'),('NFL.com injuries',f'{F}/nfl_inj.csv'),
 ('practice log',f'{F}/inactives/practice_log.csv'),('official inactives',f'{F}/inactives/official_inactives.csv'),('manual inactives',f'{F}/inactives/manual_*.csv'),
 ('weather',f'{F}/wx.json'),('weather kick',f'{F}/wx_kick.json'),('kick wind',f'{F}/kick_wind.csv'),('qb wind',f'{F}/qb_wind.csv'),('venue overrides',f'{F}/venue_overrides.json'),
 ('NGS passing',f'{F}/ngs_pass.csv.gz'),('ESPN game summaries',f'{F}/espn/*.json'),
 ('backtest lines (triplet)',f'{F}/backtest/triplet_backtest_lines_20261026.csv'),('backtest lines (W7 MNF)',f'{F}/backtest/w7_mnf/lines.csv')]
def et(p): return datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%b %d %H:%M ET')
def main():
    con=duckdb.connect();out=['# Football DB source inventory',f'Generated {datetime.datetime.now():%b %d %Y %H:%M} ET by inventory.py. Banned = columns the no-market guard strips at ingest (never loaded).','',
        '| Source | Files | Rows | Cols | Seasons | Newest file (ET) | Banned cols stripped |','|---|---|---|---|---|---|---|']
    for name,pat in SRC:
        fs=sorted(f for f in glob.glob(pat) if not any(n in f for n in NEVER))
        if not fs: out.append(f'| {name} | 0 (NOT FOUND: {pat}) | | | | | |');continue
        rows=cols='';seas='';bad=set()
        try:
            if fs[0].endswith('.parquet'):
                rel=f"read_parquet({fs!r},union_by_name=true)"
            elif fs[0].endswith('.json'):
                rows=len(fs);cols='json';rel=None
                if len(fs)==1:
                    o=json.load(open(fs[0]));rows=len(o)
            else: rel=f"read_csv({fs!r},union_by_name=true,sample_size=-1,ignore_errors=true)"
            if rel:
                desc=con.execute(f"describe select * from {rel}").fetchall();cn=[d[0] for d in desc];cols=len(cn);bad={c for c in cn if banned(c)}
                rows=con.execute(f"select count(*) from {rel}").fetchone()[0]
                if 'season' in cn: seas='%s-%s'%con.execute(f"select min(season),max(season) from {rel}").fetchone()
        except Exception as e: rows=f'ERR {str(e)[:60]}'
        out.append(f'| {name} | {len(fs)} | {rows} | {cols} | {seas} | {max(et(f) for f in fs)} | {", ".join(sorted(bad)) or "none"} |')
    open(f'{H}/INVENTORY.md','w').write('\n'.join(out)+'\n');print('\n'.join(out))
if __name__=='__main__': main()
