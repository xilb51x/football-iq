#!/usr/bin/env python3
"""Rebuild only the games whose injury/QB (and, on Saturday, weather) inputs changed.

Uses the same scripts as run.sh (injury_fresh, qb_notes_auto, stale_qb_check, gate, gen,
volume, slate, verify) inside a scratch copy, then window_merge with MERGE_ORDER=pub so
every other game's published block stays as it was. Nothing is copied onto the published
week folder until the merged slate still has every previously published game.

A failure exits before that copy. The caller must not push. No betting inputs.
"""
import argparse, datetime as dt, json, os, shutil, subprocess, sys
from zoneinfo import ZoneInfo

import changed_games as C

H = os.environ.get('FOOTBALL_ROOT', '/workspace/football')
PY = os.environ.get('PY', '/usr/bin/python3')
ET = ZoneInfo('America/New_York')
EXC = ['./backtest', './src_hist', './audit_bak', './week7*', './w6*', './w7*', './scratch*',
       './week*_build*', './week*_window*', '*.log', './round8_prepared']


def sh(cmd, cwd, env=None, check=True):
    print('$', cmd, flush=True)
    r = subprocess.run(cmd, shell=True, cwd=cwd, env={**os.environ, **(env or {})})
    if check and r.returncode:
        raise SystemExit(f'REFRESH FAIL at: {cmd} (exit {r.returncode}); published folder not replaced')
    return r.returncode


