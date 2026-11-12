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
