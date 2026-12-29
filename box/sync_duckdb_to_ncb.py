#!/usr/bin/env python3
"""DuckDB -> NoCodeBackend sync for the Football IQ operational tables (box side; safe and idempotent).

Reads football.duckdb READ-ONLY and upserts the slim operational tables listed in ncb/tables.json into the
dedicated football NCB instance. The warehouse (pbp, player_week, snaps, ngs, ... 46 tables) is never sent.

    python3 box/sync_duckdb_to_ncb.py                    # DRY RUN (default): counts + changed rows, no network
    python3 box/sync_duckdb_to_ncb.py --apply            # write; needs NOCODEBACKEND_API_KEY + NCB_INSTANCE in env
    python3 box/sync_duckdb_to_ncb.py --apply --tables prediction_grades,predictions_frozen
Env: FOOTBALL_DB (default /workspace/football-db/football.duckdb), SYNC_STATE (default <repo>/box/state/ncb_sync_state.json)

Idempotent: each row has a stable key (natural key or row_key, see ncb/tables.json). A sha1 of the row is kept in
the local state file, so unchanged rows are skipped and a re-run after a failure only sends what is left.
Rows are converted for NCB: booleans -> 0/1, timestamps -> ISO text, NaN -> null, long text cut at 60000 chars.
v2.0 (2026-12-18): text in a VARCHAR(N) column (types from ncb/tables.json) is cut to N characters, ending in
"...", before hashing and sending, and a TRUNC line says which row and column. This fixes the Dec 14 MNF freeze sync
error "Data too long for column 'note'" on predictions_frozen (note is VARCHAR(255)). DuckDB keeps the full text.
v2.1 (2026-12-28, MNF): --season/--week send only that week's rows, and --max-seconds stops sending after a time budget
(the rest is left for the next run; not an error). On Actions the state file does not persist, so a window freeze
re-sent every week's frozen lines: the Dec 28 MNF window spent 34 min here (3,740 rows, weeks 7-16) and the 8:00 PM
pre-kickoff QB/lineup re-check waited behind it until 8:08 PM. refreeze_post_inactives.sh now syncs the current week only.
The no-market guard (football-db/no_market_guard.py banned()) runs on every column name first; any hit aborts.
After a successful --apply it writes one load_log row (tbl = box:sync) that the Notte nightly uses as freshness."""
import os, re, sys, json, math, hashlib, argparse, datetime, pathlib
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "ncb")); sys.path.insert(0, str(REPO / "football-db"))
from no_market_guard import banned  # noqa: E402

DB = os.environ.get("FOOTBALL_DB", "/workspace/football-db/football.duckdb")
STATE = pathlib.Path(os.environ.get("SYNC_STATE", str(HERE / "state" / "ncb_sync_state.json")))
DEFS = json.load(open(REPO / "ncb" / "tables.json"))["tables"]
TEXT_MAX = 60000
SYNC_VERSION = "2.1"
_VARCHAR = re.compile(r"^\s*VARCHAR\s*\(\s*(\d+)\s*\)", re.I)


def col_limits(d):
    """{column: max characters} for every VARCHAR(N) column in a tables.json table definition."""
    out = {}
    for c in d.get("columns") or []:
        m = _VARCHAR.match(str(c.get("type") or ""))
        if m:
            out[c["name"]] = int(m.group(1))
    return out


def fit(v, n):
    """Cut text to n characters, ending in '...' so a reader can see it was cut."""
    if not isinstance(v, str) or len(v) <= n:
        return v
    return v[:max(n - 3, 0)] + "..." if n > 3 else v[:n]


def fit_row(r, limits, table="", log=None):
    """Cut every VARCHAR(N) column of one row to its N; report each cut once through log(text)."""
    for k, n in limits.items():
        v = r.get(k)
        if isinstance(v, str) and len(v) > n:
            r[k] = fit(v, n)
            if log:
                log(f"  TRUNC {table} {k}: {len(v)} chars cut to {n} (full text stays in DuckDB)")
    return r


def clean(v):
    if v is None: return None
    if isinstance(v, bool): return 1 if v else 0
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)): return None
    if isinstance(v, (datetime.datetime, datetime.date)): return v.isoformat()
    if hasattr(v, "item"): return clean(v.item())          # numpy scalars
    if isinstance(v, str) and len(v) > TEXT_MAX: return v[:TEXT_MAX]
    return v


def rows_for(con, table, d):
    key_expr = next((c["note"].split("= ", 1)[1] for c in d["columns"] if c["name"] == "row_key"), None)
    sel = (f"{key_expr} as row_key, " if key_expr else "") + "*"
    cur = con.execute(f"select {sel} from {table} where {d['sync_filter']}")
    names = [x[0] for x in cur.description]
    bad = [n for n in names if banned(n)]
    if bad:
        raise SystemExit(f"FAIL no-market guard: {table} has banned columns {bad}")
    seen = set()
    key = d["upsert_key"]
    limits = col_limits(d)
    for tup in cur.fetchall():
        r = {n: clean(v) for n, v in zip(names, tup)}
        fit_row(r, limits, f"{table} {r.get(key)}", print)
        if r[key] in seen:          # exact-duplicate source rows (e.g. repeated load_log lines) collapse to one
            continue
        seen.add(r[key])
        yield r


