"""game_isolate.py: one game's failure drops that game only (Week 15 JAX outage, Dec 20 2026)."""
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import game_isolate as GI  # noqa: E402

W15_1PM = [('JAX', 'HOU'), ('CIN', 'CAR'), ('CLE', 'NYG'), ('BAL', 'PIT'), ('IND', 'TEN'), ('MIA', 'GB'), ('NO', 'TB')]


def order(tmp_path, games, extra=None):
    p = tmp_path / 'order.json'
    o = {'pulled': '2026-12-20 11:30', 'postinactives_window': '1pm',
         'events': [{'a': a, 'h': h, 'final': False, 'eid': str(i)} for i, (a, h) in enumerate(games)]}
    o.update(extra or {})
    p.write_text(json.dumps(o))
    return str(p)


def runner(path, bad_teams=(), bad_step='qb_reconfirm.py', combo_fail=False, calls=None):
    """Fake step runner: bad_step fails whenever order.json holds a game with a bad team."""
    def run(cmd):
        teams = {t for e in json.load(open(path))['events'] for t in (e['a'], e['h'])}
        if calls is not None:
            calls.append((cmd, sorted(teams)))
        if bad_step in cmd and teams & set(bad_teams):
            return 1
        if combo_fail and 'gen.py' in cmd and len(teams) > 2:
            return 1
        return 0
    return run


def test_all_games_pass_runs_once(tmp_path):
    p = order(tmp_path, W15_1PM)
    calls = []
    kept, dropped = GI.run_isolated(['qb_reconfirm.py --window 1pm', 'stale_qb_check.py --strict'], p, runner(p, calls=calls), log=lambda *_: None)
    assert kept == W15_1PM and dropped == []
    assert len(calls) == 2  # no per-game probing when the whole window passes


def test_week15_jax_qb_failure_drops_only_jax(tmp_path):
    p = order(tmp_path, W15_1PM)
    steps = ['qb_reconfirm.py --window 1pm', 'stale_qb_check.py --strict', 'inactives_fetch.py --window 1pm --min 3']
    kept, dropped = GI.run_isolated(steps, p, runner(p, bad_teams={'JAX'}, bad_step='stale_qb_check.py'), log=lambda *_: None)
    assert kept == W15_1PM[1:]
    assert dropped == [{'game': 'JAX@HOU', 'step': 'stale_qb_check.py --strict', 'rc': 1}]
    # order.json is left holding the kept games, so gate/gen/freeze only see those
    left = [(e['a'], e['h']) for e in json.load(open(p))['events']]
    assert left == W15_1PM[1:]
    assert json.load(open(p))['postinactives_window'] == '1pm'  # other keys kept


def test_christmas_fri_window_inactives_not_out_for_later_games(tmp_path):
    fri = [('GB', 'CHI'), ('BUF', 'DEN'), ('LA', 'SEA')]  # 1:00, 4:30, 8:15 PM ET, all window "fri"
    p = order(tmp_path, fri)
    kept, dropped = GI.run_isolated(['inactives_fetch.py --window fri --min 3'], p,
                                    runner(p, bad_teams={'BUF', 'DEN', 'LA', 'SEA'}, bad_step='inactives_fetch.py'), log=lambda *_: None)
    assert kept == [('GB', 'CHI')]
    assert [d['game'] for d in dropped] == ['BUF@DEN', 'LA@SEA']


def test_failure_only_together_stops_the_run(tmp_path):
    p = order(tmp_path, W15_1PM[:4])
    with pytest.raises(GI.IsolationFail, match='every game passes on its own'):
        GI.run_isolated(['gate.py', 'gen.py'], p, runner(p, combo_fail=True), log=lambda *_: None)
    assert len(json.load(open(p))['events']) == 4  # order.json restored


def test_every_game_failing_stops_the_run(tmp_path):
    p = order(tmp_path, W15_1PM[:3])
    with pytest.raises(GI.IsolationFail, match='every game fails'):
        GI.run_isolated(['qb_reconfirm.py'], p, runner(p, bad_teams={'JAX', 'CIN', 'CLE'}), log=lambda *_: None)


def test_single_game_failure_stops_the_run(tmp_path):
    p = order(tmp_path, [('JAX', 'DAL')])
    with pytest.raises(GI.IsolationFail, match='only game'):
        GI.run_isolated(['qb_reconfirm.py'], p, runner(p, bad_teams={'JAX'}), log=lambda *_: None)


def test_empty_order_is_a_no_op(tmp_path):
    p = order(tmp_path, [])
    assert GI.run_isolated(['qb_reconfirm.py'], p, runner(p), log=lambda *_: None) == ([], [])


