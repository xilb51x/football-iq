"""
football-weekly-backup: Notte backup trigger for .github/workflows/football-weekly.yml (Dec 5 2026, James 2:56 PM ET).

Why: on Sat Dec 5 2026 GitHub Actions dropped every daytime football-weekly schedule (10 AM / 2 PM ET slots and the
*/15 game-day ticks) while football-db / football-grade fired. This function re-creates a dropped slot with ONE
workflow_dispatch, and only when GitHub did not run that slot itself.

Slots covered (same table as football/weekly_schedule.py, which stays the only decider):
  * Saturday fixed slots, ET: 10:00 injury, 14:00 final, 18:00 injury  -> dispatch slot=injury|final.
  * Game-day ticks: every 15 min that GitHub's interval crons cover ('*/15 12-23 * * 0,1,4,5,6' and
    '0,15,30,45 0-1 * * 0,1,2,5,6', UTC). A tick only matters when weekly_schedule.due_window() would have published at it
    (first not-final kickoff 0-100 min ahead, same window_of()). -> dispatch slot=window publish_window=<w>.
    football-publish then runs official inactives + wx_fresh (fresh weather.gov hourly); a missing outdoor forecast fails
    the run and ncb/alert_publish.py alerts. That gate lives in football-publish, not here.

Dropped-slot test (per slot):
  * Checked only between slot+grace and slot+max_age (fixed: 20..60 min; ticks: 8..20 min), so each tick gets one check.
  * Fixed slot covered = a football-weekly run (schedule or workflow_dispatch, any result) created in [slot-1 min, now]
    whose `publish` job did not skip, or that is still deciding (pending). An interval run that skipped does NOT cover it
    (GitHub fires both crons at 2 PM; only the fixed one refreshes).
  * Tick covered = any football-weekly run created in [tick-1 min, now].
  * Dedupe: NCB load_log tbl=notte:weekly-backup, note.request_key=backup:<kind>:<slot UTC>. A row means handled; never
    dispatched twice. The dispatched run also shows up in the GitHub run list for the next check.
Overlap guard: football-publish.yml jobs share concurrency group football-publish (cancel-in-progress false), so a late
GitHub run and a backup run build one after the other, never at once.

test_assume_due=1 (dry only): treat every tick as having a window due, to test the GitHub check on a past date.
Modes: dry (default; reads ESPN, GitHub and NCB, writes nothing, never dispatches), auto (dispatch + NCB row).
Run inputs (names only): gh_token (actions:write on football-iq), ncb_api_key, ncb_instance (football instance).
"""

VERSION = "football-weekly-backup v1.0 2026-12-05"

#@@HELPERS@@

GH_API = "https://api.github.com"
JOB = "notte:weekly-backup"
START_SEASON = 2026
START_WEEK = 13
LEAD_LO = 0
LEAD_HI = 100
# (name, ET weekday Mon=0, hour, minute, dispatch slot) - weekly_schedule.FIXED Saturday rows
SAT_FIXED = [("saturday_injury_am", 5, 10, 0, "injury"), ("saturday_final", 5, 14, 0, "final"),
             ("saturday_injury_pm", 5, 18, 0, "injury")]
# GitHub interval crons in UTC: (hours, cron weekdays Sun=0)
INTERVALS = [(set(range(12, 24)), {0, 1, 4, 5, 6}), ({0, 1}, {0, 1, 2, 5, 6})]
GH = {"calls": 0}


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


def kickoff_key(e):
    return e["kickoff_et"]


def due_window(now: datetime, evs: list, lead_lo: int = LEAD_LO, lead_hi: int = LEAD_HI):
    """Copy of football/weekly_schedule.due_window (tests assert they agree)."""
    upcoming = sorted([e for e in evs if not e.get("final") and e["kickoff_et"] > now], key=kickoff_key)
    for e in upcoming:
        mins = (e["kickoff_et"] - now).total_seconds() / 60
        if lead_lo <= mins <= lead_hi:
            w = window_of(e["kickoff_et"])
            same = [g for g in upcoming if window_of(g["kickoff_et"]) == w and g["kickoff_et"].date() == e["kickoff_et"].date()]
            return {"publish_window": w, "games": [f"{g['away']}@{g['home']}" for g in same],
                    "first_kickoff": same[0]["kickoff_et"] if same else e["kickoff_et"], "first_kickoff_min": round(mins)}
        if mins < lead_lo:
            continue
        break
    return None


