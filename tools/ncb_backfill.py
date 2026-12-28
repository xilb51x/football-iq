#!/usr/bin/env python3
"""Back up every rebuilt projection line with its real result into NCB footballdb.backfill_lines (v1.0, Dec 28 2026).

James (Dec 28 2026): "back data all data we can get into a database that should have been the entire time".
Our own saved projections exist only for 2026 weeks 7, 8, 10-16 (predictions_frozen_lines / prediction_grades). This job
adds, with the real result next to each line:
  - source "r23-walkforward": every R23 line rebuilt walk-forward for 2022-2026 (football-metrics r23_history.json; each
    week predicted by a model fit only on earlier games). Refreshed every week by football-r23-refit.
  - source "history-only": 2026 weeks 1-3 (R23 needs 3 games this season), center = the player's own recent games before
    that week (last season at half weight, dashboard/chance_v2.recent), for players with real volume coming in
    (pass stats 15+ recent attempts, rush stats 3+ carries, receiving stats 1.5+ catches). Same rows as
    backtest/chance_2026_only.py 1.2.
  - source "published" (1.1): our own published, pre-kickoff lines with the real result, from football-grade's
    weekNN/grades_lines.csv. football-grade runs this right after it grades a game, and football-postgame.yml (football/grade_catchup.py 1.1)
    starts football-grade every 20 min once a game is final, so each game lands in NCB the same night it ends.
Football data only (nflverse + our model). Idempotent: rows are keyed by row_key; only missing keys are created.
Run: python3 tools/ncb_backfill.py [--history r23_history.json --nflverse DIR] [--published RESULTS_DIR --weeks "16"] [--mode dry|apply]
Env (apply): NOCODEBACKEND_API_KEY, NCB_INSTANCE (football instance). Values are never printed.
"""
import argparse, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo

VERSION = "1.1"   # 1.1 (Dec 28 2026, James: "it should be after each game ends"): --published adds our graded published lines per game; --history optional
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "dashboard")); sys.path.insert(0, os.path.join(HERE, "..", "ncb"))
import chance_v2 as C

TABLE = "backfill_lines"
VOL = {"pass att": ("pass att", 15), "completions": ("pass att", 15), "pass yds": ("pass att", 15), "pass TD": ("pass att", 15),
       "INT": ("pass att", 15), "rush att": ("rush att", 3), "rush yds": ("rush att", 3), "receptions": ("receptions", 1.5),
       "rec yds": ("receptions", 1.5), "rush+rec yds": ("rush att", 3)}


def row_key(season, week, game_id, team, player, stat, source):
    return "|".join([str(season), str(week), str(game_id or ""), str(team or ""), C.norm(player), stat, source])[:190]


def r23_records(hist_json, built):
    out = []
    mv = f"r23 {hist_json.get('version', '')} built {hist_json.get('built', '')}"[:60]
    for s, w, g, t, name, st, pred, act in hist_json["rows"]:
        out.append({"row_key": row_key(s, w, g, t, name, st, "r23-walkforward"), "season": s, "week": w, "game_id": g, "team": t,
                    "player": name, "stat": st, "prediction": None if pred is None else round(float(pred), 3),
                    "actual": None if act is None else float(act), "source": "r23-walkforward", "model_version": mv, "built_at_et": built})
    return out


def history_only_records(hist, built, season=2026, weeks=(1, 2, 3)):
    out = []
    for name, games in hist.items():
        for s, w, r in games:
            if s != season or w not in weeks:
                continue
            for st in C.STATS:
                vs, vmin = VOL[st]
                v = C.recent(hist, name, vs, s, w)
                if v is None or v < vmin:
                    continue
                c = C.recent(hist, name, st, s, w)
                player = r.get("player_display_name") or r.get("player_name")
                out.append({"row_key": row_key(s, w, r.get("game_id"), r.get("team"), player, st, "history-only"), "season": s, "week": w,
                            "game_id": r.get("game_id"), "team": r.get("team"), "player": player, "stat": st,
                            "prediction": round(c, 3), "actual": C._val(r, st), "source": "history-only",
                            "model_version": f"history-only recent() chance_v2 {C.CHANCE_VERSION}", "built_at_et": built})
    return out


