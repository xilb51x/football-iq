#!/usr/bin/env python3
"""push_slate_netlify.py - export the Football IQ slate and upload it to Netlify Blobs (store football, key slate.json, site
football-iq-dash-james) via blobs.mjs next to this file. One copy runs on the box (/workspace/dashboard/football-deploy/, jobs
football_slate_push every 15 min, football_slate_daily 06:00 ET, football_postinact_refresh after each window) and the same file
runs on the GitHub Actions publisher (dashboard/football-deploy-box/ in the football-iq repo).
Steps: best-effort fast-forward of the football-iq checkout (box only), `/usr/bin/python3 dashboard/export_slate.py`, validate,
FROZEN-GAME PROTECTION (103b, Nov 22 2026): read the live slate first. A game frozen on the live slate stays frozen
across an ordinary push. A post-inactives freeze may replace a pre-inactives freeze, and a later pre-kickoff
post-inactives revision (new frozen_at_et, new model version) may replace the previous freeze of that same game.
The earlier predictions_frozen row is not deleted. A freeze timestamp at or after kickoff does not replace the live
game. An older week never overwrites a newer one. Then upload only
when the merged slate changed (generated_at ignored) or --force. Any failure: one FAIL line, exit 1, previous slate stays.
Env (all optional): FIQ_REPO (checkout, default /workspace/fiq-dashboard-repo), FIQ_NO_GIT=1 (skip fetch/merge, Actions),
NETLIFY_TOKEN_FILE (read by blobs.mjs at run time, never printed), PUSH_STATE_DIR. --dry-run: no git, no upload, no state write.
Football data only: export_slate.py reads frozen projections; nothing from betting/market data."""
import argparse, hashlib, json, os, re, subprocess, sys, time
REPO = os.environ.get("FIQ_REPO", "/workspace/fiq-dashboard-repo")
TRACK_BRANCH = "main"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.environ.get("PUSH_STATE_DIR", os.path.join(HERE, "state-netlify"))
STATE = os.path.join(STATE_DIR, "slate_hash.json")
BLOBS = os.path.join(HERE, "blobs.mjs")
NETLIFY_CRED_PATH = os.environ.get("NETLIFY_TOKEN_FILE", "/workspace/.secrets/netlify_token")
def fail(msg):
    print("FAIL football_slate_push: " + msg); sys.exit(1)
def live_slate_raw():
    """Exact football/slate.json blob bytes, or None if there is none yet. Raises on a read error."""
    r = subprocess.run(["node", BLOBS, "get", "football", "slate.json"], capture_output=True, timeout=120)
    if r.returncode == 4: return None          # blobs.mjs: not found
    if r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", "replace").strip()[-120:]
        raise RuntimeError(err or "exit %d" % r.returncode)
    return r.stdout
def live_slate():
    """Current slate on Netlify Blobs, or None if there is none yet. Raises on a read error (we then refuse to push blind)."""
    raw = live_slate_raw()
    return None if raw is None else json.loads(raw)
def record_pushed_bytes(raw):
    """If SLATE_BYTES_SHA256_FILE is set (Actions live action=full), write the sha256 of the exact slate.json bytes
    this run pushed, or of the live blob bytes it left in place when the put was skipped as unchanged."""
    path = os.environ.get("SLATE_BYTES_SHA256_FILE") or ""
    if not path:
        return
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    open(path, "w").write(hashlib.sha256(raw).hexdigest() + "\n")
PI = "_post_inactives"
def _ts(v):
    if not v: return None
    import datetime as dt
    from zoneinfo import ZoneInfo
    if isinstance(v, dt.datetime):
        t = v
    else:
        try: t = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except ValueError: return None
    if t.tzinfo is None:
        t = t.replace(tzinfo=ZoneInfo("America/New_York"))
    return t.astimezone(dt.timezone.utc)
def upgrade(g, lv):
    """True if the export's version of a live-frozen game may replace it.

    Same frozen version, a post-inactives freeze replacing a pre-inactives freeze, or a later
    pre-kickoff `_rN_post_inactives` revision. Never an unfrozen row. Never a later freeze of
    the same post-inactives version. Never a freeze taken at or after kickoff, or one whose
    kickoff time cannot be parsed.
    """
    if not g.get("frozen"): return False
    if g.get("model_version") == lv.get("model_version") and g.get("frozen_at_et") == lv.get("frozen_at_et"): return True
    new_mv, old_mv = str(g.get("model_version") or ""), str(lv.get("model_version") or "")
    if not new_mv.endswith(PI): return False
    if not old_mv.endswith(PI): return True
    if not re.search(r"_r\d+_post_inactives$", new_mv): return False
    new_at, old_at = _ts(g.get("frozen_at_et")), _ts(lv.get("frozen_at_et"))
    ko = _ts(g.get("kickoff_et") or lv.get("kickoff_et"))
    if not new_at or not old_at or not ko or not (new_at > old_at): return False
    if new_at >= ko: return False
    return True
