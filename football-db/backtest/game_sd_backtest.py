#!/usr/bin/env python3
"""FIB-33 walk-forward backtest: per-game uncertainty (SD) for game total and margin vs one flat SD.

Football data only (games scores, roof, wind, team_game plays). No betting lines, no prices.
Walk-forward: the pre-game mean for every game uses only games played before it; SD coefficients for test
season S are fit only on seasons before S. 2026 is also scored on our REAL graded predictions
(prediction_grades kind='game'), with the shape fit on 2006-2025 and the level from graded weeks before each week.

Usage: python3 football-db/backtest/game_sd_backtest.py --db /workspace/football-db/football.duckdb \
         --out-coef dashboard/game_sd_coef.json --out-report docs/audit/GAME-SD-BACKTEST.md
"""
import argparse, json, math, os, sys
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm

FEATS = ["log_total", "dome", "wind15", "abs_margin7"]  # pace z (combined plays) was ~0 (b=0.002) in the first fit and is dropped


def load(con):
    g = con.execute("""select game_id, season, week, gameday, away_team, home_team, away_score, home_score, roof, wind
                       from games where game_type='REG' and home_score is not null and season >= 2005
                       order by gameday, game_id""").fetchdf()
    tg = con.execute("select game_id, team, plays from team_game").fetchdf()
    return g, tg


def build_rows(g, tg, lam=0.12, prior=22.0, hfa=1.5):
    """Walk-forward EW means per team (points for / against, plays). Season start regresses 1/3 to league mean."""
    plays = {(r.game_id, r.team): r.plays for r in tg.itertuples()}
    st = {}
    last_season = {}
    lg_plays = []
    rows = []
    for r in g.itertuples():
        for t in (r.home_team, r.away_team):
            if t not in st:
                st[t] = {"pf": prior, "pa": prior, "pl": 63.0, "n": 0}
            if last_season.get(t) not in (None, r.season):
                s = st[t]
                s["pf"] = s["pf"] * 2 / 3 + prior / 3
                s["pa"] = s["pa"] * 2 / 3 + prior / 3
                s["n"] = 0
            last_season[t] = r.season
        h, a = st[r.home_team], st[r.away_team]
        mu_h = (h["pf"] + a["pa"]) / 2 + hfa / 2
        mu_a = (a["pf"] + h["pa"]) / 2 - hfa / 2
        pace = h["pl"] + a["pl"]
        roof = str(r.roof or "").lower()
        dome = 1.0 if roof in ("dome", "closed") else 0.0
        try:
            w = float(r.wind)
            w = 0.0 if math.isnan(w) else w
        except (TypeError, ValueError):
            w = 0.0
        rows.append(dict(game_id=r.game_id, season=int(r.season), week=int(r.week), mu_total=mu_h + mu_a,
                         mu_margin=mu_h - mu_a, pace=pace, dome=dome, wind=0 if dome else float(w),
                         total=float(r.home_score + r.away_score), margin=float(r.home_score - r.away_score),
                         early=min(h["n"], a["n"]) < 3))
        for t, s, pf, pa in ((r.home_team, h, r.home_score, r.away_score), (r.away_team, a, r.away_score, r.home_score)):
            s["pf"] += lam * (pf - s["pf"]); s["pa"] += lam * (pa - s["pa"]); s["n"] += 1
            p = plays.get((r.game_id, t))
            try:
                p = float(p)
            except (TypeError, ValueError):
                p = float("nan")
            if not math.isnan(p):
                s["pl"] += lam * (p - s["pl"])
    return rows


def feats(rows, pace_mu, pace_sd):
    X = np.array([[1.0, math.log(max(r["mu_total"], 20) / 44.0), r["dome"], 1.0 if r["wind"] >= 15 else 0.0,
                   abs(r["mu_margin"]) / 7.0] for r in rows])
    return X


def fit(X, y):
    def nll(b):
        ls = X @ b
        return np.sum(ls + 0.5 * (y / np.exp(ls)) ** 2) + 0.5 * np.sum(b[1:] ** 2) * 1.0  # light ridge
    b0 = np.zeros(X.shape[1]); b0[0] = math.log(np.std(y))
    return minimize(nll, b0, method="BFGS").x


def fit_flat(y):
    return float(np.sqrt(np.mean(y ** 2)))


