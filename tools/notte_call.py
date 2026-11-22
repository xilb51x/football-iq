#!/usr/bin/env python3
"""Box-side Notte helper (Nov 21 2026). Builds run/schedule variables from /workspace/.secrets by NAME, never prints values.
  notte_call.py run <function_id> key=val ...          one run (stream false); prints status + result (secrets redacted)
  notte_call.py schedule-add <function_id> '<cron>' key=val ...
  notte_call.py schedules <function_id> | schedule-del <function_id> <schedule_id> | usage
A value '@secret:<file>' reads /workspace/.secrets/<file>; '@env:<file>:<VAR>' reads VAR from that .env file."""
import json, sys, urllib.request
SEC = "/workspace/.secrets"; API = "https://api.notte.cc"
KEY = open(f"{SEC}/notte_api_key").read().strip(); HIDE = set()
import os as _os
for _n in _os.listdir(SEC):   # redact every known credential value in anything printed (run GETs echo variables back)
    _p = f"{SEC}/{_n}"
    if _os.path.isfile(_p) and _os.path.getsize(_p) < 20000:
        for _l in open(_p, errors="ignore").read().splitlines():
            _v = _l.split("=", 1)[1].strip().strip('"\'') if "=" in _l and _n.endswith((".env", ".envline")) else _l.strip()
            if len(_v) >= 12: HIDE.add(_v)
def val(v):
    if v.startswith("@secret:"): x = open(f"{SEC}/{v[8:]}").read().strip(); HIDE.add(x); return x
    if v.startswith("@env:"):
        f, var = v[5:].split(":", 1)
        for l in open(f"{SEC}/{f}"):
            if l.startswith(var + "="): x = l.split("=", 1)[1].strip().strip('"\''); HIDE.add(x); return x
        raise SystemExit(f"{var} not in {f}")
    return int(v) if v.isdigit() else v
def kv(args): return {a.split("=", 1)[0]: val(a.split("=", 1)[1]) for a in args}
def call(m, path, body=None, timeout=330):
    r = urllib.request.Request(API + path, method=m, data=json.dumps(body).encode() if body is not None else None,
                               headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": "fiq-notte-call/1.0"})
    try: return json.load(urllib.request.urlopen(r, timeout=timeout))
    except urllib.error.HTTPError as e: return {"http_error": e.code, "body": e.read().decode()[:600]}
def red(o):
    if isinstance(o, dict) and isinstance(o.get("variables"), dict): o = {**o, "variables": sorted(o["variables"])}
    s = json.dumps(o, default=str)
    for h in HIDE | {KEY}: s = s.replace(h, "<redacted>") if h else s
    return s
a = sys.argv[1:]
if a[0] == "run": print(red(call("POST", f"/functions/{a[1]}/runs/start", {"variables": kv(a[2:]), "stream": False})))
elif a[0] == "schedule-add": print(red(call("POST", f"/functions/{a[1]}/schedules", {"cron": a[2], "variables": kv(a[3:])})))
elif a[0] == "schedules": print(red(call("GET", f"/functions/{a[1]}/schedules")))
elif a[0] == "schedule-del": print(red(call("DELETE", f"/functions/{a[1]}/schedules/{a[2]}")))
elif a[0] == "usage": print(red(call("GET", "/usage")))
if a[0] == "get":   # notte_call.py get <function_id> <run_id> [wait_s]
    import time
    t0 = time.time()
    while True:
        r = call("GET", f"/functions/{a[1]}/runs/{a[2]}")
        if str(r.get("status")) not in ("active", "pending", "running") or time.time() - t0 > (int(a[3]) if len(a) > 3 else 240): break
        time.sleep(5)
    print(red(r))
