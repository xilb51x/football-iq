#!/usr/bin/env python3
"""export_slate.py - build dashboard/data/slate.json for the Football IQ dashboard (football-only; NO betting/line data).

Reads OUR frozen projections (DuckDB `predictions` view: floor / prediction / ceiling / anytime-TD prob per player line)
and OUR graded history (`prediction_grades`), and writes one JSON file the static dashboard loads.

Model probability per stat (walk-forward: only weeks BEFORE the exported week are used, no look-ahead):
  p_floor = share of graded lines with actual >= floor        (prediction_grades.floor_hit)
  p_pred  = share with actual >= prediction                   (prediction_grades.pred_hit)
  p_ceil  = share with actual >  ceiling                      (prediction_grades.above_ceiling)
Stats with fewer than --min-graded graded lines fall back to DEFAULTS (design targets of the published numbers).
The dashboard turns these three anchors into P(actual >= any number) - see probability() in app.js.

Usage (box):
  /usr/bin/python3 dashboard/export_slate.py                       # latest week with frozen lines, default DB ($FDB)
  /usr/bin/python3 dashboard/export_slate.py --week 11 --season 2026 --out dashboard/data/slate.json
Exit: 0 ok, 1 error (no lines, banned key, DB missing)."""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
from no_market_guard import banned  # noqa: E402

# Fallback anchors when a stat has too few graded lines. Floor = published conservative number (built to hit most of
# the time); prediction = model median; ceiling = tau .85 coverage (triplet_lib.py) -> ~15% land above it.
DEFAULTS = {"p_floor": 0.80, "p_pred": 0.50, "p_ceil": 0.15}
PLAYER_STATS = ["pass att", "completions", "pass yds", "pass TD", "INT", "rush att", "rush yds",
                "receptions", "rec yds", "rush+rec yds", "anytime TD"]


def keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from keys(v)


def calibration(con, season, week, min_graded):
    """Per-stat hit shares from graded live player lines in weeks before (season, week)."""
    try:
        rows = con.execute(
            """select stat, count(*) n, avg(floor_hit::double) pf, avg(pred_hit::double) pp, avg(above_ceiling::double) pc
               from prediction_grades
               where kind = 'line' and not coalesce(is_test, false) and player is not null
                 and floor_hit is not null and (season < ? or (season = ? and week < ?))
               group by stat""", [season, season, week]).fetchall()
    except Exception as e:  # table missing on a fresh DB -> defaults everywhere
        print(f"WARN calibration: {e}", file=sys.stderr)
        rows = []
    cal = {}
    for st in PLAYER_STATS:
        cal[st] = dict(DEFAULTS, n=0, source="default")
    for st, n, pf, pp, pc in rows:
        if st not in cal or n < min_graded or pf is None:
            continue
        # keep anchors ordered and away from 0/1 so the curve stays monotone and finite
        pf = min(max(pf, 0.55), 0.98)
        pp = min(max(pp if pp is not None else 0.5, 0.20), pf - 0.02)
        pc = min(max(pc if pc is not None else 0.15, 0.02), pp - 0.02)
        cal[st] = {"p_floor": round(pf, 4), "p_pred": round(pp, 4), "p_ceil": round(pc, 4), "n": int(n), "source": "graded"}
    return cal


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("FDB", "/workspace/football-db/football.duckdb"))
    ap.add_argument("--season", type=int)
    ap.add_argument("--week", type=int)
    ap.add_argument("--out", default=os.path.join(HERE, "data", "slate.json"))
    ap.add_argument("--min-graded", type=int, default=30)
    a = ap.parse_args()
    if not os.path.exists(a.db):
        print(f"EXPORT ERROR: DB not found: {a.db}", file=sys.stderr)
        return 1
    import duckdb
    con = duckdb.connect(a.db, read_only=True)

    if a.season is None or a.week is None:
        r = con.execute("select season, week from predictions order by season desc, week desc limit 1").fetchone()
        if not r:
            print("EXPORT ERROR: no frozen predictions", file=sys.stderr)
            return 1
        a.season = a.season or r[0]
        a.week = a.week or r[1]

    # latest freeze per game (a post-inactives re-freeze supersedes the first freeze)
    rows = con.execute(
        """with latest as (
             select game_id, arg_max(model_version, frozen_at_et) mv from predictions
             where season = ? and week = ? group by game_id)
           select p.line_id, p.game_id, p.model_version, p.frozen_at_et, p.kickoff_et, p.team, p.player, p.stat,
                  p.floor, p.prediction, p.ceiling, p.td_prob, p.lower_prob_flag, p.winner, p.margin, p.total, p.p_win
           from predictions p join latest l on p.game_id = l.game_id and p.model_version = l.mv
           where p.player is not null
           order by p.kickoff_et, p.game_id, p.team, p.player, p.stat""", [a.season, a.week]).fetchall()
    if not rows:
        print(f"EXPORT ERROR: no player lines for {a.season} week {a.week}", file=sys.stderr)
        return 1

    teams = {}
    try:
        for gid, at, ht in con.execute("select game_id, away_team, home_team from games where season = ? and week = ?",
                                       [a.season, a.week]).fetchall():
            teams[gid] = (at, ht)
    except Exception:
        pass

    games, lines = {}, []
    for (line_id, gid, mv, frozen, ko, team, player, stat, fl, pr, ce, tdp, lpf, win, mar, tot, pw) in rows:
        if stat not in PLAYER_STATS:
            continue
        if gid not in games:
            parts = gid.split("_")  # game_id = SEASON_WK_AWAY_HOME
            at, ht = teams.get(gid) or ((parts[2], parts[3]) if len(parts) >= 4 else ("", ""))
            games[gid] = {"game_id": gid, "away": at, "home": ht, "kickoff_et": ko, "model_version": mv,
                          "frozen_at_et": frozen, "winner": win, "margin": mar, "total_pts": tot, "p_win": pw}
        lines.append({"line_id": line_id, "game_id": gid, "team": team, "player": player, "stat": stat,
                      "floor": fl, "prediction": pr, "ceiling": ce, "td_prob": tdp, "lower_prob": bool(lpf)})

    out = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "season": a.season, "week": a.week,
        "source": "football.duckdb predictions view (frozen, live, latest freeze per game)",
        "rule": "Football metrics only. Probabilities come from our graded history, never from prices.",
        "calibration": calibration(con, a.season, a.week, a.min_graded),
        "games": sorted(games.values(), key=lambda g: (g["kickoff_et"] or "", g["game_id"])),
        "lines": lines,
    }
    hit = sorted({k for k in keys(out) if banned(k)})
    if hit:
        print(f"EXPORT ERROR: banned keys {hit}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=1, default=lambda v: v.isoformat() if hasattr(v, "isoformat") else str(v))
    os.replace(tmp, a.out)
    print(f"EXPORT OK: {a.season} wk{a.week} {len(out['games'])} games, {len(lines)} player lines -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