def scores(mu, sd, actual, kind):
    """Continuous log score, Brier/logloss over a strike grid, winner, and interval coverage."""
    out = {}
    z = (actual - mu) / sd
    out["nll"] = float(np.mean(np.log(sd) + 0.5 * z ** 2 + 0.5 * math.log(2 * math.pi)))
    pit = norm.cdf(z)
    out["cov50"] = float(np.mean((pit > 0.25) & (pit < 0.75)))
    out["cov80"] = float(np.mean((pit > 0.10) & (pit < 0.90)))
    briers, lls = [], []
    if kind == "total":
        offs = np.arange(-10, 11)  # whole-number strikes N = round(mu)+k; event actual >= N
        for k in offs:
            N = np.round(mu) + k
            p = np.clip(1 - norm.cdf(((N - 0.5) - mu) / sd), 0.01, 0.99)
            o = (actual >= N).astype(float)
            briers.append(np.mean((p - o) ** 2)); lls.append(-np.mean(o * np.log(p) + (1 - o) * np.log(1 - p)))
    else:
        offs = np.arange(-10, 11)  # half-point strikes s = floor(mu)+0.5+k; event home margin > s
        for k in offs:
            s = np.floor(mu) + 0.5 + k
            p = np.clip(1 - norm.cdf((s - mu) / sd), 0.01, 0.99)
            o = (actual > s).astype(float)
            briers.append(np.mean((p - o) ** 2)); lls.append(-np.mean(o * np.log(p) + (1 - o) * np.log(1 - p)))
        keep = actual != 0
        p = np.clip(norm.cdf(mu[keep] / sd[keep]), 0.01, 0.99); o = (actual[keep] > 0).astype(float)
        out["win_brier"] = float(np.mean((p - o) ** 2))
        out["win_logloss"] = float(-np.mean(o * np.log(p) + (1 - o) * np.log(1 - p)))
    out["strike_brier"] = float(np.mean(briers)); out["strike_logloss"] = float(np.mean(lls))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("FDB", "/workspace/football-db/football.duckdb"))
    ap.add_argument("--out-coef")
    ap.add_argument("--out-report")
    ap.add_argument("--first-test", type=int, default=2015)
    a = ap.parse_args()
    import duckdb
    con = duckdb.connect(a.db, read_only=True)
    g, tg = load(con)
    rows = [r for r in build_rows(g, tg) if r["season"] >= 2006 and not r["early"]]
    seasons = sorted({r["season"] for r in rows})
    agg = {k: {"flat": [], "game": []} for k in ("total", "margin")}
    per_season = []
    for S in [s for s in seasons if s >= a.first_test]:
        tr = [r for r in rows if r["season"] < S]; te = [r for r in rows if r["season"] == S]
        pm, ps = np.mean([r["pace"] for r in tr]), np.std([r["pace"] for r in tr])
        Xtr, Xte = feats(tr, pm, ps), feats(te, pm, ps)
        line = {"season": S, "n": len(te)}
        for k, mk in (("total", "mu_total"), ("margin", "mu_margin")):
            ytr = np.array([r[k] - r[mk] for r in tr]); mu = np.array([r[mk] for r in te]); act = np.array([r[k] for r in te])
            b = fit(Xtr, ytr); sd_g = np.exp(Xte @ b); sd_f = np.full(len(te), fit_flat(ytr))
            f, gg = scores(mu, sd_f, act, k), scores(mu, sd_g, act, k)
            agg[k]["flat"].append((len(te), f)); agg[k]["game"].append((len(te), gg))
            line[k] = (f, gg)
        per_season.append(line)

    def wavg(lst, key):
        n = sum(x[0] for x in lst if key in x[1]); return sum(x[0] * x[1][key] for x in lst if key in x[1]) / n if n else None

    # Final production fit on every season (2006-2025 and 2026 so far); production normalises the shape to mean 1.
    pm, ps = np.mean([r["pace"] for r in rows]), np.std([r["pace"] for r in rows])
    X = feats(rows, pm, ps)
    coef = {"features": ["intercept"] + FEATS, "pace_mean": float(pm), "pace_sd": float(ps),
            "fit_seasons": [seasons[0], seasons[-1]], "n_games": len(rows)}
    for k, mk in (("total", "mu_total"), ("margin", "mu_margin")):
        y = np.array([r[k] - r[mk] for r in rows]); b = fit(X, y)
        shape = np.exp(X @ b - b[0]); coef[k] = {"b": [float(v) for v in b], "shape_mean": float(np.mean(shape)),
                                                  "flat_sd_baseline": fit_flat(y)}

    # 2026 on our REAL graded predictions: level = flat graded SD from weeks before (as production), shape from <=2025.
    real = con.execute("""select game_id, season, week, arg_max(pred_total, k) pt, arg_max(actual_total, k) act_t,
                                 arg_max(pred_home_margin, k) pm, arg_max(actual_home_margin, k) am
                          from (select *, (cast(model_version like '%_post_inactives' as integer) * 1e12 + epoch(graded_at_et)) k
                                from prediction_grades) where kind='game' and not coalesce(is_test,false)
                            and pred_total is not null and actual_total is not null group by 1,2,3 order by 3""").fetchdf()
    byid = {r["game_id"]: r for r in build_rows(g, tg)}
    tr = [r for r in rows if r["season"] < 2026]
    pm2, ps2 = np.mean([r["pace"] for r in tr]), np.std([r["pace"] for r in tr])
    Xtr = feats(tr, pm2, ps2)
    bt = {k: fit(Xtr, np.array([r[k] - r[mk] for r in tr])) for k, mk in (("total", "mu_total"), ("margin", "mu_margin"))}
    sm = {k: float(np.mean(np.exp(Xtr @ bt[k] - bt[k][0]))) for k in bt}
    real_res = {}
    for k, pc, ac, lvl0 in (("total", "pt", "act_t", 13.7), ("margin", "pm", "am", 13.5)):
        mus, acts, sdf, sdg = [], [], [], []
        for r in real.itertuples():
            h = byid.get(r.game_id)
            if h is None:
                continue
            prior = real[real.week < r.week]
            lvl = lvl0
            if k == "total" and len(prior) >= 8:
                lvl = float(np.std(prior["act_t"] - prior["pt"]))
            hh = dict(h); hh["mu_total"] = float(r.pt); hh["mu_margin"] = float(r.pm)
            x = feats([hh], pm2, ps2)[0]
            mus.append(getattr(r, pc)); acts.append(getattr(r, ac)); sdf.append(lvl)
            sdg.append(lvl * math.exp(x @ bt[k] - bt[k][0]) / sm[k])
        mus, acts, sdf, sdg = map(np.array, (mus, acts, sdf, sdg))
        real_res[k] = {"n": len(mus), "flat": scores(mus, sdf, acts, k), "game": scores(mus, sdg, acts, k)}

    L = ["# FIB-33 game-line SD backtest (walk-forward, football data only)", "",
         "Pre-game mean: walk-forward exponentially weighted team points for/against (no betting lines). Per-game SD:",
         "log SD = b0 + b1 log(projected total/44) + b2 dome + b3 wind>=15 mph + b4 |projected margin|/7 (pace z was tried first: b=0.002, dropped).",
         f"Test seasons {a.first_test}-{seasons[-1]}, each fit only on earlier seasons. Lower is better for NLL, Brier and log loss; coverage targets 50% and 80%.", ""]
    for k in ("total", "margin"):
        L += [f"## {k} (pooled {sum(x[0] for x in agg[k]['flat'])} games)", "",
              "| metric | flat SD | per-game SD |", "|---|---|---|"]
        keys = ["nll", "strike_brier", "strike_logloss", "cov50", "cov80"] + (["win_brier", "win_logloss"] if k == "margin" else [])
        for m in keys:
            L.append(f"| {m} | {wavg(agg[k]['flat'], m):.5f} | {wavg(agg[k]['game'], m):.5f} |")
        L.append("")
    L += ["## Per season (NLL flat / per-game)", "", "| season | n | total | margin |", "|---|---|---|---|"]
    for ln in per_season:
        L.append(f"| {ln['season']} | {ln['n']} | {ln['total'][0]['nll']:.4f} / {ln['total'][1]['nll']:.4f} | {ln['margin'][0]['nll']:.4f} / {ln['margin'][1]['nll']:.4f} |")
    L += ["", "## 2026 on our real graded predictions (shape fit on 2006-2025; level = graded SD from earlier weeks)", "",
          "| line | n | metric | flat | per-game |", "|---|---|---|---|---|"]
    for k, v in real_res.items():
        for m in v["flat"]:
            L.append(f"| {k} | {v['n']} | {m} | {v['flat'][m]:.5f} | {v['game'][m]:.5f} |")
    L += ["", "## Final coefficients (all seasons)", "", "```", json.dumps(coef, indent=1), "```", ""]
    rep = "\n".join(L)
    print(rep)
    coef["backtest"] = {k: {m: [wavg(agg[k]["flat"], m), wavg(agg[k]["game"], m)] for m in agg[k]["flat"][0][1]} for k in agg}
    coef["backtest_real_2026"] = real_res
    if a.out_coef:
        json.dump(coef, open(a.out_coef, "w"), indent=1)
    if a.out_report:
        os.makedirs(os.path.dirname(a.out_report), exist_ok=True)
        open(a.out_report, "w").write(rep)


if __name__ == "__main__":
    sys.exit(main())
