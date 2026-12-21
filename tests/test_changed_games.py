"""Changed-game diff and the published-slate splice. No network, no model run."""
import json, os, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import changed_games as C

BUF_NE = ('BUF', 'NE')
KC_DAL = ('KC', 'DAL')


def _rows(team, name, status, practice='LP'):
    return {'team': team, 'name': name, 'pos': 'WR', 'inj': 'Ankle', 'practice': practice,
            'game_status': status, 'spread': '-3.5', 'odds': '-110', 'kalshi': '0.55'}


def _fp(games, rows, notes, wx=None, inactives=None):
    return C.build_fingerprint(games, rows, notes, wx, inactives, 2026, 14)


def _notes(buf='J.Allen', ne='D.Maye'):
    return {'QB': {'BUF': [buf, 'Josh Allen', 'Dec 8 ESPN'], 'NE': [ne, 'Drake Maye', 'Dec 8 ESPN']}}


def test_window_checks_forecast_and_qb_before_cutting_unchanged_games():
    src = open(os.path.join(REPO, 'football', 'postinactives.py')).read()
    runner = open(os.path.join(REPO, 'box', 'publish_runner.sh')).read()
    assert src.index('qb_reconfirm.py --window') < src.index('wx_fresh.py') < src.index('filter-window') < src.index("isolate(iso,'gate/gen')")  # Dec 21 2026: post steps run via game_isolate
    assert 'FIQ_CHANGED_ONLY' in runner and 'skip_push' in runner and 'refresh_changed.py' in runner


def test_injury_change_selects_only_that_game():
    games = [BUF_NE, KC_DAL]
    prev = _fp(games, [_rows('NE', 'Pop Douglas', 'Questionable')], _notes())
    cur = _fp(games, [_rows('NE', 'Pop Douglas', 'Out')], _notes())
    assert C.diff_games(prev, cur, 'injury') == ['BUF@NE']


def test_row_order_and_betting_columns_do_not_count():
    games = [BUF_NE]
    a = [_rows('NE', 'Pop Douglas', 'Questionable'), _rows('BUF', 'Khalil Shakir', 'Questionable', 'FP')]
    b = list(reversed(a))
    prev = _fp(games, a, _notes())
    cur = _fp(games, b, _notes())
    assert C.diff_games(prev, cur, 'injury') == []
    assert 'spread' not in json.dumps(cur)


def test_qb_starter_change_selects_the_game_and_a_new_source_date_does_not():
    games = [BUF_NE, KC_DAL]
    prev = _fp(games, [], _notes())
    same = _notes()
    same['QB']['BUF'][2] = 'Dec 9 re-pull'
    assert C.diff_games(prev, _fp(games, [], same), 'injury') == []
    changed = _notes(buf='M.Trubisky')
    assert C.diff_games(prev, _fp(games, [], changed), 'injury') == ['BUF@NE']


def test_final_includes_weather_and_injury_mode_ignores_it():
    games = [BUF_NE]
    wx1 = {'BUF_NE': [['12-13T13:00', 40, '10 mph', 'NW', 20, 'Cloudy'], ['gusts_mph_that_day', [['t', 15]]]]}
    wx2 = {'BUF_NE': [['12-13T13:00', 34, '18 mph', 'NW', 60, 'Rain'], ['gusts_mph_that_day', [['t', 30]]]]}
    prev = _fp(games, [], _notes(), wx1)
    cur = _fp(games, [], _notes(), wx2)
    assert C.diff_games(prev, cur, 'injury') == []
    assert C.diff_games(prev, cur, 'final') == ['BUF@NE']
    dome = _fp(games, [], _notes(), {})
    assert C.diff_games(dome, _fp(games, [], _notes(), {}), 'final') == []


