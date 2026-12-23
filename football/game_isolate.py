#!/usr/bin/env python3
"""game_isolate.py v1.1 (Dec 21 2026; v1.1 = CLI for run.sh full builds; v1.0 = postinactives/refresh_changed): one game's bad input no longer stops every other game's refresh.

Why: Week 15 (Dec 20 2026) the 11:30 AM post-inactives run for the 1 PM window stopped on one team (JAX: qb_reconfirm
swapped Quinn Ewers out, then the stale-QB check failed). postinactives.py exits on the first failed step, so NONE of the
1 PM games got their after-inactives numbers before kickoff. Same shape in refresh_changed.py (Wed-Sat injury refreshes).

What it does: run a group of team-scoped steps (QB re-confirm, stale-QB gate, official inactives, gate, gen) for the
whole game set. If the group fails, re-run it one game at a time (order.json cut to that game) to find the game(s)
that fail on their own, drop them, then run the group once more for the games that pass. The dropped games keep their
previous published numbers (window_merge / MERGE_ORDER=pub leave them as they were) and are not frozen, so the next
15-minute window tick tries them again. The caller writes the drops to /tmp/out/dropped_games.* and alerts.

It never hides a failure it cannot pin on single games: when every game passes alone but the group still fails, when
every game fails, or when the final run of the passing games fails, it raises IsolationFail and the caller stops the
whole run exactly as before ("nothing frozen", previous slate kept).

Football inputs only. No betting data."""
import json
import os

VERSION = '1.2'
DROP_DIR = os.environ.get('FIQ_DROP_DIR', '/tmp/out')   # tests point this at a temp folder
DROP_TXT = os.path.join(DROP_DIR, 'dropped_games.txt')
DROP_JSON = os.path.join(DROP_DIR, 'dropped_games.json')


class IsolationFail(Exception):
    """The failure could not be pinned on single games; stop the whole run (old behavior)."""


def pair(e):
    return (e['a'], e['h'])


def key(p):
    return f'{p[0]}@{p[1]}'


def write_order(path, base, games):
    o = dict(base)
    want = set(games)
    o['events'] = [e for e in base.get('events') or [] if pair(e) in want]
    with open(path, 'w') as f:
        json.dump(o, f, indent=1)


def run_isolated(steps, order_path, run, label='', log=print):
    """Run `steps` (shell commands) for the games in order_path, isolating failing games.

    run(cmd) -> exit code (must not raise on a non-zero exit). order_path is rewritten for each attempt and left
    holding the kept games on return. Returns (kept, dropped): kept = [(away, home)] in order.json order,
    dropped = [{'game': 'A@H', 'step': cmd, 'rc': n}]. Raises IsolationFail as described in the module doc."""
    with open(order_path) as f:
        base = json.load(f)
    games = [pair(e) for e in base.get('events') or []]
    tag = f'GAME-ISOLATE v{VERSION}' + (f' {label}' if label else '')

    prior = os.environ.get('GAME_COUNT_RELAX')

    def group(gs):
        write_order(order_path, base, gs)
        # v1.2 (Dec 23 2026): a part of the slate (one game alone, or the kept games) must pass gen.py's full-slate game-count
        # guard, as in postinactives/refresh_changed. Without this every Week 16 game "failed on its own" at gen.py
        # (GAME LIST FAIL: order.json has 1 games) once one team (ATL's QB note) failed, and the whole build stopped.
        if len(gs) < len(games):
            os.environ['GAME_COUNT_RELAX'] = '1'
        elif prior is None:
            os.environ.pop('GAME_COUNT_RELAX', None)
        else:
            os.environ['GAME_COUNT_RELAX'] = prior
        for s in steps:
            rc = run(s)
            if rc:
                return s, rc
        return None

    if not games:
        return [], []
    first = group(games)
    if first is None:
        return games, []
    step, rc = first
    log(f'{tag}: step failed for the {len(games)}-game set ({step} exit {rc}); checking each game on its own')
    if len(games) == 1:
        write_order(order_path, base, games)
        raise IsolationFail(f'{key(games[0])} failed at {step} (exit {rc}); it is the only game in this run')
    kept, dropped = [], []
    for g in games:
        r = group([g])
        if r is None:
            kept.append(g)
            log(f'{tag}: {key(g)} passes on its own')
        else:
            dropped.append({'game': key(g), 'step': r[0], 'rc': r[1]})
            log(f'{tag}: {key(g)} fails on its own at {r[0]} (exit {r[1]})')
    if not dropped:
        write_order(order_path, base, games)
        raise IsolationFail(f'every game passes on its own but the {len(games)}-game set fails at {step}; not guessing which to drop')
    if not kept:
        write_order(order_path, base, games)
        raise IsolationFail('every game fails on its own: ' + '; '.join(f"{d['game']} at {d['step']}" for d in dropped))
    r = group(kept)
    if r is not None:
        raise IsolationFail(f'the {len(kept)} passing games still fail together at {r[0]} (exit {r[1]})')
    log(f'{tag}: continuing with {", ".join(key(g) for g in kept)}; dropped {", ".join(d["game"] for d in dropped)} '
        '(previous numbers kept for those games, retried on the next run)')
    return kept, dropped