def week_allowed(season: int, week: int) -> bool:
    return season > START_SEASON or (season == START_SEASON and week >= START_WEEK)


def interval_tick(t_utc: datetime) -> bool:
    cron_dow = (t_utc.weekday() + 1) % 7
    for hours, days in INTERVALS:
        if t_utc.hour in hours and cron_dow in days:
            return True
    return False


def candidate_slots(now: datetime, fixed_grace: int, fixed_max_age: int, tick_grace: int, tick_max_age: int) -> list:
    """Slots whose check window contains now. now is ET-aware."""
    out = []
    for name, wd, hh, mm, slot in SAT_FIXED:
        s = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if now.weekday() == wd and s + timedelta(minutes=fixed_grace) <= now <= s + timedelta(minutes=fixed_max_age):
            out.append({"kind": "fixed", "name": name, "slot": slot, "at": s})
    base = now.astimezone(timezone.utc).replace(second=0, microsecond=0)
    base = base.replace(minute=base.minute - base.minute % 15)
    for k in range(0, 3):
        t = base - timedelta(minutes=15 * k)
        age = (now - t).total_seconds() / 60
        if tick_grace <= age <= tick_max_age and interval_tick(t):
            out.append({"kind": "tick", "name": "gameday_tick", "slot": "window", "at": t.astimezone(ET)})
    return out


def slot_key(c: dict) -> str:
    return "backup:" + c["name"] + ":" + c["at"].astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def gh(method: str, path: str, token: str, params=None, body=None):
    GH["calls"] = GH["calls"] + 1
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "football-weekly-backup"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    r = requests.request(method, GH_API + path, params=params, json=body, headers=h, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"github {method} {path} {r.status_code}: {r.text[:200]}")
    return r.json() if r.text.strip() else {}


