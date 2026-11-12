#!/usr/bin/env python3
"""Write the Notte report rows (NCB load_log tbl report:*) to the bot team's files on the box. File only; no messages.
    report:daily-done     -> /workspace/knowledge/daily-ideas/<date>/football-iq-bot.md
    report:weekly-review  -> /workspace/knowledge/weekly-review/<date>/Football IQ Bot.md  (numbers part; the bot adds OPEN TASKS/NEEDS/IDEAS)
Usage: python3 box/pull_reports.py [--date YYYY-MM-DD] [--dry-run]     Env: NOCODEBACKEND_API_KEY, NCB_INSTANCE, KNOWLEDGE_ROOT (default /workspace/knowledge)
Never overwrites a file that is newer than the report row unless --force."""
import os, sys, argparse, datetime, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "ncb"))
from client import NCB
K = pathlib.Path(os.environ.get("KNOWLEDGE_ROOT", "/workspace/knowledge"))
DEST = {"report:daily-done": "daily-ideas/{d}/football-iq-bot.md", "report:weekly-review": "weekly-review/{d}/Football IQ Bot.md"}
ap = argparse.ArgumentParser(); ap.add_argument("--date", default=datetime.date.today().isoformat())
ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
ncb = NCB()
for tbl, pat in DEST.items():
    rows = [r for r in ncb.read_all("load_log", {"tbl": tbl}) if str(r.get("row_key", "")).endswith(a.date)]
    if not rows:
        print(f"none {tbl} {a.date}"); continue
    r = rows[-1]; p = K / pat.format(d=a.date)
    if p.exists() and not a.force:
        print(f"SKIP exists {p} (use --force)"); continue
    print(f"{'would write' if a.dry_run else 'write'} {p} ({len(str(r.get('note') or ''))} chars)")
    if not a.dry_run:
        p.parent.mkdir(parents=True, exist_ok=True); p.write_text(str(r.get("note") or "") + "\n")
