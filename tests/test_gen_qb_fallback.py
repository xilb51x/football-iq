"""Dec 19 2026: gen.py QB fallback when an AUTO (ESPN depth chart) QB note names a QB the roster gate removed.
Week 15: qb_notes_auto wrote MIA M.Willis (on IR since Dec 11, still on ESPN's depth chart); gate.py removed him (nflverse RES),
and football-weekly / the shadow full publish stopped with 'GATE FAIL: MIA QB M.Willis not confirmed by roster gate'."""
import ast, datetime, pathlib, sys, types
import pandas as pd

SRC = pathlib.Path(__file__).resolve().parents[1] / 'football' / 'gen.py'
NAMES = {'_auto_qb_note', 'recent_passer_fallback', 'sched_qb_fallback'}


def _load(P, PASS, PNAME, QB, PLN):
    tree = ast.parse(SRC.read_text())
    mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in NAMES], type_ignores=[])
    qr = types.ModuleType('qb_reconfirm')
    qr.same_qb = lambda a, b: str(a).split('.')[-1].split()[-1].lower() == str(b).split('.')[-1].split()[-1].lower()
    qr.short_name = lambda full: f"{full.split()[0][0]}.{full.split()[-1]}"
    sys.modules['qb_reconfirm'] = qr
    g = dict(P=P, PASS=PASS, PNAME=PNAME, QB=QB, _PLN=PLN, _dt=datetime, pd=pd)
    exec(compile(mod, str(SRC), 'exec'), g)
    return g


def _data():
    P = pd.DataFrame([
        dict(posteam='MIA', passer_player_name='M.Willis', passer_player_id='00-0038128', pass_attempt=1, week=12),
        dict(posteam='MIA', passer_player_name='M.Willis', passer_player_id='00-0038128', pass_attempt=1, week=12),
        dict(posteam='MIA', passer_player_name='K.McCord', passer_player_id='00-0040001', pass_attempt=1, week=14),
    ])
    PLN = pd.DataFrame([dict(gsis_id='00-0038128', display_name='Malik Willis', position='QB'),
                        dict(gsis_id='00-0040001', display_name='Kyle McCord', position='QB')])
    PASS = {('MIA', '00-0040001')}
    PNAME = {('MIA', 'Kyle McCord')}
    return P, PASS, PNAME, PLN


AUTO = ['M.Willis', 'Malik Willis', 'Malik Willis is the starting QB for MIA on the ESPN depth chart (Base, listed #1), pulled Dec 19 '
        '(2026-12-19T14:00:00) from site.api.espn.com football/nfl team depth charts.', True]
HAND = ['M.Willis', 'Malik Willis', 'Hand-verified Dec 19: Willis starts (team announcement).', True]
S = types.SimpleNamespace(home_team='MIA', away_team='NYJ', home_qb_name='Malik Willis', away_qb_name='Justin Fields')


def test_auto_note_falls_back_to_recent_gate_passing_passer():
    P, PASS, PNAME, PLN = _data()
    g = _load(P, PASS, PNAME, {'MIA': tuple(AUTO)}, PLN)
    fb = g['sched_qb_fallback']('MIA', S, 'M.Willis')
    assert fb and fb[0] == 'K.McCord' and fb[1] == 'Kyle McCord' and 'most recent passer (week 14)' in fb[2]


def test_hand_note_is_never_overridden():
    P, PASS, PNAME, PLN = _data()
    g = _load(P, PASS, PNAME, {'MIA': tuple(HAND)}, PLN)
    assert g['sched_qb_fallback']('MIA', S, 'M.Willis') is None


def test_schedule_qb_still_first_when_it_passes():
    P, PASS, PNAME, PLN = _data()
    g = _load(P, PASS, PNAME, {}, PLN)
    S2 = types.SimpleNamespace(home_team='MIA', away_team='NYJ', home_qb_name='Kyle McCord', away_qb_name='Justin Fields')
    fb = g['sched_qb_fallback']('MIA', S2, 'M.Willis')
    assert fb and fb[1] == 'Kyle McCord' and 'nflverse schedule QB' in fb[2]


def test_no_gate_passing_qb_still_stops():
    P, PASS, PNAME, PLN = _data()
    g = _load(P, set(), set(), {'MIA': tuple(AUTO)}, PLN)
    assert g['sched_qb_fallback']('MIA', S, 'M.Willis') is None
