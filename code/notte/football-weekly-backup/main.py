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

VERSION = "football-weekly-backup v1.1 2026-12-31"

# ---------------- shared helpers (pasted into every main.py by code/notte/_shared/build.py; edit HERE, then rebuild) ----------------
# Notte sandbox rules: no `os`, no `threading`, no lambdas, no private attributes. Keys arrive as run inputs and are never printed.
import json
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

ET = ZoneInfo("America/New_York")
NCB = "https://api.nocodebackend.com"
ESPN_SITE = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
ESPN_CORE = "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl"
E2N = {"LAR": "LA", "WSH": "WAS"}          # ESPN -> nflverse team codes (same map as football/inactives_fetch.py)
TEXT_MAX = 60000                             # NCB TEXT ~64 KB; keep headroom
PAGE = 500                                   # NCB page limit (metadata.hasMore says when to read the next page)
# James's hard rule (Oct 27 2026): no betting/line data. ESPN payloads carry these keys; they are dropped before any use.
ESPN_DROP_KEYS = {"odds", "pickcenter", "againstTheSpread", "predictor", "winprobability"}

KEYS: dict = {}
ERRORS: list = []
STATS = {"ncb_calls": 0, "ncb_writes": 0, "espn_calls": 0}


def _err(where, exc):
    if len(ERRORS) < 30:
        ERRORS.append(f"{where}: {str(exc)[:300]}")


def now_et() -> datetime:
    return datetime.now(timezone.utc).astimezone(ET)


def iso_et(d: datetime) -> str:
    return d.astimezone(ET).replace(microsecond=0).isoformat()


def strip_market(o):
    """Recursively drop ESPN betting keys (same idea as football/market_guard.strip_json)."""
    if isinstance(o, dict):
        return {k: strip_market(v) for k, v in o.items() if k not in ESPN_DROP_KEYS}
    if isinstance(o, list):
        return [strip_market(v) for v in o]
    return o


def espn(url: str, params=None):
    for attempt in range(3):
        STATS["espn_calls"] = STATS["espn_calls"] + 1
        try:
            r = requests.get(url, params=params, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code < 400:
                return strip_market(r.json())
        except Exception as exc:
            _err(f"espn {url}", exc)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"espn {url}: retries exhausted")


def scoreboard(season: int, week: int) -> dict:
    p = {"seasontype": 2, "dates": season}
    if week:
        p["week"] = week
    return espn(f"{ESPN_SITE}/scoreboard", p)


def events(sb: dict) -> list:
    """Football fields only: ids, teams (nflverse codes), kickoff (ET), scores, final flag."""
    out = []
    for e in sb.get("events", []):
        comp = (e.get("competitions") or [{}])[0]
        side = {}
        for c in comp.get("competitors", []):
            t = c.get("team", {})
            side[c.get("homeAway")] = {"team": E2N.get(t.get("abbreviation"), t.get("abbreviation")),
                                       "espn_team_id": t.get("id"), "score": c.get("score")}
        if "home" not in side or "away" not in side:
            continue
        st = (comp.get("status") or e.get("status") or {}).get("type", {})
        ko = datetime.fromisoformat(e["date"].replace("Z", "+00:00")).astimezone(ET)
        out.append({"eid": e.get("id"), "away": side["away"]["team"], "home": side["home"]["team"],
                    "away_tid": side["away"]["espn_team_id"], "home_tid": side["home"]["espn_team_id"],
                    "away_score": _int(side["away"]["score"]), "home_score": _int(side["home"]["score"]),
                    "kickoff_et": ko, "final": bool(st.get("completed"))})
    return out


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def game_id(season: int, week: int, away: str, home: str) -> str:
    return f"{season}_{week:02d}_{away}_{home}"     # nflverse game_id format (games.game_id)


def current_week(season: int, week: int) -> int:
    if week:
        return int(week)
    sb = scoreboard(season, 0)
    return int((sb.get("week") or {}).get("number") or 0)


# ---------------- NoCodeBackend ----------------
READ_SEQ = [0]


