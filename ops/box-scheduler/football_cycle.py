#!/usr/bin/env python3
"""football_cycle.py - scheduler side of James's football Predict/Test/Review/Improve cycle (Technology, Oct 29 2026).
No LLM. Football IQ owns the scripts in /workspace/football-db/ (predict.py, grade.py, game_script.py, review.py);
this only decides WHEN to run them. A missing script -> 'SKIP <script> not present yet', rc 0. Real failure -> 'FAIL ...', rc 1.

  football_cycle.py pregame  [--window HH:MM-HH:MM]  games kicking off in 60-90 min (late catch-up down to 20 min) with no
                                       entry in state/football_predicted.json -> predict.py --game ID (300 s). Success (or row
                                       already in predictions_frozen) recorded so it never runs twice. Failure retried each pass
                                       until 20 min before kickoff, then 'FAIL pregame <id>' once. Never runs after kickoff.
  football_cycle.py postgame           current + previous week (week.json): all games scored (football.duckdb games or sched.csv)
                                       and not in state/football_graded.json -> grade.py --week N, game_script.py --week N, mark
                                       done. Waits up to 20 min for the football update lock (football_update_gate.sh).
                                       Then /workspace/betting-db/cycle.py score --season S --week N (Parlay Bot; SKIP->retry).
  football_cycle.py weekly             review.py
  --dry-run   print what would run, run nothing, write no state.   --selftest   fixture tests (temp dir, nothing real touched).
  Test overrides: --now 'YYYY-MM-DD HH:MM' (ET), --sched CSV, --state-dir DIR, --db-dir DIR, --week-file FILE, --no-db.
Months Mar-Aug: every subcommand prints SKIP off-season and exits 0.
"""
import argparse, csv, datetime as dt, fcntl, json, os, subprocess, sys, tempfile, time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
PY = "/workspace/analysis_env/bin/python"
DB_DIR = "/workspace/football-db"
SCHED = "/workspace/football/sched.csv"
WEEK_FILE = "/workspace/football/week.json"
STATE_DIR = "/workspace/knowledge/technology/state"
LOCK = "football_update.lock"          # shared with football_update_gate.sh (flock)
PRED_TIMEOUT = 300
WIN_LO, WIN_HI, LAST_CALL = 60, 90, 20   # minutes before kickoff (first try <=90: after inactives ~90 min out)
LOCK_WAIT = 1200
CYCLE_SCORE = "/workspace/betting-db/cycle.py"      # Parlay Bot: cycle.py score --season S --week N


