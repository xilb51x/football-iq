"""CTO review tests for improve-r19 (14 tests from the CTO review, test_window_gaps_documented adapted to the fix
for review item 4, plus 4 tests for the review fixes). Run from the repo root: python3 -m pytest -q tests
Each fix is tested against the branch file AND the origin/main file to show the bug and the fix."""
import ast, json, os, subprocess, sys, types, datetime as dt, textwrap
from zoneinfo import ZoneInfo
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def src(path, ref=None):
    if ref is None: return open(os.path.join(REPO, path)).read()
    return subprocess.run(['git', '-C', REPO, 'show', f'{ref}:{path}'], capture_output=True, text=True, check=True).stdout

def funcs(code, names, glb):
    """exec only the named top-level defs from a script (scripts run work at import time)."""
    tree = ast.parse(code); keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=keep, type_ignores=[]), 'x', 'exec'), glb); return glb

# ---------- bug 1: window_merge drops top-level keys (triplet) ----------
def _mk(d, items, extra):
    os.makedirs(d, exist_ok=True)
    order = [{'header': '## Sun 1:00 PM: AAA at BBB', 'a': 'AAA', 'h': 'BBB'}, {'header': '## Sun 4:25 PM: CCC at DDD', 'a': 'CCC', 'h': 'DDD'}]
    for fn in ('THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md'):
        open(f'{d}/{fn}', 'w').write('# t\n\n' + '\n'.join(o['header'] + '\n- x' for o in order))
    open(f'{d}/VOLUME_ALL.md', 'w').write('# v\n## AAA @ BBB x\n- v\n## CCC @ DDD x\n- v')
    for fn in ('INDEX.md', 'MESSAGE.md'): open(f'{d}/{fn}', 'w').write('x')
    json.dump(dict(order=order, items=items, **extra), open(f'{d}/PUBLISHED.json', 'w'))

@pytest.mark.parametrize('ref,expect', [(None, True), ('origin/main', False)])
def test_window_merge_keeps_triplet(tmp_path, ref, expect):
    it = lambda a, h: {'a': a, 'h': h, 'game': 'g', 'player': 'p', 'stat': 'rec yds', 'floor': 10, 'median': 20, 'ceiling': 30}
    _mk(tmp_path / 'new', [it('AAA', 'BBB'), it('CCC', 'DDD')], {'triplet': True, 'lower_probability': {'x': 1}})
    _mk(tmp_path / 'pub', [it('AAA', 'BBB'), it('CCC', 'DDD')], {'triplet': True})
    json.dump({'window': '1pm', 'pulled': '2026-11-15 11:35', 'games': [['AAA', 'BBB']]}, open(tmp_path / 'w.json', 'w'))
    (tmp_path / 'wm.py').write_text(src('football/window_merge.py', ref))
    env = dict(os.environ, NEW=str(tmp_path / 'new'), PUB=str(tmp_path / 'pub'), MERGED=str(tmp_path / 'm'), WINDOW=str(tmp_path / 'w.json'))
    r = subprocess.run([sys.executable, 'wm.py'], cwd=tmp_path, env=env, capture_output=True, text=True); assert r.returncode == 0, r.stderr
    out = json.load(open(tmp_path / 'm' / 'PUBLISHED.json'))
    assert ('triplet' in out) is expect and ('lower_probability' in out) is expect
    assert out['window']['window'] == '1pm' and len(out['items']) == 2

# ---------- bug 2: 0-byte ESPN summary crash (gen.py espn_wx/_grass) ----------
def _gen(ref, tmp_path, fetch):
    mg = types.ModuleType('market_guard'); mg.strip_espn_bytes = lambda b: b; sys.modules['market_guard'] = mg
    import urllib.request as u
    g = {'os': os, 'json': json}
    funcs(src('football/gen.py', ref), {'espn_wx', '_grass'}, g)
    os.chdir(tmp_path); os.makedirs('espn', exist_ok=True)
    return g

class _Boom:
    def __call__(self, *a, **k): raise TimeoutError('simulated ESPN timeout')

def test_espn_wx_branch_survives_timeout_and_zero_byte(tmp_path, monkeypatch):
    import urllib.request as u; monkeypatch.setattr(u, 'urlopen', _Boom())
    g = _gen(None, tmp_path, None)
    assert g['espn_wx']('1') is None and not os.path.exists('espn/1.json')     # timeout leaves no 0-byte file
    open('espn/2.json', 'w').close()                                              # pre-existing 0-byte file
    assert g['espn_wx']('2') is None                                              # refetch attempted, no crash
    assert g['_grass']('2') == 'surface NOT FOUND' and g['_grass']('3') == 'surface NOT FOUND'

def test_espn_wx_main_had_the_bug(tmp_path, monkeypatch):
    import urllib.request as u; monkeypatch.setattr(u, 'urlopen', _Boom())
    g = _gen('origin/main', tmp_path, None)
    assert g['espn_wx']('1') is None and os.path.getsize('espn/1.json') == 0    # main truncates before the fetch
    with pytest.raises(json.JSONDecodeError): g['espn_wx']('1')                   # ... and then crashes on it

def test_espn_wx_branch_writes_on_success(tmp_path, monkeypatch):
    import urllib.request as u, io
    body = json.dumps({'gameInfo': {'weather': {'temperature': 50}, 'venue': {'grass': True}}}).encode()
    monkeypatch.setattr(u, 'urlopen', lambda *a, **k: io.BytesIO(body))
    g = _gen(None, tmp_path, None)
    assert g['espn_wx']('9') == {'temperature': 50} and g['_grass']('9') == 'grass'

# ---------- bug 3 (thresholds empty pool) is tested by replay, see REVIEW.md ----------

