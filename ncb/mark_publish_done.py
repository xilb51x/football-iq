#!/usr/bin/env python3
"""Write one football NCB load_log row tbl=gh:publish-done (note.request_key = <season>w<week>:<action>) after a publish.
Read by the Notte football-publish-dispatch watchdog. Keys from env only (NOCODEBACKEND_API_KEY, NCB_INSTANCE); never printed.
Usage: mark_publish_done.py <request_key> [dispatch_request_key]   DRY=1: print only."""
import datetime as dt, json, os, sys, zoneinfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import NCB
key = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else ""
if "football" not in os.environ.get("NCB_INSTANCE", "football").lower(): sys.exit("FAIL NCB_INSTANCE is not the football instance")
ts = dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")).replace(microsecond=0).isoformat()
rec = {"ts_et": ts, "tbl": "gh:publish-done", "mode": "auto", "n": 1, "note": json.dumps({"request_key": key, "dispatch": src, "shadow": bool(os.environ.get("SHADOW"))})}
if os.environ.get("DRY"): print("DRY would write load_log", rec); sys.exit(0)
NCB()._req("POST", "/create/load_log", body=rec); print("load_log gh:publish-done", key)