def test_inactives_diff_first_list_is_a_change_and_order_is_not():
    games = [BUF_NE, KC_DAL]
    names = {'BUF': ['A', 'B'], 'NE': ['C'], 'KC': ['D'], 'DAL': ['E']}
    cur = _fp(games, [], _notes(), inactives=[{'team': t, 'name': n, 'season': 2026, 'week': 14} for t, ns in names.items() for n in ns])
    assert C.diff_games(None, cur, 'inactives') == ['BUF@NE', 'KC@DAL']
    prev = _fp(games, [], _notes(), inactives=[{'team': t, 'name': n} for t, ns in names.items() for n in reversed(ns)])
    assert C.diff_games(prev, cur, 'inactives') == []
    moved = dict(names)
    moved['NE'] = ['C', 'F']
    nxt = _fp(games, [], _notes(), inactives=[{'team': t, 'name': n, 'season': 2026, 'week': 14} for t, ns in moved.items() for n in ns])
    assert C.diff_games(prev, nxt, 'inactives') == ['BUF@NE']
    # A stored empty list is a real baseline, not "missing".
    stored = json.loads(json.dumps(prev))
    stored['games']['KC@DAL']['inactives'] = {'KC': [], 'DAL': []}
    assert C.diff_games(stored, cur, 'inactives') == ['KC@DAL']


def test_missing_inactives_entry_is_a_change_and_other_week_rows_are_ignored():
    games = [BUF_NE]
    prev = _fp(games, [], _notes())
    prev['games']['BUF@NE']['inactives'] = None
    cur = _fp(games, [], _notes(), inactives=[{'team': 'BUF', 'name': 'A', 'season': 2026, 'week': 13},
                                                  {'team': 'BUF', 'name': 'B', 'season': 2026, 'week': 14}])
    assert cur['games']['BUF@NE']['inactives']['BUF'] == ['B']
    assert C.diff_games(prev, cur, 'inactives') == ['BUF@NE']


def test_merge_keeps_unchanged_game_and_inactives_baseline():
    games = [BUF_NE, KC_DAL]
    prev = _fp(games, [_rows('NE', 'Pop Douglas', 'Questionable')], _notes())
    prev['games']['KC@DAL']['inactives'] = {'KC': ['D'], 'DAL': ['E']}
    cur = _fp(games, [_rows('NE', 'Pop Douglas', 'Out')], _notes())
    merged = C.merge_fingerprint(prev, cur, ['BUF@NE'], 'injury')
    assert merged['games']['BUF@NE']['injury']['NE'][0][4] == 'Out'
    assert merged['games']['KC@DAL']['inactives'] == {'KC': ['D'], 'DAL': ['E']}


def test_started_games_are_not_refreshed():
    import datetime as dt
    now = dt.datetime(2026, 12, 13, 14, 0)
    games = [
        {'away': 'BUF', 'home': 'NE', 'final': False, 'kickoff': dt.datetime(2026, 12, 13, 13, 0)},
        {'away': 'KC', 'home': 'DAL', 'final': False, 'kickoff': dt.datetime(2026, 12, 13, 16, 25)},
        {'away': 'MIN', 'home': 'SF', 'final': True, 'kickoff': dt.datetime(2026, 12, 14, 20, 20)},
    ]
    kept = C.drop_started(games, now)
    assert [(g['away'], g['home']) for g in kept] == [('KC', 'DAL')]


def test_filter_window_exit_codes(tmp_path):
    order = {'events': [
        {'a': 'BUF', 'h': 'NE', 'final': False, 'date': '2026-12-13T18:00:00Z'},
        {'a': 'KC', 'h': 'DAL', 'final': False, 'date': '2026-12-13T21:25:00Z'},
    ]}
    (tmp_path / 'order.json').write_text(json.dumps(order))
    (tmp_path / 'week.json').write_text(json.dumps({'season': 2026, 'week': 14}))
    rows = 'team,name,season,week\nBUF,A,2026,14\nNE,C,2026,14\nKC,D,2026,14\nDAL,E,2026,14\n'
    (tmp_path / 'inactives.csv').write_text(rows)
    last = {'window': '1pm', 'games': [['BUF', 'NE'], ['KC', 'DAL']], 'teams': ['BUF', 'DAL', 'KC', 'NE'], 'sources': {'BUF': 'x', 'NE': 'x', 'KC': 'x', 'DAL': 'x'}}
    (tmp_path / 'last.json').write_text(json.dumps(last))
    fp = _fp([BUF_NE, KC_DAL], [], {}, inactives=[
        {'team': 'BUF', 'name': 'A', 'season': 2026, 'week': 14},
        {'team': 'NE', 'name': 'C', 'season': 2026, 'week': 14},
        {'team': 'KC', 'name': 'D', 'season': 2026, 'week': 14},
        {'team': 'DAL', 'name': 'E', 'season': 2026, 'week': 14},
    ])
    (tmp_path / 'fp.json').write_text(json.dumps(fp))
    script = os.path.join(REPO, 'football', 'changed_games.py')
    base = [sys.executable, script, 'filter-window', '--order', str(tmp_path / 'order.json'),
            '--csv', str(tmp_path / 'inactives.csv'), '--last-window', str(tmp_path / 'last.json'),
            '--fingerprint', str(tmp_path / 'fp.json')]
    same = subprocess.run(base, capture_output=True, text=True)
    assert same.returncode == 3, same.stderr
    # One new inactive name rebuilds only that game.
    rows2 = rows + 'NE,F,2026,14\n'
    (tmp_path / 'inactives.csv').write_text(rows2)
    cut = subprocess.run(base, capture_output=True, text=True)
    assert cut.returncode == 0, cut.stderr
    left = json.load(open(tmp_path / 'order.json'))
    assert [(e['a'], e['h']) for e in left['events']] == [('BUF', 'NE')]
    last_out = json.load(open(tmp_path / 'last.json'))
    assert last_out['games'] == [['BUF', 'NE']]
    assert 'KC' not in last_out['teams']


