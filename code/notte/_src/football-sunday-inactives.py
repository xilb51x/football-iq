"""
Football Sunday inactives — Notte function (every 15 min on game days; DISABLED until James approves).

The official inactives post about 90 minutes before each kickoff window. This function:
  1. Picks the kickoff window (run input `window`, or `auto` = games kicking off in 60-100 minutes).
     Window rules match football/inactives_fetch.py (v1.2): Thu thu_early < 16:00, thu_late 16:00-18:59, tnf 19:00+;
     Fri fri_early / fri_late / fri and Sat sat_early / sat_late / sat split the same way; wed = Wed; mnf = Mon;
     Sun early < 12:00, 1pm 12:00-15:59, late 16:00-18:59, snf 19:00+ (ET).
  2. Reads each team's ESPN game roster (core API); players with didNotPlay = true are the inactives
     (same source 1 as inactives_fetch.py). A team counts as RELEASED only with >= min_inactives names.
  3. Upserts NCB `inactives` rows (natural key season+week+team+name+inactive_window+src, src = notte-espn) — idempotent.
  4. When every team in the window is released, writes a `load_log` row tbl = notte:refreeze-request
     (one request per window, matched on note request_key) listing the game_ids.
     The re-freeze itself (run.sh --window, then predict.py from the published slate with a
     *_post_inactives model version, NEVER --force-late) needs the model code + DuckDB, so it runs on
     the box: box/refreeze_post_inactives.sh (see docs/ROUTINES.md).
Beat-writer / team-post manual lists (inactives/manual_<window>.csv) stay a box step.
Modes: auto, dry (no writes), smoke (ESPN only).  Keys are run inputs; never printed.
"""

VERSION = "football-sunday-inactives v1.2 2026-11-13 (STAGED, not redeployed: window split; redeploy needs James OK)"

#@@HELPERS@@


def window_of(k: datetime) -> str:
    d, h = k.strftime("%a"), k.hour
    if d == "Thu":
        if h < 16:
            return "thu_early"
        if h < 19:
            return "thu_late"
        return "tnf"
    if d == "Fri":
        if h < 16:
            return "fri_early"
        if h < 19:
            return "fri_late"
        return "fri"
    if d == "Sat":
        if h < 16:
            return "sat_early"
        if h < 19:
            return "sat_late"
        return "sat"
    if d == "Wed":
        return "wed"
    if d == "Mon":
        return "mnf"
    if d == "Sun":
        return "early" if h < 12 else "1pm" if h < 16 else "late" if h < 19 else "snf"
    return d.lower()


def roster_inactives(eid: str, tid: str) -> list:
    r = espn(f"{ESPN_CORE}/events/{eid}/competitions/{eid}/competitors/{tid}/roster", {"limit": 200})
    dnp = [x for x in r.get("entries", []) if x.get("didNotPlay")]
    if not dnp:
        return []
    ro = espn(f"{ESPN_SITE}/teams/{tid}/roster")
    names = {}
    for grp in ro.get("athletes", []):
        for x in grp.get("items", []):
            names[str(x.get("id"))] = (x.get("fullName"), (x.get("position") or {}).get("abbreviation"))
    out = []
    for x in dnp:
        nm, pos = names.get(str(x.get("playerId")), (x.get("displayName"), None))
        if nm:
            out.append((nm, pos))
    return out


def run(ncb_api_key: str = "", ncb_instance: str = "", mode: str = "auto", window: str = "auto",
        season: int = 2026, week: int = 0, min_inactives: int = 3, time_budget_s: int = 240):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    started = time.time()
    deadline = started + int(time_budget_s)
    dry = mode != "auto"
    out = {"version": VERSION, "mode": mode}
    try:
        n = now_et()
        wk = current_week(int(season), int(week))
        evs = [e for e in events(scoreboard(int(season), wk)) if not e["final"]]
        if window == "auto":
            sel = [e for e in evs if 60 <= (e["kickoff_et"] - n).total_seconds() / 60 <= 100]
            win = window_of(sel[0]["kickoff_et"]) if sel else ""
            sel = [e for e in evs if window_of(e["kickoff_et"]) == win] if win else []
        else:
            win = window
            sel = [e for e in evs if window_of(e["kickoff_et"]) == win]
        out.update({"week": wk, "inactive_window": win or None, "games": [game_id(int(season), wk, e["away"], e["home"]) for e in sel]})
        if not sel:
            out["skip"] = "no not-final games in this window"
            return out
        pulled = n.strftime("%Y-%m-%d %H:%M")
        released, missing, written = {}, [], 0
        for e in sel:
            for team, tid in ((e["away"], e["away_tid"]), (e["home"], e["home_tid"])):
                if time.time() > deadline:
                    out["stopped"] = "time budget reached; next run resumes"
                    break
                try:
                    lst = roster_inactives(e["eid"], tid)
                except Exception as exc:
                    _err(f"roster {team}", exc)
                    lst = []
                if len(lst) < int(min_inactives):
                    missing.append(f"{team} ({len(lst)})")
                    continue
                released[team] = [nm for nm, _ in lst]
                if mode == "smoke":
                    continue
                for nm, pos in lst:
                    rec = {"team": team, "name": nm, "pos": pos,
                           "sources": f"ESPN game roster didNotPlay (core API, pulled {pulled} ET)",
                           "season": int(season), "week": wk, "inactive_window": win, "src": "notte-espn"}
                    try:
                        ncb_upsert_on("inactives",
                                      ["season", "week", "team", "name", "inactive_window", "src"], rec, dry)
                        written = written + 1
                    except Exception as exc:
                        _err(f"inactives {team} {nm}", exc)
        out.update({"released": {t: len(v) for t, v in released.items()}, "not_released": missing, "rows_written": written})
        if mode != "smoke":
            if not missing and released:
                req = {"inactive_window": win, "season": int(season), "week": wk, "games": out["games"],
                       "action": "box/refreeze_post_inactives.sh", "requested_at_et": iso_et(n),
                       "request_key": f"{season}|{wk}|{win}"}
                log_row("notte:refreeze-request", mode, len(out["games"]), req, dry, key_suffix=f"{season}|{wk}|{win}")
                out["refreeze_requested"] = True
            log_row("notte:football-sunday-inactives", mode, written, out, dry)
    except Exception as exc:
        _err("run", exc)
    out.update({"errors": ERRORS, **STATS, "seconds": round(time.time() - started)})
    return out
