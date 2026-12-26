"""Weekly "why we missed" review, plain code, no AI (v1.0, Dec 26 2026).

James (Dec 26 2026): "THOSE are questions you need to be asking of the data why didn't our model predict the things that did
happen" and "How can we offload that from Ai models to our tools or a free tool?"

Runs inside football-grade (free GitHub Actions, public repo) after the results are merged on the football-results branch.
Reads every football/results/weekNN/grades_lines.csv (published pre-kickoff floor / prediction / ceiling vs actual) and writes:
  weekNN/MISS_REVIEW.md, weekNN/miss_review.json  - this week's misses, calibration by stat, and repeat patterns
  grades_status.json["miss_review"]               - a short summary the dashboard shows in "Why we missed"
Optional --legs (JSON list of slip legs exported from NCB bettingdb.trade_slips; never committed) adds slip-leg calibration by
chance bucket (High 80%+, Medium 60-80%, Low under 60%). Football metrics only; no betting lines are read.

What it checks (targets come from how the ranges are built: about 1 in 10 below the floor and 1 in 10 above the ceiling):
  1. Calibration by stat: % below floor, % above ceiling, % at or above the prediction (half is the target).
  2. Repeat patterns: a stat (or a team's passing / rushing / receiving group) missing the same way in 3 of the last 4 weeks.
  3. Biggest misses: lines furthest outside their range, with the grader's football cause tags.
CLI: python3 tools/miss_review.py --results football/results [--week 16] [--legs legs.json] [--status grades_status.json]
"""
import argparse, csv, glob, json, math, os, re, sys, datetime as dt

VERSION = "1.0"
TARGET_OUT = 0.10            # expected share below the floor, and above the ceiling
FLAG_OUT = 0.20              # a week counts as a miss week for a stat when its share outside one side is at least this
MIN_N = 8                    # lines a stat needs in a week to count
REPEAT_WEEKS, REPEAT_OF = 3, 4
GROUP = {"pass att": "passing", "completions": "passing", "pass yds": "passing", "pass TD": "passing", "INT": "passing",
         "rush att": "rushing", "rush yds": "rushing", "receptions": "receiving", "rec yds": "receiving", "rush+rec yds": "receiving"}
BUCKETS = (("High", 0.80, 1.01), ("Medium", 0.60, 0.80), ("Low", 0.0, 0.60))


def _f(x):
    try:
        v = float(x)
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def _b(x):
    return str(x).strip().lower() in ("true", "1", "yes")


def load_week(path):
    out = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("status") not in ("ok", "graded", "") or r.get("stat") == "anytime TD":
                continue
            fl, pr, ce, ac = _f(r.get("floor")), _f(r.get("prediction")), _f(r.get("ceiling")), _f(r.get("actual"))
            if None in (fl, pr, ce, ac):
                continue
            out.append(dict(r, floor=fl, prediction=pr, ceiling=ce, actual=ac, below=ac < fl, above=ac > ce, at_pred=ac >= pr))
    return out


def side_miss(r):
    """How far outside the range, in range widths (0 inside)."""
    w = max(1e-9, r["ceiling"] - r["floor"])
    if r["below"]:
        return (r["floor"] - r["actual"]) / w
    if r["above"]:
        return (r["actual"] - r["ceiling"]) / w
    return 0.0


def calib(rows, key):
    agg = {}
    for r in rows:
        a = agg.setdefault(key(r), [0, 0, 0, 0])
        a[0] += 1; a[1] += r["below"]; a[2] += r["above"]; a[3] += r["at_pred"]
    return {k: dict(n=n, below=round(b / n, 3), above=round(o / n, 3), at_pred=round(p / n, 3)) for k, (n, b, o, p) in agg.items()}


def repeat_patterns(weeks):
    """weeks: {week: rows}. Same-direction misses in >= REPEAT_WEEKS of the last REPEAT_OF weeks, by stat and by team group."""
    last = sorted(weeks)[-REPEAT_OF:]
    flags = []
    for label, key in (("stat", lambda r: r["stat"]), ("team group", lambda r: f"{r['team']} {GROUP.get(r['stat'], 'team lines' if r['stat'].startswith('team ') else 'other')}")):
        per = {w: calib(weeks[w], key) for w in last}
        names = set().union(*[set(p) for p in per.values()]) if per else set()
        for name in sorted(names):
            for side, word in (("below", "under the floor"), ("above", "over the ceiling")):
                hits = [w for w in last if per[w].get(name, {}).get("n", 0) >= (MIN_N if label == "stat" else 4)
                        and per[w][name][side] >= (FLAG_OUT if label == "stat" else 0.5)]
                if len(hits) >= REPEAT_WEEKS:
                    rate = sum(per[w][name][side] * per[w][name]["n"] for w in hits) / sum(per[w][name]["n"] for w in hits)
                    flags.append(dict(kind=label, name=name, side=side, weeks=hits, rate=round(rate, 3),
                                      text=f"{name}: {round(rate * 100)}% {word} in weeks {', '.join(map(str, hits))} (target about 10%)"))
    return sorted(flags, key=lambda f: -f["rate"])


def leg_hit(leg, actual):
    thr = _f(leg.get("threshold"))
    if actual is None or thr is None:
        return None
    return actual >= thr if leg.get("side") == "over" else actual < thr


