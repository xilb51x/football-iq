#!/usr/bin/env python3
"""Sync Stage 2 Football IQ datasets to the dedicated football NoCodeBackend instance.

Default is a dry run (no network). --apply upserts into tables defined in ncb/tables.json
(coaches, referee_history, source_snapshots). Those three tables must be created first in
the NCB footballdb dashboard (see docs/NCB-SCHEMA.md); if a table is missing the dataset is
skipped with a clear log and this script does not fail the caller.

    python3 ncb/sync_stage2_metrics.py                          # dry run, default paths
    python3 ncb/sync_stage2_metrics.py --apply                  # write (needs NCB env)
    python3 ncb/sync_stage2_metrics.py --apply --metric-state /tmp/r21/metric_state.json

Env (never hardcoded, never printed): NOCODEBACKEND_API_KEY, NCB_INSTANCE
  (GitHub Actions maps secrets.NCB_FOOTBALL_KEY / secrets.NCB_FOOTBALL_INSTANCE onto these).
Football metrics only: no betting, line, odds, or Kalshi fields. Idempotent upserts by
row_key (repeated runs update, they do not append duplicates). load_log is upserted with a
stable row_key (gh:stage2-sync|...), not appended.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
import zoneinfo

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "football-db"))

from no_market_guard import banned  # noqa: E402

TEXT_MAX = 60000
CHUNK = 50000
ET = zoneinfo.ZoneInfo("America/New_York")
MISSING_RE = re.compile(
    r"not found|doesn'?t exist|does not exist|unknown table|no such table|table .* exist",
    re.I,
)
# NCB Quick Create auto-promotes columns named game_id/pred_id/line_id to FKs; `window` is reserved.
SNAPSHOT_TABLE = "source_snapshots"
COACHES_TABLE = "coaches"
REF_HIST_TABLE = "referee_history"
LOAD_TBL = "gh:stage2-sync"

STAGE2_TABLES = (COACHES_TABLE, REF_HIST_TABLE, SNAPSHOT_TABLE)
DEFAULT_MAX_CONSECUTIVE_FAILURES = 3


class CircuitOpen(Exception):
    """NCB looks down: stop remaining upserts so a publish window cannot stall."""

    def __init__(self, table, consecutive, limit):
        self.table = table
        self.consecutive = consecutive
        self.limit = limit
        msg = (f"CIRCUIT BREAKER: {consecutive} consecutive NCB failures on {table} "
               f"(limit {limit}); aborting remaining rows so the workflow cannot stall.")
        super().__init__(msg)


def now_et():
    return dt.datetime.now(ET).replace(microsecond=0).isoformat()


def sha1_of(obj):
    raw = obj if isinstance(obj, (bytes, bytearray)) else json.dumps(obj, sort_keys=True, default=str).encode()
    return hashlib.sha1(raw).hexdigest()


def is_missing_table(exc):
    msg = str(exc)
    if re.search(r"\b404\b", msg):
        return True
    return bool(MISSING_RE.search(msg))


def guard_record(table, rec):
    bad = [k for k in rec if banned(k)]
    if bad:
        raise SystemExit(f"FAIL no-market guard: {table} has banned columns {bad}")
    out = {}
    for k, v in rec.items():
        if v is None:
            out[k] = None
        elif isinstance(v, bool):
            out[k] = 1 if v else 0
        elif isinstance(v, str) and len(v) > TEXT_MAX:
            out[k] = v[:TEXT_MAX]
        else:
            out[k] = v
    return out


def _int(v, default=None):
    if v is None or v == "":
        return default
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def coaches_rows(path):
    """Yield NCB records from football/data/coaches_2026.csv (and future season files)."""
    p = pathlib.Path(path)
    if not p.is_file():
        return
    with p.open(newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            team = (raw.get("team") or "").strip()
            season = _int(raw.get("season"))
            week_from = _int(raw.get("week_from"))
            if not team or season is None or week_from is None:
                continue
            rec = {
                "row_key": f"{season}|{team}|{week_from}",
                "team": team,
                "season": season,
                "week_from": week_from,
                "week_to": _int(raw.get("week_to")),
                "hc": (raw.get("hc") or "")[:250],
                "hc_since": _int(raw.get("hc_since")),
                "oc": (raw.get("oc") or "")[:250],
                "oc_since": _int(raw.get("oc_since")),
                "dc": (raw.get("dc") or "")[:250],
                "dc_since": _int(raw.get("dc_since")),
                "off_play_caller": (raw.get("off_play_caller") or "")[:250],
                "off_play_caller_role": (raw.get("off_play_caller_role") or "")[:250],
                "off_pc_since": _int(raw.get("off_pc_since")),
                "def_play_caller": (raw.get("def_play_caller") or "")[:250],
                "def_play_caller_role": (raw.get("def_play_caller_role") or "")[:250],
                "def_pc_since": _int(raw.get("def_pc_since")),
                "notes": raw.get("notes") or "",
                "sources": raw.get("sources") or "",
                "updated_at_et": now_et(),
            }
            yield rec


def referee_history_rows(path):
    """Yield NCB records from football/data/referee_history.csv. Uses game_key (not game_id) to avoid NCB auto-FK."""
    p = pathlib.Path(path)
    if not p.is_file():
        return
    with p.open(newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            # Ban any unexpected betting columns in the source CSV.
            bad = [k for k in raw if banned(k)]
            if bad:
                raise SystemExit(f"FAIL no-market guard: referee_history.csv has banned columns {bad}")
            gkey = (raw.get("game_id") or raw.get("game_key") or "").strip()
            if not gkey:
                continue
            yield {
                "row_key": gkey,
                "game_key": gkey,
                "season": _int(raw.get("season")),
                "week": _int(raw.get("week")),
                "referee": (raw.get("referee") or "")[:250],
                "pens": _int(raw.get("pens")),
                "plays_g": _int(raw.get("plays_g")),
                "updated_at_et": now_et(),
            }


def snapshot_rows(dataset, season, week, publish_window, source_name, payload, built=""):
    """Chunk a JSON-serializable payload into source_snapshots rows (each content_json < 60k)."""
    text = payload if isinstance(payload, str) else json.dumps(payload, sort_keys=True, default=str)
    digest = sha1_of(text)
    pieces = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)] or [""]
    chunk_n = len(pieces)
    window = publish_window or "refit"
    for i, piece in enumerate(pieces):
        yield {
            "row_key": f"{dataset}|{season}|{week}|{window}|{source_name}|{i}",
            "dataset": dataset,
            "season": _int(season),
            "week": _int(week),
            "publish_window": window[:250],
            "source_name": str(source_name)[:250],
            "chunk_i": i,
            "chunk_n": chunk_n,
            "sha1": digest,
            "content_json": piece,
            "built": (built or "")[:250],
            "n": chunk_n,
            "updated_at_et": now_et(),
        }


def load_json(path):
    p = pathlib.Path(path)
    if not p.is_file():
        return None
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def banned_keys_in(obj, path=""):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            loc = f"{path}.{k}" if path else str(k)
            if banned(str(k)):
                found.append(loc)
            found.extend(banned_keys_in(v, loc))
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:50]):
            found.extend(banned_keys_in(v, f"{path}[{i}]"))
    return found


# 'book' only as its own word (book, book_odds, dk_book, ...), so facebook / bookkeeping / notebook are not flagged; kalshi, sportsbook and
# bookmaker are always flagged. The repo no_market_guard (odds, spread, draftkings, ...) still runs on every key as well.
KALSHI_KEY_RE = re.compile(r"kalshi|sportsbook|bookmak|(?<![a-z])book(?![a-z])", re.I)


def kalshi_keys_in(obj, path=""):
    """Kalshi / sportsbook / bookmaker-looking keys (the repo no_market_guard regex has no Kalshi term; Sleeper payloads carry kalshi_id)."""
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            loc = f"{path}.{k}" if path else str(k)
            if KALSHI_KEY_RE.search(str(k)):
                found.append(loc)
            found.extend(kalshi_keys_in(v, loc))
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:50]):
            found.extend(kalshi_keys_in(v, f"{path}[{i}]"))
    return found


def find_why_paths(football_root, week, publish_window=None):
    """Return existing WHY.json / METRICS_APPLIED.json pairs for this week (full + windows)."""
    root = pathlib.Path(football_root)
    weekdir = root / f"week{week}"
    found = []
    if publish_window and publish_window not in ("full", "refit", ""):
        candidates = [weekdir / "post_inactives" / publish_window, weekdir]
    else:
        candidates = [weekdir, weekdir / "pre_inactives"]
        post = weekdir / "post_inactives"
        if post.is_dir():
            candidates.extend(sorted(p for p in post.iterdir() if p.is_dir()))
    seen = set()
    for folder in candidates:
        why = folder / "WHY.json"
        applied = folder / "METRICS_APPLIED.json"
        if not why.is_file() and not applied.is_file():
            continue
        try:
            rel = str(folder.relative_to(weekdir)) if folder != weekdir else "full"
        except ValueError:
            rel = folder.name or "full"
        window = "full" if rel in (".", "full", "pre_inactives") else pathlib.Path(rel).name
        key = (str(why), str(applied), window)
        if key in seen:
            continue
        seen.add(key)
        found.append((why if why.is_file() else None, applied if applied.is_file() else None, window))
    return found


class SyncResult(dict):
    def bump(self, table, action, n=1):
        slot = self.setdefault(table, {"created": 0, "updated": 0, "skipped": 0, "missing_table": 0, "errors": 0})
        slot[action] = slot.get(action, 0) + n


def _missing_msg(table):
    print(f"NCB table {table!r} is not created yet. Create it in the footballdb dashboard "
          f"using the Stage 2 section of docs/NCB-SCHEMA.md; skipping {table}.")


def load_index(ncb, table, key, missing, cache):
    """One paged read per table per run. Returns (idx, by_key) or (None, {}) if the table is missing."""
    if table in missing:
        return None, {}
    if table in cache:
        return cache[table]
    try:
        rows = ncb.read_all(table)
    except Exception as e:
        if is_missing_table(e):
            missing.add(table)
            _missing_msg(table)
            cache[table] = (None, {})
            return None, {}
        raise
    idx, by_key = {}, {}
    for r in rows:
        if r.get(key) is None:
            continue
        k = str(r.get(key))
        idx[k] = r.get("id")
        by_key[k] = r
    cache[table] = (idx, by_key)
    return idx, by_key


def upsert_rows(ncb, table, key, rows, result, missing, apply, cache=None,
                max_consecutive_failures=DEFAULT_MAX_CONSECUTIVE_FAILURES):
    rows = list(rows)
    if not rows:
        return 0
    if not apply:
        for rec in rows:
            guard_record(table, rec)
            result.bump(table, "skipped")
        print(f"DRY {table}: {len(rows)} would upsert (idempotent key {key})")
        return len(rows)
    cache = {} if cache is None else cache
    limit = max(1, int(max_consecutive_failures or DEFAULT_MAX_CONSECUTIVE_FAILURES))
    try:
        idx, by_key = load_index(ncb, table, key, missing, cache)
    except Exception as e:
        if is_missing_table(e):
            missing.add(table)
            _missing_msg(table)
            result.bump(table, "missing_table", len(rows))
            return 0
        print(f"  ERROR {table} index/read: {str(e)[:200]}")
        result.bump(table, "errors")
        result.bump(table, "circuit_breaker")
        raise CircuitOpen(table, 1, limit) from e
    if idx is None and table in missing:
        result.bump(table, "missing_table", len(rows))
        return 0
    sent = 0
    consecutive = 0
    for rec in rows:
        rec = guard_record(table, rec)
        k = str(rec[key])
        prev = by_key.get(k) if table == SNAPSHOT_TABLE else None
        if prev and str(prev.get("sha1") or "") == str(rec.get("sha1") or "") \
                and int(prev.get("chunk_n") or 0) == int(rec.get("chunk_n") or 0):
            result.bump(table, "skipped")
            continue
        try:
            action = ncb.upsert(table, key, rec, idx)
            consecutive = 0
            result.bump(table, "updated" if action == "updated" else "created")
            if idx is not None:
                by_key[k] = rec
                # Do not invent an id for created rows (a fake id would PUT the wrong path).
            sent += 1
        except Exception as e:
            if is_missing_table(e):
                missing.add(table)
                _missing_msg(table)
                result.bump(table, "missing_table")
                return sent
            consecutive += 1
            result.bump(table, "errors")
            print(f"  ERROR {table} {k}: {str(e)[:200]}")
            if consecutive >= limit:
                result.bump(table, "circuit_breaker")
                print(f"CIRCUIT BREAKER: {consecutive} consecutive NCB failures on {table} "
                      f"(limit {limit}); aborting remaining rows so the workflow cannot stall.")
                raise CircuitOpen(table, consecutive, limit) from e
    print(f"APPLY {table}: {result[table]}")
    return sent


def drop_stale_snapshot_chunks(ncb, dataset, season, week, window, source_name, chunk_n, missing, apply):
    """After a shrink, delete leftover higher-index chunks so stale data cannot be reassembled."""
    if not apply or SNAPSHOT_TABLE in missing:
        return 0
    prefix = f"{dataset}|{season}|{week}|{window}|{source_name}|"
    try:
        rows = ncb.read_all(SNAPSHOT_TABLE)
    except Exception as e:
        if is_missing_table(e):
            missing.add(SNAPSHOT_TABLE)
            return 0
        print(f"  WARN could not list {SNAPSHOT_TABLE} to drop stale chunks: {str(e)[:200]}")
        return 0
    dropped = 0
    for r in rows:
        key = str(r.get("row_key") or "")
        if not key.startswith(prefix):
            continue
        try:
            i = int(key.rsplit("|", 1)[-1])
        except ValueError:
            continue
        if i >= chunk_n and r.get("id") is not None:
            try:
                ncb._req("DELETE", f"/delete/{SNAPSHOT_TABLE}/{r['id']}")
                dropped += 1
            except Exception as e:
                print(f"  WARN delete stale chunk {key}: {str(e)[:200]}")
    return dropped


def upsert_load_log(ncb, season, week, publish_window, summary, apply, missing):
    """Idempotent load_log write (stable row_key). Fail-soft; never appends a new row for the same key."""
    if not apply or "load_log" in missing:
        return "dry" if not apply else "skipped"
    rec = {
        "row_key": f"{LOAD_TBL}|{season}|{week}|{publish_window or 'refit'}",
        "ts_et": now_et(),
        "tbl": LOAD_TBL,
        "mode": "apply",
        "n": int(summary.get("n_upserted") or 0),
        "note": json.dumps({
            "season": season, "week": week, "publish_window": publish_window or "refit",
            "created": summary.get("created"), "updated": summary.get("updated"),
            "skipped": summary.get("skipped"), "missing_table": summary.get("missing_table"),
        })[:250],
    }
    rec = guard_record("load_log", rec)
    try:
        idx = ncb.index("load_log", "row_key")
        # If the live table has no row_key column, index values are all None; fall back to tbl+note prefix match.
        if not any(idx):
            rows = ncb.read_all("load_log")
            want = rec["row_key"]
            for r in rows:
                note = r.get("note") or ""
                if r.get("tbl") == LOAD_TBL and (r.get("row_key") == want or want in str(note)):
                    if r.get("id") is not None:
                        ncb._req("PUT", f"/update/load_log/{r['id']}", body=rec)
                        return "updated"
            ncb._req("POST", "/create/load_log", body=rec)
            return "created"
        return ncb.upsert("load_log", "row_key", rec, idx)
    except Exception as e:
        if is_missing_table(e):
            missing.add("load_log")
            print("NCB table 'load_log' missing or unreadable; skipping load_log write.")
            return "missing_table"
        print(f"  WARN load_log upsert failed (non-fatal): {str(e)[:200]}")
        return "error"


def summarize(result):
    out = {"created": 0, "updated": 0, "skipped": 0, "missing_table": 0, "errors": 0,
           "circuit_breaker": 0, "n_upserted": 0}
    for slot in result.values():
        if not isinstance(slot, dict):
            continue
        for k in ("created", "updated", "skipped", "missing_table", "errors", "circuit_breaker"):
            out[k] += int(slot.get(k) or 0)
    out["n_upserted"] = out["created"] + out["updated"]
    return out


def refuse_non_football_instance(instance, apply):
    inst = (instance or os.environ.get("NCB_INSTANCE") or "")
    if apply and "football" not in inst.lower():
        raise SystemExit("FAIL NCB_INSTANCE is not the football instance (value not printed)")


def run(args, ncb=None):
    apply = bool(args.apply) and not bool(args.dry_run)
    # --dry-run wins if both are set; default is dry.
    if not args.apply:
        apply = False
    refuse_non_football_instance(getattr(args, "instance", None), apply)
    if ncb is None:
        from client import NCB
        ncb = NCB(dry=not apply, key=getattr(args, "key", None), instance=getattr(args, "instance", None))
    result = SyncResult()
    missing = set()
    cache = {}
    max_fail = int(getattr(args, "max_consecutive_failures", DEFAULT_MAX_CONSECUTIVE_FAILURES)
                   or DEFAULT_MAX_CONSECUTIVE_FAILURES)
    season = args.season
    week = args.week
    window = args.publish_window or ("full" if args.why or args.metrics_applied else "refit")
    circuit = None

    def _up(table, key, rows):
        nonlocal circuit
        if circuit is not None:
            return 0
        try:
            return upsert_rows(ncb, table, key, rows, result, missing, apply, cache=cache,
                               max_consecutive_failures=max_fail)
        except CircuitOpen as e:
            circuit = e
            print(str(e))
            return 0

    # --- coaches CSV (repo-tracked)
    if args.coaches:
        if pathlib.Path(args.coaches).is_file():
            rows = list(coaches_rows(args.coaches))
            if rows and season is None:
                season = rows[0]["season"]
            _up(COACHES_TABLE, "row_key", rows)
        else:
            print(f"SKIP coaches: file not found ({args.coaches})")

    # --- referee_history CSV (repo-tracked)
    if args.referee_history:
        if pathlib.Path(args.referee_history).is_file():
            _up(REF_HIST_TABLE, "row_key", referee_history_rows(args.referee_history))
        else:
            print(f"SKIP referee_history: file not found ({args.referee_history})")

    # --- metric_state.json (R21 fit artifact)
    if args.metric_state and pathlib.Path(args.metric_state).is_file():
        state = load_json(args.metric_state)
        if state is None:
            print(f"SKIP metric_state: unreadable ({args.metric_state})")
        else:
            bad = banned_keys_in(state)
            if bad:
                print(f"SKIP metric_state: no-market guard hit keys {bad[:8]}")
            else:
                season = season or state.get("season")
                week = week or state.get("week")
                built = str(state.get("built") or "")
                snap_window = "refit"
                rows = list(snapshot_rows("metric_state", season, week, snap_window,
                                          "metric_state.json", state, built=built))
                _up(SNAPSHOT_TABLE, "row_key", rows)
                if rows and circuit is None:
                    drop_stale_snapshot_chunks(ncb, "metric_state", season, week, snap_window,
                                               "metric_state.json", rows[0]["chunk_n"], missing, apply)
                priors = state.get("referee_priors") or {}
                if priors:
                    prow = list(snapshot_rows("referee_priors", season, week, snap_window,
                                              "referee_priors.json", priors, built=built))
                    _up(SNAPSHOT_TABLE, "row_key", prow)
                    if prow and circuit is None:
                        drop_stale_snapshot_chunks(ncb, "referee_priors", season, week, snap_window,
                                                   "referee_priors.json", prow[0]["chunk_n"], missing, apply)
    elif args.metric_state:
        print(f"SKIP metric_state: file not found ({args.metric_state})")

    # --- Stage 3 free-source last-good snapshots (ESPN trench history, participation priors, Sleeper context).
    # Same table (source_snapshots), same chunking, same circuit breaker; no new NCB tables. Football data only (guard on every part).
    if args.free_sources_snapshot:
        fp = pathlib.Path(args.free_sources_snapshot)
        snap = load_json(fp) if fp.is_file() else None
        if snap is None:
            print(f"SKIP free_sources: snapshot unreadable or not found ({args.free_sources_snapshot})")
        else:
            built = str(snap.get("built") or "")
            for part in ("espn_trench", "participation_priors", "sharp_personnel", "sharp_coverage", "sleeper"):
                payload = snap.get(part)
                if not payload:
                    print(f"SKIP free_sources.{part}: empty (nothing to back up)")
                    continue
                bad = banned_keys_in(payload) + kalshi_keys_in(payload)
                if bad:
                    print(f"SKIP free_sources.{part}: no-market guard hit keys {bad[:8]}")
                    continue
                rows = list(snapshot_rows("free_sources", season or 0, week or 0, "refit", f"{part}.json", payload, built=built))
                _up(SNAPSHOT_TABLE, "row_key", rows)
                if rows and circuit is None:
                    drop_stale_snapshot_chunks(ncb, "free_sources", season or 0, week or 0, "refit",
                                               f"{part}.json", rows[0]["chunk_n"], missing, apply)

    # --- live referee assignment cache (optional, publish-time)
    if args.referee_assignments:
        p = pathlib.Path(args.referee_assignments)
        if p.is_file():
            data = load_json(p)
            if data is not None:
                bad = banned_keys_in(data)
                if bad:
                    print(f"SKIP referee_assignments: no-market guard hit keys {bad[:8]}")
                else:
                    rows = list(snapshot_rows("referee_assignments", season or 0, week or 0,
                                              window, "referee_assignments.json", data))
                    _up(SNAPSHOT_TABLE, "row_key", rows)
                    if rows and circuit is None:
                        drop_stale_snapshot_chunks(ncb, "referee_assignments", season or 0, week or 0,
                                                   window, "referee_assignments.json",
                                                   rows[0]["chunk_n"], missing, apply)
        else:
            print(f"SKIP referee_assignments: file not found ({args.referee_assignments})")

    # --- WHY.json / METRICS_APPLIED.json (explicit paths and/or auto-discover)
    pairs = []
    if args.why or args.metrics_applied:
        pairs.append((
            pathlib.Path(args.why) if args.why else None,
            pathlib.Path(args.metrics_applied) if args.metrics_applied else None,
            window,
        ))
    if args.football_root and week is not None:
        pairs.extend(find_why_paths(args.football_root, week, args.publish_window))

    seen_files = set()
    for why_p, applied_p, win in pairs:
        for dataset, path, source_name in (
            ("why", why_p, "WHY.json"),
            ("metrics_applied", applied_p, "METRICS_APPLIED.json"),
        ):
            if path is None:
                continue
            path = pathlib.Path(path)
            if not path.is_file() or str(path) in seen_files:
                continue
            seen_files.add(str(path))
            payload = load_json(path)
            if payload is None:
                print(f"SKIP {dataset}: unreadable ({path})")
                continue
            bad = banned_keys_in(payload)
            if bad:
                print(f"SKIP {dataset}: no-market guard hit keys {bad[:8]}")
                continue
            built = ""
            if isinstance(payload, dict):
                built = str(payload.get("asof") or payload.get("built") or "")
                season = season or payload.get("season")
                week = week or payload.get("week")
            rows = list(snapshot_rows(dataset, season or 0, week or 0, win, source_name, payload, built=built))
            _up(SNAPSHOT_TABLE, "row_key", rows)
            if rows and circuit is None:
                drop_stale_snapshot_chunks(ncb, dataset, season or 0, week or 0, win,
                                           source_name, rows[0]["chunk_n"], missing, apply)

    totals = summarize(result)
    if apply and circuit is None:
        totals["load_log"] = upsert_load_log(ncb, season, week, window, totals, apply, missing)
    elif circuit is not None:
        totals["load_log"] = "circuit_open"
        totals["circuit_open"] = True
    # Never print env or secret values.
    print(json.dumps({"mode": "APPLY" if apply else "DRY", "season": season, "week": week,
                      "publish_window": window, "tables": dict(result), "totals": totals,
                      "missing_tables": sorted(missing), "ncb_calls": getattr(ncb, "calls", 0)}))
    # Fail-soft: missing tables and missing files are not an error. Only row-level errors fail.
    return 1 if totals["errors"] or totals.get("circuit_breaker") or circuit is not None else 0


def build_parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write to NCB (default is dry run)")
    ap.add_argument("--dry-run", action="store_true", help="force dry run even if --apply is set")
    ap.add_argument("--season", type=int)
    ap.add_argument("--week", type=int)
    ap.add_argument("--publish-window", default="", help="full | tnf | 1pm | late | snf | mnf | refit | ...")
    ap.add_argument("--coaches", default=str(REPO / "football/data/coaches_2026.csv"))
    ap.add_argument("--referee-history", default=str(REPO / "football/data/referee_history.csv"))
    ap.add_argument("--metric-state", default="", help="path to metric_state.json (R21 artifact)")
    ap.add_argument("--free-sources-snapshot", default="", help="path to free_sources_snapshot.json (Stage 3 last-good backup)")
    ap.add_argument("--why", default="", help="path to a WHY.json")
    ap.add_argument("--metrics-applied", default="", help="path to a METRICS_APPLIED.json")
    ap.add_argument("--referee-assignments", default="", help="optional live cache JSON")
    ap.add_argument("--football-root", default="", help="auto-discover weekN/**/WHY.json + METRICS_APPLIED.json")
    ap.add_argument("--fail-soft", action="store_true", default=True,
                    help="kept for callers; missing tables already exit 0")
    ap.add_argument("--max-consecutive-failures", type=int,
                    default=DEFAULT_MAX_CONSECUTIVE_FAILURES,
                    help="abort a table after this many consecutive NCB HTTP/network failures (default 3)")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except SystemExit as e:
        if isinstance(e.code, int):
            return e.code
        print(str(e))
        return 2


if __name__ == "__main__":
    sys.exit(main())
