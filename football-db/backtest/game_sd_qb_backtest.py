#!/usr/bin/env python3
"""FIB-34 walk-forward backtest: add QB volatility features to the per-game total and margin widths.

Compared with what is CURRENTLY shipped (FIB-33): totals = per-game shape (log total, dome, wind15, |margin|/7);
margin/winner = flat. Same harness, pre-game means and test seasons as game_sd_backtest.py (fit only on earlier seasons).

QB features per team-game, built only from games BEFORE this one (football data only):
  qb_vol   ln(shrunk SD of team points in the starter's earlier starts / league SD); empirical-Bayes shrink
           var = (n*s^2 + K*L^2)/(n+K), K=8, last 16 starts
  new_qb   starter has < 3 earlier starts in the db (first start / backup / rookie proxy)
  qb_chg   starter differs from the team's previous game starter
  qb_q     starter was Questionable or Doubtful on that week's final injury report
Game features = both teams combined: mean qb_vol, count new_qb, count qb_chg, count qb_q.
Note: the starter is the listed game starter (games.*_qb_id); in production it is the projected starter from the QB notes.
"""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_sd_backtest as B

K_SHRINK, WIN = 8.0, 16
QB_FEATS = ["qb_vol", "new_qb", "qb_chg", "qb_q"]


def qb_features(con, g):
    """{game_id: dict(qb_vol, new_qb, qb_chg, qb_q, home/away detail)} walk-forward over games g (chronological)."""
    qb = {r[0]: (r[1], r[2], r[3], r[4]) for r in con.execute(
        "select game_id, home_qb_id, away_qb_id, home_qb_name, away_qb_name from games").fetchall()}
    q = set()
    for s, w, gid in con.execute("""select cast(season as int), cast(week as int), gsis_id from injuries
                                     where position = 'QB' and report_status in ('Questionable','Doubtful')""").fetchall():
        q.add((s, w, gid))
    hist, last_starter, allpts = {}, {}, []
    out = {}
    for r in g.itertuples():
        hq, aq, hn, an = qb.get(r.game_id, (None, None, None, None))
        L = float(np.std(allpts[-3000:])) if len(allpts) > 200 else 10.0
        det = {}
        for side, team, qid, name in (("home", r.home_team, hq, hn), ("away", r.away_team, aq, an)):
            pts = hist.get(qid, [])[-WIN:] if qid else []
            n = len(pts)
            s2 = float(np.var(pts, ddof=1)) if n >= 2 else L * L
            var = (n * s2 + K_SHRINK * L * L) / (n + K_SHRINK)
            det[side] = {"team": team, "qb": name, "starts": len(hist.get(qid, [])) if qid else 0,
                         "vol": math.log(math.sqrt(var) / L), "new": 1.0 if (not qid or len(hist.get(qid, [])) < 3) else 0.0,
                         "chg": 1.0 if (team in last_starter and last_starter[team] != qid) else 0.0,
                         "q": 1.0 if qid and (int(r.season), int(r.week), qid) in q else 0.0}
        out[r.game_id] = {"qb_vol": (det["home"]["vol"] + det["away"]["vol"]) / 2,
                          "new_qb": det["home"]["new"] + det["away"]["new"],
                          "qb_chg": det["home"]["chg"] + det["away"]["chg"],
                          "qb_q": det["home"]["q"] + det["away"]["q"], "detail": det}
        for qid, team, p in ((hq, r.home_team, r.home_score), (aq, r.away_team, r.away_score)):
            if qid:
                hist.setdefault(qid, []).append(float(p))
                last_starter[team] = qid
            allpts.append(float(p))
    return out


