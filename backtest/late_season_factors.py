"""Late-season factors: do playoff stakes (and related things) move player results past what the model already sees?
(v1.0, Dec 28 2026, Claude)

James, Dec 28 2026: clinched teams rest starters, wild-card teams are hungry, eliminated teams slip or try new players;
"Do due dolligence on this though stop just taking my word for things and build off my ideas think holistically".

Football data only (no prices, no lines): nflverse schedule scores, weekly player stats, PFR snap counts, R23 walk-forward
predictions (football-metrics r23_history.json), 2026 week 16 published lines (football-results grades_lines.csv).

Part A, usage (snap counts, 2021-2026): each team-game's starters (QB/RB/WR/TE with 70%+ of the offense's snaps over
their last 4 games) -> this game's snap share vs their own last-4 share, and the share who fell under half their usual
snaps. Split by the team's playoff stakes entering the week (football/playoff_stakes.py) and by week 18.
Part B, model misses (R23 rows 2022-2026 + 2026 week 16): center = the chance model's center (0.5 prediction + 0.5
recent games); per row ratio = actual / center and z = (actual - center) / sqrt(center). Mean z and sum(actual)/sum(center)
by factor: stakes status, opponent's status, week 18, backup QB (team's QB this game is not the QB who started its
previous game), interim coach (coach is not the week-1 coach), wind 15+ mph outdoors, temperature 25F or colder.
A factor matters only if its mean z is clearly off zero (|t| >= 2) on enough rows.
Part D, the Quick slip stakes rules (keep_leg, the same rules as autoslip.js 2.2) on the late weeks of 2023-2026.
Part C, the 2026 walk-forward test of a stakes factor: center x m[status, stat family], m fit only on rows before the test
week (two fits: 2026 rows only, and all R23 seasons), shrunk toward 1 with 300 rows. Scored like chance_2026_only.py:
both sides of every strike on the grid, Brier, and by leg chance tier (High 78%+, Medium 55-78%, Low 30-55%).
Run: python backtest/late_season_factors.py DATA_DIR  (DATA_DIR: r23_history.json, w16_grades_lines.csv, stakes json,
     nfl/games.csv, nfl/stats_player_week_YYYY.csv, nfl/snap_counts_YYYY.csv)
"""
import collections, csv, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE + "/../dashboard"); sys.path.insert(0, HERE + "/../football")
import chance_v2 as C
import playoff_stakes as P

VERSION = "1.0"
FAMILY = {"pass att": "pass", "completions": "pass", "pass yds": "pass", "rush att": "rush", "rush yds": "rush",
          "rush+rec yds": "rush", "receptions": "rec", "rec yds": "rec"}
BUCKETS = (("High", 0.78, 1.01), ("Medium", 0.55, 0.78), ("Low", 0.30, 0.55))
STEP = {"pass yds": 25, "rush yds": 10, "rec yds": 10, "rush+rec yds": 10}
SHRINK = 300


def keep_leg(status, week, side, q, out_rule=False):
    """Quick slip stakes rules v1 (same as dashboard/web/autoslip.js stakesKeep): locked team -> no legs; clinched team in
    week 18 -> no Over legs; must-win team -> no Under legs at 55%+; out_rule (tested, not shipped unless it helps): out
    team -> no legs at 78-85% (only 85%+ goes in High)."""
    if status == "locked":
        return False
    if status == "clinched" and week >= 18 and side == "over":
        return False
    if status == "must_win" and side == "under" and q >= 0.55:
        return False
    if out_rule and status == "out" and 0.78 <= q < 0.85:
        return False
    return True
STATUSES = ("locked", "clinched", "must_win", "alive", "out")


def read_games(path):
    G = {}
    for r in csv.DictReader(open(path)):
        if r["game_type"] != "REG" or int(r["season"]) < 2021:
            continue
        G[r["game_id"]] = r
    return G