def _games(order, now):
    out = []
    for e in order.get('events') or []:
        ko = dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone(ET).replace(tzinfo=None)
        out.append({'away': e['a'], 'home': e['h'], 'final': bool(e.get('final')), 'kickoff': ko, 'raw': e})
    return C.drop_started(out, now.replace(tzinfo=None) if now.tzinfo else now)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--kind', required=True, choices=('injury', 'final'))
    ap.add_argument('--root', default=H)
    ap.add_argument('--fingerprint', required=True)
    ap.add_argument('--no-fetch', action='store_true')
    args = ap.parse_args()
    root = args.root
    os.chdir(root)
    os.environ['TZ'] = 'America/New_York'
    os.environ['PYTHONHASHSEED'] = '0'
    if not os.path.exists(args.fingerprint):
        raise SystemExit('FAIL no published fingerprint; previous slate kept (not refreshing blind)')
    previous = json.load(open(args.fingerprint))
    if not args.no_fetch:
        sh(f'{root}/.venv/bin/python refresh.py && {root}/.venv/bin/python order.py && '
           f'{root}/.venv/bin/python data_refresh.py --files depth.csv.gz,snaps.csv && {root}/.venv/bin/python wx.py', cwd=root)
        sh(f'{root}/.venv/bin/python qb_notes_auto.py', cwd=root)
    week = json.load(open('week.json'))
    season, wk = week['season'], week['week']
    if previous.get('season') not in (None, season) or previous.get('week') not in (None, wk):
        raise SystemExit(f"FAIL fingerprint is {previous.get('season')}w{previous.get('week')}, week.json is {season}w{wk}; previous slate kept")
    now = dt.datetime.now(ET)
    order = json.load(open('order.json'))
    live = _games(order, now)
    current = C.collect_from_root(root, wk)
    # Diff only games still to be played. Started games stay as published.
    live_keys = {C.game_key(g['away'], g['home']) for g in live}
    current['games'] = {k: v for k, v in current['games'].items() if k in live_keys}
    try:
        changed = C.diff_games(previous, current, args.kind)
    except ValueError as exc:
        raise SystemExit(f'FAIL {exc}; previous slate kept')
    changed = [k for k in changed if k in live_keys]
    print(f'REFRESH {args.kind}: {len(changed)} changed game(s): {", ".join(changed) or "(none)"}')
    os.makedirs('/tmp/out', exist_ok=True)
    if not changed:
        open('/tmp/out/skip_push', 'w').write(f'no {args.kind} changes\n')
        print('REFRESH UNCHANGED: previous published slate kept (no rebuild, no push)')
        return 0
    pub = os.path.join(root, f'week{wk}')
    if not os.path.exists(os.path.join(pub, 'PUBLISHED.json')):
        raise SystemExit(f'FAIL {pub}/PUBLISHED.json missing; run action=full first; previous slate kept')
    before = json.load(open(os.path.join(pub, 'PUBLISHED.json')))
    before_n = len(before.get('order') or [])
    if before_n < 1:
        raise SystemExit('FAIL published slate has no games; refusing to refresh')
    scratch = f'/workspace/football_refresh/{season}w{wk:02d}_{args.kind}'
    # tar excludes audit_bak (large history). slate.py always reads audit_bak/old/SLATE_SUMMARY.md
    # for its header/footer template, so copy that tree the same way postinactives.py does.
    # backtest/*.py: verify.py imports backtest/grading.py. The inputs bundle ships an empty backtest dir, so
    # football-publish.yml overlays git backtest/grading.py into <root>/backtest (Dec 11 2026, run 48864137356).
    sh(
        f"rm -rf {scratch} && mkdir -p {scratch} && "
        f"tar -C {root} {' '.join('--exclude='+repr(x) for x in EXC)} -cf - . | tar -C {scratch} -xf - && "
        f"mkdir -p {scratch}/audit_bak && cp -rp {root}/audit_bak/old {scratch}/audit_bak/ && "
        f"mkdir -p {scratch}/backtest && "
        # POSIX only: sh() runs /bin/sh (dash on the Actions runner), where the old bash-only `compgen -G` test was
        # "not found" -> false, so backtest/*.py was never copied and verify.py died on `import grading` (Dec 11 2026).
        f"for f in {root}/backtest/*.py; do [ -e \"$f\" ] && cp -p \"$f\" {scratch}/backtest/; done; "
        f"[ -f {scratch}/backtest/grading.py ] || {{ echo 'FAIL refresh scratch copy has no backtest/grading.py (verify.py needs it)'; exit 1; }}",
        cwd=root,
    )
    keep = [list(C._pair(k)) for k in changed]
    code = (
        "import json; o=json.load(open('order.json')); w={keep!r}; "
        "o['events']=[e for e in o['events'] if [e['a'], e['h']] in w]; "
        "json.dump(o, open('order.json','w'), indent=1); print('order cut', len(o['events']))"
    ).format(keep=keep)
    sh(f"{PY} -c \"{code}\"", cwd=scratch)
    env = dict(OUT='build', PUB=f'week{wk}', GAME_COUNT_RELAX='1', NO_WEEK_CHECK='1')
    steps = [
        '.venv/bin/python injury_fresh.py',
        '.venv/bin/python qb_notes_auto.py',
        '.venv/bin/python stale_qb_check.py --strict',
        'rm -rf build && mkdir -p build',
        '.venv/bin/python gate.py',
        '.venv/bin/python gen.py',
        '.venv/bin/python volume.py > /dev/null',
        '.venv/bin/python user_stats.py',
        f"{PY} td_live.py {season} {wk} td_model_probs.csv > /dev/null 2>&1 || {{ echo 'TD MODEL SKIPPED'; rm -f td_model_probs.csv; }}",
        '.venv/bin/python thresholds.py',
        '.venv/bin/python slate.py',
        '.venv/bin/python published_sync.py',
        '.venv/bin/python verify.py',
    ]
    # Dec 21 2026 (game_isolate.py v1.0): one game's stale QB note or roster-gate failure no longer stops every other
    # changed game. The failing game keeps its published block (MERGE_ORDER=pub), keeps its old fingerprint (so the
    # next refresh tries it again) and is written to /tmp/out/dropped_games.* for the alert.
    import game_isolate as GI
    team_steps = ('qb_notes_auto.py', 'stale_qb_check.py', 'rm -rf build', 'gate.py', 'gen.py')
    iso = [s_ for s_ in steps if any(t in s_ for t in team_steps)]

    def run_rc(cmd):
        print('$', cmd, flush=True)
        return subprocess.run(cmd, shell=True, cwd=scratch, env={**os.environ, **env}).returncode

    for step in steps[:steps.index(iso[0])]:
        sh(step, cwd=scratch, env=env)
    try:
        kept, dropped = GI.run_isolated(iso, os.path.join(scratch, 'order.json'), run_rc, label=f'refresh {args.kind}')
    except GI.IsolationFail as exc:
        raise SystemExit(f'REFRESH FAIL: {exc}; published folder not replaced')
    if dropped:
        kk = {tuple(p) for p in kept}
        keep = [p for p in keep if tuple(p) in kk]
        changed = [k for k in changed if tuple(C._pair(k)) in kk]
        for d in dropped:
            print(f"FOOTBALL ALERT: week {wk} refresh {args.kind}: {d['game']} dropped at {GI.step_name(d['step'])}; "
                  'previous numbers kept, retried next refresh', flush=True)
        GI.record_drops(f'week {wk} refresh {args.kind}', dropped)
    for step in steps[steps.index(iso[-1]) + 1:]:
        sh(step, cwd=scratch, env=env)
    teams = sorted({t for pair in keep for t in pair})
    last = {
        'window': f'refresh_{args.kind}',
        'pulled': now.strftime('%Y-%m-%d %H:%M'),
        'games': keep,
        'teams': teams,
        'sources': {t: f'refresh {args.kind}' for t in teams},
    }
    os.makedirs(os.path.join(scratch, 'inactives'), exist_ok=True)
    json.dump(last, open(os.path.join(scratch, 'inactives', 'last_window.json'), 'w'), indent=1)
    merge_env = dict(
        NEW=os.path.join(scratch, 'build'),
        PUB=pub,
        MERGED=os.path.join(scratch, 'merged'),
        WINDOW=os.path.join(scratch, 'inactives', 'last_window.json'),
        MERGE_ORDER='pub',
    )
    sh(f'{PY} {root}/window_merge.py', cwd=scratch, env=merge_env)
    merged_path = os.path.join(scratch, 'merged', 'PUBLISHED.json')
    merged = json.load(open(merged_path))
    got = [(o['a'], o['h']) for o in merged.get('order') or []]
    got_set = set(got)
    before_set = {(o['a'], o['h']) for o in before.get('order') or []}
    # Games left off the weekly full build (game_isolate) come back here as changed games and are appended.
    added = got_set - before_set
    if added and not added <= {tuple(p) for p in keep}:
        raise SystemExit(f'FAIL merged slate gained games that were not rebuilt: {sorted(added - {tuple(p) for p in keep})}; previous slate kept')
    if len(got) != before_n + len(added) or not before_set <= got_set:
        raise SystemExit(f'FAIL merged games {sorted(got_set)} != published {sorted(before_set)}; previous slate kept')
    sh(f"grep -rilP '(?<!las )vegas|overUnder|moneyline|spread_line|total_line' {scratch}/merged && exit 4 || echo 'NO-MARKET WORD CHECK OK'", cwd=scratch)
    # Copy slate files, then per-game files for the changed games only. PUBLISHED.json last.
    merged_dir = os.path.join(scratch, 'merged')
    os.makedirs(pub, exist_ok=True)
    names = ['THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md', 'VOLUME_ALL.md', 'INDEX.md', 'MESSAGE.md']
    for name in names:
        src = os.path.join(merged_dir, name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(pub, name))
    for away, home in keep:
        for name in (f'{away}_at_{home}.md', f'VOLUME_{away}_at_{home}.md'):
            src = os.path.join(merged_dir, name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(pub, name))
    why = os.path.join(scratch, 'build', 'WHY.json')
    if os.path.exists(why):
        dest_dir = os.path.join(pub, 'post_inactives', f'refresh_{args.kind}')
        os.makedirs(dest_dir, exist_ok=True)
        shutil.copy2(why, os.path.join(dest_dir, 'WHY.json'))
    shutil.copy2(merged_path, os.path.join(pub, 'PUBLISHED.json'))
    updated = C.merge_fingerprint(previous, current, changed, args.kind)
    json.dump(updated, open(args.fingerprint, 'w'), indent=1, sort_keys=True)
    print(f'REFRESH OK v2.1 (game_isolate {GI.VERSION}) {args.kind}: replaced {len(changed)} game(s); {before_n} games still on the slate'
          + (f'; added {len(added)} game(s) missing from the slate' if added else '')
          + (f"; dropped {', '.join(d['game'] for d in dropped)} (previous numbers kept)" if dropped else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