def published_records(results_dir, weeks, built, season=2026):
    """weekNN/grades_lines.csv (tools/football_grade.py) -> rows for lines that have a real result."""
    import csv
    out = []
    for w in weeks:
        p = os.path.join(results_dir, f"week{int(w):02d}", "grades_lines.csv")
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p)):
            try:
                act = float(r.get("actual"))
            except (TypeError, ValueError):
                continue
            try:
                pred = round(float(r.get("prediction")), 3)
            except (TypeError, ValueError):
                pred = None
            gid = r.get("game_id"); wk = int(gid.split("_")[1]) if gid and gid.count("_") >= 3 else int(w)
            out.append({"row_key": row_key(season, wk, gid, r.get("team"), r.get("player"), r.get("stat"), "published"), "season": season,
                        "week": wk, "game_id": gid, "team": r.get("team"), "player": r.get("player"), "stat": r.get("stat"),
                        "prediction": pred, "actual": act, "source": "published", "model_version": (r.get("model_version") or "")[:60],
                        "built_at_et": built})
    return out


def dedupe(records):
    seen, out = set(), []
    for r in records:
        if r["row_key"] in seen:
            continue
        seen.add(r["row_key"]); out.append(r)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--history"); ap.add_argument("--nflverse")
    ap.add_argument("--published", help="football-results results dir (weekNN/grades_lines.csv)")
    ap.add_argument("--weeks", default="", help="weeks to read from --published, e.g. '15 16'")
    ap.add_argument("--mode", default="dry", choices=["dry", "apply"])
    a = ap.parse_args(argv)
    built = dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M ET")
    recs = []
    if a.history:
        recs += r23_records(json.load(open(a.history)), built)
    if a.nflverse:
        hist = C.load_history([open(os.path.join(a.nflverse, f"stats_player_week_{y}.csv")).read()
                               for y in range(2021, 2027) if os.path.exists(os.path.join(a.nflverse, f"stats_player_week_{y}.csv"))])
        recs += history_only_records(hist, built)
    weeks = [int(x) for x in a.weeks.replace(",", " ").split() if x.isdigit()]
    if a.published:
        recs += published_records(a.published, weeks, built)
    recs = dedupe(recs)
    if not recs:
        print(f"ncb_backfill {VERSION}: nothing to back up"); return 0
    by = {}
    for r in recs:
        by.setdefault((r["source"], r["season"]), 0); by[(r["source"], r["season"])] += 1
    print(f"ncb_backfill {VERSION}: {len(recs)} rows built: " + ", ".join(f"{k[0]} {k[1]}={v}" for k, v in sorted(by.items())))
    from client import NCB
    ncb = NCB(dry=a.mode != "apply")
    have = set()
    if a.mode == "apply":
        if a.published and not (a.history or a.nflverse):   # per-game run: read only those weeks' published rows
            for w in sorted({r["week"] for r in recs}):
                have |= {str(r.get("row_key")) for r in ncb.read_all(TABLE, {"season": 2026, "week": w, "source": "published"}, max_pages=40)}
        else:
            have = {str(r.get("row_key")) for r in ncb.read_all(TABLE, max_pages=400)}
    todo = [r for r in recs if r["row_key"] not in have]
    sent, failed = ncb.bulk_create(TABLE, todo)
    print(f"NCB {a.mode}: {len(have)} already stored, {len(todo)} new, {sent} created, {failed} failed, calls={ncb.calls}")
    if a.mode == "apply":
        ts = dt.datetime.now(ZoneInfo("America/New_York")).replace(microsecond=0).isoformat()
        ncb._req("POST", "/create/load_log", body={"ts_et": ts, "tbl": "gh:backfill-lines", "mode": "auto", "n": sent,
                 "note": json.dumps({"v": VERSION, "new": len(todo), "failed": failed, "run": os.environ.get("GITHUB_RUN_ID", "")})[:240]})
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
