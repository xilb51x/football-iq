#!/usr/bin/env python3
"""Sync kickoff times from the ESPN scoreboard into football-db/kickoff_overrides.json (Dec 11 2026, P0).

Why: nflverse lags NFL flex moves. Week 14 KC@CIN stayed at Sun 4:25 PM ET in sched.csv / duckdb `games` while ESPN had
1:00 PM ET, so the slate, the pregame freeze and the post-inactives rebuild all used the wrong kickoff. The publish
workflow now runs this before apply_kickoff_overrides.py on every build.

What it does: for every game of the week on the ESPN scoreboard, compare ESPN's kickoff (America/New_York) with the
schedule's gameday/gametime. Each mismatch is written to kickoff_overrides.json ("source": ESPN scoreboard auto-sync),
then apply_kickoff_overrides.py rewrites sched.csv and duckdb `games`. Committed manual entries are kept unless ESPN
disagrees with them, in which case ESPN wins and the old value is recorded in "was". Schedule data only: the scoreboard is
stripped of betting keys (weekly_schedule.strip_market) and only team abbreviations and dates are read.

Exit codes: 0 ok (changes or none), 2 ESPN unreachable / unreadable (the caller prints a loud KICKOFF SYNC FAIL alert;
the committed overrides still apply).
CLI: python kickoff_sync.py --season 2026 --week 14 --sched /workspace/football/sched.csv \
        --overrides /workspace/football-db/kickoff_overrides.json [--dry-run]
"""
import argparse, csv, datetime as dt, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weekly_schedule as WS  # noqa: E402


def game_id(season, week, away, home):
    return f"{int(season)}_{int(week):02d}_{away}_{home}"


def sched_times(path, season, week):
    """{game_id: (gameday, gametime)} for the week from sched.csv."""
    out = {}
    with open(path, newline='') as f:
        for r in csv.DictReader(f):
            try:
                if int(float(r.get('season') or 0)) != int(season) or int(float(r.get('week') or 0)) != int(week):
                    continue
            except ValueError:
                continue
            out[r['game_id']] = (r.get('gameday') or '', r.get('gametime') or '')
    return out


def diff_kickoffs(events, sched, season, week):
    """[(game_id, (gameday, gametime) from ESPN, (gameday, gametime) in schedule)] for every mismatch.

    events: weekly_schedule.events_from_scoreboard rows (kickoff_et aware, America/New_York).
    A game ESPN lists that the schedule does not have is skipped (no invented game ids)."""
    out = []
    for e in events:
        gid = game_id(season, week, e['away'], e['home'])
        if gid not in sched:
            continue
        ko = e['kickoff_et']
        espn = (ko.strftime('%Y-%m-%d'), ko.strftime('%H:%M'))
        if espn != tuple(sched[gid]):
            out.append((gid, espn, tuple(sched[gid])))
    return out


def merge_overrides(doc, diffs, now_et):
    """Write each mismatch into doc['games'] (returns the ids changed)."""
    games = doc.setdefault('games', {})
    changed = []
    for gid, (gd, gt), (sgd, sgt) in diffs:
        cur = games.get(gid)
        if cur and (cur.get('gameday'), cur.get('gametime')) == (gd, gt):
            continue
        games[gid] = {'gameday': gd, 'gametime': gt, 'was': f'{sgd} {sgt}'.strip(),
                      'source': f'ESPN scoreboard auto-sync (kickoff_sync.py) {now_et:%b %d %Y %I:%M %p} ET'}
        changed.append(gid)
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--season', type=int, required=True)
    ap.add_argument('--week', type=int, required=True)
    ap.add_argument('--sched', required=True)
    ap.add_argument('--overrides', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    now = dt.datetime.now(WS.ET)
    try:
        _, events = WS.fetch_scoreboard(a.season, a.week)
    except Exception as e:
        print(f'KICKOFF SYNC FAIL: ESPN scoreboard week {a.week} unreachable ({type(e).__name__}: {e}); '
              'committed kickoff_overrides.json still applies, but flexed games may be at the wrong time')
        return 2
    if not events:
        print(f'KICKOFF SYNC FAIL: ESPN scoreboard week {a.week} has no games')
        return 2
    sched = sched_times(a.sched, a.season, a.week)
    diffs = diff_kickoffs(events, sched, a.season, a.week)
    doc = json.load(open(a.overrides)) if os.path.exists(a.overrides) else {'games': {}}
    changed = merge_overrides(doc, diffs, now)
    for gid, espn, old in diffs:
        print(f'KICKOFF SYNC {gid}: schedule {old[0]} {old[1]} -> ESPN {espn[0]} {espn[1]} ET')
    if changed and not a.dry_run:
        tmp = a.overrides + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(doc, f, indent=1)
        os.replace(tmp, a.overrides)
    print(f"KICKOFF SYNC {'DRY ' if a.dry_run else ''}OK: {len(events)} ESPN games, {len(diffs)} schedule mismatch(es), "
          f"{len(changed)} override(s) written")
    return 0


if __name__ == '__main__':
    sys.exit(main())
