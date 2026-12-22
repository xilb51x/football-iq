#!/usr/bin/env python3
"""Walk-forward test of the anytime TD chance in dashboard/chance_v2.py v2.1 (v1.1, Dec 21 2026 ET; v1.1 = every week).

  python3 backtest/td_chance_walkforward.py --stats s25.csv s26.csv [--legs legs.csv]
--stats: nflverse stats_player_week_<year>.csv files, oldest first. Every QB/RB/WR/TE game in every season after the first
file, every regular-season week, with a carry or
target is scored with the history number alone (old td_prob is not archived for every player), built only from earlier games (1+ TD, Brier and log loss, by chance bucket and position).
--legs (optional, not in the repo: comes from the trade bot's settled slips): CSV week,player,tds,side,model_p,won for
anytime TD legs; scores the old td_prob (model_p) and v2.1 on the same legs.
--grades / --frozen (optional): ncb-backup prediction_grades.json.gz and predictions_frozen_lines.json.gz; every published
anytime TD line (td_prob 50%+, weeks 8, 10-14) graded from the game logs, old td_prob vs v2.1.
"""
import argparse, collections, csv, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard"))
import chance_v2 as C  # noqa: E402


def lam_from_under(p, k):   # expected TDs that make P(fewer than k TDs) = p
    lo, hi = 1e-6, 10.0
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if 1 - C.td_at_least(m, k) > p else (lo, m)
    return (lo + hi) / 2


def score(pairs):
    b = sum((p - y) ** 2 for p, y in pairs) / len(pairs)
    l = -sum(math.log(p if y else 1 - p) for p, y in pairs) / len(pairs)
    return b, l


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", nargs="+", required=True)
    ap.add_argument("--legs")
    ap.add_argument("--grades")
    ap.add_argument("--frozen")
    a = ap.parse_args()
    hist = C.load_history([open(p, encoding="utf-8").read() for p in a.stats])
    print(f"td_chance_walkforward v1.1 (chance_v2 {C.CHANCE_VERSION}, TD_WEIGHT {C.TD_WEIGHT})")
    pairs, buck, pos = [], collections.defaultdict(lambda: [0, 0.0, 0]), collections.defaultdict(lambda: [0, 0.0, 0])
    seasons = sorted({s for g in hist.values() for s, _, _ in g})
    weeks = [(s, w) for s in seasons[1:] for w in range(1, 19)]   # every season after the first file, every week
    by_season = collections.defaultdict(list)
    for season, w in weeks:
        rates = C.td_rates(hist, season, w)
        for name, games in hist.items():
            for s, wk, r in games:
                if s != season or wk != w:
                    continue
                g = r.get("position_group") or r.get("position")
                if g not in C.TD_POS or C._f(r, "carries") + C._f(r, "targets") <= 0:
                    continue
                lam = C.td_lambda(hist, r["player_display_name"], season, w, rates)
                if lam is None:
                    continue
                p, y = C.td_at_least(lam, 1), (C._f(r, "rushing_tds") + C._f(r, "receiving_tds")) >= 1
                pairs.append((p, y)); by_season[season].append((p, y))
                for d, k in ((buck, min(9, int(p * 10))), (pos, g)):
                    d[k][0] += 1; d[k][1] += p; d[k][2] += y
    b, l = score(pairs)
    print(f"every player, seasons {seasons[1]}-{seasons[-1]}, every week: {len(pairs)} games, Brier {b:.4f}, log loss {l:.4f}")
    for season, ps in sorted(by_season.items()):
        bs, ls = score(ps)
        print(f"  {season}: {len(ps)} games, Brier {bs:.4f}, said {sum(p for p, _ in ps)/len(ps):.3f}, scored {sum(y for _, y in ps)/len(ps):.3f}")
    for k in sorted(buck):
        n, p, y = buck[k]
        print(f"| {k/10:.1f}-{(k+1)/10:.1f} | {n} | {p/n:.3f} | {y/n:.3f} |")
    for k in sorted(pos):
        n, p, y = pos[k]
        print(f"| {k} | {n} | {p/n:.3f} | {y/n:.3f} |")
    if a.grades:
        published_report(published(a.grades, a.frozen, hist), hist)
    if a.legs:
        old, new, hist_only, qb = [], [], [], [0, 0, 0.0, 0.0]
        for r in csv.DictReader(open(a.legs)):
            w, k = int(r["week"]), int(float(r["tds"]))
            y = (r["won"] == "true") == (r["side"] == "over")          # he scored k or more
            p_old = float(r["model_p"]) if r["side"] == "over" else 1 - float(r["model_p"])
            lam = C.td_lambda(hist, r["player"], 2026, w, C.td_rates(hist, 2026, w))
            if lam is None:
                continue
            lam_old = lam_from_under(float(r["model_p"]), k) if r["side"] == "under" else -math.log(1 - float(r["model_p"]))
            hist_only.append((C.td_at_least(lam, k), y))
            lam = C.TD_BLEND * lam_old + (1 - C.TD_BLEND) * lam
            old.append((min(.99, max(.01, p_old)), y)); new.append((C.td_at_least(lam, k), y))
            g = (hist.get(C.norm(r["player"])) or [[0, 0, {}]])[-1][2].get("position_group")
            if g == "QB":
                qb[0] += 1; qb[1] += y; qb[2] += p_old; qb[3] += C.td_at_least(lam, k)
        print(f"TD legs: {len(old)}; old Brier {score(old)[0]:.4f} log loss {score(old)[1]:.4f}; "
              f"history only Brier {score(hist_only)[0]:.4f}; v2.1 (half and half) Brier {score(new)[0]:.4f} log loss {score(new)[1]:.4f}")
        if qb[0]:
            print(f"QB legs {qb[0]}: scored {qb[1]}, old said {qb[2]/qb[0]:.3f}, v2.1 says {qb[3]/qb[0]:.3f}")


