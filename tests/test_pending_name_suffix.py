"""Dec 11 2026: practice_log names ('Kyle Pitts') must match ESPN roster names with suffixes ('Kyle Pitts Sr.')."""
import re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]

def _ns(s):
    return re.sub(r'\s+(?:Jr|Sr|II|III|IV|V)\.?$', '', str(s)).strip()

def test_suffix_strip():
    assert _ns('Kyle Pitts Sr.') == 'Kyle Pitts'
    assert _ns('Marvin Harrison Jr.') == 'Marvin Harrison'
    assert _ns('Michael Pittman Jr') == 'Michael Pittman'
    assert _ns('Kenneth Walker III') == 'Kenneth Walker'
    assert _ns('Victor Jones') == 'Victor Jones'  # no false strip of trailing letters

def test_gate_pending_view_matches_suffix():
    src = (ROOT / 'football/gate.py').read_text()
    start = src.index('_NSX=lambda'); end = src.index('PEND=_PendView(PEND)') + len('PEND=_PendView(PEND)')
    ns = {'re': re, 'PEND': {('ATL', 'Kyle Pitts'): 'did not practice all week'}}
    exec(src[start:end], ns)
    P = ns['PEND']
    assert ('ATL', 'Kyle Pitts Sr.') in P and P[('ATL', 'Kyle Pitts Sr.')] == 'did not practice all week'
    assert ('ATL', 'Kyle Pitts') in P
    assert ('ATL', 'Drake London') not in P

def test_thresholds_and_verify_use_suffix_match():
    t = (ROOT / 'football/thresholds.py').read_text()
    assert '_NS(fn) in PD[t]' in t and 'PD[_t].update({_NS(n)' in t
    v = (ROOT / 'football/verify.py').read_text()
    assert '_nsv(_nm) in _pas' in v and '_nsv(nn)==_nsv(_nm)' in v and '(_t,_nsv(_nm)) in _ED' in v and '(r.team,_nsv(r.name))' in v


def _push_mod():
    import importlib.util
    spec = importlib.util.spec_from_file_location('psn', ROOT / 'dashboard/football-deploy-box/push_slate_netlify.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def _g(gid, frozen=False):
    return {'game_id': gid, 'kickoff_et': '2026-12-13T13:00', 'frozen': frozen}

def test_partial_export_keeps_all_live_games(monkeypatch):
    m = _push_mod()
    monkeypatch.delenv('SLATE_DROP_GAMES', raising=False)
    live = {'season': 2026, 'week': 14, 'games': [_g('A', True), _g('B'), _g('C')],
            'lines': [{'game_id': 'A', 'x': 'old'}, {'game_id': 'B', 'x': 'old'}, {'game_id': 'C', 'x': 'old'}]}
    new = {'season': 2026, 'week': 14, 'games': [_g('B')], 'lines': [{'game_id': 'B', 'x': 'new'}]}
    out, kept = m.protect(new, live)
    assert {g['game_id'] for g in out['games']} == {'A', 'B', 'C'}
    assert {(l['game_id'], l['x']) for l in out['lines']} == {('A', 'old'), ('B', 'new'), ('C', 'old')}
    monkeypatch.setenv('SLATE_DROP_GAMES', 'C')
    out, _ = m.protect(new, live)
    assert {g['game_id'] for g in out['games']} == {'A', 'B'}
