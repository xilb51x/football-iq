"""Chance v2.2 test (v1.0, Dec 22 2026): spread table from our graded published lines (2.1, live) vs from R23 walk-forward
predictions on every week 2022-2026 (2.2). Walk-forward: each test week uses only rows before it. Brier over a strike grid.
Run: python backtest/chance_v22_every_week.py GRADES.json.gz WEEK15.csv FROZEN.json.gz REBUILD.pkl STATS_DIR
(REBUILD.pkl = rows [season, week, game_id, team, gsis, name, stat, prediction, actual] from football/r23_model.history())"""
import sys, math, pickle, collections
HERE = __import__('os').path.dirname(__import__('os').path.abspath(__file__)); sys.path.insert(0, HERE + '/../dashboard'); sys.path.insert(0, HERE)
import chance_v2 as C, chance_v2_walkforward as W
hist = C.load_history([open(f'{sys.argv[5]}/stats_player_week_{y}.csv').read() for y in range(2021, 2027)])
pub = W.load(sys.argv[1], sys.argv[2])
pub = [r for r in pub if r['week'] not in (10,11)] + W.frozen_rows(sys.argv[3], hist)
R = pickle.load(open(sys.argv[4],'rb'))
reb = [dict(season=s, week=w, player=n, stat=st, prediction=p, actual=a) for s,w,g,t,gs,n,st,p,a in R if st in C.STATS]
STEP = {"pass yds": 25, "rush yds": 10, "rec yds": 10, "rush+rec yds": 10}
def grid(c, st):
    s = STEP.get(st, 1); lo = max(s, math.floor(0.3*c/s)*s); hi = 2*c + s
    return list(range(int(lo), int(hi)+1, s)) or [max(1, round(c))]
def score(test, table_for, label, use_center=True):
    b = n = 0.0; per = collections.defaultdict(lambda: [0.0, 0])
    for wk, rows in test.items():
        tabs = table_for(wk)
        for r in rows:
            st = r['stat']
            if len(tabs[st]) < C.MIN_GRADED: continue
            c = C.center(r['prediction'], C.recent(hist, r['player'], st, r['season'], r['week']))
            for x in grid(c, st):
                p = C.p_at_least(tabs[st], c, x); y = 1.0 if r['actual'] >= x else 0.0
                b += (p-y)**2; n += 1; per[wk][0] += (p-y)**2; per[wk][1] += 1
    print(f"{label:38s} Brier {b/n:.4f} n {int(n)}  by week " + " ".join(f"{w}:{v[0]/v[1]:.4f}" for w, v in sorted(per.items())))
    return b/n
cache = {}
def tabA(key):   # published graded lines before (season, week)
    return C.residuals([r for r in pub if (r['season'], r['week']) < key], hist)
def tabB(key):   # R23 rebuilt, every week 2022 -> before key
    return C.residuals([r for r in reb if (r['season'], r['week']) < key], hist)
def memo(f, tag):
    def g(key):
        if (tag, key) not in cache: cache[(tag, key)] = f(key)
        return cache[(tag, key)]
    return g
A, B = memo(tabA, 'A'), memo(tabB, 'B')
Cc = lambda key: {st: A(key)[st] + B(key)[st] for st in C.STATS}
print('== test 1: graded PUBLISHED 2026 lines (weeks 10-15), centered on the published prediction')
t1 = collections.defaultdict(list)
for r in pub:
    if r['week'] >= 10: t1[(2026, r['week'])].append(r)
score(t1, A, 'A: published grades only (live now)'); score(t1, B, 'B: R23 rebuilt, every week 2022-26'); score(t1, Cc, 'A + B')
print('== test 2: R23 rebuilt 2026 lines (weeks 4-15), centered on the R23 prediction (after PR 192)')
t2 = collections.defaultdict(list)
for r in reb:
    if r['season'] == 2026 and r['week'] >= 4: t2[(2026, r['week'])].append(r)
score(t2, A, 'A: published grades only (live now)'); score(t2, B, 'B: R23 rebuilt, every week 2022-26')