# ---------- kickoff / window ET-UTC handling (postinactives.py) ----------
ET = ZoneInfo('America/New_York')
def _pi():
    g = {'dt': dt, 'ET': ET}; return funcs(src('football/postinactives.py'), {'win', 'ko'}, g)

@pytest.mark.parametrize('iso,local,window', [
    ('2026-11-15T18:00Z', '2026-11-15 13:00', '1pm'),       # EST
    ('2026-10-25T17:00Z', '2026-10-25 13:00', '1pm'),       # EDT (DST) same wall time
    ('2026-11-15T21:25Z', '2026-11-15 16:25', 'late'),
    ('2026-11-16T01:20Z', '2026-11-15 20:20', 'snf'),       # UTC Monday -> ET Sunday night
    ('2026-11-17T01:15Z', '2026-11-16 20:15', 'mnf'),       # UTC Tuesday -> ET Monday night
    ('2026-11-13T01:15Z', '2026-11-12 20:15', 'tnf'),
    ('2026-11-15T14:30Z', '2026-11-15 09:30', 'early'),     # London
])
def test_ko_and_window(iso, local, window):
    g = _pi(); k = g['ko']({'date': iso})
    assert k.strftime('%Y-%m-%d %H:%M') == local and g['win'](k) == window

def test_window_gaps_documented():
    # review item 4: was 'fri' not a --window choice and all three Thanksgiving games in 'tnf'; now fixed
    g = _pi()
    assert g['win'](g['ko']({'date': '2026-11-27T20:00Z'})) == 'fri_early'    # Black Friday 3:00 PM (r19-followups: Fri split by kickoff)
    tg = [g['win'](g['ko']({'date': d})) for d in ('2026-11-26T17:30Z', '2026-11-26T21:30Z', '2026-11-27T01:20Z')]
    assert tg == ['thu_early', 'thu_late', 'tnf']                        # each Thanksgiving game has its own window
    for f in ('football/postinactives.py', 'football/inactives_fetch.py'):
        code = src(f)
        for w in ('fri', 'fri_early', 'fri_late', 'thu_early', 'thu_late', 'tnf', 'sat', 'sat_early', 'sat_late', 'wed'):
            assert f"'{w}'" in code, (f, w)                              # valid --window choice in both scripts

def test_inactives_fetch_window_matches_postinactives():
    g = _pi(); h = funcs(src('football/inactives_fetch.py'), {'win'}, {'dt': dt, 'ET': ET})
    for iso in ('2026-11-26T17:30Z', '2026-11-26T21:30Z', '2026-11-27T01:20Z', '2026-11-27T20:00Z', '2026-12-20T01:15Z',
                '2026-11-15T14:30Z', '2026-11-15T18:00Z', '2026-11-15T21:25Z', '2026-11-16T01:20Z', '2026-11-17T01:15Z'):
        k = g['ko']({'date': iso}); assert g['win'](k) == h['win'](k), iso

def test_postinactives_refuses_per_game_and_copy_back_is_fatal():
    code = src('football/postinactives.py')
    assert 'SKIPPED' in code and 'SKIP FREEZE' in code                   # per-game kickoff check (rebuild and freeze)
    lines = [l for l in code.splitlines() if 'cp -p' in l]
    soft = [l for l in lines if '|| true' in l or '; true' in l]
    assert len(soft) == 1 and 'espn_window_' in soft[0]                   # only the optional ESPN-window copy may fail
    assert any('cmp ' in l and 'PUBLISHED.json' in l for l in lines)      # copy-back verified

def test_gate_stale_out_release_return_after_txcheck():
    code = src('football/gate.py')
    i_tx = code.index('tr=txcheck('); i_rel = code.index('if _so and t in INACT_RELEASED')
    assert i_rel > i_tx                                                   # released stale-Out cannot skip the transaction check

def test_notte_post_inactives_gate_windows_and_404():
    code = src('code/notte/_src/football-post-inactives-gate.py')
    assert '"thu_early"' in code and '"thu_late"' in code and '"fri"' in code
    assert 'status_code == 404' in code                                   # not posted -> fast exit, no retries
    sch = json.loads(src('code/notte/football-post-inactives-gate/schedule.json'))
    assert sch['state'] == 'disabled' and sch['schedules'] == []
    crons = [x['cron'] for x in sch['proposed_schedules']]
    # fdc2651 hours/days are kept (r19-followups adds THU/SAT at hours 0-1 and a WED slot on top)
    def days(c): return set(c.split()[4].split(','))
    assert any(c.startswith('0/15 0 ') and {'FRI', 'SUN', 'MON', 'TUE'} <= days(c) for c in crons)
    assert any(c.startswith('0 1 ') and {'FRI', 'SUN', 'MON', 'TUE'} <= days(c) for c in crons)

# ---------- stale_out truth table (gate.py) ----------
def _so(enabled=True):
    import pandas as pd
    nfl = pd.DataFrame([{'team': 'NYG', 'name': 'Cam Skattebo', 'practice': 'Limited'}])
    g = {'_SOH': enabled, 'nfl': nfl}; return funcs(src('football/gate.py'), {'stale_out'}, g)['stale_out']

def test_stale_out_rules():
    so = _so(); a = {'name': 'Cam Skattebo'}
    assert so('NYG', a, None, ['Out']) and 'Limited' in so('NYG', a, None, ['Out'])
    assert so('NYG', a, 'Questionable', ['Out'])
    assert so('NYG', a, 'Out', ['Out']) is None and so('NYG', a, 'Doubtful', ['Out']) is None
    assert so('NYG', a, None, ['Out', 'Injured Reserve']) is None and so('NYG', a, None, ['Questionable']) is None
    assert _so(False)('NYG', a, None, ['Out']) is None
