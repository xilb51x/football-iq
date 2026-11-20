"""
Football weekly + window publish dispatcher — Notte function (DISABLED until James approves activation).

Task 079 asked for: a full-week slate publish by Wednesday 9 PM ET, then the window re-runs before TNF / Sunday / SNF / MNF.
Weeks 10 and 11 were missed because nothing did this automatically. This function is the scheduler/decider:
  * Wed 9:00-9:59 PM ET (or action=full): request the FULL-WEEK publish for week N (pre-inactives lines for every not-final game).
  * Game days, every 15 min (action=auto): the first not-final kickoff window that is 75-100 min out -> request a WINDOW publish
    (postinactives.py --window <w>: official inactives, rebuild, merge, freeze). TNF/Sat/Sun early/1pm/late/SNF/MNF/Thanksgiving.
  * Watchdog: from Thu 12:00 PM ET, if no `gh:publish-done` row exists for week N in NCB load_log, result.alert = slate_missing.
A request = one GitHub Actions workflow_dispatch on the football-iq repo (the model + DuckDB cannot run inside Notte), deduped by
an NCB load_log row (tbl notte:publish-dispatch, note.request_key = <season>w<week>:<action>[:<window>]) so a retry never doubles.
Modes: auto (dispatch + NCB write), dry (decide only; no dispatch, no NCB write), smoke (ESPN only).
Run inputs (names only; values live in Notte schedule variables): gh_token, ncb_api_key, ncb_instance (football NCB instance;
football metrics only: this function never reads or writes any market data). No Kalshi anything here.
"""

VERSION = "football-publish-dispatch v1.0 2026-11-20"

#@@HELPERS@@

GH_API = "https://api.github.com"
JOB = "notte:publish-dispatch"
DONE = "gh:publish-done"


def window_of(k: datetime) -> str:
    d, h = k.strftime("%a"), k.hour
    if d == "Thu":
        return "thu_early" if h < 16 else ("thu_late" if h < 19 else "tnf")
    if d == "Fri":
        return "fri"
    if d == "Sat":
        return "sat"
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
    return "other"


def decide(now: datetime, evs: list, action: str, lead_lo: int = 75, lead_hi: int = 100) -> dict:
    """Pure decision (unit-tested). evs = not-final events with kickoff_et (ET datetimes)."""
    if action == "full" or (action == "auto" and now.strftime("%a") == "Wed" and now.hour == 21):
        return {"action": "full", "publish_window": "", "games": [(e["away"], e["home"]) for e in evs]}
    if action in ("auto", "window"):
        upcoming = sorted([e for e in evs if e["kickoff_et"] > now], key=kickoff_key)
        for e in upcoming:
            mins = (e["kickoff_et"] - now).total_seconds() / 60
            if lead_lo <= mins <= lead_hi:
                w = window_of(e["kickoff_et"])
                same = [g for g in upcoming if window_of(g["kickoff_et"]) == w and g["kickoff_et"].date() == e["kickoff_et"].date()]
                return {"action": "window", "publish_window": w, "games": [(g["away"], g["home"]) for g in same],
                        "first_kickoff_min": round(mins)}
            if mins < lead_lo:
                continue
            break
    return {"action": "none", "publish_window": "", "games": []}


def live_week(season: int, week: int) -> int:
    """ESPN's default scoreboard (no dates/week params) is the current NFL week. The shared current_week() asks with
    dates=<season>, which returns the LAST week of the season (18) - so it is not used here (reported Nov 20 2026)."""
    if week:
        return int(week)
    sb = espn(f"{ESPN_SITE}/scoreboard")
    if int((sb.get("season") or {}).get("year") or season) != int(season):
        raise RuntimeError("ESPN current season differs from the season input")
    return int((sb.get("week") or {}).get("number") or 0)


def kickoff_key(e):
    return e["kickoff_et"]


def watchdog(now: datetime, done_rows: list, season: int, week: int) -> str:
    """slate_missing when it is Thu noon ET or later in the game week and no publish-done row exists for the week."""
    if now.strftime("%a") not in ("Thu", "Fri", "Sat", "Sun", "Mon") or (now.strftime("%a") == "Thu" and now.hour < 12):
        return ""
    tag = f"{season}w{week}"
    for r in done_rows:
        if _note_key(r.get("note")).startswith(tag):
            return ""
    return "slate_missing"


def dispatch(gh_token: str, repo: str, workflow: str, ref: str, inputs: dict) -> int:
    r = requests.post(f"{GH_API}/repos/{repo}/actions/workflows/{workflow}/dispatches", timeout=30,
                      headers={"Authorization": f"Bearer {gh_token}", "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "football-publish-dispatch"},
                      json={"ref": ref, "inputs": inputs})
    if r.status_code != 204:
        raise RuntimeError(f"github dispatch {r.status_code}: {r.text[:200]}")
    return r.status_code


def run(gh_token: str = "", ncb_api_key: str = "", ncb_instance: str = "", mode: str = "dry", action: str = "auto",
        season: int = 2026, week: int = 0, repo: str = "xilb51x/football-iq", workflow: str = "football-publish.yml",
        ref: str = "main", now_override: str = "", time_budget_s: int = 120):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    out = {"version": VERSION, "mode": mode, "action_in": action}
    try:
        if ncb_instance.strip() and "football" not in ncb_instance.strip().lower():
            raise RuntimeError("ncb_instance must be the football instance (football metrics only)")
        n = datetime.fromisoformat(now_override).astimezone(ET) if now_override else now_et()
        wk = live_week(int(season), int(week))
        evs = [e for e in events(scoreboard(int(season), wk)) if not e["final"]]
        d = decide(n, evs, action)
        out.update({"now_et": iso_et(n), "week": wk, "decision": d["action"], "publish_window": d["publish_window"],
                    "games": [f"{a}@{h}" for a, h in d["games"]]})
        if mode == "smoke":
            return out
        req_key = f"{int(season)}w{wk}:{d['action']}" + (f":{d['publish_window']}:{n.strftime('%Y%m%d')}" if d["publish_window"] else "")
        out["request_key"] = req_key
        if KEYS.get("ncb") and KEYS.get("ncb_instance"):
            done_rows = ncb_read_all("load_log", {"tbl": DONE}, max_pages=4)
            out["alert"] = watchdog(n, done_rows, int(season), wk) or None
            if d["action"] != "none" and _load_log_existing(JOB, req_key):
                out["skip"] = "already dispatched (load_log)"
                return out
        if d["action"] == "none":
            out["skip"] = "nothing due"
            return out
        if mode != "auto":
            out["would_dispatch"] = {"repo": repo, "workflow": workflow, "ref": ref}
            return out
        if not gh_token.strip():
            raise RuntimeError("gh_token run input is empty")
        inputs = {"action": d["action"], "publish_window": d["publish_window"], "season": str(int(season)), "week": str(wk),
                  "request_key": req_key}
        out["dispatch_status"] = dispatch(gh_token.strip(), repo, workflow, ref, inputs)
        out["ncb"] = log_row(JOB, mode, len(d["games"]), {"request_key": req_key, "games": out["games"], "repo": repo}, False, req_key)
    except Exception as exc:
        _err("run", exc)
        out["ok"] = False
    out["errors"] = ERRORS
    out["stats"] = STATS
    out.setdefault("ok", not ERRORS)
    return out