def cut_last_window(path, kept):
    """Rewrite inactives/last_window.json down to the kept games (games, teams, sources).

    The fingerprint write (changed_games.py write --inactives-only) and verify.py's VERIFY_TEAMS read this file. A game
    dropped after the inactives step must not be recorded as refreshed, or the next run would see "no change" and never
    retry it. Missing file -> nothing to do."""
    if not os.path.exists(path):
        return False
    with open(path) as f:
        last = json.load(f)
    want = {tuple(g) for g in kept}
    teams = {t for g in want for t in g}
    last['games'] = [g for g in last.get('games') or [] if tuple(g) in want]
    last['teams'] = [t for t in last.get('teams') or [] if t in teams]
    if isinstance(last.get('sources'), dict):
        last['sources'] = {t: v for t, v in last['sources'].items() if t in teams}
    with open(path, 'w') as f:
        json.dump(last, f, indent=1)
    return True


def step_name(cmd):
    """Short name of a shell step for alerts: the first *.py script it runs, else the command."""
    for tok in str(cmd).replace(';', ' ').split():
        if tok.endswith('.py'):
            return os.path.basename(tok)
    return str(cmd)[:60]


def record_drops(context, drops, out_txt=DROP_TXT, out_json=DROP_JSON):
    """Append drops (each may carry 'alert': False for a normal wait) to the run's drop files.

    The .txt file gets one line per drop that needs an alert; the .json file keeps every drop. Both are read by
    box/publish_runner.sh and the football-publish workflow (alert step) after the rest of the slate is pushed."""
    if not drops:
        return 0
    os.makedirs(os.path.dirname(out_txt) or '.', exist_ok=True)
    prev = []
    if os.path.exists(out_json):
        try:
            with open(out_json) as f:
                prev = json.load(f)
        except Exception:
            prev = []
    rows = prev + [dict(d, context=context) for d in drops]
    with open(out_json, 'w') as f:
        json.dump(rows, f, indent=1)
    n = 0
    with open(out_txt, 'a') as f:
        for d in drops:
            if d.get('alert', True):
                f.write(f"{context}: {d['game']} not refreshed ({step_name(d['step'])} failed for this game"
                        f"{'; ' + d['why'] if d.get('why') else ''}); previous numbers kept\n")
                n += 1
    return n


def main(argv=None):
    """CLI (v1.1) for football/run.sh full builds: python game_isolate.py --label "full week16" --step CMD [--step CMD ...].

    Runs the steps with /bin/sh in the current folder against ./order.json (or --order). On success, order.json holds the
    kept games and any dropped games are written to /tmp/out/dropped_games.* (alerted). Exit 1 = the failure could not
    be pinned on single games (the build stops, as before)."""
    import argparse
    import subprocess
    import sys
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('--step', action='append', required=True)
    ap.add_argument('--order', default='order.json')
    ap.add_argument('--label', default='')
    a = ap.parse_args(argv)

    def run(cmd):
        print('$', cmd, flush=True)
        return subprocess.run(cmd, shell=True).returncode

    try:
        kept, dropped = run_isolated(a.step, a.order, run, label=a.label)
    except IsolationFail as exc:
        print(f'GAME-ISOLATE FAIL {a.label}: {exc}', flush=True)
        return 1
    for d in dropped:
        print(f"FOOTBALL ALERT: {a.label}: {d['game']} dropped at {step_name(d['step'])}; left off the slate for now, "
              'retried by the next refresh', flush=True)
    record_drops(a.label, dropped)
    print(f'GAME-ISOLATE v{VERSION} OK {a.label}: {len(kept)} game(s) built' + (f", dropped {', '.join(d['game'] for d in dropped)}" if dropped else ''), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