def legs_review(legs, rows):
    by = {(r["game_id"], r["player"], r["stat"]): r["actual"] for r in rows}
    out = {b[0]: [0, 0, 0.0] for b in BUCKETS}
    misses = []
    for leg in legs or []:
        p = _f(leg.get("model_p"))
        h = leg_hit(leg, by.get((leg.get("game_id"), leg.get("player"), leg.get("stat"))))
        if p is None or h is None:
            continue
        name = next(b[0] for b in BUCKETS if b[1] <= p < b[2])
        o = out[name]; o[0] += 1; o[1] += int(h); o[2] += p
        if not h:
            misses.append(dict(player=leg.get("player"), stat=leg.get("stat"), side=leg.get("side"), threshold=leg.get("threshold"),
                               model_p=p, actual=by.get((leg.get("game_id"), leg.get("player"), leg.get("stat")))))
    table = {k: dict(n=n, hit=h, expected=round(e, 1), hit_rate=round(h / n, 3) if n else None) for k, (n, h, e) in out.items()}
    return table, sorted(misses, key=lambda m: -m["model_p"])


def review(results_dir, week=None, legs=None, top=12):
    paths = sorted(glob.glob(os.path.join(results_dir, "week[0-9][0-9]", "grades_lines.csv")))
    weeks = {int(re.search(r"week(\d\d)", p).group(1)): load_week(p) for p in paths}
    weeks = {w: r for w, r in weeks.items() if r}
    if not weeks:
        return None
    wk = week if week in weeks else max(weeks)
    rows = weeks[wk]
    stat_cal = calib(rows, lambda r: r["stat"])
    big = sorted((r for r in rows if r["below"] or r["above"]), key=side_miss, reverse=True)[:top]
    res = dict(version=VERSION, week=wk, generated_at=dt.datetime.now().strftime("%Y-%m-%d %H:%M"), n_lines=len(rows),
               overall=calib(rows, lambda r: "all")["all"], by_stat=stat_cal,
               patterns=repeat_patterns({w: weeks[w] for w in weeks if w <= wk}),
               biggest=[dict(game_id=r["game_id"], team=r["team"], player=r["player"], stat=r["stat"], floor=r["floor"],
                             prediction=r["prediction"], ceiling=r["ceiling"], actual=r["actual"], side="below" if r["below"] else "above",
                             tags=r.get("tags") or "", cause=r.get("cause_summary") or "") for r in big])
    if legs:
        res["legs"], res["leg_misses"] = legs_review(legs, rows)
    return res


def to_md(R):
    pc = lambda x: f"{round(x * 100)}%"
    o = R["overall"]
    L = [f"# Why we missed: Week {R['week']} (miss_review {R['version']}, {R['generated_at']} ET)", "",
         f"{o['n']} graded lines: {pc(o['below'])} under the floor, {pc(o['above'])} over the ceiling (target about 10% each), "
         f"{pc(o['at_pred'])} at or above the prediction (target about half).", "", "## Repeat patterns (3 of the last 4 weeks)", ""]
    L += [f"- {f['text']}" for f in R["patterns"]] or ["- None this week."]
    L += ["", "## By stat", "", "| stat | lines | under floor | over ceiling | at or above prediction |", "|---|---|---|---|---|"]
    for s, c in sorted(R["by_stat"].items(), key=lambda kv: -max(kv[1]["below"], kv[1]["above"])):
        L.append(f"| {s} | {c['n']} | {pc(c['below'])} | {pc(c['above'])} | {pc(c['at_pred'])} |")
    L += ["", "## Biggest misses", ""]
    for b in R["biggest"]:
        why = "; ".join(x for x in (b["tags"], b["cause"]) if x) or "no football cause tag"
        L.append(f"- {b['team']} {b['player']} {b['stat']}: {b['actual']:g} vs range {b['floor']:g}-{b['ceiling']:g} (prediction {b['prediction']:g}). {why}")
    if R.get("legs"):
        L += ["", "## Slip legs by chance bucket", "", "| bucket | legs | hit | model expected |", "|---|---|---|---|"]
        for k, v in R["legs"].items():
            if v["n"]:
                L.append(f"| {k} | {v['n']} | {v['hit']} | {v['expected']} |")
    return "\n".join(L) + "\n"


def summary(R):
    """Small block for grades_status.json (dashboard 'Why we missed')."""
    o = R["overall"]
    worst = sorted(R["by_stat"].items(), key=lambda kv: -max(kv[1]["below"], kv[1]["above"]))[:3]
    return dict(version=VERSION, week=R["week"], generated_at=R["generated_at"], n=o["n"], below=o["below"], above=o["above"],
                at_pred=o["at_pred"], patterns=[f["text"] for f in R["patterns"][:5]],
                worst_stats=[dict(stat=s, n=c["n"], below=c["below"], above=c["above"]) for s, c in worst],
                biggest=[f"{b['team']} {b['player']} {b['stat']}: {b['actual']:g} vs {b['floor']:g}-{b['ceiling']:g}" for b in R["biggest"][:5]],
                legs=R.get("legs"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--week", type=int)
    ap.add_argument("--legs")
    ap.add_argument("--status", help="grades_status.json to add the dashboard summary to (default: <results>/grades_status.json)")
    a = ap.parse_args(argv)
    legs = json.load(open(a.legs)) if a.legs and os.path.exists(a.legs) else None
    R = review(a.results, a.week, legs)
    if not R:
        print(f"miss_review {VERSION}: no graded lines found under {a.results}")
        return 0
    wd = os.path.join(a.results, f"week{R['week']:02d}")
    json.dump(R, open(os.path.join(wd, "miss_review.json"), "w"), indent=1)
    open(os.path.join(wd, "MISS_REVIEW.md"), "w").write(to_md(R))
    sp = a.status or os.path.join(a.results, "grades_status.json")
    if os.path.exists(sp):
        st = json.load(open(sp)); st["miss_review"] = summary(R); json.dump(st, open(sp, "w"), indent=1)
    print(f"miss_review {VERSION}: week {R['week']}, {R['n_lines']} lines, {len(R['patterns'])} repeat patterns, wrote {wd}/MISS_REVIEW.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
