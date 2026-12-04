"""Pre-kickoff freeze revisions: inactive corrections, material weather, no-change, and the kickoff lock."""
import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football'))
import changed_games as C
import freeze_watch as W

BUF = ('BUF', 'NE')
NOW = dt.datetime(2026, 12, 13, 12, 0)  # noon ET, before a 1:00 PM kickoff
KO = '2026-12-13T18:00:00Z'  # 1:00 PM ET


def _wx(temp, wind, pop, phrase):
    return {'BUF_NE': [[ '12-13T13:00', temp, f'{wind} mph', 'NW', pop, phrase]]}


def _fp(wx, names):
    rows = [{'team': t, 'name': n, 'season': 2026, 'week': 14} for t, ns in names.items() for n in ns]
    return C.build_fingerprint([BUF], [], {}, wx, rows, 2026, 14)


def _run(tmp, fp, rows, wx, now):
    order = {'events': [{'a': 'BUF', 'h': 'NE', 'final': False, 'date': KO}]}
    (tmp / 'order.json').write_text(json.dumps(order))
    (tmp / 'week.json').write_text(json.dumps({'season': 2026, 'week': 14}))
    (tmp / 'inactives.csv').write_text('team,name,season,week\n' + ''.join(f'{t},{n},2026,14\n' for t, ns in rows.items() for n in ns))
    (tmp / 'fp.json').write_text(json.dumps(fp))
    (tmp / 'wx.json').write_text(json.dumps(wx))
    last = {'window': '1pm', 'games': [['BUF', 'NE']], 'teams': ['BUF', 'NE'], 'sources': {'BUF': 'x', 'NE': 'x'}}
    (tmp / 'last.json').write_text(json.dumps(last))
    return subprocess.run(
        [sys.executable, os.path.join(REPO, 'football', 'changed_games.py'), 'filter-window',
         '--order', str(tmp / 'order.json'), '--csv', str(tmp / 'inactives.csv'),
         '--last-window', str(tmp / 'last.json'), '--fingerprint', str(tmp / 'fp.json'),
         '--wx', str(tmp / 'wx.json'), '--now', now.isoformat()],
        capture_output=True, text=True)


def test_inactive_correction_after_freeze_rebuilds_only_that_game(tmp_path):
    wx = _wx(40, 10, 20, 'Cloudy')
    fp = _fp(wx, {'BUF': ['A'], 'NE': ['C']})
    fp['games']['BUF@NE']['freezes'] = [{'model_version': 'live-abc_post_inactives', 'note': 'official inactives'}]
    r = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C', 'F']}, wx, NOW)
    assert r.returncode == 0, r.stderr + r.stdout
    notes = json.load(open(tmp_path / 'revision_notes.json'))
    assert 'inactives' in notes['BUF@NE'][0] and 'F' in notes['BUF@NE'][0]
    assert W.revision_note(notes['BUF@NE']).startswith('revision: inactives')
    left = json.load(open(tmp_path / 'order.json'))
    assert [(e['a'], e['h']) for e in left['events']] == [('BUF', 'NE')]


def test_material_weather_after_freeze_rebuilds_and_a_wobble_does_not(tmp_path):
    base = _wx(40, 12, 20, 'Cloudy')
    fp = _fp(base, {'BUF': ['A'], 'NE': ['C']})
    wind = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, _wx(41, 18, 20, 'Cloudy'), NOW)
    assert wind.returncode == 0, wind.stderr + wind.stdout
    notes = json.load(open(tmp_path / 'revision_notes.json'))
    assert any('wind' in s and '15' in s for s in notes['BUF@NE'])
    wobble = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, _wx(42, 14, 30, 'Cloudy'), NOW)
    assert wobble.returncode == 3, wobble.stderr + wobble.stdout


def _run_tx(tmp, fp, rows, wx, now, transactions):
    r = _run(tmp, fp, rows, wx, now)
    if transactions is None:
        return r
    (tmp / 'tx.json').write_text(json.dumps(transactions))
    return subprocess.run(
        [sys.executable, os.path.join(REPO, 'football', 'changed_games.py'), 'filter-window',
         '--order', str(tmp / 'order.json'), '--csv', str(tmp / 'inactives.csv'),
         '--last-window', str(tmp / 'last.json'), '--fingerprint', str(tmp / 'fp.json'),
         '--wx', str(tmp / 'wx.json'), '--now', now.isoformat(),
         '--transactions', str(tmp / 'tx.json')],
        capture_output=True, text=True)


