"""NO BETTING DATA (James's hard rule, Oct 27 2026 5:41 AM ET): predictions come only from football metrics.
Never look at or use betting/line data (spreads, totals, odds, moneylines, DraftKings, market lines, implied totals) anywhere:
models, backtests, survivor picks, comparisons or messages. This module strips those fields from every data source on load/download
and check() fails the build if any slip back in."""
import os,json,gzip
MARKET_COLS=['away_moneyline','home_moneyline','spread_line','away_spread_odds','home_spread_odds','total_line','under_odds','over_odds',
             'vegas_wp','vegas_home_wp','vegas_wpa','vegas_home_wpa']
ESPN_KEYS=['pickcenter','odds','againstTheSpread']
def strip_df(df):
    return df.drop(columns=[c for c in MARKET_COLS if c in df.columns])
def strip_json(o):
    if isinstance(o,dict): return {k:strip_json(v) for k,v in o.items() if k not in ESPN_KEYS}
    if isinstance(o,list): return [strip_json(v) for v in o]
    return o
def strip_espn_bytes(raw):
    return json.dumps(strip_json(json.loads(raw))).encode()
def _csv_cols(p):
    with (gzip.open(p,'rt') if p.endswith('.gz') else open(p,errors='ignore')) as h: return [c.strip('"') for c in h.readline().strip().split(',')]
def check(files=('sched.csv','pbp.csv.gz'),pkls=('all.pkl','clean.pkl'),espn_dir='espn'):
    bad=[]
    for f in files:
        if os.path.exists(f): bad+=[f'{f}:{c}' for c in _csv_cols(f) if c in MARKET_COLS]
    if pkls:
        import pandas as pd
        for f in pkls:
            if os.path.exists(f): bad+=[f'{f}:{c}' for c in pd.read_pickle(f).columns if c in MARKET_COLS]
    if espn_dir and os.path.isdir(espn_dir):
        for f in os.listdir(espn_dir):
            if f.endswith('.json'):
                try: j=json.load(open(os.path.join(espn_dir,f)))
                except Exception: continue
                if strip_json(j)!=j: bad.append(f'{espn_dir}/{f}:odds/pickcenter')
    if bad: raise SystemExit('NO-MARKET CHECK FAIL (betting data barred by James): '+', '.join(bad[:10]))
    print('NO-MARKET CHECK OK (no betting/line fields in sched, pbp, pickles, ESPN summaries)')