def parse_gh_time(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def list_runs(token: str, repo: str, workflow: str, since_utc: datetime) -> list:
    q = {"created": ">=" + since_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "per_page": 100}
    res = gh("GET", f"/repos/{repo}/actions/workflows/{workflow}/runs", token, q)
    out = []
    for r in res.get("workflow_runs") or []:
        if r.get("event") in ("schedule", "workflow_dispatch"):
            out.append({"id": r.get("id"), "event": r.get("event"), "status": r.get("status"),
                        "conclusion": r.get("conclusion"), "created": parse_gh_time(r.get("created_at"))})
    return out


def publish_state(token: str, repo: str, run_id) -> str:
    """'ran' (a publish job did not skip), 'skipped', or 'pending' (decide still running)."""
    jobs = gh("GET", f"/repos/{repo}/actions/runs/{run_id}/jobs", token, {"per_page": 50}).get("jobs") or []
    pub = [j for j in jobs if str(j.get("name") or "").startswith("publish")]
    if any(j.get("conclusion") not in (None, "skipped") or j.get("status") in ("in_progress", "queued", "waiting") for j in pub):
        return "ran"
    dec = [j for j in jobs if j.get("name") == "decide"]
    if pub and all(j.get("conclusion") == "skipped" for j in pub):
        return "skipped"
    if not dec or any(j.get("status") != "completed" for j in dec):
        return "pending"
    return "skipped"


def covered(c: dict, runs: list, now: datetime, state_of) -> dict:
    """Pure: did GitHub (or anyone) run this slot? state_of(run) -> ran|skipped|pending (fixed slots only)."""
    lo = c["at"] - timedelta(minutes=1)
    hits = [r for r in runs if lo <= r["created"] <= now + timedelta(minutes=1)]
    if c["kind"] == "tick":
        return {"covered": bool(hits), "runs": [r["id"] for r in hits]}
    states = {}
    for r in hits:
        states[str(r["id"])] = state_of(r)
    vals = list(states.values())
    if "ran" in vals:
        return {"covered": True, "runs": states}
    if "pending" in vals:
        return {"covered": True, "pending": True, "runs": states}
    return {"covered": False, "runs": states}


def run(gh_token: str = "", ncb_api_key: str = "", ncb_instance: str = "", mode: str = "dry", season: int = 2026,
        repo: str = "xilb51x/football-iq", workflow: str = "football-weekly.yml", ref: str = "main",
        now_override: str = "", fixed_grace_min: int = 20, fixed_max_age_min: int = 60, tick_grace_min: int = 8,
        tick_max_age_min: int = 20, probe: str = "", test_assume_due: str = ""):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    ERRORS.clear()   # warm containers reuse module state
    STATS.update({"ncb_calls": 0, "ncb_writes": 0, "espn_calls": 0})
    GH.update({"calls": 0})
    out = {"version": VERSION, "mode": mode, "slots": []}
    try:
        if mode not in ("dry", "auto"):
            raise RuntimeError("mode must be dry or auto")
        if test_assume_due and mode != "dry":
            raise RuntimeError("test_assume_due is a dry-run test switch only")
        if ncb_instance.strip() and "football" not in ncb_instance.strip().lower():
            raise RuntimeError("ncb_instance must be the football instance")
        n = datetime.fromisoformat(now_override).astimezone(ET) if now_override else now_et()
        out["now_et"] = iso_et(n)
        if probe:
            # reachability proof only (dry): one GitHub read + one NCB read, nothing written
            out["probe_github_runs"] = len(list_runs(gh_token.strip(), repo, workflow, n.astimezone(timezone.utc) - timedelta(hours=6)))
            out["probe_ncb_rows"] = len(ncb_read_all("load_log", {"tbl": JOB}, max_pages=2))
        cands = candidate_slots(n, int(fixed_grace_min), int(fixed_max_age_min), int(tick_grace_min), int(tick_max_age_min))
        if not cands:
            out["skip"] = "no slot in its check window"
            return out
        sb = espn(f"{ESPN_SITE}/scoreboard")
        if int((sb.get("season") or {}).get("year") or season) != int(season):
            raise RuntimeError("ESPN current season differs from the season input")
        wk = int((sb.get("week") or {}).get("number") or 0)
        out["week"] = wk
        if not week_allowed(int(season), wk):
            out["skip"] = f"before {START_SEASON} week {START_WEEK}"
            return out
        evs = [e for e in events(sb) if not e["final"]]
        need = []
        for c in cands:
            rec = {"name": c["name"], "slot_et": iso_et(c["at"]), "request_key": slot_key(c)}
            if c["kind"] == "tick":
                d = due_window(c["at"], evs)
                if not d and test_assume_due:
                    d = {"publish_window": "test", "games": [], "first_kickoff": n + timedelta(hours=1)}
                if not d:
                    rec["result"] = "not needed (no kickoff window due at this tick)"
                    out["slots"].append(rec)
                    continue
                if d["first_kickoff"] <= n:
                    rec["result"] = "not needed (kickoff already passed)"
                    out["slots"].append(rec)
                    continue
                rec["publish_window"] = d["publish_window"]
                rec["games"] = d["games"]
            need.append((c, rec))
        if need:
            since = min([c["at"] for c, _r in need]).astimezone(timezone.utc) - timedelta(minutes=2)
            runs = list_runs(gh_token.strip(), repo, workflow, since)
            cache = {}

            def state_of(r):
                k = str(r["id"])
                if k not in cache:
                    cache[k] = publish_state(gh_token.strip(), repo, r["id"])
                return cache[k]

            for c, rec in need:
                cv = covered(c, runs, n, state_of)
                rec["github"] = cv
                if cv["covered"]:
                    rec["result"] = "fired (pending decide)" if cv.get("pending") else "fired"
                    out["slots"].append(rec)
                    continue
                if KEYS.get("ncb") and KEYS.get("ncb_instance") and _load_log_existing(JOB, rec["request_key"]):
                    rec["result"] = "already handled (NCB load_log)"
                    out["slots"].append(rec)
                    continue
                inputs = {"slot": c["slot"], "season": str(int(season))}
                if c["kind"] == "tick":
                    inputs["publish_window"] = rec["publish_window"]
                rec["dispatch_inputs"] = inputs
                if mode != "auto":
                    rec["result"] = "DROPPED: would dispatch (dry)"
                    out["slots"].append(rec)
                    continue
                if not gh_token.strip():
                    raise RuntimeError("gh_token run input is empty")
                gh("POST", f"/repos/{repo}/actions/workflows/{workflow}/dispatches", gh_token.strip(), body={"ref": ref, "inputs": inputs})
                rec["result"] = "DROPPED: dispatched"
                rec["ncb"] = log_row(JOB, mode, 1, {"request_key": rec["request_key"], "slot_et": rec["slot_et"],
                                                     "inputs": inputs, "github_runs_seen": cv.get("runs")}, False, rec["request_key"])
                out["slots"].append(rec)
    except Exception as exc:
        _err("run", exc)
        out["ok"] = False
    finally:
        out["errors"] = ERRORS
        out["stats"] = dict(STATS, github_calls=GH["calls"])
        out.setdefault("ok", not ERRORS)
    return out