def test_no_change_skips(tmp_path):
    wx = _wx(40, 12, 20, 'Cloudy')
    fp = _fp(wx, {'BUF': ['A'], 'NE': ['C']})
    r = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, wx, NOW)
    assert r.returncode == 3, r.stderr + r.stdout
    assert 'unchanged' in r.stdout
    order = json.load(open(tmp_path / 'order.json'))
    assert len(order['events']) == 1


def test_a_suspension_before_kickoff_rebuilds_and_the_same_picture_does_not(tmp_path):
    wx = _wx(40, 12, 20, 'Cloudy')
    fp = _fp(wx, {'BUF': ['A'], 'NE': ['C']})
    pic = {'BUF': ['2026-12-13|suspension|The Bills suspended A Player.'], 'NE': []}
    changed = _run_tx(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, wx, NOW, pic)
    assert changed.returncode == 0, changed.stderr + changed.stdout
    notes = json.load(open(tmp_path / 'revision_notes.json'))
    assert any('transaction/suspension' in s and 'BUF' in s for s in notes['BUF@NE'])
    # The stored picture matches, so inactives + weather + transactions do not rebuild.
    fp['games']['BUF@NE']['transactions'] = {'BUF': pic['BUF'], 'NE': []}
    (tmp_path / 'fp.json').write_text(json.dumps(fp))
    same = _run_tx(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, wx, NOW, pic)
    assert same.returncode == 3, same.stderr + same.stdout
    assert 'unchanged' in same.stdout
    # A new suspension after kickoff stays locked. The live slate is not replaced.
    after = dt.datetime(2026, 12, 13, 13, 5)
    later = {'BUF': pic['BUF'] + ['2026-12-13|suspension|The Bills suspended B Player.'], 'NE': []}
    locked = _run_tx(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, wx, after, later)
    assert locked.returncode == 3, locked.stderr + locked.stdout
    assert 'locked' in locked.stdout
    assert W.transactions_reason({'BUF': pic['BUF']}, {'BUF': pic['BUF']}) is None
    assert W.transactions_reason({}, {}) is None
    assert W.transactions_reason({'BUF': []}, {}) is None


def test_post_kickoff_stays_locked_even_if_the_list_changed(tmp_path):
    wx = _wx(40, 12, 20, 'Cloudy')
    fp = _fp(wx, {'BUF': ['A'], 'NE': ['C']})
    after = dt.datetime(2026, 12, 13, 13, 5)  # 1:05 PM ET, kickoff was 1:00
    r = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C', 'F']}, _wx(20, 30, 80, 'Snow'), after)
    assert r.returncode == 3, r.stderr + r.stdout
    assert 'locked' in r.stdout
    order = json.load(open(tmp_path / 'order.json'))
    assert len(order['events']) == 1


def test_missing_outdoor_forecast_fails_closed(tmp_path):
    wx = _wx(40, 12, 20, 'Cloudy')
    fp = _fp(wx, {'BUF': ['A'], 'NE': ['C']})
    r = _run(tmp_path, fp, {'BUF': ['A'], 'NE': ['C']}, {}, NOW)
    assert r.returncode == 1
    assert 'missing game-time forecast' in (r.stderr + r.stdout)


def test_thresholds_match_the_config_file():
    cfg = json.load(open(os.path.join(REPO, 'football', 'freeze_watch.json')))
    assert cfg['pop_delta_points'] == 20
    assert cfg['pop_bands'] == [40, 60]
    assert cfg['wind_mph_bands'] == [10, 15, 20]
    assert cfg['temp_f_band'] == 10 and cfg['temp_freeze_f'] == 32
    old = W.snapshot([['t', 40, '10 mph', 'N', 20, 'Cloudy']])
    assert W.material_weather(old, W.snapshot([['t', 48, '10 mph', 'N', 20, 'Cloudy']])) == []
    assert any('32F' in s for s in W.material_weather(old, W.snapshot([['t', 30, '10 mph', 'N', 20, 'Cloudy']])))
    assert any('precip type' in s for s in W.material_weather(old, W.snapshot([['t', 40, '10 mph', 'N', 25, 'Rain']])))
    assert any('roof' in s for s in W.material_weather(old, W.snapshot(None)))
    dome = W.snapshot(None)
    assert W.material_weather(dome, W.snapshot(None)) == []