def protect(new, live):
    """Keep every game that is frozen on the live slate (same season/week) exactly as live has it, with its lines."""
    if not live: return new, []
    ls, ns = (int(live.get("season") or 0), int(live.get("week") or 0)), (int(new.get("season") or 0), int(new.get("week") or 0))
    if ns < ls: fail("export is %s week %s but the live slate is %s week %s; not going backwards" % (ns[0], ns[1], ls[0], ls[1]))
    if ns != ls: return new, []
    lg = {g["game_id"]: g for g in live.get("games", [])}
    keep = [gid for gid, g in lg.items() if g.get("frozen")]
    kept = []
    games = []
    for g in new["games"]:
        lv = lg.get(g["game_id"])
        if lv and lv.get("frozen") and not upgrade(g, lv):
            games.append(lv); kept.append(g["game_id"])
        else: games.append(g)
    have = {g["game_id"] for g in games}
    for gid in keep:                            # frozen live game missing from this export: keep it too
        if gid not in have: games.append(lg[gid]); kept.append(gid)
    # Dec 11 2026 (P0 regression): a refresh/push runner only rebuilds the games it re-ran, so its export held 2-3 games and
    # the push replaced the 15-game live slate. Carry every other same-week live game (frozen or not) with its lines.
    # Removing a game on purpose needs SLATE_DROP_GAMES=<game_id,...>.
    drop = {x.strip() for x in os.environ.get("SLATE_DROP_GAMES", "").split(",") if x.strip()}
    have = {g["game_id"] for g in games}
    for gid, g in lg.items():
        if gid not in have and gid not in drop: games.append(g); kept.append(gid)
    ks = set(kept)
    lines = [l for l in new["lines"] if l.get("game_id") not in ks] + [l for l in live.get("lines", []) if l.get("game_id") in ks]
    order = {g["game_id"]: i for i, g in enumerate(sorted(games, key=lambda g: (g.get("kickoff_et") or "", g["game_id"])))}
    out = dict(new); out["games"] = sorted(games, key=lambda g: order[g["game_id"]]); out["lines"] = lines
    return out, sorted(set(kept))
def main():
    import fcntl
    os.makedirs(STATE_DIR, exist_ok=True)
    global _lock
    _lock = open(os.path.join(STATE_DIR, ".push_slate.lock"), "w")
    try: fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fcntl.flock(_lock, fcntl.LOCK_EX)       # the 06:00 daily (--force) and the 15-min push share one slot
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.dry_run and os.environ.get("FIQ_NO_GIT") != "1":
      subprocess.run(["git", "-C", REPO, "fetch", "-q", "origin", TRACK_BRANCH], capture_output=True, timeout=120)
      subprocess.run(["git", "-C", REPO, "merge", "-q", "--ff-only", "origin/" + TRACK_BRANCH], capture_output=True, timeout=60)
    r = subprocess.run(["/usr/bin/python3", "dashboard/export_slate.py"], cwd=REPO, capture_output=True, text=True, timeout=300)
    print((r.stdout + r.stderr).strip()[-300:])
    if r.returncode != 0: fail("export_slate.py exit %d, previous slate kept" % r.returncode)
    path = os.path.join(REPO, "dashboard/data/slate.json")
    try: d = json.load(open(path))
    except Exception: fail("slate.json is not JSON")
    if not d.get("lines") or not d.get("games"): fail("slate has no lines/games")
    if os.path.exists(NETLIFY_CRED_PATH) or os.environ.get("BLOBS_MOCK_DIR"):
        try: live = live_slate()
        except Exception as e: fail("cannot read the live slate (%s); not pushing blind" % str(e)[:120])
        d, kept = protect(d, live)
        if kept: print("frozen-game protection: kept live version of %d game(s): %s" % (len(kept), ", ".join(kept)))
        json.dump(d, open(path + ".tmp", "w")); os.replace(path + ".tmp", path)
    elif not a.dry_run: fail("token file missing (%s)" % NETLIFY_CRED_PATH)
    raw = open(path, "rb").read()
    body = {k: v for k, v in d.items() if k != "generated_at"}
    h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    old = {}
    try: old = json.load(open(STATE))
    except Exception: pass
    if old.get("sha256") == h and not a.force:
        print("slate unchanged, Blobs not written")
        if not a.dry_run and os.environ.get("SLATE_BYTES_SHA256_FILE"):
            # The blob was not rewritten; record the exact live bytes this run left in place.
            left = live_slate_raw()
            if left is None: fail("live slate disappeared after an unchanged push; not recording a hash")
            record_pushed_bytes(left)
        return
    if a.dry_run:
        print("dry-run: would upload %d bytes to Netlify Blobs football/slate.json (week %s, %d games, %d lines)" % (len(raw), d.get("week"), len(d["games"]), len(d["lines"])))
        return
    try: r = subprocess.run(["node", BLOBS, "put", "football", "slate.json", path], capture_output=True, text=True, timeout=120)
    except Exception as e: fail("blobs helper error %s" % type(e).__name__)
    if r.returncode != 0: fail("Blobs upload failed: " + (r.stderr.strip()[-120:] or "exit %d" % r.returncode))
    record_pushed_bytes(raw)
    json.dump({"sha256": h, "uploaded_at": time.strftime("%Y-%m-%d %H:%M:%S"), "bytes": len(raw), "week": d.get("week")}, open(STATE, "w"))
    print("slate uploaded: week %s, %d games, %d lines, %d bytes" % (d.get("week"), len(d["games"]), len(d["lines"]), len(raw)))
if __name__ == "__main__":
    main()
