#!/usr/bin/env python3
"""Grade catch-up (Dec 11 2026, P0): dispatch football-grade when a final game of the week has no graded results.

Why: football-grade runs on GitHub cron only, and GitHub delays or drops scheduled runs. Week 14 TNF (MIN 10, NE 9) was never
graded because the Fri 3 AM ET run did not happen (football-results had only week12/week13). football-weekly runs every
15 minutes on game days (backed up by the Notte football-weekly-backup function), so it calls this after its decide step.

Rule: a game is due when ESPN marks it final, it kicked off at least MIN_AFTER_H hours ago (nflverse needs time to post
stats) and at most MAX_AFTER_H hours ago, and its game_id is not in football/results/week<NN>/summary.json
`graded_game_ids` on the football-results branch. A due game dispatches football-grade (week, games, ncb_sync=apply)
unless a football-grade run is queued/running or started within MIN_GAP_MIN minutes (then it waits for the next tick).
Football fields only: the ESPN scoreboard is stripped of betting keys by weekly_schedule.

v1.1 (Dec 28 2026, James: "it should be after each game ends"): due 3.5 h after kickoff (was 4 h; a game runs about
3 h 10 min), at most one dispatch every 40 min (was 120), and --week 0 = ESPN's current week. football-postgame.yml runs it
every 20 minutes from noon to 3 AM ET, so late games are graded (and backed up to NCB) the same night, not the next morning.

CLI (Actions): python grade_catchup.py --season 2026 --week 14 --summary-dir DIR --runs runs.json
Prints `GRADE CATCHUP DISPATCH week=14 games=MIN@NE` (and writes dispatch/week/games to $GITHUB_OUTPUT) or a skip reason.
"""
import argparse, datetime as dt, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weekly_schedule as WS  # noqa: E402

VERSION = "1.1"
MIN_AFTER_H = 3.5
MAX_AFTER_H = 96.0
MIN_GAP_MIN = 40


def game_id(season, week, away, home):
    return f"{int(season)}_{int(week):02d}_{away}_{home}"


def due_games(events, graded_ids, season, week, now):
    """[(game_id, 'AWAY@HOME')] final, inside the grading window, not yet graded."""
    graded = set(graded_ids or [])
    out = []
    for e in events:
        if not e.get('final'):
            continue
        age_h = (now - e['kickoff_et']).total_seconds() / 3600
        if age_h < MIN_AFTER_H or age_h > MAX_AFTER_H:
            continue
        gid = game_id(season, week, e['away'], e['home'])
        if gid not in graded:
            out.append((gid, f"{e['away']}@{e['home']}"))
    return out


def recent_grade_run(runs, now):
    """Reason string when a football-grade run is active or started inside MIN_GAP_MIN minutes, else None."""
    for r in runs or []:
        if r.get('status') in ('queued', 'in_progress', 'waiting', 'requested', 'pending'):
            return f"football-grade run {r.get('id')} is {r.get('status')}"
        try:
            t = dt.datetime.fromisoformat(str(r.get('created_at')).replace('Z', '+00:00'))
        except ValueError:
            continue
        if (now - t).total_seconds() / 60 < MIN_GAP_MIN:
            return f"football-grade run {r.get('id')} started {int((now - t).total_seconds() // 60)} min ago"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--season', type=int, required=True)
    ap.add_argument('--week', type=int, required=True, help='current week (0 = ESPN current week); the previous week is checked too (MNF after ESPN rolls over)')
    ap.add_argument('--summary-dir', default='', help='dir with week<NN>.json = football-results summary.json per week (missing = nothing graded)')
    ap.add_argument('--runs', default='', help='JSON list of recent football-grade runs (id, status, created_at)')
    a = ap.parse_args(argv)
    now = dt.datetime.now(dt.timezone.utc)
    if not a.week:
        try:
            a.week, _ = WS.fetch_scoreboard(a.season, 0)
        except Exception as e:
            print(f'GRADE CATCHUP FAIL: ESPN current week unreachable ({type(e).__name__})')
            return 2
    print(f'grade_catchup {VERSION}: season {a.season} week {a.week}')
    due_by_week, rc = {}, 0
    for wk in [w for w in (a.week, a.week - 1) if w >= 1]:
        sp = os.path.join(a.summary_dir, f'week{wk:02d}.json') if a.summary_dir else ''
        graded = json.load(open(sp)).get('graded_game_ids') or [] if sp and os.path.exists(sp) and os.path.getsize(sp) else []
        try:
            _, events = WS.fetch_scoreboard(a.season, wk)
        except Exception as e:
            print(f'GRADE CATCHUP FAIL: ESPN scoreboard week {wk} unreachable ({type(e).__name__}); scheduled grader only')
            rc = 2
            continue
        due = due_games(events, graded, a.season, wk, now)
        if due:
            due_by_week[wk] = due
        else:
            print(f'GRADE CATCHUP OK: week {wk} has no final ungraded game ({len(graded)} graded)')
    out = {'dispatch': 'false', 'week': '', 'games': ''}
    if due_by_week:
        wk = min(due_by_week)          # oldest week first; the next tick picks up the other one
        out['week'] = str(wk)
        out['games'] = ' '.join(g for _, g in due_by_week[wk])
        runs = json.load(open(a.runs)) if a.runs and os.path.exists(a.runs) else []
        busy = recent_grade_run(runs, now)
        if busy:
            print(f"GRADE CATCHUP WAIT: week {wk} ungraded final game(s) {out['games']}; {busy}")
        else:
            out['dispatch'] = 'true'
            print(f"GRADE CATCHUP DISPATCH week={wk} games={out['games']}")
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho:
        with open(gho, 'a') as f:
            for k, v in out.items():
                f.write(f'{k}={v}\n')
    return rc if not due_by_week else 0


if __name__ == '__main__':
    sys.exit(main())