def test_record_drops_alert_lines_and_waits(tmp_path):
    txt, js = str(tmp_path / 'd.txt'), str(tmp_path / 'd.json')
    n = GI.record_drops('week 16 window fri', [
        {'game': 'BUF@DEN', 'step': '.venv/bin/python inactives_fetch.py --window fri', 'rc': 1, 'alert': False, 'why': '210 min to kickoff'},
        {'game': 'JAX@DAL', 'step': '.venv/bin/python stale_qb_check.py --strict', 'rc': 1, 'alert': True, 'why': '60 min to kickoff'},
    ], out_txt=txt, out_json=js)
    assert n == 1
    lines = open(txt).read().splitlines()
    assert lines == ['week 16 window fri: JAX@DAL not refreshed (stale_qb_check.py failed for this game; 60 min to kickoff); previous numbers kept']
    rows = json.load(open(js))
    assert [r['game'] for r in rows] == ['BUF@DEN', 'JAX@DAL'] and rows[0]['context'] == 'week 16 window fri'
    GI.record_drops('week 16 refresh injury', [{'game': 'NYG@DET', 'step': 'gen.py', 'rc': 1}], out_txt=txt, out_json=js)
    assert len(json.load(open(js))) == 3 and len(open(txt).read().splitlines()) == 2


def test_step_name():
    assert GI.step_name('.venv/bin/python qb_reconfirm.py --window 1pm') == 'qb_reconfirm.py'
    assert GI.step_name('rm -rf build && mkdir -p build') == 'rm -rf build && mkdir -p build'


def test_postinactives_and_refresh_use_isolation():
    src = open(os.path.join(REPO, 'football', 'postinactives.py')).read()
    assert 'GI.run_isolated' in src and "isolate([x for x in pre if any(t in x for t in TEAM_STEPS)],'QB/inactives')" in src
    assert "isolate(iso,'gate/gen')" in src and 'POST-INACTIVES v2.0' in src
    src = open(os.path.join(REPO, 'football', 'refresh_changed.py')).read()
    assert 'GI.run_isolated(iso' in src and 'REFRESH OK v2.1' in src
    wf = open(os.path.join(REPO, '.github', 'workflows', 'football-publish.yml')).read()
    assert 'Alert games not refreshed (rest of the slate published)' in wf


def test_cut_last_window_keeps_only_refreshed_games(tmp_path):
    p = tmp_path / 'last_window.json'
    p.write_text(json.dumps({'window': 'fri', 'pulled': '2026-12-25 11:35', 'games': [['GB', 'CHI'], ['BUF', 'DEN']],
                             'teams': ['BUF', 'CHI', 'DEN', 'GB'], 'sources': {'GB': 'x', 'CHI': 'y', 'BUF': 'z', 'DEN': 'w'}}))
    assert GI.cut_last_window(str(p), [('GB', 'CHI')])
    d = json.load(open(p))
    assert d['games'] == [['GB', 'CHI']] and d['teams'] == ['CHI', 'GB'] and set(d['sources']) == {'GB', 'CHI'}
    assert d['window'] == 'fri'
    assert not GI.cut_last_window(str(tmp_path / 'missing.json'), [])


# ---- v1.1: weekly full build (run.sh) + refresh adds games that were left off ----
FAIL_IF = ("python3 -c \"import json,sys; t={x for e in json.load(open('order.json'))['events'] for x in (e['a'],e['h'])}; "
           "sys.exit(1 if t & set(sys.argv[1].split(',')) else 0)\" ")


def test_cli_full_build_drops_only_the_failing_team(tmp_path):
    import subprocess
    order(tmp_path, [('LAC', 'MIA'), ('TB', 'ATL'), ('CLE', 'BAL')])
    env = dict(os.environ, FIQ_DROP_DIR=str(tmp_path / 'out'))
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'game_isolate.py'), '--label', 'full week16',
                        '--step', 'true', '--step', FAIL_IF + 'MIA', '--step', 'true'],
                       cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'FOOTBALL ALERT: full week16: LAC@MIA dropped' in r.stdout and 'GAME-ISOLATE v1.2 OK' in r.stdout
    assert [(e['a'], e['h']) for e in json.load(open(tmp_path / 'order.json'))['events']] == [('TB', 'ATL'), ('CLE', 'BAL')]
    assert 'LAC@MIA not refreshed' in open(tmp_path / 'out' / 'dropped_games.txt').read()


def test_cli_full_build_stops_when_every_game_fails(tmp_path):
    import subprocess
    order(tmp_path, [('LAC', 'MIA'), ('TB', 'ATL')])
    env = dict(os.environ, FIQ_DROP_DIR=str(tmp_path / 'out'))
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'game_isolate.py'), '--label', 'full week16',
                        '--step', FAIL_IF + 'MIA,TB'], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 1 and 'GAME-ISOLATE FAIL' in r.stdout
    assert len(json.load(open(tmp_path / 'order.json'))['events']) == 2


def test_run_sh_full_mode_isolates_and_window_mode_is_unchanged():
    src = open(os.path.join(REPO, 'football', 'run.sh')).read()
    full, window = src.split('# ---------------- per-window inactives rebuild')
    assert 'python game_isolate.py --label "full $PUB"' in full
    for s in ('--step "python stale_qb_check.py --strict"', '--step "python gate.py"', '--step "python gen.py"'):
        assert s in full
    assert '\npython stale_qb_check.py --strict\nif [ -z "$WINDOW" ]' not in src   # no slate-wide stop before the full build
    assert 'python stale_qb_check.py --strict' in window


