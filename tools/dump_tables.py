#!/usr/bin/env python3
"""dump_tables.py DB OUTDIR t1 t2 ... - export tables/views (all columns, deterministic order) to parquet for row-level parity (t850u)."""
import sys, os, duckdb
db, out, tabs = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True); con = duckdb.connect(db, read_only=True)
for t in tabs:
    cols = ", ".join('"%s"' % c[0] for c in con.execute(f'describe "{t}"').fetchall())
    con.execute(f"copy (select * from \"{t}\" order by {cols}) to '{out}/{t}.parquet' (format parquet)"); print("dumped", t)