def to_ncb(r, d):
    """Row as NCB stores it: drop columns NCB does not have, rename reserved words (tables.json ncb_drop / ncb_rename)."""
    out = {k: v for k, v in r.items() if k not in set(d.get("ncb_drop") or [])}
    for a, b in (d.get("ncb_rename") or {}).items():
        if a in out:
            out[b] = out.pop(a)
    return out


def nat_key(rec, fields):
    return tuple(str(rec.get(f)) for f in fields)


def natural_index(ncb, table, fields):
    """{natural key tuple: newest NCB id} in one paged read (tables with no single key column, e.g. inactives)."""
    idx = {}
    for r in ncb.read_all(table):
        k = nat_key(r, fields)
        if r.get("id") is not None and (k not in idx or int(r["id"]) > int(idx[k])):
            idx[k] = r["id"]
    return idx


def natural_upsert(ncb, table, fields, rec, idx):
    if ncb.dry:
        return "dry"
    rid = idx.get(nat_key(rec, fields))
    if rid is not None:
        ncb._req("PUT", f"/update/{table}/{rid}", body=rec); return "updated"
    ncb._req("POST", f"/create/{table}", body=rec); return "created"


def in_scope(r, season=None, week=None):
    """v2.1: True when the row matches --season/--week. A table without that column is not filtered on it."""
    for col, want in (("season", season), ("week", week)):
        if want is None or col not in r:
            continue
        try:
            if int(r[col]) != int(want):
                return False
        except (TypeError, ValueError):
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true"); ap.add_argument("--tables")
    ap.add_argument("--season", type=int, help="only rows of this season (tables with a season column)")
    ap.add_argument("--week", type=int, help="only rows of this week (tables with a week column)")
    ap.add_argument("--max-seconds", type=float, default=0, help="stop sending after this many seconds (0 = no limit)")
    a = ap.parse_args()
    import time as _time
    t0 = _time.time()
    print(f"sync_duckdb_to_ncb v{SYNC_VERSION}")
    import duckdb
    con = duckdb.connect(DB, read_only=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    # Stage 2 tables (coaches, referee_history, source_snapshots) live in NCB only;
    # they are not in DuckDB. Default list skips any table with sync_from_duckdb=false.
    want = a.tables.split(",") if a.tables else [n for n, d in DEFS.items() if d.get("sync_from_duckdb", True)]
    from client import NCB
    ncb = NCB(dry=not a.apply)
    total = {"changed": 0, "unchanged": 0, "errors": 0}
    for t in want:
        d = DEFS[t]; key = d["upsert_key"]; st = state.setdefault(t, {})
        nat = d.get("ncb_natural_key")
        try:
            idx = (natural_index(ncb, t, nat) if nat else ncb.index(t, key)) if a.apply else None
        except Exception as e:
            print(f"  ERROR {t}: could not read the NCB index ({str(e)[:200]})"); total["errors"] += 1
            print(f"APPLY {t}: 0 to send, 0 unchanged, 1 errors"); continue
        ch = un = er = de = 0
        for r in rows_for(con, t, d):
            if not in_scope(r, a.season, a.week):
                continue
            if a.max_seconds and _time.time() - t0 >= a.max_seconds:
                de += 1; continue
            k = str(r[key]); h = hashlib.sha1(json.dumps(r, sort_keys=True, default=str).encode()).hexdigest()
            if st.get(k) == h:
                un += 1; continue
            try:
                if nat:
                    rec = to_ncb(r, d)
                    natural_upsert(ncb, t, nat, rec, idx)   # rows_for already collapses repeats of the same key
                else:
                    ncb.upsert(t, key, r, idx)
                if a.apply: st[k] = h
                ch += 1
            except Exception as e:
                er += 1; print(f"  ERROR {t} {k}: {str(e)[:200]}")
        if a.apply:
            STATE.parent.mkdir(parents=True, exist_ok=True); STATE.write_text(json.dumps(state))   # checkpoint per table
        print(f"{'APPLY' if a.apply else 'DRY'} {t}: {ch} to send, {un} unchanged, {er} errors" + (f", {de} left for the next run (time budget)" if de else ""))
        total["changed"] += ch; total["unchanged"] += un; total["errors"] += er
    if a.apply and total["errors"] == 0:
        ts = datetime.datetime.now().astimezone().replace(microsecond=0).isoformat()
        ncb.upsert("load_log", "row_key", {"row_key": f"box:sync|{ts}", "ts_et": ts, "tbl": "box:sync", "mode": "apply",
                                           "n": total["changed"], "note": json.dumps(total)})
    print(json.dumps(total), f"ncb_calls={ncb.calls}")
    if total["errors"]:
        # Dec 11 2026 (P0): 1,334 errors used to scroll past inside a green run. Say it loudly; the caller fails the step.
        print(f"NCB SYNC FAIL: {total['errors']} write error(s) of {ncb.calls} calls (see ERROR lines above)")
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error::NCB SYNC FAIL: {total['errors']} write error(s)")
    sys.exit(1 if total["errors"] else 0)


if __name__ == "__main__":
    main()