def _ncb(method: str, path: str, params=None, body=None):
    if not KEYS.get("ncb") or not KEYS.get("ncb_instance"):
        raise RuntimeError("ncb_api_key / ncb_instance run inputs are empty")
    STATS["ncb_calls"] = STATS["ncb_calls"] + 1
    if method != "GET":
        STATS["ncb_writes"] = STATS["ncb_writes"] + 1
    p = {"Instance": KEYS["ncb_instance"]}
    p.update(params or {})
    r = requests.request(method, NCB + path, params=p, json=body, timeout=30,
                         headers={"Authorization": f"Bearer {KEYS['ncb']}", "Content-Type": "application/json"})
    if r.status_code >= 400:
        raise RuntimeError(f"ncb {method} {path} {r.status_code}: {r.text[:300]}")
    return r.json() if r.text.strip() else {}


def _rows(res) -> list:
    if isinstance(res, dict):
        for k in ("data", "rows", "records"):
            if isinstance(res.get(k), list):
                return res[k]
    return res if isinstance(res, list) else []


def _has_more(res) -> bool:
    return bool(isinstance(res, dict) and (res.get("metadata") or {}).get("hasMore"))


def ncb_read_all(table: str, filters=None, max_pages: int = 40) -> list:
    """Paged read (500/page, follows metadata.hasMore). Filters are equality params, e.g. {"season": 2026}.
    Rows are re-checked client-side so a filter the API ignores cannot leak other rows in."""
    out, page = [], 1
    filters = filters or {}
    while page <= max_pages:
        READ_SEQ[0] = READ_SEQ[0] + 1
        res = _ncb("GET", f"/read/{table}", dict(filters, page=page, limit=PAGE))
        rows = [r for r in _rows(res) if all(str(r.get(k)) == str(v) for k, v in filters.items())]
        out.extend(rows)
        if not _has_more(res):
            break
        page += 1
    return out


def ncb_find(table: str, field: str, value: str):
    rows = ncb_read_all(table, {field: value}, max_pages=2)
    return max(rows, key=lambda_free_id) if rows else None


def lambda_free_id(r):
    return int(r.get("id") or 0)


def ncb_upsert(table: str, field: str, record: dict, dry: bool) -> str:
    """Idempotent: update the row whose <field> matches, else create. dry=True writes nothing."""
    if dry:
        return "dry"
    existing = ncb_find(table, field, record[field])
    if existing and existing.get("id") is not None:
        _ncb("PUT", f"/update/{table}/{existing['id']}", body=record)
        return "updated"
    _ncb("POST", f"/create/{table}", body=record)
    return "created"


# NCB schema notes (v1.1): `inactives.window` is `inactive_window` on NCB (reserved word). There is no `row_key`
# column on any NCB table, so no payload sends one; upserts key on the natural columns instead.
# game_id / pred_id / line_id / grade_id are plain varchar text keys (e.g. 2026_08_CAR_GB), never numeric parent ids.


def ncb_upsert_on(table: str, fields: list, record: dict, dry: bool) -> str:
    """Idempotent upsert keyed by the natural columns in `fields` (equality filters; newest matching id wins).
    dry=True writes nothing. Used for inactives and load_log, which have no single varchar key."""
    if dry:
        return "dry"
    filters = {f: record[f] for f in fields if record.get(f) is not None}
    existing = None
    if filters:
        rows = ncb_read_all(table, filters, max_pages=4)
        if rows:
            existing = max(rows, key=lambda_free_id)
    if existing and existing.get("id") is not None:
        _ncb("PUT", f"/update/{table}/{existing['id']}", body=record)
        return "updated"
    _ncb("POST", f"/create/{table}", body=record)
    return "created"


def _is_date(s: str) -> bool:
    return len(s) == 10 and s[4] == "-" and s[7] == "-" and s.replace("-", "").isdigit()


def _note_key(note) -> str:
    try:
        d = json.loads(str(note or ""))
    except (TypeError, ValueError):
        return ""
    return str(d.get("request_key") or "") if isinstance(d, dict) else ""


