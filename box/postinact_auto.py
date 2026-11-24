#!/usr/bin/env python3
"""TEMPORARY box fallback (Nov 21 2026, t768s3191): automatic post-inactives refresh per kickoff window.
Scheduler job football_postinact_refresh runs this every 5 min on game days. For each window of today's not-final games
(postinactives.py window rules) it acts from 100 to 25 min before the window's FIRST kickoff:
  bash box/refreeze_post_inactives.sh <window>  (official inactives -> rebuild -> merge -> freeze *_post_inactives)
  then push_slate_netlify.py --force (dashboard + slate.json the auto-bettor reads).
Inactives not out yet -> 'WAIT' and the next 5-min slot retries; only the last try before the deadline prints FAIL (alert).
Done windows are recorded in box/state/postinact_done.json, so each window runs once. --dry-run: decide only. --now 'YYYY-MM-DDTHH:MM' for tests.
Replaced by the Notte football-publish-dispatch -> GitHub Actions route once that route is proven end to end."""
import datetime as dt, json, os, subprocess, sys, time
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = "/workspace/football"; STATE = os.path.join(REPO, "box/state/postinact_done.json"); LOGD = "/workspace/football/postinact_auto_logs"
LO, HI = 25, 100
def window_of(k):
    d, h = k.strftime("%a"), k.hour
    if d == "Thu": return "thu_early" if h < 16 else "thu_late" if h < 19 else "tnf"
    if d == "Fri": return "fri"
    if d == "Sat": return "sat"
    if d == "Mon": return "mnf"
    if d == "Sun": return "early" if h < 12 else "1pm" if h < 16 else "late" if h < 19 else "snf"
    return "other"
def windows(now, events):
    """{window: first kickoff} for today's not-final games."""
    out = {}
    for e in events:
        if e["final"]: continue
        k = dt.datetime.fromisoformat(e["date"].replace("Z", "+00:00")).astimezone(ET)
        if k.date() != now.date(): continue
        w = window_of(k); out[w] = min(out.get(w, k), k)
    return out
LOCK = "/workspace/football/.postinact.lock"
def lock_free():
    import fcntl
    with open(LOCK, "a") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return True
        except OSError: return False
def due(now, wins, done, tag):
    r = []
    for w, k in sorted(wins.items(), key=lambda kv: kv[1]):
        m = (k - now).total_seconds() / 60
        if LO <= m <= HI and f"{tag}:{w}" not in done: r.append((w, k, m))
    return r
def classify_refreeze_log(text):
    """Find GATE FAIL in the whole log, not just the last 600 characters.

    About 190 characters of trailing lines ('POST-INACTIVES FAIL at…', 'FAIL postinactives.py…')
    come after the gate message, and buffered stdout (WEATHER FRESHNESS) can land after the
    stderr GATE FAIL. Searching only the tail classified those runs as 'see log' and skipped
    the early gate alert.
    """
    lines = text.splitlines()
    gate = [x for x in lines if x.startswith("GATE FAIL")]
    # 'POST-INACTIVES FAIL at…' must not match; only the inactives_fetch 'INACTIVES FAIL' line (or a roster 404).
    not_out = not gate and any(x.startswith("INACTIVES FAIL") or "roster 404" in x for x in lines)
    why = gate[-1] if gate else ("inactives not out yet" if not_out else "see log")
    return gate, why, not_out
def main():
    a = sys.argv[1:]; dry = "--dry-run" in a
    now = dt.datetime.fromisoformat(a[a.index("--now") + 1]).replace(tzinfo=ET) if "--now" in a else dt.datetime.now(ET)
    o = json.load(open(f"{F}/order.json")); wk = json.load(open(f"{F}/week.json")); tag = f"{wk['season']}w{wk['week']}"
    done = json.load(open(STATE)) if os.path.exists(STATE) else {}
    todo = due(now, windows(now, o["events"]), done, tag)
    if not todo: print(f"{now:%a %H:%M} ET: no window due"); return 0
    lk = None
    if not dry:   # CTO Nov 22 2026: never two post-inactives rebuilds at once (same lock as football/postinactives.py)
        import fcntl
        lk = open(LOCK, "a")
        try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print(f"{now:%a %H:%M} ET: WAIT another post-inactives rebuild holds {LOCK}; next slot retries"); return 0
        os.environ["POSTINACT_LOCK_HELD"] = "1"   # our child postinactives.py runs under this lock
    else:
        print(f"DRY lock {LOCK}: " + ("free" if lock_free() else "HELD by another rebuild (a real run would WAIT)"))
    rc = 0
    for w, k, m in todo:
        print(f"{now:%a %H:%M} ET: window {w} first kickoff {k:%H:%M} ET in {m:.0f} min")
        if dry: print(f"DRY would run refreeze_post_inactives.sh {w} then push_slate_netlify.py --force"); continue
        # 103b: cross-publisher dedup with the GitHub Actions publisher (first post-inactives freeze on the live slate wins)
        dd = subprocess.run(["/usr/bin/python3", f"{REPO}/box/window_frozen_live.py", w], capture_output=True, text=True, timeout=180)
        print(dd.stdout.strip()[-400:])
        if dd.returncode == 0:
            done[f"{tag}:{w}"] = now.isoformat(timespec="seconds"); json.dump(done, open(STATE, "w"), indent=1)
            print(f"REFRESH OK window {w} ({tag}): already post-inactives frozen on the live slate by the other publisher; nothing rebuilt"); continue
        os.makedirs(LOGD, exist_ok=True); log = f"{LOGD}/{tag}_{w}_{now:%Y%m%d_%H%M}.log"
        try:
            with open(log, "w") as fh:
                r = subprocess.run(["bash", f"{REPO}/box/refreeze_post_inactives.sh", w], stdout=fh, stderr=subprocess.STDOUT, timeout=1500)
        except subprocess.TimeoutExpired:
            with open(log, "a") as fh:
                fh.write("\nTIMEOUT: refreeze_post_inactives.sh exceeded 1500s\n")
            last = m - 5 < LO
            print(("FAIL" if last else "WAIT") + f" window {w}: refreeze timeout after 1500s log={log}")
            if last: rc = 1
            continue
        log_text = open(log).read()
        if r.returncode != 0:
            last = m - 5 < LO
            gate, why, not_out = classify_refreeze_log(log_text)
            print(("FAIL" if last else "WAIT") + f" window {w}: refreeze exit {r.returncode} ({why}) log={log}")
            if gate and not last and f"{tag}:{w}:gate_alert" not in done:   # 103b: a gate stop is not 'inactives late'; say so once, now
                print(f"ALERT post-inactives {tag} {w}: {gate[-1]} - retrying every 5 min until {LO} min before kickoff; check the QB note / official inactives. log={log}")
                done[f"{tag}:{w}:gate_alert"] = now.isoformat(timespec="seconds"); json.dump(done, open(STATE, "w"), indent=1)
            if last: rc = 1
            continue
        p = subprocess.run(["python3", "/workspace/dashboard/football-deploy/push_slate_netlify.py", "--force"], capture_output=True, text=True, timeout=300)
        print((p.stdout + p.stderr).strip()[-300:])
        if p.returncode != 0: print(f"FAIL window {w}: slate push failed after refreeze (will retry)"); rc = 1; continue
        done[f"{tag}:{w}"] = now.isoformat(timespec="seconds"); json.dump(done, open(STATE, "w"), indent=1)
        print(f"REFRESH OK window {w} ({tag}) log={log}")
    return rc
if __name__ == "__main__": sys.exit(main())
