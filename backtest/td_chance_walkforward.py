#!/usr/bin/env python3
"""Walk-forward test of the anytime TD chance in dashboard/chance_v2.py v2.1 (v1.0, Dec 21 2026 ET).

  python3 backtest/td_chance_walkforward.py --stats s25.csv s26.csv [--legs legs.csv]
--stats: nflverse stats_player_week_2025.csv and _2026.csv. Every QB/RB/WR/TE game in 2026 weeks 9-15 with a carry or
target is scored with the history number alone (old td_prob is not archived for every player), built only from earlier games (1+ TD, Brier and log loss, by chance bucket and position).
--legs (optional, not in the repo: comes from the trade bot's settled slips): CSV week,player,tds,side,model_p,won for
anytime TD legs; scores the old td_prob (model_p) and v2.1 on the same legs.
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
    a = ap.parse_args()
    hist = C.load_history([open(p, encoding="utf-8").read() for p in a.stats])
    print(f"td_chance_walkforward v1.0 (chance_v2 {C.CHANCE_VERSION}, TD_WEIGHT {C.TD_WEIGHT})")
    pairs, buck, pos = [], collections.defaultdict(lambda: [0, 0.0, 0]), collections.defaultdict(lambda: [0, 0.0, 0])
    for w in range(9, 16):
        rates = C.td_rates(hist, 2026, w)
        for name, games in hist.items():
            for s, wk, r in games:
                if s != 2026 or wk != w:
                    continue
                g = r.get("position_group") or r.get("position")
                if g not in C.TD_POS or C._f(r, "carries") + C._f(r, "targets") <= 0:
                    continue
                lam = C.td_lambda(hist, r["player_display_name"], 2026, w, rates)
                if lam is None:
                    continue
                p, y = C.td_at_least(lam, 1), (C._f(r, "rushing_tds") + C._f(r, "receiving_tds")) >= 1
                pairs.append((p, y))
                for d, k in ((buck, min(9, int(p * 10))), (pos, g)):
                    d[k][0] += 1; d[k][1] += p; d[k][2] += y
    b, l = score(pairs)
    print(f"every player, weeks 9-15: {len(pairs)} games, Brier {b:.4f}, log loss {l:.4f}")
    for k in sorted(buck):
        n, p, y = buck[k]
        print(f"| {k/10:.1f}-{(k+1)/10:.1f} | {n} | {p/n:.3f} | {y/n:.3f} |")
    for k in sorted(pos):
        n, p, y = pos[k]
        print(f"| {k} | {n} | {p/n:.3f} | {y/n:.3f} |")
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


if __name__ == "__main__":
    main()
