"""
Football post-inactives gate (ROUND 19, Nov 13 2026) — Notte function. PREPARED ONLY: not deployed, schedule disabled.

Complements football-sunday-inactives (which writes the inactives rows; the CTO owns that function and its cron fix).
For one kickoff window this function decides whether the box may run the post-inactives rebuild and freeze:
  1. Window = run input `window` (early, 1pm, late, snf, mnf, thu_early, thu_late, tnf, fri_early, fri_late, fri, sat_early, sat_late, sat, wed) or `auto` (games kicking off in 60-100 minutes).
     Same ET window rules as football/inactives_fetch.py and football/postinactives.py (Thu: thu_early < 4 PM, thu_late 4-6:59 PM,
     tnf 7 PM+; Fri and Sat split the same way: fri_early/fri_late/fri, sat_early/sat_late/sat; wed = W12 Wed Nov 25 GB@LA 8:00 PM).
  2. Per game: a game that has kicked off is dropped (no late freeze); the request covers the window's remaining games only.
  3. Release check: ESPN core game roster didNotPlay >= min_inactives per team. ESPN answers 404 until the list is posted; that
     counts as 'not posted' at once (no retry, no sleep), so a full 1pm window stays far inside the time budget.
  4. Stale-Out candidates (R19-02): offensive skill players whose ESPN roster injury status is Out. The box gate compares these
     with the NFL.com report (Out/Doubtful vs no designation) before deciding; this function only lists them.
  5. When every team is released: one load_log row tbl = notte:postinactives-request (request_key season|week|window|r19) with
     the game_ids, the stale-Out candidates, and the box command
     `/usr/bin/python3 /workspace/football/postinactives.py --window <w>` (rebuild in a window-only scratch copy, then
     predict.py --model-version <live-sha>_post_inactives). The rebuild and freeze need the model code + DuckDB, so they stay on the box.
Modes: auto (writes the request row), dry (reads; no writes), smoke (ESPN only; no NCB at all). Keys are run inputs; never printed.
No betting data: strip_market() drops ESPN odds/pickcenter/predictor/winprobability keys on receipt.
"""

VERSION = "football-post-inactives-gate v0.3 2026-11-13 (r19-followups: wed + Fri/Sat splits, prepared, not deployed)"

#@@HELPERS@@

SKILL = {"QB", "RB", "WR", "TE", "FB"}


def window_of(k: datetime) -> str:
    d = k.strftime("%a")
    h = k.hour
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
        if h < 12:
            return "early"
        if h < 16:
            return "1pm"
        if h < 19:
            return "late"
        return "snf"
    return d.lower()


def dnp_count(eid: str, tid: str) -> int:
    """didNotPlay count; 0 at once when ESPN answers 404 (list not posted yet: no retries, no sleep); -1 on other errors (one retry)."""
    url = f"{ESPN_CORE}/events/{eid}/competitions/{eid}/competitors/{tid}/roster"
    for attempt in range(2):
        STATS["espn_calls"] = STATS["espn_calls"] + 1
        try:
            r = requests.get(url, params={"limit": 200}, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 404:
                return 0
            if r.status_code < 400:
                d = strip_market(r.json())
                return len([x for x in d.get("entries", []) if x.get("didNotPlay")])
        except Exception as exc:
            _err(f"roster {eid}/{tid}", exc)
        if attempt == 0:
            time.sleep(1)
    return -1


def espn_out(tid: str) -> list:
    out = []
    try:
        ro = espn(f"{ESPN_SITE}/teams/{tid}/roster")
    except Exception as exc:
        _err(f"team roster {tid}", exc)
        return out
    for grp in ro.get("athletes", []):
        for x in grp.get("items", []):
            pos = (x.get("position") or {}).get("abbreviation")
            st = [i.get("status") for i in x.get("injuries", []) or []]
            if pos in SKILL and "Out" in st:
                out.append({"name": x.get("fullName"), "pos": pos, "espn_id": str(x.get("id"))})
    return out


def run(ncb_api_key: str = "", ncb_instance: str = "", mode: str = "dry", window: str = "auto",
        season: int = 2026, week: int = 0, min_inactives: int = 3, time_budget_s: int = 200):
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
        else:
            win = window
        sel = [e for e in evs if window_of(e["kickoff_et"]) == win] if win else []
        out.update({"week": wk, "inactive_window": win or None,
                    "games": [game_id(int(season), wk, e["away"], e["home"]) for e in sel]})
        if not sel:
            out["skip"] = "no not-final games in this window"
            return out
        # per game, by its own kickoff: a started game is dropped (no late freeze); the window's later games still go ahead
        started_games = [game_id(int(season), wk, e["away"], e["home"]) for e in sel if e["kickoff_et"] <= n]
        sel = [e for e in sel if e["kickoff_et"] > n]
        out["skipped_kicked_off"] = started_games
        out["games"] = [game_id(int(season), wk, e["away"], e["home"]) for e in sel]
        if not sel:
            out["refused"] = f"every game in the window kicked off already: {started_games}; no late freeze"
            return out
        released, missing, stale = {}, [], []
        for e in sel:
            for team, tid in ((e["away"], e["away_tid"]), (e["home"], e["home_tid"])):
                if time.time() > deadline:
                    out["stopped"] = "time budget reached; next run resumes"
                    break
                c = dnp_count(e["eid"], tid)
                if c >= int(min_inactives):
                    released[team] = c
                else:
                    missing.append(f"{team} ({'not posted' if c == 0 else 'ESPN error' if c < 0 else c})")
                for p in espn_out(tid):
                    p["team"] = team
                    stale.append(p)
        mins = [round((e["kickoff_et"] - n).total_seconds() / 60) for e in sel]
        out.update({"released": released, "not_released": missing, "espn_out_skill": stale, "minutes_to_kickoff": mins})
        if mode == "smoke":
            return out
        if not missing and released:
            req = {"inactive_window": win, "season": int(season), "week": wk, "games": out["games"],
                   "action": f"/usr/bin/python3 /workspace/football/postinactives.py --window {win}",
                   "espn_out_skill": stale, "requested_at_et": iso_et(n),
                   "request_key": f"{season}|{wk}|{win}|r19"}
            log_row("notte:postinactives-request", mode, len(out["games"]), req, dry, key_suffix=f"{season}|{wk}|{win}|r19")
            out["request_written"] = not dry
        log_row("notte:football-post-inactives-gate", mode, len(released), out, dry)
    except Exception as exc:
        _err("run", exc)
    out.update({"errors": ERRORS, **STATS, "seconds": round(time.time() - started)})
    return out
