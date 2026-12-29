#!/usr/bin/env python3
"""push_lineup_check.py v1.0 (Dec 28 2026, MNF NYG@DET): merge /tmp/out/lineup_check.json (written by postinactives.py
after every window's QB re-confirm + inactives check, changed or not) into Netlify Blobs football/lineup_check.json.
The dashboard's slip intake refuses slips in the last 45 min before kickoff unless the game's stamp is under 20 min old
(dashboard/netlify/lib/slips.mjs lineupGate). Games from other windows keep their stamps; a new week starts fresh.
Usage: push_lineup_check.py [--file /tmp/out/lineup_check.json] [--blobs path/to/blobs.mjs] [--dry-run]
Env: NETLIFY_TOKEN_FILE (read by blobs.mjs, never printed); BLOBS_MOCK_DIR for tests. Football data only."""
import argparse, json, os, subprocess, sys, tempfile
VERSION = "1.0"


def merge(old, new):
    """New stamps win per game; a different season/week replaces the old blob."""
    if not isinstance(old, dict) or (old.get('season'), old.get('week')) != (new.get('season'), new.get('week')):
        old = {'season': new.get('season'), 'week': new.get('week'), 'games': {}}
    games = dict(old.get('games') or {})
    games.update(new.get('games') or {})
    return {'season': new.get('season'), 'week': new.get('week'), 'updated_at': new.get('checked_at'),
            'version': VERSION, 'games': games}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default='/tmp/out/lineup_check.json')
    ap.add_argument('--blobs', default=os.environ.get('LINEUP_BLOBS') or os.path.join(os.path.dirname(os.environ.get(
        'SLATE_PUSH', '/workspace/dashboard/football-deploy/push_slate_netlify.py')), 'blobs.mjs'))
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    if not os.path.exists(a.file):
        print('LINEUP CHECK PUSH: no stamp file (not a window run); nothing to do'); return 0
    new = json.load(open(a.file))
    r = subprocess.run(['node', a.blobs, 'get', 'football', 'lineup_check.json'], capture_output=True, timeout=120)
    old = None
    if r.returncode == 0:
        try: old = json.loads(r.stdout)
        except ValueError: old = None
    elif r.returncode != 4:
        print(f'FOOTBALL ALERT: lineup check read failed (exit {r.returncode}); slips near kickoff will be refused until a push works')
        return 1
    doc = merge(old, new)
    if a.dry_run:
        print(json.dumps(doc, indent=1)); return 0
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(doc, f)
    w = subprocess.run(['node', a.blobs, 'put', 'football', 'lineup_check.json', f.name], capture_output=True, timeout=120)
    os.unlink(f.name)
    if w.returncode != 0:
        print(f'FOOTBALL ALERT: lineup check push failed (exit {w.returncode}); slips near kickoff will be refused until a push works')
        return 1
    print(f"LINEUP CHECK PUSH OK v{VERSION}: {len(new.get('games') or {})} game(s) stamped {new.get('checked_at')}; {len(doc['games'])} in week {doc['week']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
