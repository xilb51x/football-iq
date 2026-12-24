# Quick slips v1.9 balance backtest (Dec 24 2026). Input: graded Week 15 slip legs (local, private; not in the repo): list of
# {game, pl, st, sd, thr, m (chance at purchase), new (new model chance or null), hit}. Usage: python backtest/quick_slips_balance_bt.py
import json, math, collections, itertools, random
L = json.load(open('graded_new.json'))
for x in L: x['p'] = x['new'] if x['new'] is not None else x['m']
TIERS = {'High': (.78, 1.01), 'Medium': (.55, .78), 'Low': (.30, .55)}
def chunks(legs, floor):
    out, cur, p = [], [], 1.0
    for x in legs:
        if cur and len(cur) >= 2 and p * x['p'] < floor: out.append(cur); cur, p = [], 1.0
        cur.append(x); p *= x['p']
    if len(cur) >= 2: out.append(cur)
    return out
def one_per_player(legs):
    seen, out = set(), []
    for x in legs:
        k = (x['game'], x['pl'])
        if k in seen: continue
        seen.add(k); out.append(x)
    return out
for t, (lo, hi) in TIERS.items():
    pool = one_per_player(sorted([x for x in L if lo <= x['p'] < hi], key=lambda x: -x['p']))
    print(f"{t}: {len(pool)} legs (1 per player), hit {sum(x['hit'] for x in pool)/len(pool):.3f}, avg chance {sum(x['p'] for x in pool)/len(pool):.3f}")
    for floor in ({'High': (.6, .5, .4, .3), 'Medium': (.35, .25, .15), 'Low': (.2, .12, .08)}[t]):
        S = chunks(pool, floor)
        if not S: continue
        won = sum(all(x['hit'] for x in s) for s in S); exp = sum(math.prod(x['p'] for x in s) for s in S)
        top = S[:6]; wt = sum(all(x['hit'] for x in s) for s in top)
        print(f"   slip chance >= {floor:.2f}: {len(S)} slips, avg {sum(map(len,S))/len(S):.1f} legs, won {won} (model expected {exp:.1f}); best 6 slips won {wt}")