def published(grades, frozen, hist):
    """Every published anytime TD line with td_prob: graded rows + frozen weeks 10-11 graded from the game logs."""
    import gzip, json
    seen, rows = set(), []
    for x in json.load(gzip.open(grades)):
        if x["stat"] == "anytime TD" and not x["is_test"] and x["td_prob"] is not None and x["actual"] is not None and x["status"] == "ok":
            seen.add((x["game_id"], x["player"])); rows.append((x["player"], x["season"], x["week"], x["td_prob"], x["actual"] >= 1))
    if frozen:
        for x in json.load(gzip.open(frozen)):
            if x["stat"] != "anytime TD" or x["is_test"] or x["td_prob"] is None or (x["game_id"], x["player"]) in seen:
                continue
            g = [r for s, w, r in (hist.get(C.norm(x["player"])) or []) if s == x["season"] and w == x["week"]]
            if not g:
                continue
            seen.add((x["game_id"], x["player"]))
            rows.append((x["player"], x["season"], x["week"], x["td_prob"], C._f(g[0], "rushing_tds") + C._f(g[0], "receiving_tds") >= 1))
    return rows


def published_report(rows, hist):
    old, new = [], []
    for pl, s, w, tdp, y in rows:
        lam = C.td_lambda(hist, pl, s, w, C.td_rates(hist, s, w))
        if lam is None:
            continue
        lam = C.TD_BLEND * -math.log(1 - min(tdp, 0.99)) + (1 - C.TD_BLEND) * lam
        old.append((min(.99, max(.01, tdp)), y)); new.append((C.td_at_least(lam, 1), y))
    weeks = sorted({w for _, _, w, _, _ in rows})
    print(f"published TD lines (weeks {weeks}): {len(old)}; old Brier {score(old)[0]:.4f} said {sum(p for p,_ in old)/len(old):.3f} "
          f"scored {sum(y for _,y in old)/len(old):.3f}; v2.1 Brier {score(new)[0]:.4f} said {sum(p for p,_ in new)/len(new):.3f}")


if __name__ == "__main__":
    main()
