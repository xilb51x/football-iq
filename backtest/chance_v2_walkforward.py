#!/usr/bin/env python3
"""Walk-forward test of dashboard/chance_v2.py against the old chance curve (v1.1, Dec 21 2026 ET; v1.1 = every graded week).

Data (all football results, no prices):
  --grades   ncb-backup branch prediction_grades.json.gz (weeks 8-14 graded lines)
  --week15   football-results branch football/results/week15/grades_lines.csv
  --stats    nflverse stats_player_week_2025.csv and stats_player_week_2026.csv
  --frozen   (v1.1) ncb-backup predictions_frozen_lines.json.gz: weeks 10-11 frozen lines that were never graded (week 11)
             or only partly graded (week 10), graded here from the nflverse game logs; they replace week 10's graded rows
Each test week (10-15 with --frozen, else 12-15) is scored with a model built only from earlier weeks. Every line is scored at Kalshi-style
strikes across its range (whole numbers for counts, every 10 yds for rush/rec, every 25 for pass yds, 1-2 INT,
1-3 pass TD), with Brier score and log loss (lower is better).
  python3 backtest/chance_v2_walkforward.py --grades pg.json.gz --week15 grades_lines.csv --stats s25.csv s26.csv
"""
import argparse, collections, csv, gzip, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard"))
import chance_v2 as C  # noqa: E402

STATS = list(C.STATS)
STEP = {"pass yds": 25, "rush yds": 10, "rec yds": 10, "rush+rec yds": 10}


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load(grades, week15):
    rows = []
    for x in json.load(gzip.open(grades)):
        if x["kind"] != "line" or x["is_test"] or not x["player"] or x["floor_hit"] is None or x["stat"] not in STATS:
            continue
        if x["status"] != "ok" or x["week"] > 14:
            continue
        rows.append(dict(season=x["season"], week=x["week"], game=x["game_id"], mv=x["model_version"] or "", id=x["id"],
                         stat=x["stat"], player=x["player"], fl=f(x["floor"]), prediction=f(x["prediction"]),
                         ce=f(x["ceiling"]), actual=f(x["actual"])))
    for i, x in enumerate(csv.DictReader(open(week15))):
        if x["status"] != "ok" or x["stat"] not in STATS:
            continue
        rows.append(dict(season=2026, week=15, game=x["game_id"], mv=x["model_version"], id=10 ** 7 + i, stat=x["stat"],
                         player=x["player"], fl=f(x["floor"]), prediction=f(x["prediction"]), ce=f(x["ceiling"]),
                         actual=f(x["actual"])))
    best = {}
    for r in rows:   # one version per game: *_post_inactives first, else the newest
        k = (r["mv"].endswith("_post_inactives"), r["id"])
        g = best.setdefault(r["game"], {})
        g[r["mv"]] = max(g.get(r["mv"], k), k)
    keep = {g: max(v.items(), key=lambda kv: kv[1])[0] for g, v in best.items()}
    return [r for r in rows if keep[r["game"]] == r["mv"] and None not in (r["fl"], r["prediction"], r["ce"], r["actual"])]


def frozen_rows(path, hist, weeks=(10, 11)):
    d = [x for x in json.load(gzip.open(path)) if x["week"] in weeks and not x["is_test"] and x["player"] and x["stat"] in STATS]
    best = {}
    for x in d:
        k = ((x["model_version"] or "").endswith("_post_inactives"), x["id"])
        g = best.setdefault(x["game_id"], {})
        g[x["model_version"]] = max(g.get(x["model_version"], k), k)
    keep = {g: max(v.items(), key=lambda kv: kv[1])[0] for g, v in best.items()}
    out = []
    for x in d:
        if keep[x["game_id"]] != x["model_version"]:
            continue
        g = [r for s, w, r in (hist.get(C.norm(x["player"])) or []) if s == 2026 and w == x["week"]]
        if not g:      # no game row = did not play (graded weeks drop these too)
            continue
        r = dict(season=2026, week=x["week"], game=x["game_id"], mv=x["model_version"], id=x["id"], stat=x["stat"],
                 player=x["player"], fl=f(x["floor"]), prediction=f(x["prediction"]), ce=f(x["ceiling"]), actual=C._val(g[0], x["stat"]))
        if None not in (r["fl"], r["prediction"], r["ce"]):
            out.append(r)
    return out


def strikes(r):
    if r["stat"] == "INT":
        return [1, 2]
    if r["stat"] == "pass TD":
        return [1, 2, 3]
    w = max(1.0, r["ce"] - r["fl"])
    lo, hi = max(1, r["fl"] - 0.5 * w), r["ce"] + 0.5 * w + 1
    s = STEP.get(r["stat"], 1)
    t0 = max(s, math.ceil(lo / s) * s)
    return list(range(int(t0), int(hi) + 1, s)) or [max(1, round(r["prediction"]))]


def clamp(p):
    return min(0.99, max(0.01, p))