def team_game_context(G):
    """{(season, week, team): {...}} QB change vs the team's previous game, interim coach, wind, temp, opponent."""
    out = {}
    by_team = collections.defaultdict(list)
    for gid, r in G.items():
        s, w = int(r["season"]), int(r["week"])
        for side, o in (("away", "home"), ("home", "away")):
            by_team[(s, P.team(r[side + "_team"]))].append((w, r[side + "_qb_name"], r[side + "_coach"], r, P.team(r[o + "_team"])))
    for (s, t), L in by_team.items():
        L.sort(key=lambda x: x[0])
        first_coach = L[0][2]; prev_qb = None
        for w, qb, coach, r, opp in L:
            try:
                wind = float(r["wind"]) if r["wind"] not in ("", "NA") else None
            except ValueError:
                wind = None
            try:
                temp = float(r["temp"]) if r["temp"] not in ("", "NA") else None
            except ValueError:
                temp = None
            outdoor = r["roof"] in ("outdoors", "open")
            out[(s, w, t)] = {"backup_qb": bool(prev_qb and qb and qb != prev_qb), "interim_coach": bool(coach and coach != first_coach),
                              "wind15": bool(outdoor and wind is not None and wind >= 15), "cold25": bool(outdoor and temp is not None and temp <= 25),
                              "opp": opp, "game_id": r["game_id"]}
            prev_qb = qb or prev_qb
    return out


def snap_usage(data_dir, stakes, ctx):
    """Part A."""
    rows = []
    for y in range(2021, 2027):
        p = f"{data_dir}/nfl/snap_counts_{y}.csv"
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p)):
            if r["game_type"] != "REG" or r["position"] not in ("QB", "RB", "WR", "TE"):
                continue
            rows.append((y, int(r["week"]), P.team(r["team"]), C.norm(r["player"]), r["position"], float(r["offense_pct"] or 0)))
    by_player = collections.defaultdict(dict)
    team_weeks = collections.defaultdict(set)
    for y, w, t, n, pos, pct in rows:
        by_player[(y, t, n)][w] = pct; team_weeks[(y, t)].add(w)
    agg = collections.defaultdict(lambda: [0, 0.0, 0])   # n starters, sum ratio, n under half
    examples = collections.defaultdict(list)
    for (y, t, n), wk in by_player.items():
        tw = sorted(team_weeks[(y, t)])
        for i, w in enumerate(tw):
            if i < 4:
                continue
            prior = [wk.get(x, 0.0) for x in tw[i - 4:i]]
            base = sum(prior) / 4
            if base < 0.70:
                continue
            now = wk.get(w, 0.0)
            st = ((stakes.get(str(y)) or {}).get(str(w)) or {}).get(t, {}).get("status")
            if not st:
                continue
            ratio = now / base
            for key in (("status", st), ("status_wk18" if w == 18 else "status_wk4_17", st)):
                a = agg[key]; a[0] += 1; a[1] += ratio; a[2] += now < 0.5 * base
            if st == "locked" and now < 0.5 * base:
                examples[(y, w, t)].append(n)
    out = {}
    for (kind, st), (n, s, u) in sorted(agg.items()):
        out.setdefault(kind, {})[st] = {"starter_games": n, "snap_share_vs_usual": round(s / n, 3), "under_half_usual": round(u / n, 3)}
    out["locked_examples"] = {f"{y} wk{w} {t}": len(v) for (y, w, t), v in sorted(examples.items())}
    return out


def model_rows(data_dir, hist):
    H = json.load(open(f"{data_dir}/r23_history.json"))
    rows = []
    for s, w, g, t, name, st, pred, act in H["rows"]:
        if st not in FAMILY or pred is None or act is None:
            continue
        c = C.center(pred, C.recent(hist, name, st, s, w))
        rows.append((s, w, P.team(t), name, st, c, float(act)))
    gl = f"{data_dir}/w16_grades_lines.csv"
    if os.path.exists(gl):
        for r in csv.DictReader(open(gl)):
            if r["stat"] not in FAMILY or not r.get("prediction") or not r.get("actual"):
                continue
            c = C.center(float(r["prediction"]), C.recent(hist, r["player"], r["stat"], 2026, 16))
            rows.append((2026, 16, P.team(r["team"]), r["player"], r["stat"], c, float(r["actual"])))
    return rows