def _slate(path, floors):
    os.makedirs(path, exist_ok=True)
    order = [
        {'header': '## Sun 1:00 PM: BUF at NE', 'a': 'BUF', 'h': 'NE'},
        {'header': '## Sun 4:25 PM: KC at DAL', 'a': 'KC', 'h': 'DAL'},
    ]
    for fn in ('THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md'):
        open(os.path.join(path, fn), 'w').write('# t\n\n' + '\n'.join(o['header'] + '\n- line' for o in order))
    open(os.path.join(path, 'VOLUME_ALL.md'), 'w').write('# v\n## BUF @ NE x\n- v\n## KC @ DAL x\n- v\n')
    for fn in ('INDEX.md', 'MESSAGE.md'):
        open(os.path.join(path, fn), 'w').write('index')
    items = [
        {'a': 'BUF', 'h': 'NE', 'game': 'BUF at NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': floors['BUF'], 'median': 250, 'ceiling': 320},
        {'a': 'KC', 'h': 'DAL', 'game': 'KC at DAL', 'player': 'Patrick Mahomes', 'stat': 'pass yds', 'floor': floors['KC'], 'median': 260, 'ceiling': 330},
    ]
    json.dump({'order': order, 'items': items, 'triplet': True}, open(os.path.join(path, 'PUBLISHED.json'), 'w'))


def test_merge_order_pub_replaces_only_the_changed_game(tmp_path):
    _slate(tmp_path / 'new', {'BUF': 211, 'KC': 1})
    # New build contains only the changed game. The unchanged floor must survive from pub.
    new = tmp_path / 'new'
    pub_json = json.load(open(new / 'PUBLISHED.json'))
    pub_json['order'] = [pub_json['order'][0]]
    pub_json['items'] = [pub_json['items'][0]]
    json.dump(pub_json, open(new / 'PUBLISHED.json', 'w'))
    open(new / 'THRESHOLDS.md', 'w').write('# t\n\n## Sun 1:00 PM: BUF at NE\n- rebuilt\n')
    open(new / 'USER_STATS.md', 'w').write('# t\n\n## Sun 1:00 PM: BUF at NE\n- rebuilt\n')
    open(new / 'SLATE_SUMMARY.md', 'w').write('# t\n\n## Sun 1:00 PM: BUF at NE\n- rebuilt\n')
    open(new / 'VOLUME_ALL.md', 'w').write('# v\n## BUF @ NE x\n- rebuilt\n')
    _slate(tmp_path / 'pub', {'BUF': 180, 'KC': 199})
    json.dump({'window': 'refresh_injury', 'pulled': '2026-12-10 17:40', 'games': [['BUF', 'NE']]}, open(tmp_path / 'w.json', 'w'))
    env = dict(os.environ, NEW=str(new), PUB=str(tmp_path / 'pub'), MERGED=str(tmp_path / 'm'),
               WINDOW=str(tmp_path / 'w.json'), MERGE_ORDER='pub')
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'window_merge.py')], env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    out = json.load(open(tmp_path / 'm' / 'PUBLISHED.json'))
    assert [(o['a'], o['h']) for o in out['order']] == [('BUF', 'NE'), ('KC', 'DAL')]
    floors = {(it['a'], it['h']): it['floor'] for it in out['items']}
    assert floors[('BUF', 'NE')] == 211
    assert floors[('KC', 'DAL')] == 199
    text = open(tmp_path / 'm' / 'THRESHOLDS.md').read()
    assert '- rebuilt' in text and 'KC at DAL' in text
    assert 'triplet' in out