def old_fit(tr):   # dashboard/export_slate.py calibration() (cal v2)
    cal = {}
    for st in STATS:
        xs = [r for r in tr if r["stat"] == st]
        if len(xs) < 30:
            cal[st] = (0.8, 0.5, 0.15)
            continue
        pos = [r for r in xs if r["prediction"] > 0]
        base = pos if len(pos) >= 30 else xs
        pf = sum(r["actual"] >= r["fl"] for r in xs) / len(xs)
        pp = sum(r["actual"] >= r["prediction"] for r in base) / len(base)
        pc = sum(r["actual"] > r["ce"] for r in xs) / len(xs)
        pf = min(max(pf, .55), .98); pp = min(max(pp, .2), pf - .02); pc = min(max(pc, .02), pp - .02)
        cal[st] = (pf, pp, pc)
    return cal


def old_p(cal, r, x):   # dashboard/web/app.js pAtLeast() without chance_at
    pf, pp, pc = cal[r["stat"]]
    pts = [[0, 1]]
    for v, p in ((r["fl"], pf), (r["prediction"], pp), (r["ce"] + 1, pc)):
        if v <= pts[-1][0]:
            pts[-1][1] = min(pts[-1][1], p)
            continue
        pts.append([v, min(p, pts[-1][1])])
    if x <= 0:
        return .99
    for i in range(1, len(pts)):
        (x0, p0), (x1, p1) = pts[i - 1], pts[i]
        if x <= x1:
            return clamp(p0 + (p1 - p0) * (x - x0) / (x1 - x0))
    xl, pl = pts[-1]
    return clamp(pl * math.exp(-(x - xl) / max(1, r["ce"] + 1 - r["prediction"])))


def ladder_p(lad, x):   # app.js reading chance_at
    if x <= lad[0][0]:
        return lad[0][1] if x == lad[0][0] else clamp(1 - (1 - lad[0][1]) * x / lad[0][0])
    for (x0, p0), (x1, p1) in zip(lad, lad[1:]):
        if x <= x1:
            return clamp(p0 + (p1 - p0) * (x - x0) / (x1 - x0))
    return lad[-1][1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", required=True)
    ap.add_argument("--week15", required=True)
    ap.add_argument("--stats", nargs="+", required=True)
    ap.add_argument("--frozen")
    a = ap.parse_args()
    rows = load(a.grades, a.week15)
    hist = C.load_history([open(p, encoding="utf-8").read() for p in a.stats])
    tests = (12, 13, 14, 15)
    if a.frozen:
        rows = [r for r in rows if r["week"] not in (10, 11)] + frozen_rows(a.frozen, hist)
        tests = (10, 11, 12, 13, 14, 15)
    print(f"chance_v2_walkforward v1.1 (chance_v2 {C.CHANCE_VERSION}): {len(rows)} graded lines,",
          sorted(collections.Counter(r["week"] for r in rows).items()))
    tot = collections.defaultdict(lambda: [0.0, 0.0, 0, 0, 0])
    per = collections.defaultdict(lambda: [0.0, 0])
    mae = collections.defaultdict(lambda: [0.0, 0])
    for w in tests:
        tr = [r for r in rows if r["week"] < w]
        te = [r for r in rows if r["week"] == w]
        cal = old_fit(tr)
        res = C.residuals(tr, hist)
        wk = {"old": [0.0, 0], "v2": [0.0, 0]}
        for r in te:
            c = C.center(r["prediction"], C.recent(hist, r["player"], r["stat"], r["season"], r["week"]))
            lad = C.ladder(res[r["stat"]], c, r["stat"]) if len(res[r["stat"]]) >= C.MIN_GRADED else None
            mae[(r["stat"], "old")][0] += abs(r["actual"] - r["prediction"]); mae[(r["stat"], "old")][1] += 1
            mae[(r["stat"], "v2")][0] += abs(r["actual"] - c); mae[(r["stat"], "v2")][1] += 1
            for x in strikes(r):
                y = 1.0 if r["actual"] >= x else 0.0
                for tag, p in (("old", old_p(cal, r, x)), ("v2", ladder_p(lad, x) if lad else old_p(cal, r, x))):
                    t = tot[tag]
                    t[0] += (p - y) ** 2; t[1] -= math.log(p if y else 1 - p); t[2] += 1
                    t[3] += (p >= .5) == (y == 1.0)
                    per[(tag, r["stat"])][0] += (p - y) ** 2; per[(tag, r["stat"])][1] += 1
                    wk[tag][0] += (p - y) ** 2; wk[tag][1] += 1
        print(f"| {w} | {len(te)} | {wk['old'][1]} | {wk['old'][0]/wk['old'][1]:.4f} | {wk['v2'][0]/wk['v2'][1]:.4f} |")
    for tag, (b, l, n, right, _) in tot.items():
        print(f"ALL {tag}: Brier {b/n:.4f} log loss {l/n:.4f} favored side right {right/n:.3f} n={n}")
    for st in STATS:
        print(f"| {st} | {per[('old', st)][1]} | {per[('old', st)][0]/per[('old', st)][1]:.4f} | {per[('v2', st)][0]/per[('v2', st)][1]:.4f} |"
              f" {mae[(st, 'old')][0]/mae[(st, 'old')][1]:.2f} | {mae[(st, 'v2')][0]/mae[(st, 'v2')][1]:.2f} |")


if __name__ == "__main__":
    main()
