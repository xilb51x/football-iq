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

VERSION = "football-publish-dispatch v1.1 2026-12-31"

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


# b20261202_notte_secrets helper
def _nte_secret(name):
    """Read one Notte function_env secret with the runtime's own login. Never logged or returned."""
    try:
        import requests
        from notte_sdk import NotteClient
        api = NotteClient().functions
        r = requests.get(api.server_url.rstrip('/') + '/secrets/' + name, params={'namespace': 'function_env'},
                         headers=api.headers(), timeout=20)
        if r.status_code == 200:
            return str(r.json().get('value') or '')
    except Exception:
        pass
    return ''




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


def run(gh_token: str = "", ncb_api_key: str = "", ncb_instance: str = "", mode: str = "dry", action: str = "auto",
        season: int = 2026, week: int = 0, repo: str = "xilb51x/football-iq", workflow: str = "football-publish.yml",
        ref: str = "main", now_override: str = "", time_budget_s: int = 120):
    # b20261202_notte_secrets: empty secret variables are read from Notte function_env secrets
    gh_token = gh_token or _nte_secret('FOOTBALL_GH_DISPATCH_TOKEN')
    ncb_api_key = ncb_api_key or _nte_secret('FOOTBALL_IQ_NCB_SECRET_KEY')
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
            out["selfheal_ring"] = selfheal_ring("slate_missing", wk, "watchdog result.alert = slate_missing", mode, n) if out.get("alert") == "slate_missing" else None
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
        try:
            _sh_now = n
        except Exception:
            _sh_now = datetime.now(ET)
        out["selfheal_ring"] = selfheal_ring("publish dispatch failed", out.get("week"), "exception", mode, _sh_now)
        out["ok"] = False
    out["errors"] = ERRORS
    out["stats"] = STATS
    out.setdefault("ok", not ERRORS)
    return out
