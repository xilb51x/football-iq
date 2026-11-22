#!/usr/bin/env python3
"""window_frozen_live.py WINDOW - cross-publisher dedup (103b, Nov 22 2026). Exit 0 = every game of today's WINDOW is already post-inactives frozen
on the LIVE dashboard slate (Netlify Blobs football/slate.json), so the caller (box postinact_auto.py or the GitHub Actions publish
runner) skips its own rebuild/freeze. Exit 1 = not all frozen (or no such games) -> go ahead. Exit 2 = live slate unreadable -> go
ahead (the push itself never replaces a live frozen game: push_slate_netlify.py frozen-game protection).
Env: BLOBS (path to blobs.mjs; default the box copy), NETLIFY_TOKEN_FILE (read by blobs.mjs, never printed). --now for tests."""
import datetime as dt, json, os, subprocess, sys
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
BLOBS = os.environ.get("BLOBS", "/workspace/dashboard/football-deploy/blobs.mjs")
def window_of(k):
    d, h = k.strftime("%a"), k.hour
    if d == "Thu": return "thu_early" if h < 16 else "thu_late" if h < 19 else "tnf"
    if d == "Fri": return "fri"
    if d == "Sat": return "sat"
    if d == "Mon": return "mnf"
    if d == "Sun": return "early" if h < 12 else "1pm" if h < 16 else "late" if h < 19 else "snf"
    return "other"
def main():
    a = sys.argv[1:]
    if not a: print("usage: window_frozen_live.py WINDOW [--now YYYY-MM-DDTHH:MM]"); return 2
    w = a[0]; now = dt.datetime.now(ET).replace(tzinfo=None)
    if "--now" in a: now = dt.datetime.fromisoformat(a[a.index("--now") + 1])
    try:
        r = subprocess.run(["node", BLOBS, "get", "football", "slate.json"], capture_output=True, text=True, timeout=120)
        if r.returncode != 0: raise RuntimeError(r.stderr.strip()[-100:] or "exit %d" % r.returncode)
        s = json.loads(r.stdout)
    except Exception as e:
        print(f"LIVE-DEDUP: live slate unreadable ({str(e)[:100]}); proceeding"); return 2
    gs = [g for g in s.get("games", []) if g.get("kickoff_et")]
    gs = [g for g in gs if dt.datetime.fromisoformat(g["kickoff_et"]).date() == now.date() and window_of(dt.datetime.fromisoformat(g["kickoff_et"])) == w]
    if not gs: print(f"LIVE-DEDUP: no {w} games today on the live slate (week {s.get('week')}); proceeding"); return 1
    nf = [g["game_id"] for g in gs if not (g.get("frozen") and str(g.get("model_version", "")).endswith("_post_inactives"))]
    if nf: print(f"LIVE-DEDUP: {w} not yet post-inactives frozen on the live slate: {', '.join(nf)}; proceeding"); return 1
    print(f"LIVE-DEDUP: all {len(gs)} {w} game(s) already post-inactives frozen on the live slate (" + ", ".join(f"{g['game_id']} {g.get('model_version')} at {g.get('frozen_at_et')}" for g in gs) + "); skip")
    return 0
if __name__ == "__main__": sys.exit(main())
