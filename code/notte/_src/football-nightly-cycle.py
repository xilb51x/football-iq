"""
Football nightly cycle — Notte function (schedule ~5:00 AM ET; DISABLED until James approves).

What it does (bounded, resumable, no LLM, football data only):
  1. Finds the NFL week (run input `week`, else ESPN's current week) and the games that went final.
  2. Reads frozen predictions for those games from NCB `predictions_frozen` (is_test = 0).
  3. Writes game-level grades to NCB `prediction_grades` with the SAME grade_id as football-db/grade.py
     ("<pred_id>|game"): winner right, home-margin error, total error. Rows already present are skipped,
     so a re-run continues where the last one stopped.  Player stat-line grades and football causes need
     box-score/PBP data that lives in the 1.3 GB DuckDB, so they stay with grade.py on the box; the box
     sync (box/sync_duckdb_to_ncb.py) later overwrites these rows with the full grade.py rows (same keys).
  4. Updates final scores on NCB `games` rows that exist (away_score, home_score, result, game_total_points).
  5. Checks warehouse freshness: newest box-sync row in `load_log`; flags BOX_UPDATE_STALE if older than 36 h
     on a game week (the warehouse update itself — update.py / PBP — cannot run on Notte).
  6. Writes one `load_log` row (tbl = notte:football-nightly-cycle) with the run summary.

Modes: auto (normal), dry (reads only, writes nothing), smoke (ESPN only, no NCB).
ESPN odds/pickcenter keys are stripped on receipt (James's Oct 27 2026 no-betting-data rule).
Keys are run inputs (Notte blocks the os module). Never printed.
"""

VERSION = "football-nightly-cycle v1.1 2026-11-12"
BASE_MARGIN_MAE, BASE_TOTAL_MAE = 10.62, 10.82     # same baselines as football-db/pred_lib.py

#@@HELPERS@@


def grade_game_row(f: dict, ev: dict, now: str) -> dict:
    """Mirror of football-db/grade.py grade_game() for the game row (causes left to grade.py).

    pred_id / game_id / line_id are the original varchar text keys (e.g. 2026_08_CAR_GB).
    line_id is null for a game-level grade. grade_id is "<pred_id>|game".
    """
    hs, as_ = ev["home_score"], ev["away_score"]
    res = hs - as_
    tot = hs + as_
    aw = ev["home"] if res > 0 else ev["away"] if res < 0 else "TIE"
    pm = _f(f.get("pred_home_margin"))
    pt = _f(f.get("pred_total"))
    return {
        "grade_id": f"{f['pred_id']}|game", "pred_id": f["pred_id"], "line_id": None, "kind": "game",
        "game_id": f["game_id"], "season": _int(f.get("season")), "week": _int(f.get("week")),
        "model_version": f.get("model_version"), "is_test": _int(f.get("is_test")) or 0, "late": _int(f.get("late")) or 0,
        "pred_winner": f.get("pred_winner"), "actual_winner": aw, "winner_right": b01(f.get("pred_winner") == aw),
        "pred_home_margin": pm, "actual_home_margin": float(res),
        "margin_abs_err": abs(pm - res) if pm is not None else None,
        "pred_total": pt, "actual_total": float(tot), "total_abs_err": abs(pt - tot) if pt is not None else None,
        "status": "ok", "cause_summary": "provisional: Notte game-level grade from ESPN final score; grade.py on the box adds causes and stat lines",
        "graded_at_et": now,
    }


def _f(v):
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def run(ncb_api_key: str = "", ncb_instance: str = "", mode: str = "auto", season: int = 2026,
        week: int = 0, time_budget_s: int = 240):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    started = time.time()
    deadline = started + int(time_budget_s)
    dry = mode != "auto"
    out = {"version": VERSION, "mode": mode}
    try:
        n = now_et()
        if 3 <= n.month <= 8:
            out["skip"] = f"off-season month {n.month}"
            return out
        wk = current_week(int(season), int(week))
        out["week"] = wk
        evs = events(scoreboard(int(season), wk))
        finals = {game_id(int(season), wk, e["away"], e["home"]): e for e in evs if e["final"]}
        out["games"] = len(evs)
        out["finals"] = sorted(finals)
        if mode == "smoke":
            out["sample"] = [{k: (str(v) if k == "kickoff_et" else v) for k, v in e.items()} for e in evs[:3]]
            return out

        frozen = [r for r in ncb_read_all("predictions_frozen", {"season": int(season), "week": wk})
                  if str(r.get("is_test")) in ("0", "False", "false", "None", "")]
        have = {r.get("grade_id") for r in ncb_read_all("prediction_grades", {"season": int(season), "week": wk, "kind": "game"})}
        ts = iso_et(n)
        graded, skipped, waiting = [], 0, []
        for f in frozen:
            if time.time() > deadline:
                out["stopped"] = "time budget reached; next run resumes"
                break
            ev = finals.get(f.get("game_id"))
            if not ev:
                waiting.append(f.get("game_id"))
                continue
            gid = f"{f['pred_id']}|game"
            if gid in have:
                skipped = skipped + 1
                continue
            try:
                ncb_upsert("prediction_grades", "grade_id", grade_game_row(f, ev, ts), dry)
                graded.append(gid)
            except Exception as exc:
                _err(f"grade {gid}", exc)
        out.update({"graded": graded, "already_graded": skipped, "not_final_yet": sorted(set(waiting))})

        scores = 0
        for gid, ev in finals.items():
            if time.time() > deadline:
                break
            try:
                row = ncb_find("games", "game_id", gid)
                if row and str(row.get("home_score")) in ("None", "", "null"):
                    if not dry:
                        _ncb("PUT", f"/update/games/{row['id']}", body={
                            "away_score": ev["away_score"], "home_score": ev["home_score"],
                            "result": ev["home_score"] - ev["away_score"],
                            "game_total_points": ev["home_score"] + ev["away_score"]})
                    scores += 1
            except Exception as exc:
                _err(f"games {gid}", exc)
        out["scores_updated"] = scores

        sync = [r for r in ncb_read_all("load_log", {"tbl": "box:sync"}, max_pages=5)]
        last = max((str(r.get("ts_et")) for r in sync), default="")
        out["last_box_sync_et"] = last or None
        if not last or (n - datetime.fromisoformat(last)).total_seconds() > 36 * 3600:
            out["warning"] = "BOX_UPDATE_STALE: no box warehouse sync in 36 h (run box/nightly_fallback.sh)"

        g = [grade_game_row(f, finals[f["game_id"]], ts) for f in frozen if f.get("game_id") in finals]
        if g:
            out["winner_right"] = f"{sum(x['winner_right'] for x in g)}/{len(g)}"
            m = [x["margin_abs_err"] for x in g if x["margin_abs_err"] is not None]
            t = [x["total_abs_err"] for x in g if x["total_abs_err"] is not None]
            if m:
                out["margin_mae"] = round(sum(m) / len(m), 2)
                out["margin_vs_baseline"] = round(sum(m) / len(m) - BASE_MARGIN_MAE, 2)
            if t:
                out["total_mae"] = round(sum(t) / len(t), 2)
                out["total_vs_baseline"] = round(sum(t) / len(t) - BASE_TOTAL_MAE, 2)
        log_row("notte:football-nightly-cycle", mode, len(graded), out, dry)
    except Exception as exc:
        _err("run", exc)
    out.update({"errors": ERRORS, **STATS, "seconds": round(time.time() - started)})
    return out
