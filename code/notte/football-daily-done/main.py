"""
Football IQ daily done + ideas — Notte function (7:00 PM ET; FILE ONLY; DISABLED until James approves).

No-model gate from the old Grok routine, made deterministic:
  - reads today's (ET) NCB `load_log` rows and today's `prediction_grades` (graded_at_et today);
  - nothing happened -> the report is the single line "DONE: nothing today";
  - otherwise -> DONE (up to 3 lines with the jobs that ran), KPI (season floor hit rate by stat
    vs the 90% target, ON/BEHIND/NO DATA), RISKS (job errors seen in today's load_log notes),
    NEEDS: none.  IDEAS / LEARNED / COLLAB need judgment and stay with the bot (docs/ROUTINES.md).
Output: stored in NCB `load_log` (tbl = report:daily-done, one row per ET date matched on ts_et; no row_key) and
returned; box/pull_reports.py writes /workspace/knowledge/daily-ideas/<date>/football-iq-bot.md.
Sends no messages.  Modes: auto, dry.  Keys are run inputs; never printed.
"""

VERSION = "football-daily-done v1.1 2026-11-12"
FLOOR_TARGET = 0.90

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


def run(ncb_api_key: str = "", ncb_instance: str = "", mode: str = "auto", season: int = 2026):
    KEYS.update({"ncb": ncb_api_key.strip(), "ncb_instance": ncb_instance.strip()})
    started = time.time()
    dry = mode != "auto"
    out = {"version": VERSION, "mode": mode}
    try:
        n = now_et()
        day = n.strftime("%Y-%m-%d")
        logs = [r for r in ncb_read_all("load_log", max_pages=10)
                if str(r.get("ts_et", "")).startswith(day) and not str(r.get("tbl", "")).startswith("report:")]
        grades = ncb_read_all("prediction_grades", {"season": int(season)})
        today = [r for r in grades if str(r.get("graded_at_et", "")).startswith(day)]
        if not logs and not today:
            md = "DONE: nothing today"
        else:
            jobs = {}
            for r in logs:
                jobs.setdefault(str(r.get("tbl")), 0)
                jobs[str(r.get("tbl"))] = jobs[str(r.get("tbl"))] + int(float(r.get("n") or 0))
            done = [f"- {t}: {k} rows (proof: NCB load_log {day})" for t, k in sorted(jobs.items())][:3]
            if today:
                done = (done + [f"- graded {len(today)} prediction rows today (proof: NCB prediction_grades graded_at_et {day})"])[:3]
            kpi = []
            lines = [r for r in grades if r.get("kind") == "line" and str(r.get("is_test")) in ("0", "False", "false", "None", "")]
            by = {}
            for r in lines:
                if r.get("floor_hit") not in (None, "", "None"):
                    by.setdefault(str(r.get("stat")), []).append(int(float(r["floor_hit"])))
            at = sum(1 for v in by.values() if v and sum(v) / len(v) >= FLOOR_TARGET)
            kpi.append(f"- floor categories at 90%+ | {at} of {len(by)} | all | {'ON' if by and at == len(by) else 'BEHIND' if by else 'NO DATA'} | NCB prediction_grades")
            risks = [f"- {r.get('tbl')} reported errors | M | M | check the run output" for r in logs if '"errors": [' in str(r.get("note")) and '"errors": []' not in str(r.get("note"))][:3]
            md = "\n".join(["DONE"] + done + ["KPI"] + kpi + ["RISKS"] + (risks or ["- none"]) + ["NEEDS", "- none",
                            f"(generated by {VERSION}; IDEAS/LEARNED/COLLAB are bot judgment, not automated)"])
        out["report"] = md
        log_row("report:daily-done", mode, len(logs) + len(today), md, dry, key_suffix=day)
    except Exception as exc:
        _err("run", exc)
    out.update({"errors": ERRORS, **STATS, "seconds": round(time.time() - started)})
    return out
