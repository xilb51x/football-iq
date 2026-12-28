"""Chance spread from 2026 games only vs from 5 seasons (v1.0, Dec 27 2026, Claude).

James, Dec 27 10:13 PM ET: "Back test every thing against this years data not prior years".
Chance v2.2 learns its spread (how far real results land from our center) from R23 walk-forward misses on 2022-2026.
This test learns it from 2026 rows only and compares, walk-forward: each 2026 test week W uses only rows before W
(5-season table: every row before (2026, W); 2026 table: 2026 weeks < W). Same center, same kernel, same p_at_least.
Scored on R23 2026 lines over a strike grid (as in chance_v22_every_week.py), both sides of every strike, and by the leg
chance the side would have (High 78%+, Medium 55-78%, Low 30-55%, as in the dashboard's Quick slip tiers).
Football data only (nflverse weekly stats + r23_history.json from the football-metrics branch). No prices.
v1.1: every 2026 week that has projections: R23 weeks 4-15 (R23 needs 3 games, so weeks 1-3 have none, and no other
projections were saved for weeks 1-3), plus week 16 from our published lines graded so far (football-results
week16/grades_lines.csv). "2026 only" has nothing to learn from before week 4, so it starts at week 5. Also tests the
"lower the chance on Medium-band unders" fix walk-forward on every week (fit on earlier 2026 weeks only).
v1.2: no projections were ever saved for 2026 weeks 1-6 or 9 (checked NCB footballdb predictions_frozen_lines /
prediction_grades / source_snapshots, Dec 28 2026: weeks 7, 8, 10-16 only), and R23 needs 3 games this season. So weeks
1-3 are rebuilt walk-forward from history only: center = the player's own recent games before that week (last season at
half weight, the same recent() the live model blends in), for every player with real volume coming in (pass stats: 15+
recent attempts; rush stats: 3+ carries; receiving stats: 1.5+ catches). These rows also feed the 2026-only table.
Run: python backtest/chance_2026_only.py r23_history.json NFLVERSE_DIR [week16_grades_lines.csv]
"""
import collections, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + "/../dashboard")
import chance_v2 as C

VERSION = "1.2"   # 1.2 (Dec 28 2026, James: "Go find the data or look at our NCB databases"): weeks 1-3 added from history-only centers. 1.1 (Dec 28 2026, James: "run all weeks of this season"): every 2026 week with data (4-16), under-chance fix tested on all of them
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


def score_rows(by_stat, test_rows, key_masks):
    """Yield (key, W, st, side, chance, hit) for both sides of every strike on the grid."""
    for st, (A, rs) in by_stat.items():
        lcs_all = np.log(np.maximum(A[:, 2], 0) + 1); lo_all = A[:, 3] - A[:, 4]; hi_all = A[:, 3] + A[:, 4]
        for W, tests in sorted(test_rows.get(st, {}).items()):
            for key, mfun in key_masks.items():
                m = mfun(A, W)
                if m.sum() < C.MIN_GRADED:
                    continue
                lcs, lo, hi = lcs_all[m], lo_all[m], hi_all[m]
                for c, act in tests:
                    wts = np.exp(-np.abs(lcs - math.log(max(c, 0) + 1)) / C.KERNEL); den = wts.sum()
                    for x in grid(c, st):
                        cut = (x - 0.5 - c) / C.scale(c)
                        f = np.where(cut <= lo, 1.0, np.where(cut >= hi, 0.0, (hi - cut) / (hi - lo)))
                        p = min(0.99, max(0.01, (float((wts * f).sum()) + 0.5) / (den + 1)))
                        y = 1 if act >= x else 0
                        yield key, W, st, p, y


def summarize(recs):
    out = {}
    for key in ("5 seasons", "2026 only"):
        R = [r for r in recs if r[0] == key]
        wk = collections.defaultdict(lambda: [0.0, 0]); cal = collections.defaultdict(lambda: [0, 0, 0.0])
        for _, W, st, p, y in R:
            wk[W][0] += (p - y) ** 2; wk[W][1] += 1
            for side, q, hit in (("over", p, y), ("under", 1 - p, 1 - y)):
                b = bucket(q)
                if b:
                    c = cal[(b, side)]; c[0] += 1; c[1] += hit; c[2] += q
        n = sum(v[1] for v in wk.values())
        out[key] = {"brier": round(sum(v[0] for v in wk.values()) / n, 4), "n": n,
                    "by_week": {W: {"brier": round(v[0] / v[1], 4), "n": v[1]} for W, v in sorted(wk.items())},
                    "by_bucket": {f"{b} {s}": {"n": n_, "hit": round(h / n_, 3), "model": round(e / n_, 3)}
                                  for (b, s), (n_, h, e) in sorted(cal.items())}}
    return out