def test_merge_pub_order_appends_a_game_left_off_the_full_build(tmp_path):
    import subprocess
    from test_changed_games import _slate
    _slate(tmp_path / 'new', {'BUF': 1, 'KC': 205})
    new = json.load(open(tmp_path / 'new' / 'PUBLISHED.json'))
    new['order'], new['items'] = [new['order'][1]], [new['items'][1]]   # refresh rebuilt only KC@DAL
    json.dump(new, open(tmp_path / 'new' / 'PUBLISHED.json', 'w'))
    for fn in ('THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md'):
        open(tmp_path / 'new' / fn, 'w').write('# t\n\n## Sun 4:25 PM: KC at DAL\n- added\n')
    open(tmp_path / 'new' / 'VOLUME_ALL.md', 'w').write('# v\n## KC @ DAL x\n- added\n')
    _slate(tmp_path / 'pub', {'BUF': 180, 'KC': 0})
    pub = json.load(open(tmp_path / 'pub' / 'PUBLISHED.json'))
    pub['order'], pub['items'] = [pub['order'][0]], [pub['items'][0]]   # KC@DAL was left off Tuesday's full build
    json.dump(pub, open(tmp_path / 'pub' / 'PUBLISHED.json', 'w'))
    for fn in ('THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md'):
        open(tmp_path / 'pub' / fn, 'w').write('# t\n\n## Sun 1:00 PM: BUF at NE\n- line\n')
    open(tmp_path / 'pub' / 'VOLUME_ALL.md', 'w').write('# v\n## BUF @ NE x\n- v\n')
    json.dump({'window': 'refresh_injury', 'pulled': 't', 'games': [['KC', 'DAL']]}, open(tmp_path / 'w.json', 'w'))
    env = dict(os.environ, NEW=str(tmp_path / 'new'), PUB=str(tmp_path / 'pub'), MERGED=str(tmp_path / 'm'),
               WINDOW=str(tmp_path / 'w.json'), MERGE_ORDER='pub')
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'window_merge.py')], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    out = json.load(open(tmp_path / 'm' / 'PUBLISHED.json'))
    assert [(o['a'], o['h']) for o in out['order']] == [('BUF', 'NE'), ('KC', 'DAL')]
    assert {(it['a'], it['floor']) for it in out['items']} == {('BUF', 180), ('KC', 205)}
    assert 'MERGE ADD' in r.stdout and '- added' in open(tmp_path / 'm' / 'THRESHOLDS.md').read()


def test_refresh_accepts_only_added_games_it_rebuilt():
    src = open(os.path.join(REPO, 'football', 'refresh_changed.py')).read()
    assert 'added = got_set - before_set' in src and 'gained games that were not rebuilt' in src and 'REFRESH OK v2.1' in src


def test_part_of_the_slate_relaxes_gen_game_count(tmp_path, monkeypatch):
    """Week 16 (Dec 23 2026): ATL's QB note failed, then every game failed alone at gen.py's full-slate count guard."""
    monkeypatch.delenv('GAME_COUNT_RELAX', raising=False)
    p = order(tmp_path, W15_1PM)
    seen = []

    def run(cmd):
        games = json.load(open(p))['events']
        relax = os.environ.get('GAME_COUNT_RELAX') == '1'
        seen.append((len(games), relax))
        if 'stale_qb' in cmd and any('NO' in (e['a'], e['h']) for e in games):
            return 1
        if 'gen.py' in cmd and len(games) < len(W15_1PM) and not relax:
            return 1   # the real gen.py: GAME LIST FAIL unless relaxed
        return 0
    kept, dropped = GI.run_isolated(['python stale_qb_check.py --strict', 'python gen.py'], p, run, log=lambda *_: None)
    assert [d['game'] for d in dropped] == ['NO@TB']
    assert len(kept) == len(W15_1PM) - 1
    assert (len(W15_1PM), False) in seen            # the full slate keeps the guard
    assert all(relax for n, relax in seen if n < len(W15_1PM))


def test_cli_passes_count_relax_to_the_steps(tmp_path):
    import subprocess
    order(tmp_path, [('LAC', 'MIA'), ('TB', 'ATL'), ('CLE', 'BAL')])
    env = {k: v for k, v in os.environ.items() if k != 'GAME_COUNT_RELAX'}
    env['FIQ_DROP_DIR'] = str(tmp_path / 'out')
    gen_like = ('python3 -c "import json,os,sys; n=len(json.load(open(\'order.json\'))[\'events\']); '
                'sys.exit(0 if n==3 or os.environ.get(\'GAME_COUNT_RELAX\')==\'1\' else 1)"')
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'game_isolate.py'), '--label', 'full week16',
                        '--step', FAIL_IF + 'ATL', '--step', gen_like], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'dropped TB@ATL' in r.stdout