def factor_table(rows, stakes, ctx, seasons):
    acc = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])   # n, sum z, sum z^2, sum act, sum c
    for s, w, t, name, st, c, act in rows:
        if s not in seasons or c <= 0:
            continue
        rec = ((stakes.get(str(s)) or {}).get(str(w)) or {}).get(t)
        cx = ctx.get((s, w, t)) or {}
        if not rec:
            continue
        z = (act - c) / C.scale(c)
        opp = ((stakes.get(str(s)) or {}).get(str(w)) or {}).get(cx.get("opp"), {}).get("status")
        keys = [("status", rec["status"]), ("status x family", f"{rec['status']} {FAMILY[st]}"), ("opponent status", opp or "?"),
                ("week", "18" if w == 18 else "17" if w == 17 else "4-16")]
        if w == 18:
            keys.append(("week 18 status", rec["status"]))
        for f in ("backup_qb", "interim_coach", "wind15", "cold25"):
            keys.append((f, "yes" if cx.get(f) else "no"))
            if cx.get(f):
                keys.append((f + " x family", FAMILY[st]))
        keys.append(("all", "all"))
        for k in keys:
            a = acc[k]; a[0] += 1; a[1] += z; a[2] += z * z; a[3] += act; a[4] += c
    out = collections.defaultdict(dict)
    for (kind, v), (n, sz, sz2, sa, sc) in sorted(acc.items()):
        m = sz / n; sd = math.sqrt(max(sz2 / n - m * m, 1e-9))
        out[kind][v] = {"n": n, "mean_z": round(m, 3), "t": round(m / (sd / math.sqrt(n)), 2), "actual_vs_center": round(sa / sc, 3)}
    return dict(out)


def grid(c, st):
    s = STEP.get(st, 1); lo = max(s, math.floor(0.3 * c / s) * s); hi = 2 * c + s
    return list(range(int(lo), int(hi) + 1, s)) or [max(1, round(c))]