def test_merge_order_pub_refuses_a_missing_changed_game(tmp_path):
    _slate(tmp_path / 'new', {'BUF': 1, 'KC': 1})
    new = json.load(open(tmp_path / 'new' / 'PUBLISHED.json'))
    new['order'] = [new['order'][1]]
    new['items'] = [new['items'][1]]
    json.dump(new, open(tmp_path / 'new' / 'PUBLISHED.json', 'w'))
    _slate(tmp_path / 'pub', {'BUF': 180, 'KC': 199})
    json.dump({'window': 'refresh_injury', 'pulled': 't', 'games': [['BUF', 'NE']]}, open(tmp_path / 'w.json', 'w'))
    env = dict(os.environ, NEW=str(tmp_path / 'new'), PUB=str(tmp_path / 'pub'), MERGED=str(tmp_path / 'm'),
               WINDOW=str(tmp_path / 'w.json'), MERGE_ORDER='pub')
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'window_merge.py')], env=env, capture_output=True, text=True)
    assert r.returncode != 0
    assert 'not in the new build' in (r.stderr + r.stdout)
    pub = json.load(open(tmp_path / 'pub' / 'PUBLISHED.json'))
    assert {(it['a'], it['floor']) for it in pub['items']} == {('BUF', 180), ('KC', 199)}


def test_unchanged_refresh_does_not_touch_the_published_folder(tmp_path):
    root = tmp_path / 'football'
    (root / 'notes').mkdir(parents=True)
    (root / 'week14').mkdir()
    json.dump({'season': 2026, 'week': 14}, open(root / 'week.json', 'w'))
    json.dump({'events': [{'a': 'BUF', 'h': 'NE', 'final': False, 'date': '2026-12-13T18:00:00Z'}]}, open(root / 'order.json', 'w'))
    json.dump({'QB': {'BUF': ['J.Allen', 'Josh Allen', 'Dec 8'], 'NE': ['D.Maye', 'Drake Maye', 'Dec 8']}}, open(root / 'notes' / 'week14.json', 'w'))
    open(root / 'nfl_inj.csv', 'w').write('team,name,pos,inj,practice,game_status\n')
    fp = C.collect_from_root(str(root), 14)
    fp_path = root / 'week14' / 'input_fingerprint.json'
    json.dump(fp, open(fp_path, 'w'))
    published = root / 'week14' / 'PUBLISHED.json'
    published.write_text('{"order": [{"a": "BUF", "h": "NE"}]}')
    before = published.read_text()
    r = subprocess.run([sys.executable, os.path.join(REPO, 'football', 'refresh_changed.py'),
                        '--kind', 'injury', '--no-fetch', '--root', str(root), '--fingerprint', str(fp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout
    assert 'UNCHANGED' in r.stdout
    assert published.read_text() == before
    assert 'no injury changes' in open('/tmp/out/skip_push').read()


def test_refresh_scratch_copies_slate_summary_template():
    """refresh_changed must copy audit_bak/old into the scratch tree.

    The scratch tar excludes audit_bak. slate.py always opens
    audit_bak/old/SLATE_SUMMARY.md (even after week 6, it still reads that
    file for the data-gaps footer). postinactives.py already copies it;
    a missing copy is what crashed run 47458044120.
    """
    refresh = open(os.path.join(REPO, 'football', 'refresh_changed.py')).read()
    post = open(os.path.join(REPO, 'football', 'postinactives.py')).read()
    slate = open(os.path.join(REPO, 'football', 'slate.py')).read()
    assert "open('audit_bak/old/SLATE_SUMMARY.md')" in slate
    assert "'./audit_bak'" in refresh
    assert 'audit_bak/old' in refresh
    assert 'audit_bak/old' in post
    # The copy itself is after the tar that created the scratch folder (a comment
    # may mention the path earlier).
    copy_at = refresh.index('cp -rp')
    assert 'audit_bak/old' in refresh[copy_at:copy_at + 200]
    assert refresh.index('tar -C') < copy_at