def X_of(rows, kind, with_qb):
    base = B.feats(rows, 0.0, 1.0) if kind == "total" else np.ones((len(rows), 1))
    if not with_qb:
        return base
    extra = np.array([[r["qb"][f] for f in QB_FEATS] for r in rows])
    return np.hstack([base, extra])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("FDB", "/workspace/football-db/football.duckdb"))
    ap.add_argument("--out-json"); ap.add_argument("--out-report"); ap.add_argument("--first-test", type=int, default=2015)
    a = ap.parse_args()
    import duckdb
    con = duckdb.connect(a.db, read_only=True)
    g, tg = B.load(con)
    qf = qb_features(con, g)
    allrows = B.build_rows(g, tg)
    for r in allrows:
        r["qb"] = qf[r["game_id"]]
    rows = [r for r in allrows if r["season"] >= 2006 and not r["early"]]
    seasons = sorted({r["season"] for r in rows})
    agg = {k: {"cur": [], "qb": []} for k in ("total", "margin")}
    for S in [s for s in seasons if s >= a.first_test]:
        tr = [r for r in rows if r["season"] < S]; te = [r for r in rows if r["season"] == S]
        for k, mk in (("total", "mu_total"), ("margin", "mu_margin")):
            ytr = np.array([r[k] - r[mk] for r in tr]); mu = np.array([r[mk] for r in te]); act = np.array([r[k] for r in te])
            if k == "total":
                sd_c = np.exp(X_of(te, k, False) @ B.fit(X_of(tr, k, False), ytr))
            else:
                sd_c = np.full(len(te), B.fit_flat(ytr))
            sd_q = np.exp(X_of(te, k, True) @ B.fit(X_of(tr, k, True), ytr))
            agg[k]["cur"].append((len(te), B.scores(mu, sd_c, act, k))); agg[k]["qb"].append((len(te), B.scores(mu, sd_q, act, k)))

    def wavg(lst, key):
        n = sum(x[0] for x in lst if key in x[1]); return sum(x[0] * x[1][key] for x in lst if key in x[1]) / n

    # real 2026 graded predictions: shape fit on <=2025, level from graded weeks before (as production)
    real = con.execute("""select game_id, week, arg_max(pred_total, k) pt, arg_max(actual_total, k) act_t,
                                 arg_max(pred_home_margin, k) pm, arg_max(actual_home_margin, k) am
                          from (select *, (cast(model_version like '%_post_inactives' as integer) * 1e12 + epoch(graded_at_et)) k
                                from prediction_grades) where kind='game' and not coalesce(is_test,false)
                            and pred_total is not null and actual_total is not null group by 1,2 order by 2""").fetchdf()
    byid = {r["game_id"]: r for r in allrows}
    tr = [r for r in rows if r["season"] < 2026]
    real_res = {}
    for k, mk, pc, ac, lvl0 in (("total", "mu_total", "pt", "act_t", 13.7), ("margin", "mu_margin", "pm", "am", 13.5)):
        ytr = np.array([r[k] - r[mk] for r in tr])
        fits = {w: B.fit(X_of(tr, k, w), ytr) for w in (False, True)}
        sm = {w: float(np.mean(np.exp(X_of(tr, k, w) @ fits[w] - fits[w][0]))) for w in fits}
        mus, acts, sc, sq = [], [], [], []
        for r in real.itertuples():
            h = byid.get(r.game_id)
            if h is None:
                continue
            prior = real[real.week < r.week]
            lvl = float(np.std(prior["act_t"] - prior["pt"])) if (k == "total" and len(prior) >= 8) else lvl0
            hh = dict(h); hh["mu_total"] = float(r.pt); hh["mu_margin"] = float(r.pm)
            xc, xq = X_of([hh], k, False)[0], X_of([hh], k, True)[0]
            c = lvl * math.exp(xc @ fits[False] - fits[False][0]) / sm[False] if k == "total" else lvl
            mus.append(getattr(r, pc)); acts.append(getattr(r, ac)); sc.append(c)
            sq.append(lvl * math.exp(xq @ fits[True] - fits[True][0]) / sm[True])
        mus, acts, sc, sq = map(np.array, (mus, acts, sc, sq))
        real_res[k] = {"n": len(mus), "cur": B.scores(mus, sc, acts, k), "qb": B.scores(mus, sq, acts, k)}

    # final all-season fit (used only if shipped)
    final = {}
    for k, mk in (("total", "mu_total"), ("margin", "mu_margin")):
        y = np.array([r[k] - r[mk] for r in rows]); X = X_of(rows, k, True); b = B.fit(X, y)
        final[k] = {"b": [float(v) for v in b], "shape_mean": float(np.mean(np.exp(X @ b - b[0])))}
    res = {k: {m: [wavg(agg[k]["cur"], m), wavg(agg[k]["qb"], m)] for m in agg[k]["cur"][0][1]} for k in agg}
    ship = {"total": res["total"]["nll"][1] < res["total"]["nll"][0],
            "margin": res["margin"]["nll"][1] < res["margin"]["nll"][0] and res["margin"]["win_brier"][1] <= res["margin"]["win_brier"][0]}
    L = ["# FIB-34 QB volatility backtest (walk-forward, football data only)", "", __doc__.strip(), "",
         f"Rule: ship a width only if it beats CURRENT out of sample on NLL and (margin) does not worsen winner Brier. Result: total={'SHIP' if ship['total'] else 'NO SHIP'}, margin={'SHIP' if ship['margin'] else 'NO SHIP'}.", ""]
    for k in ("total", "margin"):
        L += [f"## {k} ({sum(x[0] for x in agg[k]['cur'])} test games, {a.first_test}-{seasons[-1]})", "",
              f"| metric | current ({'FIB-33 per-game' if k == 'total' else 'flat'}) | + QB features |", "|---|---|---|"]
        for m, (c, q_) in res[k].items():
            L.append(f"| {m} | {c:.5f} | {q_:.5f} |")
        L.append("")
    L += ["## 2026 real graded predictions", "", "| line | n | metric | current | + QB |", "|---|---|---|---|---|"]
    for k, v in real_res.items():
        for m in v["cur"]:
            L.append(f"| {k} | {v['n']} | {m} | {v['cur'][m]:.5f} | {v['qb'][m]:.5f} |")
    L += ["", "## All-season fit with QB features (coefficients: intercept, base..., " + ", ".join(QB_FEATS) + ")", "", "```", json.dumps(final, indent=1), "```", ""]
    rep = "\n".join(L); print(rep)
    if a.out_report:
        open(a.out_report, "w").write(rep)
    if a.out_json:
        json.dump({"oos": res, "real_2026": real_res, "final": final, "ship": ship, "qb_feats": QB_FEATS, "k_shrink": K_SHRINK, "window": WIN}, open(a.out_json, "w"), indent=1)


if __name__ == "__main__":
    sys.exit(main())
