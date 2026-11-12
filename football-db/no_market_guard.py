#!/usr/bin/env python3
"""NO-MARKET GUARD for football DuckDB stores.
James's hard rule (Oct 27 2026): no betting/line data (spreads, totals lines, odds, moneylines, implied totals,
Linemate money flow) in football projections or football tables. This script exits 1 if any banned column
(or a betting-looking table name) exists in the given DuckDB file. Read-only: opens the DB with read_only=True.

Usage:  python3 no_market_guard.py /workspace/football/db/football.duckdb [--schema main] [--quiet]
        python3 no_market_guard.py --self-test
Exit:   0 = clean, 1 = banned column/table found, 2 = DB missing/unreadable.
Note: nflverse schedule columns `total` (actual combined points) and `result` (actual margin) are game RESULTS,
not market lines, so they are allowed. `wp`/`home_wp` (nflfastR model win prob) are allowed; `vegas_*` are not."""
import re,sys,os,argparse
# exact names (nflverse schedules/pbp, ESPN, nfldata games.csv, market_guard.py MARKET_COLS)
DROP_EXACT={'away_moneyline','home_moneyline','spread_line','away_spread_odds','home_spread_odds','total_line',
 'under_odds','over_odds','vegas_wp','vegas_home_wp','vegas_wpa','vegas_home_wpa','overunder','over_under',
 'spread','moneyline','odds','pickcenter','againstthespread','implied_total','implied_points','home_implied',
 'away_implied','money_pct','bets_pct','handle_pct','opening_line','closing_line','line_open','line_close'}
# patterns: catch renamed variants (e.g. home_spread, team_implied_total, dk_odds, linemate_*)
DROP_RE=re.compile(r'(spread|moneyline|money_line|odds|vegas|implied|total_line|over_?under|pickcenter|'
                   r'against_?the_?spread|\bats_|money_pct|bets?_pct|handle|sportsbook|draftkings|fanduel|'
                   r'linemate|opening_line|closing_line|line_move|^line_(open|close))',re.I)
TABLE_RE=re.compile(r'(odds|linemate|betting|sportsbook|market_lines|money_flow|props?_lines)',re.I)
def banned(col): c=col.lower(); return c in DROP_EXACT or bool(DROP_RE.search(c))
def scan(con,schema=None):
    q="select table_schema,table_name,column_name from information_schema.columns"
    rows=con.execute(q+(" where table_schema=?" if schema else ""),[schema] if schema else []).fetchall()
    bad=[f'{s}.{t}.{c}' for s,t,c in rows if banned(c)]
    tabs={(s,t) for s,t,_ in rows}
    bad+=[f'{s}.{t} (table name)' for s,t in sorted(tabs) if TABLE_RE.search(t)]
    return bad,len(tabs),len(rows)
def self_test():
    import duckdb
    con=duckdb.connect(':memory:')
    con.execute("create table sched(game_id varchar,total int,result int,referee varchar,spread_line double)")
    con.execute("create table ok(game_id varchar,yardline_100 int,wp double,offense_snaps int)")
    con.execute("create view v as select game_id, 1 as team_implied_total from ok")
    bad,_,_=scan(con)
    assert bad==['main.sched.spread_line','main.v.team_implied_total'],bad
    for c in ['total','result','yardline_100','wp','home_wp','offense_line','line_of_scrimmage','pressure_rate','air_yards']:
        assert not banned(c),c
    print('SELF-TEST OK (flags spread_line, team_implied_total; allows total/result/wp/yardline_100)');return 0
def main():
    ap=argparse.ArgumentParser();ap.add_argument('db',nargs='?');ap.add_argument('--schema');ap.add_argument('--quiet',action='store_true')
    ap.add_argument('--self-test',action='store_true');a=ap.parse_args()
    if a.self_test: return self_test()
    if not a.db or not os.path.exists(a.db): print(f'NO-MARKET GUARD ERROR: DB not found: {a.db}');return 2
    import duckdb
    try: con=duckdb.connect(a.db,read_only=True)
    except Exception as e: print('NO-MARKET GUARD ERROR:',e);return 2
    bad,nt,nc=scan(con,a.schema)
    if bad:
        print(f'NO-MARKET GUARD FAIL ({len(bad)} banned; betting data barred by James Oct 27): '+', '.join(bad[:50]));return 1
    if not a.quiet: print(f'NO-MARKET GUARD OK: {nt} tables/views, {nc} columns, 0 betting/line fields ({a.db})')
    return 0
if __name__=='__main__': sys.exit(main())
