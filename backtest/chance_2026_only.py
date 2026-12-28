"""Chance spread from 2026 games only vs from 5 seasons (v1.0, Dec 27 2026, Claude).

James, Dec 27 10:13 PM ET: "Back test every thing against this years data not prior years".
Chance v2.2 learns its spread (how far real results land from our center) from R23 walk-forward misses on 2022-2026.
This test learns it from 2026 rows only and compares, walk-forward: each 2026 test week W uses only rows before W
(5-season table: every row before (2026, W); 2026 table: 2026 weeks < W). Same center, same kernel, same p_at_least.
Scored on R23 2026 lines over a strike grid (as in chance_v22_every_week.py), both sides of every strike, and by the leg
chance the side would have (High 78%+, Medium 55-78%, Low 30-55%, as in the dashboard's Quick slip tiers).
Football data only (nflverse weekly stats + r23_history.json from the football-metrics branch). No prices.
Run: python backtest/chance_2026_only.py r23_history.json NFLVERSE_DIR [first_week=4]
"""
import collections, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../dashboard")
import chance_v2 as C

VERSION = "1.0"
BUCKETS = (("High", 0.78, 1.01), ("Medium", 0.55, 0.78), ("Low", 0.30, 0.55))
STEP = {"pass yds": 25, "rush yds": 10, "rec yds": 10, "rush+rec yds": 10}


def grid(c, st):
    s = STEP.get(st, 1); lo = max(s, math.floor(0.3 * c / s) * s); hi = 2 * c + s
    return list(range(int(lo), int(hi) + 1, s)) or [max(1, round(c))]


def bucket(p):
    for name, lo, hi in BUCKETS:
        if lo <= p < hi:
            return name
    return None


def main(hist_path, nfl_dir, first=4):
    H = json.load(open(hist_path))
    hist = C.load_history([open(f"{nfl_dir}/stats_player_week_{y}.csv").read() for y in range(2021, 2027)])
    rows = []
    for s, w, g, t, name, st, pred, act in H["rows"]:
        if st not in C.STATS or pred is None or act is None:
            continue
        c = C.center(pred, C.recent(hist, name, st, s, w)); sc = C.scale(c)
        rows.append((s, w, st, c, (float(act) - c) / sc, 0.5 / sc, float(act)))
    last = max(w for s, w, *_ in rows if s == 2026)
    by_stat = collections.defaultdict(list)
    for r in rows:
        by_stat[r[2]].append(r)
    res = {k: {"brier": [0.0, 0], "weeks": collections.defaultdict(lambda: [0.0, 0]),
               "cal": collections.defaultdict(lambda: [0, 0, 0.0])} for k in ("5 seasons", "2026 only")}
    for st, rs in by_stat.items():
        A = np.array([(s, w, cc, u, h) for s, w, _, cc, u, h, _ in rs])
        for W in range(first, last + 1):
            test = [r for r in rs if r[0] == 2026 and r[1] == W]
            if not test:
                continue
            masks = {"5 seasons": (A[:, 0] < 2026) | ((A[:, 0] == 2026) & (A[:, 1] < W)),
                     "2026 only": (A[:, 0] == 2026) & (A[:, 1] < W)}
            if masks["2026 only"].sum() < C.MIN_GRADED:
                continue   # both tables scored on the same weeks only
            for key, m in masks.items():
                T = A[m]; lcs = np.log(np.maximum(T[:, 2], 0) + 1); lo = T[:, 3] - T[:, 4]; hi = T[:, 3] + T[:, 4]
                for _, _, _, c, _, _, act in test:
                    wts = np.exp(-np.abs(lcs - math.log(max(c, 0) + 1)) / C.KERNEL); den = wts.sum()
                    for x in grid(c, st):
                        cut = (x - 0.5 - c) / C.scale(c)
                        f = np.where(cut <= lo, 1.0, np.where(cut >= hi, 0.0, (hi - cut) / (hi - lo)))
                        p = min(0.99, max(0.01, (float((wts * f).sum()) + 0.5) / (den + 1)))
                        y = 1.0 if act >= x else 0.0
                        R = res[key]; R["brier"][0] += (p - y) ** 2; R["brier"][1] += 1
                        R["weeks"][W][0] += (p - y) ** 2; R["weeks"][W][1] += 1
                        for side, q, hit in (("over", p, y), ("under", 1 - p, 1 - y)):
                            b = bucket(q)
                            if b:
                                cal = R["cal"][(b, side)]; cal[0] += 1; cal[1] += int(hit); cal[2] += q
    out = {"version": VERSION, "through": [2026, last], "first_week": first}
    for key, R in res.items():
        out[key] = {"brier": round(R["brier"][0] / R["brier"][1], 4), "n": R["brier"][1],
                    "by_week": {w: round(v[0] / v[1], 4) for w, v in sorted(R["weeks"].items())},
                    "by_bucket": {f"{b} {s}": {"n": n, "hit": round(h / n, 3), "model": round(e / n, 3)}
                                  for (b, s), (n, h, e) in sorted(R["cal"].items())}}
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4)