def usage_cuts(rows):
    """Per stat, the center at the bottom third of every row (2022-2026): below it a player is a low-usage player."""
    cs = collections.defaultdict(list)
    for r in rows:
        cs[r[4]].append(r[5])
    return {st: sorted(v)[len(v) // 3] for st, v in cs.items()}


def walk_forward(rows, stakes, hist_table_rows, by_usage=False, season=2026, variants=("none", "fit 2026 only", "fit all seasons")):
    """Part C. Returns per variant Brier and tier hit rates on 2026 weeks 5-16, all rows and rows on non-'alive' teams.
    by_usage: the multiplier is per (status, stat family, usage level) instead of per (status, stat family)."""
    cuts = usage_cuts(rows)

    def grpkey(stt, st, c):
        return (stt, FAMILY[st] + ((" low" if c < cuts[st] else " high") if by_usage else ""))
    def status(s, w, t):
        return (((stakes.get(str(s)) or {}).get(str(w)) or {}).get(t) or {}).get("status")
    # spread table (as live): R23 residual rows before the test week, every season
    tab = collections.defaultdict(list)
    for s, w, t, n, st, c, act in hist_table_rows:
        tab[st].append((s, w, c, (act - c) / C.scale(c), 0.5 / C.scale(c)))
    tab = {st: np.array(v) for st, v in tab.items()}
    tests = [r for r in rows if r[0] == season and r[1] >= 5]
    res = {v: collections.defaultdict(lambda: [0.0, 0]) for v in variants}
    tiers = {v: collections.defaultdict(lambda: [0, 0, 0.0]) for v in variants}
    mults = {}
    for W in sorted({r[1] for r in tests}):
        for vname, pool in (("fit 2026 only", [r for r in rows if r[0] == season and r[1] < W]),
                            ("fit all seasons", [r for r in rows if (r[0], r[1]) < (season, W)])):
            if vname not in variants:
                continue
            base = collections.defaultdict(lambda: [0.0, 0.0]); grp = collections.defaultdict(lambda: [0.0, 0.0, 0])
            for s, w, t, n, st, c, act in pool:
                stt = status(s, w, t)
                if not stt:
                    continue
                f = grpkey("alive", st, c)[1]
                b = base[f]; b[0] += act; b[1] += c
                g = grp[(stt, f)]; g[0] += act; g[1] += c; g[2] += 1
            m = {}
            for (stt, f), (sa, sc, n) in grp.items():
                if stt == "alive" or sc <= 0:
                    continue
                rel = (sa / sc) / (base[f][0] / base[f][1])
                m[(stt, f)] = 1 + (rel - 1) * n / (n + SHRINK)
            mults[(vname, W)] = m
        for s, w, t, n, st, c, act in tests:
            if w != W or st not in tab:
                continue
            A = tab[st]; msk = (A[:, 0] < season) | ((A[:, 0] == season) & (A[:, 1] < W))
            if msk.sum() < C.MIN_GRADED:
                continue
            lcs = np.log(np.maximum(A[msk, 2], 0) + 1); lo = A[msk, 3] - A[msk, 4]; hi = A[msk, 3] + A[msk, 4]
            stt = status(s, w, t)
            for vname in variants:
                k = 1.0 if vname == "none" else mults[(vname, W)].get(grpkey(stt, st, c), 1.0)
                cc = c * k
                wts = np.exp(-np.abs(lcs - math.log(max(cc, 0) + 1)) / C.KERNEL); den = wts.sum()
                for x in grid(c, st):   # same strikes for every variant
                    cut = (x - 0.5 - cc) / C.scale(cc)
                    f = np.where(cut <= lo, 1.0, np.where(cut >= hi, 0.0, (hi - cut) / (hi - lo)))
                    p = min(0.99, max(0.01, (float((wts * f).sum()) + 0.5) / (den + 1)))
                    y = 1 if act >= x else 0
                    for scope in ("all", "stakes teams" if stt != "alive" else None, stt):
                        if scope:
                            r = res[vname][scope]; r[0] += (p - y) ** 2; r[1] += 1
                    for q, hit, side in ((p, y, "over"), (1 - p, 1 - y, "under")):
                        for nm, a, b in BUCKETS:
                            if a <= q < b:
                                late = "wk13+" if W >= 13 else "wk5-12"
                                for scope in ("all", "stakes teams" if stt != "alive" else None, stt, f"{stt} {side}",
                                              f"pool {late}", f"pool {late} kept by rules v1" if keep_leg(stt, W, side, q) else None,
                                              f"pool {late} kept by rules v1 + out rule" if keep_leg(stt, W, side, q, True) else None):
                                    if scope:
                                        tt = tiers[vname][(scope, nm)]; tt[0] += 1; tt[1] += hit; tt[2] += q
    out = {}
    for v in variants:
        out[v] = {"brier": {k: {"brier": round(a / b, 4), "n": b} for k, (a, b) in sorted(res[v].items())},
                  "tiers": {f"{sc} {nm}": {"n": n, "hit": round(h / n, 3), "model": round(e / n, 3)}
                            for (sc, nm), (n, h, e) in sorted(tiers[v].items())}}
    if mults:
        last = max(W for _, W in mults)
        out["multipliers_last_week"] = {v: {f"{k[0]} {k[1]}": round(x, 3) for k, x in sorted(mults[(v, last)].items())}
                                        for v in variants if v != "none"}
    return out


def usage_level_table(rows, stakes):
    """Mean z and actual/center by era (2022-2025, 2026), usage level (bottom third of centers = low) and stakes status."""
    cuts = usage_cuts(rows)
    acc = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])
    for s, w, t, n, st, c, act in rows:
        rec = ((stakes.get(str(s)) or {}).get(str(w)) or {}).get(t)
        if not rec or c <= 0:
            continue
        z = (act - c) / C.scale(c)
        a = acc[("2026" if s == 2026 else "2022-2025", "low" if c < cuts[st] else "high", rec["status"])]
        a[0] += 1; a[1] += z; a[2] += z * z; a[3] += act; a[4] += c
    out = {}
    for (era, lvl, stt), (n, sz, sz2, sa, sc) in sorted(acc.items()):
        m = sz / n; sd = math.sqrt(max(sz2 / n - m * m, 1e-9))
        out[f"{era} {lvl} {stt}"] = {"n": n, "mean_z": round(m, 3), "t": round(m / (sd / math.sqrt(n)), 2), "actual_vs_center": round(sa / sc, 3)}
    return out


