"""Grade every leg of a week's slips against the real box scores and re-score it with chance v2 (v1.0, Dec 22 2026).

Why: a combo slip settles the moment one leg loses, so the trade bot never grades the other legs (Week 15: 360 of 665
High chance legs had no result). This grades all of them from nflverse weekly stats and compares the chance each leg was
given (model_p) with how often it hit, and with chance v2 (dashboard/chance_v2.py, walk-forward: only weeks before).

Input --legs is a CSV exported from NCB bettingdb.trade_slips (one row per leg; never commit it, the slips are James's):
  slip_id,game_id,player,stat,side,threshold,model_p,prediction,td_prob
Run:
  python backtest/slip_leg_review.py --legs legs.csv --season 2026 --week 15 \
    --stats stats_player_week_2025.csv stats_player_week_2026.csv \
    --grades prediction_grades.json.gz --week15 grades_lines.csv --frozen predictions_frozen_lines.json.gz [--min-p 0.78]
"""
import argparse, collections, csv, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard")); sys.path.insert(0, HERE)
import chance_v2 as C  # noqa: E402
import chance_v2_walkforward as W  # noqa: E402

VERSION = "1.0"


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def actual(row, stat):
    if row is None:
        return None
    if stat == "anytime TD":
        return C._f(row, "rushing_tds") + C._f(row, "receiving_tds")
    return C._val(row, stat) if stat in C.STATS else None


def hit(a, side, thr):
    return None if a is None else (a >= thr if side == "over" else a < thr)


def v2_chance(leg, res, rates, hist, season, week):
    """P(side) from chance v2 at the leg's threshold, or None."""
    st, thr = leg["stat"], leg["threshold"]
    if st == "anytime TD":
        lam = C.td_lambda(hist, leg["player"], season, week, rates)
        if lam is None:
            return None
        if leg["td_prob"] is not None and 0 <= leg["td_prob"] < 1:
            lam = C.TD_BLEND * -math.log(1 - min(leg["td_prob"], .99)) + (1 - C.TD_BLEND) * lam
        p = C.td_at_least(lam, int(math.ceil(thr)))
    elif st in C.STATS and leg["prediction"] is not None and len(res[st]) >= C.MIN_GRADED:
        p = C.p_at_least(res[st], C.center(leg["prediction"], C.recent(hist, leg["player"], st, season, week)), math.ceil(thr))
    else:
        return None
    return p if leg["side"] == "over" else 1 - p


def table(rows, key, out=print):
    d = collections.defaultdict(list)
    for r in rows:
        d[key(r)].append(r)
    out("| group | legs | hit | chance given | v2 chance | Brier given | Brier v2 |")
    out("|---|---|---|---|---|---|---|")
    for k, v in sorted(d.items(), key=lambda kv: -len(kv[1])):
        n = len(v)
        out(f"| {k} | {n} | {sum(x['hit'] for x in v)/n:.3f} | {sum(x['model_p'] for x in v)/n:.3f} | {sum(x['v2'] for x in v)/n:.3f} |"
            f" {sum((x['model_p']-x['hit'])**2 for x in v)/n:.4f} | {sum((x['v2']-x['hit'])**2 for x in v)/n:.4f} |")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--legs", required=True)
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--week", type=int, required=True)
    ap.add_argument("--stats", nargs="+", required=True)
    ap.add_argument("--grades", required=True)
    ap.add_argument("--week15", required=True)
    ap.add_argument("--frozen")
    ap.add_argument("--min-p", type=float, default=0.0)
    a = ap.parse_args(argv)
    hist = C.load_history([open(p, encoding="utf-8").read() for p in a.stats])
    box = {C.norm(r["player_display_name"]): r for _, games in hist.items() for s, w, r in games if (s, w) == (a.season, a.week)}
    tr = [r for r in W.load(a.grades, a.week15) if (r["season"], r["week"]) < (a.season, a.week)]
    if a.frozen:
        tr += [r for r in W.frozen_rows(a.frozen, hist) if (r["season"], r["week"]) < (a.season, a.week)]
    res, rates = C.residuals(tr, hist), C.td_rates(hist, a.season, a.week)
    legs, slips = [], collections.defaultdict(list)
    for x in csv.DictReader(open(a.legs, encoding="utf-8")):
        leg = dict(slip=x.get("slip_id", ""), game=x["game_id"], player=x["player"], stat=x["stat"], side=x["side"],
                   threshold=f(x["threshold"]), model_p=f(x["model_p"]), prediction=f(x.get("prediction")), td_prob=f(x.get("td_prob")))
        if leg["player"] == "GAME" or leg["threshold"] is None or leg["model_p"] is None:
            continue
        leg["hit"] = hit(actual(box.get(C.norm(leg["player"])), leg["stat"]), leg["side"], leg["threshold"])
        leg["v2"] = v2_chance(leg, res, rates, hist, a.season, a.week)
        slips[leg["slip"]].append(leg)
        legs.append(leg)
    print(f"slip_leg_review v{VERSION} (chance_v2 {C.CHANCE_VERSION}): {len(legs)} legs in {len(slips)} slips, week {a.week}")
    seen, rows = set(), []
    for l in legs:   # one row per distinct leg
        k = (l["game"], C.norm(l["player"]), l["stat"], l["side"], l["threshold"])
        if k in seen or l["hit"] is None or l["v2"] is None or l["model_p"] < a.min_p:
            continue
        seen.add(k)
        rows.append(l)
    print(f"distinct graded legs with model_p >= {a.min_p}: {len(rows)}")
    table(rows, lambda r: "ALL")
    table(rows, lambda r: f"{r['stat']} {r['side']}")
    print("\n| slip legs | slips | won (every leg hit) | expected wins, chance given | expected wins, v2 |")
    print("|---|---|---|---|---|")
    by = collections.defaultdict(list)
    for v in slips.values():
        if all(l["model_p"] >= a.min_p for l in v):
            n = len(v)
            by["2-5" if n <= 5 else "6-11" if n <= 11 else "12-39" if n < 40 else "40+"].append(v)
    for k in ("2-5", "6-11", "12-39", "40+"):
        v = by.get(k, [])
        if v:
            won = sum(all(l["hit"] for l in s) for s in v)
            print(f"| {k} | {len(v)} | {won} | {sum(math.prod(l['model_p'] for l in s) for s in v):.2f} |"
                  f" {sum(math.prod(l['v2'] if l['v2'] is not None else l['model_p'] for l in s) for s in v):.2f} |")


if __name__ == "__main__":
    main()