def test_revision_keeps_the_earlier_freeze_version():
    base = 'live-abc_post_inactives'
    first, rev = W.next_freeze_version(base, [], had_baseline=False)
    assert first == base and rev is False
    second, rev2 = W.next_freeze_version(base, [first], had_baseline=True)
    assert second == 'live-abc_r2_post_inactives' and rev2 is True
    third, _ = W.next_freeze_version(base, [first, second], had_baseline=True)
    assert third == 'live-abc_r3_post_inactives'
    fp = {'games': {'BUF@NE': {'inactives': {'BUF': ['A']}, 'weather_fp': {'roof': 'outdoor'}}}}
    W.append_freezes(fp, {'BUF@NE': {'model_version': first, 'note': 'official inactives', 'frozen_at_et': '2026-12-13T11:30:00-05:00'}})
    W.append_freezes(fp, {'BUF@NE': {'model_version': second, 'note': 'revision: inactives NE C -> C, F', 'frozen_at_et': '2026-12-13T12:10:00-05:00'}})
    hist = fp['games']['BUF@NE']['freezes']
    assert [h['model_version'] for h in hist] == [first, second]
    assert hist[0]['note'] == 'official inactives'
    W.append_freezes(fp, {'BUF@NE': {'model_version': second, 'note': 'revision: inactives NE C -> C, F'}})
    assert len(fp['games']['BUF@NE']['freezes']) == 2


def _push():
    path = os.path.join(REPO, 'dashboard', 'football-deploy-box', 'push_slate_netlify.py')
    spec = importlib.util.spec_from_file_location('push_slate_netlify', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _game(mv, frozen_at, kick='2026-12-13T13:00:00-05:00'):
    return {'game_id': '2026_14_BUF_NE', 'frozen': True, 'model_version': mv,
            'frozen_at_et': frozen_at, 'kickoff_et': kick, 'winner': 'BUF'}


def test_push_replaces_a_pre_kickoff_revision_and_keeps_a_post_kickoff_lock():
    mod = _push()
    live = {'season': 2026, 'week': 14, 'games': [_game('live-abc_post_inactives', '2026-12-13T11:30:00-05:00')],
            'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 180}]}
    revised = {'season': 2026, 'week': 14,
               'games': [_game('live-abc_r2_post_inactives', '2026-12-13T12:10:00-05:00')],
               'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 170}]}
    out, kept = mod.protect(revised, live)
    assert kept == []
    assert out['games'][0]['model_version'] == 'live-abc_r2_post_inactives'
    assert out['lines'][0]['floor'] == 170
    late = {'season': 2026, 'week': 14,
            'games': [_game('live-abc_r3_post_inactives', '2026-12-13T13:10:00-05:00')],
            'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 1}]}
    locked, kept_late = mod.protect(late, live)
    assert kept_late == ['2026_14_BUF_NE']
    assert locked['games'][0]['model_version'] == 'live-abc_post_inactives'
    assert locked['lines'][0]['floor'] == 180


def test_push_only_a_named_revision_may_replace_a_post_inactives_freeze():
    """First-freeze-wins still holds unless the new row is a pre-kickoff _rN_ revision."""
    mod = _push()
    live = {'season': 2026, 'week': 14, 'games': [_game('live-abc_post_inactives', '2026-12-13T11:30:00-05:00')],
            'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 180}]}
    # A later freeze of the same version (e.g. a runner whose DuckDB missed the first row) must not replace.
    same = {'season': 2026, 'week': 14,
            'games': [_game('live-abc_post_inactives', '2026-12-13T12:10:00-05:00')],
            'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 1}]}
    kept_same, ids = mod.protect(same, live)
    assert ids == ['2026_14_BUF_NE']
    assert kept_same['games'][0]['model_version'] == 'live-abc_post_inactives'
    assert kept_same['lines'][0]['floor'] == 180
    # A revision with no parseable kickoff must not replace (fail closed).
    nokick = {'season': 2026, 'week': 14,
              'games': [_game('live-abc_r2_post_inactives', '2026-12-13T12:10:00-05:00', kick=None)],
              'lines': [{'game_id': '2026_14_BUF_NE', 'player': 'Josh Allen', 'stat': 'pass yds', 'floor': 1}]}
    # live still has kickoff; strip it too so neither side can prove pre-kickoff.
    live_nokick = json.loads(json.dumps(live))
    live_nokick['games'][0].pop('kickoff_et', None)
    locked, ids2 = mod.protect(nokick, live_nokick)
    assert ids2 == ['2026_14_BUF_NE']
    assert locked['games'][0]['model_version'] == 'live-abc_post_inactives'
