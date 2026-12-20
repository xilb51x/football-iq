"""Game-day QB re-confirm (ESPN game-roster starter flag) and per-team note age."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOT = os.path.join(REPO, 'football')
sys.path.insert(0, FOOT)
import qb_reconfirm as Q
import stale_qb_check as SQ

ET = ZoneInfo('America/New_York')
NOW = dt.datetime(2026, 11, 29, 18, 50, tzinfo=ET)  # 6:50 PM ET Sunday, before SNF
SNF = {'a': 'LV', 'h': 'CLE', 'date': '2026-11-30T01:20:00Z', 'final': False, 'eid': '401873086'}
MNF = {'a': 'CAR', 'h': 'TB', 'date': '2026-12-01T01:15:00Z', 'final': False, 'eid': '401873094'}
LATE = {'a': 'NE', 'h': 'LAC', 'date': '2026-11-29T21:25:00Z', 'final': False, 'eid': '9'}  # 4:25 PM ET, already kicked at NOW


def test_same_qb_abbreviation_and_full():
    assert Q.same_qb('Fernando Mendoza', 'F.Mendoza')
    assert Q.same_qb('Deshaun Watson', 'D.Watson')
    assert Q.same_qb('Baker Mayfield', 'B.Mayfield')
    assert Q.same_qb('Bryce Young', 'B.Young')
    assert Q.same_qb("Aidan O'Connell", 'A.OConnell')
    assert not Q.same_qb('Fernando Mendoza', "Aidan O'Connell")
    assert not Q.same_qb('Shedeur Sanders', 'D.Watson')
    assert not Q.same_qb('J.Johnson', 'Josh Allen')  # last name differs
    # Dec 6 2026 SNF false failure: ESPN "C.J. Stroud" vs projection "C.Stroud"
    assert Q.same_qb('C.J. Stroud', 'C.Stroud')
    assert Q.same_qb('C.J. Stroud', 'CJ Stroud')
    assert Q.same_qb('Michael Penix Jr.', 'M.Penix')
    assert Q.same_qb('T.J. Watt', 'Tj Watt')
    assert not Q.same_qb('C.J. Stroud', 'Davis Mills')


def test_short_name():
    assert Q.short_name('Fernando Mendoza') == 'F.Mendoza'
    assert Q.short_name('Deshaun Watson') == 'D.Watson'
    assert Q.short_name('Bryce Young') == 'B.Young'


def test_window_teams_drops_kicked_and_other_windows():
    games, teams = Q.window_teams([SNF, MNF, LATE], 'snf', now=NOW)
    assert [ (g['a'], g['h']) for g in games ] == [('LV', 'CLE')]
    assert teams == ['LV', 'CLE']
    games, teams = Q.window_teams([SNF, MNF, LATE], 'mnf', now=NOW)
    assert teams == ['CAR', 'TB']
    games, teams = Q.window_teams([SNF, MNF, LATE], 'late', now=NOW)
    assert games == [] and teams == []  # already kicked off


def test_note_checked_iso_prefers_per_team():
    nj = {
        'checked_iso': '2026-11-26T12:05:22-05:00',
        'QB_CHECKED': {'LV': '2026-11-29T17:28:51-05:00'},
    }
    assert SQ.note_checked_iso('LV', nj) == '2026-11-29T17:28:51-05:00'
    assert SQ.note_checked_iso('ARI', nj) == '2026-11-26T12:05:22-05:00'
    assert SQ.note_checked_iso('CLE', {'QB': {}}) is None


def _names():
    return {
        '4837248': dict(name='Fernando Mendoza', pos='QB', team='LV'),
        '4260394': dict(name="Aidan O'Connell", pos='QB', team='LV'),
        '3122840': dict(name='Deshaun Watson', pos='QB', team='CLE'),
        '4432762': dict(name='Shedeur Sanders', pos='QB', team='CLE'),
        '2972342': dict(name='Adam Butler', pos='DT', team='LV'),
    }


def _roster(starters):
    """starters: {player_id: True/False} plus jersey-only extras ignored."""
    entries = []
    for pid, starter in starters.items():
        pos = '8' if pid in ('4837248', '4260394', '3122840', '4432762') else '32'
        entries.append({
            'playerId': int(pid) if str(pid).isdigit() else pid,
            'starter': starter,
            'didNotPlay': False,
            'displayName': _names().get(str(pid), {}).get('name', 'X'),
            'position': {'$ref': f'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/positions/{pos}'},
        })
    return {'entries': entries}


def _opener(payloads):
    def get(url):
        for key, body in payloads.items():
            if key in url:
                if body is None:
                    import urllib.error
                    raise urllib.error.HTTPError(url, 404, 'nf', hdrs=None, fp=None)
                return json.loads(json.dumps(body))
        raise AssertionError(f'unexpected url {url}')
    return get


NOTES = {
    '_note': 'test',
    'checked_iso': '2026-11-26T12:05:22-05:00',
    'QB': {
        'LV': ['F.Mendoza', 'Fernando Mendoza', 'old note Nov 26 2026', False, 'returning'],
    },
}


def test_refresh_matching_starter_updates_note_and_not_file_timestamp(tmp_path):
    notes_path = tmp_path / 'notes' / 'week12.json'
    notes_path.parent.mkdir()
    notes_path.write_text(json.dumps(NOTES, indent=1))
    payloads = {
        '401873086/competitors/13/roster': _roster({'4837248': True, '4260394': False}),
        '401873086/competitors/5/roster': _roster({'3122840': True, '4432762': False}),
    }
    R = Q.run(
        'snf', now=NOW, opener=_opener(payloads), notes=json.loads(notes_path.read_text()),
        events=[SNF], week=12, season=2026, attempts={},
        team_ids={'LV': '13', 'CLE': '5'}, roster_names=_names(),
        write=True, notes_path=str(notes_path),
    )
    assert R['ok'] is True, R['message']
    assert R['teams']['LV']['status'] == 'OK'
    assert R['teams']['CLE']['status'] == 'OK'
    out = json.load(open(notes_path))
    assert out['checked_iso'] == '2026-11-26T12:05:22-05:00'  # file-level left alone
    assert out['QB_CHECKED']['LV'].startswith('2026-11-29T18:50')
    assert out['QB_CHECKED']['CLE'].startswith('2026-11-29T18:50')
    assert out['QB']['LV'][0] == 'F.Mendoza'
    assert out['QB']['CLE'][0] == 'D.Watson'
    assert 'ESPN game-roster starter flag' in out['QB']['LV'][2]
    assert 'Nov 29' in out['QB']['LV'][2] or 'Nov 29' in json.dumps(out)
    # per-team age is fresh; ARI-style file-level stays stale
    assert SQ.note_checked_iso('LV', out) != out['checked_iso']
    assert SQ.note_checked_iso('ARI', out) == out['checked_iso']


def test_different_starter_flag_now_auto_swaps_without_touching_the_hand_file(tmp_path):
    """Was a hard FAIL (Nov 29). Now the ESPN flag naming a different QB writes notes/week12_auto.json and the build goes on."""
    notes_path = tmp_path / 'week12.json'
    notes = {
        'checked_iso': '2026-11-26T12:05:22-05:00',
        'QB': {'CLE': ['D.Watson', 'Deshaun Watson', 'old note Nov 26 2026', False, 'returning']},
    }
    notes_path.write_text(json.dumps(notes, indent=1))
    payloads = {
        '401873086/competitors/13/roster': _roster({'4837248': True}),
        '401873086/competitors/5/roster': _roster({'4432762': True, '3122840': False}),  # Sanders starting
    }
    R = Q.run(
        'snf', now=NOW, opener=_opener(payloads), notes=json.loads(notes_path.read_text()),
        events=[SNF], week=12, season=2026, attempts={},
        team_ids={'LV': '13', 'CLE': '5'}, roster_names=_names(),
        write=True, notes_path=str(notes_path),
    )
    assert R['ok'] is True, R['message']
    assert R['teams']['CLE']['status'] == 'SWAP'
    assert 'STARTER CHANGED CLE: Deshaun Watson -> Shedeur Sanders' in R['message']
    out = json.load(open(notes_path))
    assert out['QB']['CLE'][0] == 'D.Watson' and 'CLE' not in (out.get('QB_CHECKED') or {})   # hand file untouched for CLE
    auto = json.load(open(tmp_path / 'week12_auto.json'))
    assert auto['QB']['CLE'][1] == 'Shedeur Sanders' and 'STARTER CHANGED' in auto['QB']['CLE'][2]


def test_missing_roster_is_not_a_failure(tmp_path):
    R = Q.run(
        'mnf', now=NOW, opener=_opener({'401873094/competitors/29/roster': None, '401873094/competitors/27/roster': None}),
        notes={'checked_iso': '2026-11-26T12:05:22-05:00', 'QB': {}},
        events=[MNF], week=12, season=2026, attempts={},
        team_ids={'CAR': '29', 'TB': '27'}, roster_names={},
        write=True, notes_path=str(tmp_path / 'week12.json'),
    )
    assert R['ok'] is True, R['message']
    assert R['teams']['CAR']['status'] == 'NO_STARTER'
    assert R['teams']['TB']['status'] == 'NO_STARTER'
    assert not (tmp_path / 'week12.json').exists()


def test_postinactives_runs_reconfirm_before_stale_check():
    src = open(os.path.join(FOOT, 'postinactives.py')).read()
    assert 'qb_reconfirm.py --window {A.window}' in src
    i = src.index('qb_reconfirm.py --window')
    j = src.index('stale_qb_check.py --strict')
    assert i < j


def test_short_name_drops_suffixes():
    from qb_reconfirm import short_name
    assert short_name('Anthony Richardson Sr.') == 'A.Richardson'   # Week 14 publish blocker ('A..')
    assert short_name('Michael Penix Jr.') == 'M.Penix'
    assert short_name('Robert Griffin III') == 'R.Griffin'
    assert short_name('C.J. Stroud') == 'C.Stroud'
    assert short_name('Fernando Mendoza') == 'F.Mendoza'


def test_dnp_alone_without_starter_flag_does_not_swap_week15_jax():
    """Dec 20 2026: ESPN listed Quinn Ewers didNotPlay pre-game with no starter flag; he was active and started."""
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'football'))
    import qb_reconfirm as QR
    room = [dict(full='Trevor Lawrence', short='T.Lawrence', starter=False, didNotPlay=True, event_id='e'),
            dict(full='Quinn Ewers', short='Q.Ewers', starter=False, didNotPlay=True, event_id='e'),
            dict(full='Carter Bradley', short='C.Bradley', starter=False, didNotPlay=False, event_id='e')]
    depth = lambda: [dict(full='Trevor Lawrence', short='T.Lawrence', rank=1, injuries=[]),
                     dict(full='Quinn Ewers', short='Q.Ewers', rank=2, injuries=[]),
                     dict(full='Carter Bradley', short='C.Bradley', rank=3, injuries=[])]
    league = lambda: {'JAX': [dict(full='Trevor Lawrence', status='Out')]}
    # projected Ewers (not on the injury report): keep him
    d = QR.decide_team('JAX', dict(full='Quinn Ewers', abbr='Q.Ewers'), room, [], depth, league)
    assert d['status'] == 'NO_STARTER', d
    # projected Lawrence (Out): swap to Ewers, not past him to Bradley
    d = QR.decide_team('JAX', dict(full='Trevor Lawrence', abbr='T.Lawrence'), room, [], depth, league)
    assert d['status'] == 'SWAP' and d['starter']['full'] == 'Quinn Ewers', d
    # the manual --file list still makes a QB inactive
    d = QR.decide_team('JAX', dict(full='Quinn Ewers', abbr='Q.Ewers'), room, ['Quinn Ewers'], depth, league)
    assert d['status'] == 'SWAP' and d['starter']['full'] == 'Carter Bradley', d
