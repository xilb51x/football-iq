#!/usr/bin/env python3
"""push_slate_netlify.py (STAGED, task 072; not live) - export the Football IQ slate and upload it to Netlify Blobs (store football, key slate.json)
via /workspace/football-deploy/blobs.mjs. Only the transport differs from push_slate.py (Worker KV). --dry-run: no git changes, no upload, no state write;
without a token file it says so and exits 0.  Original docstring follows.
Runs on the box (job_scheduler jobs football_slate_push every 15 min, football_slate_daily 06:00 ET).
Steps: best-effort fast-forward of the football-iq checkout, `/usr/bin/python3 dashboard/export_slate.py`, validate, upload only when
the slate changed (generated_at ignored) or --force. Any failure: one FAIL line, exit 1, previous KV slate stays.
Token: /workspace/.secrets/netlify_token, read at run time by blobs.mjs, never printed."""
import argparse, hashlib, json, os, re, subprocess, sys, time, urllib.request
REPO = "/workspace/fiq-dashboard-repo"
TRACK_BRANCH = "main"   # switched 2026-11-13 after PR #1 merged claude/funny-mendel-13t8tp into main
HERE = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(HERE, "state-netlify")
STATE = os.path.join(STATE_DIR, "slate_hash.json")
BLOBS = os.path.join(HERE, "blobs.mjs")
NETLIFY_CRED_PATH = "/workspace/.secrets/netlify_token"
def fail(msg):
    print("FAIL football_slate_push: " + msg); sys.exit(1)
def main():
    import fcntl
    os.makedirs(STATE_DIR, exist_ok=True)
    global _lock
    _lock = open(os.path.join(STATE_DIR, ".push_slate.lock"), "w")
    try: fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        # the 06:00 daily (--force) and the 15-min push share one slot: wait for the other run instead of racing on slate.json.tmp
        fcntl.flock(_lock, fcntl.LOCK_EX)
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.dry_run:
      subprocess.run(["git", "-C", REPO, "fetch", "-q", "origin", TRACK_BRANCH], capture_output=True, timeout=120)
      subprocess.run(["git", "-C", REPO, "merge", "-q", "--ff-only", "origin/" + TRACK_BRANCH], capture_output=True, timeout=60)
    r = subprocess.run(["/usr/bin/python3", "dashboard/export_slate.py"], cwd=REPO, capture_output=True, text=True, timeout=300)
    print((r.stdout + r.stderr).strip()[-300:])
    if r.returncode != 0: fail("export_slate.py exit %d, previous slate kept" % r.returncode)
    raw = open(os.path.join(REPO, "dashboard/data/slate.json"), "rb").read()
    try: d = json.loads(raw)
    except Exception: fail("slate.json is not JSON")
    if not d.get("lines") or not d.get("games"): fail("slate has no lines/games")
    body = {k: v for k, v in d.items() if k != "generated_at"}
    h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    old = {}
    try: old = json.load(open(STATE))
    except Exception: pass
    if old.get("sha256") == h and not a.force:
        print("slate unchanged, Blobs not written"); return
    if a.dry_run:
        print("dry-run: would upload %d bytes to Netlify Blobs football/slate.json (week %s, %d games, %d lines)" % (len(raw), d.get("week"), len(d["games"]), len(d["lines"])))
        print("dry-run: token file %s" % ("present" if os.path.exists(NETLIFY_CRED_PATH) else "MISSING (waiting for James); live run would FAIL here"))
        return
    try: r = subprocess.run(["node", BLOBS, "put", "football", "slate.json", os.path.join(REPO, "dashboard/data/slate.json")], capture_output=True, text=True, timeout=120)
    except Exception as e: fail("blobs helper error %s" % type(e).__name__)
    if r.returncode != 0: fail("Blobs upload failed: " + (r.stderr.strip()[-120:] or "exit %d" % r.returncode))
    os.makedirs(STATE_DIR, exist_ok=True)
    json.dump({"sha256": h, "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S"), "bytes": len(raw), "week": d.get("week")}, open(STATE, "w"))
    print("slate uploaded: week %s, %d games, %d lines, %d bytes" % (d.get("week"), len(d["games"]), len(d["lines"]), len(raw)))
main()
