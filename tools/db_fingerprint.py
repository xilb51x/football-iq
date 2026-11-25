#!/usr/bin/env python3
"""db_fingerprint.py - read-only parity fingerprint of football.duckdb (t847u football DB move, Nov 23 2026).
Per table/view: row count and, for tables under MAX_ROWS rows (or the season-2026 slice of bigger tables with a season column),
an order-independent content hash: sum of hash(row) over all rows. Same rows in any order -> same hash.
usage: db_fingerprint.py DB [--out file.json]      compare: db_fingerprint.py --compare a.json b.json"""
import json, sys, duckdb
MAX_ROWS = 3_000_000
def fp(db):
    con = duckdb.connect(db, read_only=True); out = {}
    for (t,) in con.execute("select table_name from information_schema.tables where table_schema='main' order by 1").fetchall():
        q = '"' + t.replace('"', '""') + '"'
        n = con.execute(f"select count(*) from {q}").fetchone()[0]
        desc = con.execute(f"describe {q}").fetchall(); cols = [r[0] for r in desc]
        # t850u (Nov 24 2026): normalize run noise proven by row-level diff (parity/football_db_2026-11-24_rowdiff.json):
        # run stamps (ts_et, *_at_et), 'pulled <time> ET' inside inactives.sources, DOUBLE last-ULP (float sum order) -> round 9 dp.
        sel = []
        for cn, ty, *_ in desc:
            c = '"' + cn.replace('"', '""') + '"'
            if cn == "ts_et" or cn.endswith("_at_et"): continue
            if ty == "DOUBLE": sel.append(f"round({c}, 9)")
            elif cn == "sources" and ty == "VARCHAR": sel.append(f"regexp_replace({c}, 'pulled [0-9-]+ [0-9:]+ ET', 'pulled <ts>')")
            else: sel.append(c)
        rowx = "row(" + ", ".join(sel) + ")" if sel else q
        where = "where season = 2026" if (n > MAX_ROWS and "season" in cols) else ("" if n <= MAX_ROWS else None)
        h = None
        if where is not None:
            try: h = str(con.execute(f"select sum(hash(x)) from (select {rowx} as x from {q} {where})").fetchone()[0])
            except Exception as e: h = "ERR " + type(e).__name__
        out[t] = {"rows": n, "hash": h, "scope": "all" if where == "" else ("2026" if where else "count-only")}
    return out
def compare(a, b):
    A, B = json.load(open(a)), json.load(open(b)); diff = []
    for t in sorted(set(A) | set(B)):
        if A.get(t) != B.get(t): diff.append(f"{t}: {A.get(t)} != {B.get(t)}")
    print(f"tables {len(A)} vs {len(B)}; differing {len(diff)}"); print("\n".join(diff[:60])); return 1 if diff else 0
if __name__ == "__main__":
    if sys.argv[1] == "--compare": sys.exit(compare(sys.argv[2], sys.argv[3]))
    r = fp(sys.argv[1]); s = json.dumps(r, indent=1, sort_keys=True)
    if "--out" in sys.argv: open(sys.argv[sys.argv.index("--out") + 1], "w").write(s)
    print(f"fingerprint {len(r)} tables")