def _load_log_existing(job: str, key_suffix: str):
    """Find a prior load_log row for (tbl, key_suffix) to update. NCB load_log has no row_key column.
    Date suffixes (daily/weekly reports) match the ET date prefix of ts_et; any other suffix
    (refreeze requests) must equal the request_key field of the row's JSON note."""
    rows = ncb_read_all("load_log", {"tbl": job}, max_pages=20)
    hits = []
    for r in rows:
        if _is_date(key_suffix):
            if str(r.get("ts_et") or "").startswith(key_suffix):
                hits.append(r)
        elif _note_key(r.get("note")) == key_suffix:
            hits.append(r)
    return max(hits, key=lambda_free_id) if hits else None


def log_row(job: str, mode: str, n: int, note, dry: bool, key_suffix: str = "") -> str:
    """One load_log row per run. NCB columns only: ts_et, tbl, mode, n, note (no row_key).

    key_suffix set (daily/weekly report per ET date, refreeze request per season|week|window):
    the matching existing row is updated, else one is created. No key_suffix: upsert on the
    natural columns ts_et + tbl + mode (a retry within the same second updates, never duplicates).
    """
    ts = iso_et(now_et())
    txt = note if isinstance(note, str) else json.dumps(note, default=str)
    rec = {"ts_et": ts, "tbl": job, "mode": mode, "n": int(n), "note": txt[:TEXT_MAX]}
    if dry:
        return "dry"
    if not key_suffix:
        return ncb_upsert_on("load_log", ["ts_et", "tbl", "mode"], rec, dry)
    existing = _load_log_existing(job, key_suffix)
    if existing and existing.get("id") is not None:
        _ncb("PUT", f"/update/load_log/{existing['id']}", body=rec)
        return "updated"
    _ncb("POST", "/create/load_log", body=rec)
    return "created"


def b01(v):
    return None if v is None else (1 if v else 0)
# ---------------- end shared helpers ----------------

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




# 222 self-heal relay ring (Dec 31 2026). Rings jay-ai-relay once per alert per ET day.
def _selfheal_secret(name):
    """Read one Notte function_env secret. Never logged."""
    try:
        import requests as _rq
        from notte_sdk import NotteClient
        api = NotteClient().functions
        r = _rq.get(api.server_url.rstrip("/") + "/secrets/" + name, params={"namespace": "function_env"},
                    headers=api.headers(), timeout=20)
        if r.status_code == 200:
            return str(r.json().get("value") or "")
    except Exception:
        pass
    return ""


def selfheal_ring(what, week, detail, mode, now):
    """POST one relay ring (to auto, role dev) per alert key per ET day. Never raises."""
    try:
        if mode != "auto":
            return "skipped (not auto)"
        day = now.strftime("%Y-%m-%d")
        key = f"{day}:{what}"
        if not KEYS.get("ncb") or not KEYS.get("ncb_instance"):
            return "skipped (no ncb for daily dedupe)"
        if _load_log_existing("notte:selfheal-ring", key):
            return "already rang today"
        relay_key = _selfheal_secret("AI_RELAY_MCP_ACCESS_KEY")
        if not relay_key:
            return "skipped (relay key unavailable)"
        note = f"Football IQ self-heal: {what}"
        body = (
            "Football IQ self-heal\n"
            f"Week: {week}\n"
            f"What failed: {what}\n"
            f"Detail: {detail}\n"
            f"When (ET): {now.isoformat()}\n"
            "TO: auto\nROLE: dev\n"
        )
        resp = requests.post(
            f"https://jay-ai-relay.netlify.app/doorbell/{relay_key}/ring",
            timeout=30,
            headers={"Content-Type": "application/json"},
            json={"from": "grok", "to": "auto", "role": "dev", "kind": "task", "note": note[:300], "body": body[:4000]},
        )
        if resp.status_code >= 300:
            return f"ring failed HTTP {resp.status_code}"
        log_row("notte:selfheal-ring", "auto", 1, {"request_key": key, "what": what, "week": week}, False, key)
        return "rang"
    except Exception as exc:
        return f"ring error {"exception"}"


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
        try:
            _sh_now = n
        except Exception:
            _sh_now = datetime.now(ET)
        out["selfheal_ring"] = selfheal_ring("weekly backup dispatch failed", out.get("week"), "exception", mode, _sh_now)
        out["ok"] = False
    finally:
        out["errors"] = ERRORS
        out["stats"] = dict(STATS, github_calls=GH["calls"])
        out.setdefault("ok", not ERRORS)
    return out