def biggest_misses(rows, stakes, ctx, season=2026, top=12):
    out = []
    for s, w, t, n, st, c, act in rows:
        if s != season:
            continue
        rec = ((stakes.get(str(s)) or {}).get(str(w)) or {}).get(t)
        if not rec or rec["status"] == "alive" or c <= 0:
            continue
        out.append((abs(act - c) / C.scale(c), w, t, rec["status"], n, st, round(c, 1), act, (ctx.get((s, w, t)) or {}).get("backup_qb")))
    out.sort(reverse=True)
    return [{"week": w, "team": t, "status": stt, "player": n, "stat": st, "center": c, "actual": a, "backup_qb": bq}
            for _, w, t, stt, n, st, c, a, bq in out[:top]]


def main(data_dir):
    G = read_games(f"{data_dir}/nfl/games.csv")
    ctx = team_game_context(G)
    stakes = json.load(open(f"{data_dir}/stakes_2021_2026.json"))
    hist = C.load_history([open(f"{data_dir}/nfl/stats_player_week_{y}.csv").read() for y in range(2021, 2027)])
    rows = model_rows(data_dir, hist)
    out = {"version": VERSION, "stakes_version": P.VERSION,
           "status_counts": {s: {w: dict(collections.Counter(r["status"] for r in v.values())) for w, v in sorted(ws.items(), key=lambda x: int(x[0])) if int(w) >= 12}
                             for s, ws in stakes.items()},
           "A_snap_usage": snap_usage(data_dir, stakes, ctx),
           "B_model_misses_2022_2025": factor_table(rows, stakes, ctx, {2022, 2023, 2024, 2025}),
           "B_model_misses_2026": factor_table(rows, stakes, ctx, {2026}),
           "C_walk_forward_2026": walk_forward(rows, stakes, [r for r in rows if not (r[0] == 2026 and r[1] == 16)]),
           "C_walk_forward_2026_by_usage": walk_forward(rows, stakes, [r for r in rows if not (r[0] == 2026 and r[1] == 16)], by_usage=True),
           "B_usage_level": usage_level_table(rows, stakes),
           "misses_2026_stakes_teams": biggest_misses(rows, stakes, ctx)}
    # Part D: the Quick slip stakes rules (keep_leg) on every season's late weeks, no fitting: hit vs model chance by tier,
    # every leg vs the legs the rules keep. Also the tiers by status and side per season (the evidence behind the rules).
    out["D_rules_by_season"] = {}; out["D_status_side_by_season"] = {}
    for s_ in (2023, 2024, 2025, 2026):
        tab_rows = rows if s_ < 2026 else [r for r in rows if not (r[0] == 2026 and r[1] == 16)]
        t = out["C_walk_forward_2026"]["none"]["tiers"] if s_ == 2026 else walk_forward(rows, stakes, tab_rows, season=s_, variants=("none",))["none"]["tiers"]
        out["D_rules_by_season"][s_] = {k: v for k, v in t.items() if k.startswith("pool")}
        out["D_status_side_by_season"][s_] = {k: v for k, v in t.items() if k.split()[0] in STATUSES}
    print(json.dumps(out, indent=1, default=float))
    return out


if __name__ == "__main__":
    main(sys.argv[1])