def under_fix(recs):
    """Walk-forward on every week: Medium-band unders (chance .55-.78). Fit on earlier 2026 weeks: (shift) add the
    earlier hit-minus-chance gap; (shrink) p' = .5 + k(p - .5), k by least squares. Brier on the test week."""
    R = [(W, 1 - p, 1 - y) for key, W, st, p, y in recs if key == "5 seasons" and 0.55 <= 1 - p < 0.78]
    weeks = sorted({W for W, *_ in R}); out = {"weeks": {}, "total": {}}
    tot = collections.defaultdict(lambda: [0.0, 0, 0, 0.0])
    for W in weeks[1:]:
        tr = [r for r in R if r[0] < W]; te = [r for r in R if r[0] == W]
        d = sum(y - q for _, q, y in tr) / len(tr)
        qs = np.array([q for _, q, _ in tr]); ys = np.array([y for *_, y in tr])
        k = float(((qs - .5) * (ys - .5)).sum() / ((qs - .5) ** 2).sum())
        row = {"n": len(te), "hit": round(sum(y for *_, y in te) / len(te), 3), "model": round(sum(q for _, q, _ in te) / len(te), 3),
               "shift": round(d, 3), "k": round(k, 3)}
        for name, fq in (("none", lambda q: q), ("shift", lambda q: q + d), ("shrink", lambda q: .5 + k * (q - .5))):
            b = sum((min(.99, max(.01, fq(q))) - y) ** 2 for _, q, y in te)
            row[f"brier_{name}"] = round(b / len(te), 4); t = tot[name]; t[0] += b; t[1] += len(te)
        out["weeks"][W] = row
    out["total"] = {name: round(t[0] / t[1], 4) for name, t in tot.items()}
    out["total"]["n"] = tot["none"][1]
    return out


def main(hist_path, nfl_dir, gl16=None):
    H = json.load(open(hist_path))
    hist = C.load_history([open(f"{nfl_dir}/stats_player_week_{y}.csv").read() for y in range(2021, 2027)])
    by = collections.defaultdict(list); tests = collections.defaultdict(lambda: collections.defaultdict(list))
    for s, w, g, t, name, st, pred, act in H["rows"]:
        if st not in C.STATS or pred is None or act is None:
            continue
        c = C.center(pred, C.recent(hist, name, st, s, w)); sc = C.scale(c)
        by[st].append((s, w, c, (float(act) - c) / sc, 0.5 / sc))
        if s == 2026:
            tests[st][w].append((c, float(act)))
    # v1.2: 2026 weeks 1-3 from history-only centers (no projection was ever saved for them)
    VOL = {"pass att": ("pass att", 15), "completions": ("pass att", 15), "pass yds": ("pass att", 15), "pass TD": ("pass att", 15),
           "INT": ("pass att", 15), "rush att": ("rush att", 3), "rush yds": ("rush att", 3), "receptions": ("receptions", 1.5),
           "rec yds": ("receptions", 1.5), "rush+rec yds": ("rush att", 3)}
    early = collections.Counter()
    for name, games in hist.items():
        for s, w, r in games:
            if s != 2026 or w > 3:
                continue
            for st in C.STATS:
                vs, vmin = VOL[st]
                v = C.recent(hist, name, vs, 2026, w)
                if v is None or v < vmin:
                    continue
                c = C.recent(hist, name, st, 2026, w); act = C._val(r, st); sc = C.scale(c)
                by[st].append((2026, w, c, (act - c) / sc, 0.5 / sc)); tests[st][w].append((c, act)); early[w] += 1
    last = max(w for st in by for s, w, *_ in by[st] if s == 2026)
    if gl16:
        import csv
        for r in csv.DictReader(open(gl16)):
            st = r["stat"]
            if st not in C.STATS or not r.get("prediction") or not r.get("actual"):
                continue
            c = C.center(float(r["prediction"]), C.recent(hist, r["player"], st, 2026, 16))
            tests[st][16].append((c, float(r["actual"])))
    by_stat = {st: (np.array(v), None) for st, v in by.items()}
    masks = {"5 seasons": lambda A, W: (A[:, 0] < 2026) | ((A[:, 0] == 2026) & (A[:, 1] < W)),
             "2026 only": lambda A, W: (A[:, 0] == 2026) & (A[:, 1] < W)}
    recs = list(score_rows(by_stat, tests, masks))
    out = {"version": VERSION, "r23_through": [2026, last], "week16_source": "published lines graded so far" if gl16 else None,
           "weeks_1_3_history_only_lines": dict(sorted(early.items()))}
    out.update(summarize(recs))
    # same-weeks comparison (weeks both tables could price)
    both = {W for k, W, *_ in recs if k == "2026 only"}
    same = summarize([r for r in recs if r[1] in both])
    out["same_weeks"] = {k: same[k]["brier"] for k in ("5 seasons", "2026 only")}
    out["under_fix"] = under_fix(recs)
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