def jload(p, d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d


def jsave(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp_" + os.path.basename(p))
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)


def stamp(now): return now.strftime("%Y-%m-%d %H:%M ET")


def week_info(a):
    w = jload(a.week_file, None)
    if not w or "week" not in w: return None, None
    return int(w.get("season", 2026)), int(w["week"])


def sched_rows(a, season):
    out = []
    with open(a.sched, newline="") as f:
        for r in csv.DictReader(f):
            if r.get("season") == str(season): out.append(r)
    return out


def kickoff(r):
    d, t = (r.get("gameday") or "").strip(), (r.get("gametime") or "").strip()
    if not d or not t: return None
    try:
        h, m = map(int, t.split(":")[:2]); y, mo, dd = map(int, d.split("-"))
        return dt.datetime(y, mo, dd, h, m, tzinfo=ET)
    except Exception: return None


def db_path(a):
    p = os.path.join(a.db_dir, "football.duckdb")
    return p if os.path.exists(p) else None


def db_query(a, sql, params=()):
    """Read-only DuckDB query; None if no duckdb / no db / locked / table missing."""
    if a.no_db: return None
    p = db_path(a)
    if not p: return None
    try:
        import duckdb
        con = duckdb.connect(p, read_only=True)
        try: return con.execute(sql, list(params)).fetchall()
        finally: con.close()
    except Exception: return None


def script(a, name): return name if os.path.isabs(name) else os.path.join(a.db_dir, name)


def run(a, name, args, timeout, log, want_out=False):
    """-> 'skip' | 'ok' | 'fail' | 'dry'  (want_out: (result, output lines))."""
    p = script(a, name)
    cmd = [PY, p] + args
    if not os.path.exists(p):
        log(f"SKIP {os.path.basename(name)} not present yet"); return ("skip", []) if want_out else "skip"
    if a.dry_run:
        log("DRY-RUN would run: " + " ".join(cmd)); return ("dry", []) if want_out else "dry"
    log("RUN " + " ".join(cmd))
    try:
        r = subprocess.run(cmd, cwd=a.db_dir, timeout=timeout, capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        log(f"  {name} timeout {timeout}s"); return ("fail", []) if want_out else "fail"
    lines = (r.stdout + r.stderr).strip().splitlines()
    for ln in lines[-40:]: log("  | " + ln)
    if r.returncode != 0: log(f"  {name} rc={r.returncode}")
    res = "ok" if r.returncode == 0 else "fail"
    return (res, lines) if want_out else res


def offseason(now): return 3 <= now.month <= 8


# ---------------------------------------------------------------- pregame
def in_window(now, w):
    if not w: return True
    lo, hi = w.split("-")
    t = now.strftime("%H:%M")
    return lo <= t <= hi


def frozen(a, gid):
    r = db_query(a, "select 1 from predictions_frozen where game_id = ? limit 1", (gid,))
    return bool(r)


def pregame(a, now, log):
    if not in_window(now, a.window):
        return 0  # outside the pregame window: silent no-op
    season, _ = week_info(a)
    if season is None: log("FAIL week.json unreadable"); return 1
    sp = os.path.join(a.state_dir, "football_predicted.json")
    st = jload(sp, {})
    st.setdefault("done", {}); st.setdefault("tries", {})
    days = {now.date(), (now + dt.timedelta(days=1)).date()}   # today, or tomorrow's games after midnight
    rc, changed = 0, False
    for r in sched_rows(a, season):
        gid, k = r["game_id"], kickoff(r)
        if not k or k.date() not in days or gid in st["done"]: continue
        mins = (k - now).total_seconds() / 60
        if mins <= 0: continue                          # already started: never
        t = st["tries"].get(gid)
        if mins < LAST_CALL:
            if t and not t.get("alerted"):              # tried and failed, out of time
                log(f"FAIL pregame {gid} (kickoff {k:%H:%M} ET, {t.get('n', 0)} failed tries, last {t.get('last')})")
                if not a.dry_run:
                    t["alerted"] = stamp(now); changed = True
                    with open(os.path.join(a.state_dir, "football_alerts.log"), "a") as f:
                        f.write(f"{stamp(now)} FAIL pregame {gid}\n")
                rc = 1
            continue
        if mins > WIN_HI: continue
        if mins < WIN_LO and not t and not a.catchup: continue
        # 60-120 min (first try), or retry/catch-up down to 20 min
        if frozen(a, gid):
            log(f"OK {gid} already in predictions_frozen; recorded")
            if not a.dry_run: st["done"][gid] = {"at": stamp(now), "how": "found frozen"}; changed = True
            continue
        log(f"pregame {gid} kickoff {k:%a %H:%M} ET in {mins:.0f} min")
        res = run(a, "predict.py", ["--game", gid], PRED_TIMEOUT, log)
        if res == "skip": break                          # script absent: nothing to do for any game
        if res == "dry": continue
        if res == "ok" or frozen(a, gid):
            st["done"][gid] = {"at": stamp(now), "how": "predict.py ok" if res == "ok" else "predict.py rc!=0 but frozen row exists"}
            st["tries"].pop(gid, None); changed = True
        else:
            t = st["tries"].setdefault(gid, {"n": 0}); t["n"] += 1; t["last"] = stamp(now); changed = True
            log(f"predict.py failed for {gid}; retry next pass (until {LAST_CALL} min before kickoff)")
    if changed: jsave(sp, st)
    return rc


# ---------------------------------------------------------------- postgame
def week_scored(a, season, wk):
    """True/False if a source says all games of the week have scores; uses duckdb games, then sched.csv."""
    r = db_query(a, "select count(*), count(home_score), count(away_score) from games where season=? and week=?", (season, wk))
    if r and r[0][0] and r[0][0] == r[0][1] == r[0][2]: return True, "football.duckdb"
    rows = [x for x in sched_rows(a, season) if x.get("week") == str(wk)]
    if rows and all((x.get("home_score") or "").strip() and (x.get("away_score") or "").strip() for x in rows):
        return True, "sched.csv"
    return False, None


def wait_lock(a, log):
    """Wait for football_update_gate.sh's lock (up to LOCK_WAIT s); return held fd or None."""
    os.makedirs(a.state_dir, exist_ok=True)
    fd = os.open(os.path.join(a.state_dir, LOCK), os.O_CREAT | os.O_RDWR, 0o644)
    t0, said = time.time(), False
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); return fd
        except BlockingIOError:
            if time.time() - t0 >= a.lock_wait: os.close(fd); return None
            if not said: log("football update running; waiting for lock"); said = True
            time.sleep(5)


def postgame(a, now, log):
    season, wk = week_info(a)
    if season is None: log("FAIL week.json unreadable"); return 1
    gp = os.path.join(a.state_dir, "football_graded.json")
    st = jload(gp, {})
    todo, why = [], []
    for w in (wk - 1, wk):
        if w < 1: continue
        if st.get(str(w), {}).get("done"): why.append(f"week {w} already graded"); continue
        ok, src = week_scored(a, season, w)
        if ok: todo.append((w, src))
        else: why.append(f"week {w} not all games scored yet")
    if not todo:                                        # Oct 30: one reason line so a no-op run never leaves an empty log
        log(f"postgame no-op: nothing to grade ({'; '.join(why) or 'no weeks'})"); return 0
    fd = None
    if not a.dry_run:
        fd = wait_lock(a, log)
        if fd is None: log(f"FAIL postgame: football update lock still held after {a.lock_wait}s"); return 1
    rc = 0
    try:
        for w, src in todo:
            e = st.setdefault(str(w), {})
            log(f"postgame week {w}: all games scored ({src})")
            waiting_pbp = False
            for name in ("grade.py", "game_script.py"):
                if e.get(name): continue
                res, out = run(a, name, ["--week", str(w)], 900, log, want_out=True)
                if res == "skip": break
                if res == "dry": continue
                if res != "ok":
                    # t438u: missing pbp is data-not-ready — soft wait, no JOB_FAIL doorbell.
                    joined = "\n".join(out).lower()
                    if name == "game_script.py" and "no pbp rows" in joined:
                        log(f"WAIT postgame {name} --week {w}: no pbp rows yet (retry next slot)")
                        waiting_pbp = True
                        break
                    log(f"FAIL postgame {name} --week {w}"); rc = 1; break
                e[name] = stamp(now)
            if waiting_pbp:
                if not a.dry_run: jsave(gp, st)
                continue
            if rc:
                if not a.dry_run: jsave(gp, st)          # keep the steps that did pass (retry only the failed one)
                break
            # Parlay Bot's scorer: after grade/game_script succeeded or SKIPped. Its own SKIP (rc 0, 'SKIP' line) is not recorded,
            # so it is retried next pass; rc!=0 = FAIL.
            if not e.get("cycle.py score"):
                res, out = run(a, a.cycle_score, ["score", "--season", str(season), "--week", str(w)], 900, log, want_out=True)
                if res == "fail":
                    log(f"FAIL postgame cycle.py score --week {w}"); rc = 1
                elif res == "ok" and not any(x.lstrip().startswith("SKIP") for x in out):
                    e["cycle.py score"] = stamp(now)
            if e.get("grade.py") and e.get("game_script.py") and e.get("cycle.py score"):
                e["done"] = stamp(now); log(f"OK week {w} graded")
            if not a.dry_run: jsave(gp, st)
            if rc: break
    finally:
        if fd is not None: os.close(fd)
    return rc


def weekly(a, now, log):
    res = run(a, "review.py", [], 1800, log)
    if res == "fail": log("FAIL weekly review.py"); return 1
    return 0


# ---------------------------------------------------------------- selftest
def selftest():
    import shutil
    d = tempfile.mkdtemp(prefix="fbcycle_")
    fails = []
    def chk(c, m):
        print(("PASS " if c else "FAIL ") + m)
        if not c: fails.append(m)
    hdr = "game_id,season,week,gameday,gametime,away_team,home_team,away_score,home_score,result\n"
    with open(f"{d}/sched.csv", "w") as f:
        f.write(hdr + "2026_07_A_B,2026,7,2026-10-25,13:00,A,B,20,17,-3\n2026_07_C_D,2026,7,2026-10-26,20:15,C,D,10,14,4\n"
                "2026_08_E_F,2026,8,2026-11-01,13:00,E,F,,,\n2026_08_G_H,2026,8,2026-11-01,16:25,G,H,,,\n"
                "2026_08_I_J,2026,8,2026-11-02,00:30,I,J,,,\n2025_08_X_Y,2025,8,2026-11-01,13:00,X,Y,,,\n")
    json.dump({"season": 2026, "week": 8}, open(f"{d}/week.json", "w"))
    db = f"{d}/db"; os.makedirs(db)
    calls = f"{d}/calls.txt"
    def fake(name, body):
        with open(f"{db}/{name}", "w") as f:
            f.write("import sys,os\nopen(%r,'a').write(os.path.basename(sys.argv[0])+' '+' '.join(sys.argv[1:])+'\\n')\n" % calls + body)
    def go(cmd, now, extra=()):
        argv = [cmd, "--now", now, "--sched", f"{d}/sched.csv", "--state-dir", f"{d}/state", "--db-dir", db,
                "--week-file", f"{d}/week.json", "--no-db", "--lock-wait", "2", "--cycle-score", f"{db}/cycle.py"] + list(extra)
        a = parse(argv); out = []
        rc = dispatch(a, out.append)
        return rc, out
    ncalls = lambda: len(open(calls).read().splitlines()) if os.path.exists(calls) else 0
    # missing scripts -> SKIP rc 0
    rc, out = go("pregame", "2026-11-01 11:30")
    chk(rc == 0 and any("SKIP predict.py not present yet" in x for x in out), "pregame missing predict.py -> SKIP rc0")
    rc, out = go("postgame", "2026-11-03 02:15")
    chk(rc == 0 and any("SKIP grade.py not present yet" in x for x in out) and any("SKIP cycle.py not present yet" in x for x in out),
        "postgame missing grade.py + cycle.py -> SKIP rc0")
    fake("cycle.py", "print('SKIP no finals table yet')\n")
    rc, out = go("postgame", "2026-11-03 02:15")
    chk(rc == 0 and open(calls).read() == "cycle.py score --season 2026 --week 7\n", "grade.py missing -> cycle.py score still runs (SKIP, rc0)")
    rc, out = go("postgame", "2026-11-03 06:00")
    chk(rc == 0 and ncalls() == 2 and not jload(f"{d}/state/football_graded.json", {})["7"].get("cycle.py score"), "cycle.py SKIP not recorded -> retried")
    fake("cycle.py", "print('scored')\n"); os.remove(calls)
    rc, out = go("weekly", "2026-11-03 04:30")
    chk(rc == 0 and any("SKIP review.py not present yet" in x for x in out), "weekly missing review.py -> SKIP rc0")
    fake("predict.py", "sys.exit(0)\n")
    rc, out = go("pregame", "2026-11-01 10:30")      # 13:00 is 150 min away -> nothing
    chk(rc == 0 and ncalls() == 0, "pregame 150 min before -> nothing")
    rc, out = go("pregame", "2026-11-01 11:30", ["--dry-run"])
    chk(rc == 0 and ncalls() == 0 and any("DRY-RUN" in x and "2026_08_E_F" in x for x in out), "dry-run prints, runs nothing")
    rc, out = go("pregame", "2026-11-01 11:30")      # 90 min -> E_F only (G_H 295 min, 2025 game ignored)
    c = open(calls).read() if os.path.exists(calls) else ""
    chk(rc == 0 and c == "predict.py --game 2026_08_E_F\n", "pregame picks only 2026_08_E_F at 11:30")
    rc, out = go("pregame", "2026-11-01 11:45")
    chk(ncalls() == 1, "pregame does not repeat a recorded game")
    rc, out = go("pregame", "2026-11-01 13:05")      # started -> nothing; G_H 200 min away
    chk(ncalls() == 1, "pregame never runs for started games")
    rc, out = go("pregame", "2026-11-01 23:00")      # I_J at 00:30 tomorrow date = 90 min
    chk(open(calls).read().splitlines()[-1] == "predict.py --game 2026_08_I_J", "pregame sees after-midnight game (tomorrow date)")
    rc, out = go("pregame", "2026-11-01 14:30", ["--window", "10:00-14:00"])
    chk(rc == 0 and ncalls() == 2, "outside --window -> silent no-op")
    # failure path: G_H 16:25
    fake("predict.py", "sys.exit(2)\n")
    rc, out = go("pregame", "2026-11-01 15:00")      # 85 min -> try, fail
    st = jload(f"{d}/state/football_predicted.json", {})
    chk(rc == 0 and st["tries"]["2026_08_G_H"]["n"] == 1, "predict failure recorded, rc0, retry pending")
    rc, out = go("pregame", "2026-11-01 15:55")      # 30 min -> retry (inside 20-60)
    chk(ncalls() == 4 and jload(f"{d}/state/football_predicted.json", {})["tries"]["2026_08_G_H"]["n"] == 2, "retry continues inside 60 min")
    rc, out = go("pregame", "2026-11-01 16:10")      # 15 min -> FAIL alert once
    chk(rc == 1 and any(x.startswith("FAIL pregame 2026_08_G_H") for x in out) and ncalls() == 4, "<20 min -> FAIL pregame alert, no run")
    rc, out = go("pregame", "2026-11-01 16:15")
    chk(rc == 0 and not out, "FAIL alert not repeated")
    # postgame
    fake("grade.py", "sys.exit(0)\n"); fake("game_script.py", "sys.exit(0)\n")
    rc, out = go("postgame", "2026-11-03 02:15")
    c = open(calls).read().splitlines()[-3:]
    chk(rc == 0 and c == ["grade.py --week 7", "game_script.py --week 7", "cycle.py score --season 2026 --week 7"],
        "postgame week 7 only (week 8 unscored): grade, game_script, cycle.py score")
    n = ncalls(); rc, out = go("postgame", "2026-11-03 06:00")
    chk(rc == 0 and ncalls() == n and len(out) == 1 and out[0].startswith("postgame no-op: nothing to grade"), "postgame second pass no-op, one reason line")
    fake("game_script.py", "sys.exit(1)\n")
    with open(f"{d}/sched.csv") as f: s = f.read()
    s = s.replace("2026-11-01,13:00,E,F,,,", "2026-11-01,13:00,E,F,1,2,").replace("16:25,G,H,,,", "16:25,G,H,3,4,").replace("00:30,I,J,,,", "00:30,I,J,5,6,")
    open(f"{d}/sched.csv", "w").write(s)
    rc, out = go("postgame", "2026-11-03 06:00")
    g = jload(f"{d}/state/football_graded.json", {})
    chk(rc == 1 and g["8"].get("grade.py") and not g["8"].get("done"), "game_script failure -> rc1, week 8 not marked done")
    fake("game_script.py", "sys.exit(0)\n"); n = ncalls()
    rc, out = go("postgame", "2026-11-03 09:00")
    chk(rc == 0 and ncalls() == n + 2 and jload(f"{d}/state/football_graded.json", {})["8"].get("done"), "retry runs only game_script + cycle score, then done")
    fake("cycle.py", "import sys; sys.exit(1)\n")
    json.dump({"season": 2026, "week": 10}, open(f"{d}/week.json", "w"))
    open(f"{d}/sched.csv", "a").write("2026_10_M_N,2026,10,2026-11-15,13:00,M,N,7,3,-4\n")
    rc, out = go("postgame", "2026-11-17 02:15")
    chk(rc == 1 and any("FAIL postgame cycle.py score --week 10" in x for x in out) and not jload(f"{d}/state/football_graded.json", {})["10"].get("done"),
        "cycle.py score exit 1 -> FAIL rc1, week not done")
    fake("cycle.py", "print('scored')\n")
    json.dump({"season": 2026, "week": 8}, open(f"{d}/week.json", "w"))
    # lock wait
    fd = os.open(f"{d}/state/{LOCK}", os.O_CREAT | os.O_RDWR); fcntl.flock(fd, fcntl.LOCK_EX)
    s2 = s.replace("2026_08_E_F", "2026_08_E_F")  # no-op; add week 9 complete
    json.dump({"season": 2026, "week": 9}, open(f"{d}/week.json", "w"))
    open(f"{d}/sched.csv", "a").write("2026_09_K_L,2026,9,2026-11-08,13:00,K,L,7,3,-4\n")
    rc, out = go("postgame", "2026-11-10 02:15")
    chk(rc == 1 and any("lock still held" in x for x in out), "postgame waits for update lock, FAIL after timeout")
    os.close(fd)
    rc, out = go("postgame", "2026-11-10 02:15")
    chk(rc == 0 and jload(f"{d}/state/football_graded.json", {})["9"].get("done"), "lock released -> week 9 graded")
    fake("review.py", "sys.exit(0)\n")
    rc, out = go("weekly", "2026-11-10 04:30"); chk(rc == 0 and open(calls).read().splitlines()[-1] == "review.py ", "weekly runs review.py")
    fake("review.py", "sys.exit(3)\n")
    rc, out = go("weekly", "2026-11-10 04:30"); chk(rc == 1 and any(x.startswith("FAIL") for x in out), "review.py failure -> rc1")
    rc, out = go("pregame", "2026-05-01 12:00"); chk(rc == 0 and any("off-season" in x for x in out), "May -> SKIP off-season")
    shutil.rmtree(d)
    print(f"selftest: {'FAIL ' + str(len(fails)) if fails else 'all passed'}")
    return 1 if fails else 0


# ---------------------------------------------------------------- main
def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["pregame", "postgame", "weekly"])
    ap.add_argument("--selftest", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--window", help="pregame: only act when ET time is within HH:MM-HH:MM")
    ap.add_argument("--no-catchup", dest="catchup", action="store_false",
                    help="pregame: don't make a first try for a game already inside 60 min (default: catch up down to 20 min)")
    ap.add_argument("--now"); ap.add_argument("--sched", default=SCHED); ap.add_argument("--state-dir", default=STATE_DIR)
    ap.add_argument("--db-dir", default=DB_DIR); ap.add_argument("--week-file", default=WEEK_FILE)
    ap.add_argument("--no-db", action="store_true"); ap.add_argument("--lock-wait", type=int, default=LOCK_WAIT)
    ap.add_argument("--cycle-score", default=CYCLE_SCORE, help="Parlay Bot scorer (postgame, after grade/game_script)")
    return ap.parse_args(argv)


def dispatch(a, log):
    now = dt.datetime.strptime(a.now, "%Y-%m-%d %H:%M").replace(tzinfo=ET) if a.now else dt.datetime.now(ET)
    if offseason(now): log(f"SKIP off-season month {now.month}"); return 0
    return {"pregame": pregame, "postgame": postgame, "weekly": weekly}[a.cmd](a, now, log)


def main():
    a = parse(sys.argv[1:])
    if a.selftest: return selftest()
    if not a.cmd: print("need pregame|postgame|weekly or --selftest"); return 2
    return dispatch(a, lambda m: print(m, flush=True))


if __name__ == "__main__":
    sys.exit(main())
