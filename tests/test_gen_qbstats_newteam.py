"""Dec 26 2026: gen.py qbstats() for a named starter with no 2026 snaps for his new team (Week 16 ATL Daniel Jones,
IND weeks 1-11) uses his 2026 passes for any team; a QB with own-team snaps still uses only those."""
import ast, pathlib
import numpy as np, pandas as pd

SRC = pathlib.Path(__file__).resolve().parents[1] / 'football' / 'gen.py'


def _load(P, c):
    tree = ast.parse(SRC.read_text())
    mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'qbstats'], type_ignores=[])
    g = dict(P=P, c=c, pd=pd, np=np)
    exec(compile(mod, str(SRC), 'exec'), g)
    return g['qbstats']


def _plays():
    rows = []
    for wk in range(1, 12):
        for i in range(30):
            rows.append(dict(posteam='IND', week=wk, passer_player_name='D.Jones', rusher_player_name=None, pass_attempt=1, sack=0,
                             complete_pass=int(i % 3 != 0), passing_yards=7.0, pass_touchdown=int(i == 0), interception=0,
                             qb_dropback=1, epa=0.1, qb_hit=0, cpoe=1.0, qb_scramble=0, rushing_yards=0.0))
    for wk in (14, 15):
        for i in range(35):
            rows.append(dict(posteam='ATL', week=wk, passer_player_name='A.Dalton', rusher_player_name=None, pass_attempt=1, sack=0,
                             complete_pass=1, passing_yards=6.0, pass_touchdown=0, interception=0,
                             qb_dropback=1, epa=0.0, qb_hit=0, cpoe=0.0, qb_scramble=0, rushing_yards=0.0))
    return pd.DataFrame(rows)


def test_new_team_qb_uses_his_2026_passes_for_any_team():
    P = _plays(); q = _load(P, P)
    r = q('ATL', 'D.Jones')
    assert r['starts'] == 11 and r['n_db'] == 330 and abs(r['ypa_s'] - 7.0) < 1e-9


def test_own_team_qb_unchanged():
    P = _plays(); q = _load(P, P)
    r = q('ATL', 'A.Dalton')
    assert r['starts'] == 2 and r['n_db'] == 70 and abs(r['ypa_s'] - 6.0) < 1e-9
