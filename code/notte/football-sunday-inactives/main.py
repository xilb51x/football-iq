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
