"""Game-day automatic starter swap (qb_reconfirm.py -> notes/week<N>_auto.json), the QB-change rebuild trigger, and the
write-up note. No network: ESPN is scripted. Football data only."""
import datetime as dt
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOT = os.path.join(REPO, 'football')
sys.path.insert(0, FOOT)
import changed_games as C
import line_why as LW
import notes_lib as NL
import qb_notes_auto as NA
import qb_reconfirm as Q
import stale_qb_check as SQ

ET = ZoneInfo('America/New_York')
NOW = dt.datetime(2026, 12, 6, 11, 40, tzinfo=ET)   # Sunday 11:40 AM ET, 80 min before the 1 PM games
GAME = {'a': 'SF', 'h': 'NYG', 'date': '2026-12-06T18:00:00Z', 'final': False, 'eid': '401873200'}
IDS = {'SF': '25', 'NYG': '19'}
NAMES = {
    '1': dict(name='Brock Purdy', pos='QB', team='SF'),
    '2': dict(name='Mac Jones', pos='QB', team='SF'),
    '3': dict(name='Kurtis Rourke', pos='QB', team='SF'),
    '4': dict(name='Jaxson Dart', pos='QB', team='NYG'),
    '5': dict(name='Christian McCaffrey', pos='RB', team='SF'),
}
HAND = {
    '_note': 'hand notes',
    'checked_iso': '2026-12-03T19:04:57-05:00',
    'QB': {
        'SF': ['B.Purdy', 'Brock Purdy', 'Brock Purdy starts: official 49ers report Dec 3 2026.', False, 'returning'],
        'NYG': ['J.Dart', 'Jaxson Dart', 'Jaxson Dart starts: Giants.com Dec 3 2026.', False, 'returning'],
    },
}
ESPN = ['ARI', 'ATL', 'BAL', 'BUF', 'CAR', 'CHI', 'CIN', 'CLE', 'DAL', 'DEN', 'DET', 'GB', 'HOU', 'IND', 'JAX', 'KC',
        'LV', 'LAC', 'LAR', 'MIA', 'MIN', 'NE', 'NO', 'NYG', 'NYJ', 'PHI', 'PIT', 'SF', 'SEA', 'TB', 'TEN', 'WSH']


def _entry(pid, starter=False, dnp=False, pos='8'):
    return {'playerId': int(pid), 'starter': starter, 'didNotPlay': dnp,
            'displayName': NAMES.get(pid, {}).get('name', 'X'),
            'position': {'$ref': f'http://sports.core.api.espn.com/v2/sports/football/leagues/nfl/positions/{pos}'}}


def sf_roster(purdy=(False, False), jones=(False, False), rourke=(False, False)):
    """Each arg is (starter, didNotPlay)."""
    return {'entries': [_entry('1', *purdy), _entry('2', *jones), _entry('3', *rourke), _entry('5', pos='9')]}


NYG_ROSTER = {'entries': [_entry('4', starter=True)]}


def depth(*qbs):
    ath = [{'displayName': n, 'id': str(i), 'injuries': ([{'status': s}] if s else [])} for i, (n, s) in enumerate(qbs, 1)]
    return {'timestamp': '2026-12-06T15:00:00Z', 'depthchart': [{'name': '3WR 1TE', 'positions': {'qb': {'athletes': ath}}}]}


DEPTH = depth(('Brock Purdy', 'Questionable'), ('Mac Jones', 'Questionable'), ('Kurtis Rourke', None))


def opener(sf_roster_body, depth_body=DEPTH, league=None, depth_error=False):
    teams = [{'team': {'abbreviation': a, 'id': IDS.get(a, str(1000 + i)), 'displayName': f'Team {a}'}} for i, a in enumerate(ESPN)]

    def get(url):
        if 'competitors/25/roster' in url:
            return json.loads(json.dumps(sf_roster_body))
        if 'competitors/19/roster' in url:
            return json.loads(json.dumps(NYG_ROSTER))
        if '/depthcharts' in url:
            return {'_error': 'down'} if depth_error else json.loads(json.dumps(depth_body))
        if '/injuries' in url:
            return json.loads(json.dumps(league or {'injuries': []}))
        if url == NA.TEAMS_URL:
            return {'sports': [{'leagues': [{'teams': teams}]}]}
        raise AssertionError(url)
    return get


def run(tmp_path, roster, hand=HAND, attempts=None, inactives_file=None, **kw):
    p = tmp_path / 'notes' / 'week13.json'
    p.parent.mkdir(exist_ok=True)
    if not p.exists():
        p.write_text(json.dumps(hand, indent=1))
    return Q.run('1pm', now=NOW, opener=opener(roster, **kw), events=[GAME], week=13, season=2026,
                 attempts={'SF': 'B.Purdy', 'NYG': 'J.Dart'} if attempts is None else attempts,
                 team_ids=IDS, roster_names=NAMES, write=True, notes_path=str(p), inactives_file=inactives_file), p


def auto_of(p):
    ap = NL.auto_path(str(p))
    return json.load(open(ap)) if os.path.exists(ap) else None


# ------------------------------------------------------------------------------------------ the four required cases
def test_purdy_inactive_mac_jones_starts_by_depth_chart(tmp_path):
    before = json.dumps(HAND, indent=1)
    R, p = run(tmp_path, sf_roster(purdy=(False, True)))   # Purdy didNotPlay, no starter flag yet
    assert R['ok'], R['message']
    assert R['teams']['SF']['status'] == 'SWAP' and R['teams']['NYG']['status'] == 'OK'
    assert 'STARTER CHANGED SF: Brock Purdy -> Mac Jones' in R['message']
    a = auto_of(p)
    e = a['QB']['SF']
    assert e[0] == 'M.Jones' and e[1] == 'Mac Jones' and e[3] is True and len(e) == 4      # new starter, NOT 'returning' -> 4.4 backup logic
    assert SQ.DATE.search(e[2]) and 'STARTER CHANGED' in e[2] and 'official inactive list' in e[2]
    rec = a['QB_AUTO']['SF']
    assert rec['from_qb'] == 'Brock Purdy' and rec['to_qb'] == 'Mac Jones' and rec['reason'] == 'inactive'
    assert rec['inactive_qbs'] == ['Brock Purdy'] and rec['at'].startswith('2026-12-06T11:40')
    assert a['QB_CHECKED']['SF'].startswith('2026-12-06T11:40')
    # the hand file is never clobbered by the swap (NYG match only refreshes its own stamp there)
    hand_after = json.load(open(p))
    assert hand_after['QB']['SF'] == HAND['QB']['SF']
    assert 'SF' not in (hand_after.get('QB_CHECKED') or {})
    # everything downstream reads the merged notes: Jones is the QB, the gate sees a dated fresh note
    m = NL.load_notes_path(str(p))
    assert m['QB']['SF'][1] == 'Mac Jones' and m['_QB_SRC']['SF'] == 'auto' and m['_QB_SRC']['NYG'] == 'hand'
    assert SQ.note_checked_iso('SF', m).startswith('2026-12-06T11:40')
    assert m['QB_AUTO']['SF']['to_qb'] == 'Mac Jones'
    assert before  # (hand text above is the fixture, unchanged in memory)


def test_purdy_and_jones_inactive_rourke_starts(tmp_path):
    R, p = run(tmp_path, sf_roster(purdy=(False, True), jones=(False, True)))
    assert R['ok'], R['message']
    e = auto_of(p)['QB']['SF']
    assert e[1] == 'Kurtis Rourke' and e[3] is True
    rec = auto_of(p)['QB_AUTO']['SF']
    assert set(rec['inactive_qbs']) == {'Brock Purdy', 'Mac Jones'}
    assert any('Mac Jones' in s and 'inactive' in s for s in rec['skipped'])


def test_questionable_jones_stays_eligible_but_out_per_injury_report_is_skipped(tmp_path):
    # Jones is Questionable on the depth chart and not inactive -> he is the QB2 pick (Questionable stays eligible)
    R, p = run(tmp_path, sf_roster(purdy=(False, True)))
    assert auto_of(p)['QB']['SF'][1] == 'Mac Jones'
    # but if the injury report has Jones Out (and the roster is not posted for him), skip him
    d = depth(('Brock Purdy', None), ('Mac Jones', 'Out'), ('Kurtis Rourke', None))
    R2, p2 = run(tmp_path / 'b', sf_roster(purdy=(False, True)), depth_body=d) if (tmp_path / 'b').mkdir() is None else (None, None)
    assert auto_of(p2)['QB']['SF'][1] == 'Kurtis Rourke'


def test_espn_starter_flag_names_a_different_qb(tmp_path):
    R, p = run(tmp_path, sf_roster(jones=(True, False)))   # Jones flagged starter, Purdy not on the inactive list
    assert R['ok'], R['message']
    rec = auto_of(p)['QB_AUTO']['SF']
    assert rec['to_qb'] == 'Mac Jones' and rec['reason'] == 'flag'
    assert 'starter flag' in rec['why'] and 'not Brock Purdy' in rec['why']
    assert 'NYG' not in auto_of(p)['QB']   # the other team matched its projection: no swap there


def test_returning_regular_starter_is_not_marked_a_backup(tmp_path):
    hand = json.loads(json.dumps(HAND))
    hand['QB']['SF'] = ['M.Jones', 'Mac Jones', 'Mac Jones starts Dec 3 2026.', True]
    R, p = run(tmp_path, sf_roster(purdy=(True, False)), hand=hand)   # Purdy flagged as the starter after all
    e = auto_of(p)['QB']['SF']
    assert e[1] == 'Brock Purdy' and e[3] is False and e[4] == 'returning'   # season-most passer -> normal QB path


# ------------------------------------------------------------------------------------------ conflicts fail loudly
def test_conflict_flagged_starter_is_also_inactive_blocks_and_writes_nothing(tmp_path):
    R, p = run(tmp_path, sf_roster(jones=(True, True)))
    assert R['ok'] is False
    assert 'SOURCES CONFLICT' in R['message'] and 'Mac Jones' in R['message'] and 'Nothing was rebuilt or frozen' in R['message']
    assert auto_of(p) is None
    assert json.load(open(p)) == HAND


def test_conflict_two_flagged_starters_blocks(tmp_path):
    R, p = run(tmp_path, sf_roster(purdy=(True, False), jones=(True, False)))
    assert R['ok'] is False and 'multiple QB starters' in R['message'] and auto_of(p) is None


def test_no_healthy_qb_blocks(tmp_path):
    R, p = run(tmp_path, sf_roster(purdy=(False, True), jones=(False, True), rourke=(False, True)))
    assert R['ok'] is False and 'no healthy QB could be resolved' in R['message'] and auto_of(p) is None


def test_depth_chart_unavailable_when_needed_blocks_but_not_otherwise(tmp_path):
    R, p = run(tmp_path, sf_roster(purdy=(False, True)), depth_error=True)
    assert R['ok'] is False and 'depth chart could not be fetched' in R['message'] and auto_of(p) is None
    # a flag-driven swap or a plain match never needs the depth chart
    R2, p2 = run(tmp_path / 'c', sf_roster(purdy=(True, False)), depth_error=True) if (tmp_path / 'c').mkdir() is None else (None, None)
    assert R2['ok'] is True


def test_one_conflicting_game_blocks_the_whole_window_and_no_other_swap_is_written(tmp_path):
    # SF would swap cleanly, but NYG's flagged starter is inactive -> the window fails loudly, nothing is written
    class Opener:
        def __call__(self, url):
            if 'competitors/19/roster' in url:
                return {'entries': [_entry('4', True, True)]}
            return opener(sf_roster(purdy=(False, True)))(url)
    p = tmp_path / 'notes' / 'week13.json'
    p.parent.mkdir()
    p.write_text(json.dumps(HAND))
    R = Q.run('1pm', now=NOW, opener=Opener(), events=[GAME], week=13, season=2026, attempts={}, team_ids=IDS,
              roster_names=NAMES, write=True, notes_path=str(p))
    assert R['ok'] is False and auto_of(p) is None


# ------------------------------------------------------------------------------------------ no-change cases
def test_no_change_flag_matches_projection(tmp_path):
    R, p = run(tmp_path, sf_roster(purdy=(True, False)))
    assert R['ok'] and R['teams']['SF']['status'] == 'OK' and 'STARTER CHANGED' not in R['message']
    assert auto_of(p) is None
    assert json.load(open(p))['QB_CHECKED']['SF'].startswith('2026-12-06T11:40')   # hand note's stamp refreshed as before


def test_no_change_no_flag_and_projected_qb_not_inactive(tmp_path):
    R, p = run(tmp_path, sf_roster())
    assert R['ok'] and R['teams']['SF']['status'] == 'NO_STARTER' and auto_of(p) is None


def test_missing_roster_is_still_not_a_failure(tmp_path):
    def o(url):
        if 'competitors/' in url:
            import urllib.error
            raise urllib.error.HTTPError(url, 404, 'nf', hdrs=None, fp=None)
        raise AssertionError(url)
    p = tmp_path / 'week13.json'
    p.write_text(json.dumps(HAND))
    R = Q.run('1pm', now=NOW, opener=o, events=[GAME], week=13, season=2026, attempts={}, team_ids=IDS, roster_names=NAMES,
              write=True, notes_path=str(p))
    assert R['ok'] and R['teams']['SF']['status'] == 'NO_STARTER'


def test_manual_inactives_file_counts(tmp_path):
    f = tmp_path / 'manual.csv'
    f.write_text('team,name,pos,sources\nSF,Brock Purdy,QB,49ers X post\nSF,Someone Else,WR,x\n')
    R, p = run(tmp_path, sf_roster(), inactives_file=str(f))   # ESPN roster not showing Purdy inactive yet
    assert auto_of(p)['QB']['SF'][1] == 'Mac Jones'


# ------------------------------------------------------------------------------------------ persistence and precedence
def test_auto_swap_persists_and_is_reconfirmed_without_a_second_swap(tmp_path):
    run(tmp_path, sf_roster(purdy=(False, True)))
    R, p = run(tmp_path, sf_roster(purdy=(False, True), jones=(True, False)))   # ESPN now flags Jones: matches the auto entry
    assert R['teams']['SF']['status'] == 'OK' and 'STARTER CHANGED' not in R['message']
    a = auto_of(p)
    assert a['QB']['SF'][1] == 'Mac Jones'
    assert a['QB_CHECKED']['SF'].startswith('2026-12-06T11:40')
    assert json.load(open(p))['QB']['SF'] == HAND['QB']['SF']      # hand file still untouched for SF


def test_swap_back_when_purdy_is_cleared(tmp_path):
    run(tmp_path, sf_roster(purdy=(False, True)))
    R, p = run(tmp_path, sf_roster(purdy=(True, False)))
    assert R['teams']['SF']['status'] == 'SWAP'
    rec = auto_of(p)['QB_AUTO']['SF']
    assert rec['from_qb'] == 'Mac Jones' and rec['to_qb'] == 'Brock Purdy' and rec['returning'] is True


def test_newer_hand_edit_beats_an_older_auto_entry():
    auto = {'QB': {'SF': ['M.Jones', 'Mac Jones', 'auto Dec 6', True]}, 'QB_CHECKED': {'SF': '2026-12-06T11:40:00-05:00'},
            'QB_AUTO': {'SF': {'to_qb': 'Mac Jones'}}}
    hand = {'checked_iso': '2026-12-03T19:04:57-05:00',
            'QB': {'SF': ['K.Rourke', 'Kurtis Rourke', 'hand Dec 6', True]}, 'QB_CHECKED': {'SF': '2026-12-06T12:15:00-05:00'}}
    m = NL.merge_notes(hand, auto)
    assert m['QB']['SF'][1] == 'Kurtis Rourke' and m['_QB_SRC']['SF'] == 'hand' and m['QB_AUTO'] == {}
    hand['QB_CHECKED']['SF'] = '2026-12-06T09:00:00-05:00'
    assert NL.merge_notes(hand, auto)['QB']['SF'][1] == 'Mac Jones'
    # inputs untouched
    assert 'QB_AUTO' not in hand and '_QB_SRC' not in auto


# ------------------------------------------------------------------------------------------ rebuild triggers
def _fp(qb_sf=('B.Purdy', 'Brock Purdy'), inactives=None):
    return {'games': {'SF@NYG': {'inactives': inactives if inactives is not None else {'SF': ['A'], 'NYG': ['B']},
                                 'qb': {'SF': list(qb_sf), 'NYG': ['J.Dart', 'Jaxson Dart']}, 'weather': None}}}


EV = [{'a': 'SF', 'h': 'NYG', 'final': False, 'date': '2026-12-06T18:00:00Z'}]
KO_BEFORE = dt.datetime(2026, 12, 6, 11, 40)


def test_qb_change_rebuilds_even_when_the_inactive_text_is_unchanged():
    names = {'SF': ['A'], 'NYG': ['B']}
    qb_now = {'SF': ['M.Jones', 'Mac Jones'], 'NYG': ['J.Dart', 'Jaxson Dart']}
    ch, same, locked = C.classify_window(EV, _fp(), names, None, KO_BEFORE, qb_now=qb_now)
    assert [c['key'] for c in ch] == ['SF@NYG'] and not same
    assert ch[0]['reasons'] == ['starting QB SF Brock Purdy -> Mac Jones']


def test_no_qb_change_and_same_inactives_is_unchanged():
    names = {'SF': ['A'], 'NYG': ['B']}
    qb_now = {'SF': ['B.Purdy', 'Brock Purdy'], 'NYG': ['J.Dart', 'Jaxson Dart']}
    ch, same, _ = C.classify_window(EV, _fp(), names, None, KO_BEFORE, qb_now=qb_now)
    assert ch == [] and same == ['SF@NYG']
    # name formatting differences are not a change
    qb_now['SF'] = ['Brock Purdy', 'Brock Purdy']
    assert C.classify_window(EV, _fp(), names, None, KO_BEFORE, qb_now=qb_now)[0] == []


def test_any_official_inactive_list_change_reruns_the_game_and_an_identical_list_does_not():
    qb_now = {'SF': ['B.Purdy', 'Brock Purdy'], 'NYG': ['J.Dart', 'Jaxson Dart']}
    ch, same, _ = C.classify_window(EV, _fp(), {'SF': ['A', 'Christian McCaffrey'], 'NYG': ['B']}, None, KO_BEFORE, qb_now=qb_now)
    assert [c['key'] for c in ch] == ['SF@NYG'] and ch[0]['reasons'][0].startswith('inactives SF A -> A, Christian McCaffrey')
    assert C.classify_window(EV, _fp(), {'SF': ['A'], 'NYG': ['B']}, None, KO_BEFORE, qb_now=qb_now)[0] == []


def test_first_official_list_still_rebuilds_and_no_baseline_qb_is_not_a_trigger():
    qb_now = {'SF': ['M.Jones', 'Mac Jones'], 'NYG': ['J.Dart', 'Jaxson Dart']}
    fp = {'games': {'SF@NYG': {'inactives': None, 'qb': None}}}
    ch, _, _ = C.classify_window(EV, fp, {'SF': ['A'], 'NYG': ['B']}, None, KO_BEFORE, qb_now=qb_now)
    assert ch[0]['reasons'] == ['inactives first official list']


def test_kicked_off_game_stays_locked_even_with_a_qb_change():
    names = {'SF': ['A'], 'NYG': ['B']}
    ch, same, locked = C.classify_window(EV, _fp(), names, None, dt.datetime(2026, 12, 6, 13, 5),
                                         qb_now={'SF': ['M.Jones', 'Mac Jones']})
    assert ch == [] and locked == ['SF@NYG']


def test_filter_window_cli_uses_the_auto_notes(tmp_path):
    (tmp_path / 'order.json').write_text(json.dumps({'events': EV}))
    (tmp_path / 'week.json').write_text(json.dumps({'season': 2026, 'week': 13}))
    (tmp_path / 'inactives.csv').write_text('team,name,season,week\nSF,A,2026,13\nNYG,B,2026,13\n')
    (tmp_path / 'last.json').write_text(json.dumps({'window': '1pm', 'games': [['SF', 'NYG']], 'teams': ['NYG', 'SF'], 'sources': {}}))
    (tmp_path / 'fp.json').write_text(json.dumps(_fp()))
    notes = tmp_path / 'notes' / 'week13.json'
    notes.parent.mkdir()
    notes.write_text(json.dumps(HAND))
    base = [sys.executable, os.path.join(FOOT, 'changed_games.py'), 'filter-window', '--order', str(tmp_path / 'order.json'),
            '--csv', str(tmp_path / 'inactives.csv'), '--last-window', str(tmp_path / 'last.json'),
            '--fingerprint', str(tmp_path / 'fp.json'), '--now', '2026-12-06T11:40:00-05:00']
    r = subprocess.run(base, capture_output=True, text=True)
    assert r.returncode == 3, r.stdout + r.stderr          # hand note says Purdy, same as the fingerprint -> unchanged
    NL.record_auto(str(notes), 'SF', ['M.Jones', 'Mac Jones', 'STARTER CHANGED Dec 6 2026', True], '2026-12-06T11:40:00-05:00',
                   {'to_qb': 'Mac Jones', 'from_qb': 'Brock Purdy'}, week=13)
    r = subprocess.run(base, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    rev = json.load(open(tmp_path / 'revision_notes.json'))
    assert rev == {'SF@NYG': ['starting QB SF Brock Purdy -> Mac Jones']}


def test_fingerprint_collects_the_swapped_qb_and_inactive_merge_keeps_it(tmp_path):
    (tmp_path / 'week.json').write_text(json.dumps({'season': 2026, 'week': 13}))
    (tmp_path / 'order.json').write_text(json.dumps({'events': EV}))
    notes = tmp_path / 'notes' / 'week13.json'
    notes.parent.mkdir()
    notes.write_text(json.dumps(HAND))
    NL.record_auto(str(notes), 'SF', ['M.Jones', 'Mac Jones', 'Dec 6 2026', True], '2026-12-06T11:40:00-05:00', {}, week=13)
    fresh = C.collect_from_root(str(tmp_path), 13)
    assert fresh['games']['SF@NYG']['qb']['SF'] == ['M.Jones', 'Mac Jones']
    merged = C.merge_fingerprint(_fp(), fresh, ['SF@NYG'], 'inactives')
    assert merged['games']['SF@NYG']['qb']['SF'] == ['M.Jones', 'Mac Jones']   # next window run compares against the QB this build used


# ------------------------------------------------------------------------------------------ write-ups
CHANGES = {'SF': {'team': 'SF', 'from_qb': 'Brock Purdy', 'to_qb': 'Mac Jones', 'returning': False,
                  'why': 'Brock Purdy is on the official inactive list (ESPN game roster didNotPlay), so the next QB on the ESPN depth chart who is not inactive, Mac Jones, starts'}}


def test_write_up_says_the_starter_changed_and_why():
    base = 'Christian McCaffrey: rush yards\nFloor 40 · Prediction 75 · Ceiling 110\n\n## The arithmetic\nstuff\n'
    t = LW.with_starter_note(base, 'SF', 'SF', 'NYG', changes=CHANGES)
    assert t.startswith('Christian McCaffrey: rush yards\n\n## Starter change\n')
    assert 'Mac Jones is starting at quarterback for SF instead of Brock Purdy' in t and 'official inactive list' in t
    assert '## The arithmetic' in t and t.count('## Starter change') == 1
    opp = LW.with_starter_note('Malik Nabers: receptions\nx\n', 'NYG', 'SF', 'NYG', changes=CHANGES)
    assert "SF's starting quarterback changed from Brock Purdy to Mac Jones" in opp
    game = LW.with_starter_note('SF at NYG\nx\n', None, 'SF', 'NYG', changes=CHANGES)
    assert 'Mac Jones is starting at quarterback for SF' in game
    assert LW.with_starter_note(base, 'KC', 'KC', 'DAL', changes=CHANGES) == base       # other games untouched
    assert LW.with_starter_note(base, 'SF', 'SF', 'NYG', changes={}) == base            # no change -> no note


def test_render_stat_and_td_carry_the_note_when_a_change_is_in_force(monkeypatch):
    monkeypatch.setattr(LW, '_load_starter_changes', lambda: CHANGES)
    line = {'player': 'Christian McCaffrey', 'team': 'SF', 'stat': 'rush yds', 'game_id': '2026_13_SF_NYG',
            'floor': 40, 'prediction': 75, 'ceiling': 110}
    assert '## Starter change' in LW.render_stat(line)['text']
    td = {'player': 'Christian McCaffrey', 'team': 'SF', 'stat': 'anytime TD', 'game_id': '2026_13_SF_NYG', 'td_prob': 0.4}
    assert '## Starter change' in LW.render_td(td)['text']
    monkeypatch.setattr(LW, '_load_starter_changes', lambda: {})
    assert '## Starter change' not in LW.render_stat(line)['text']


def test_starter_changes_loader_reads_the_auto_file_for_the_current_week(tmp_path, monkeypatch):
    (tmp_path / 'week.json').write_text(json.dumps({'season': 2026, 'week': 13}))
    notes = tmp_path / 'notes' / 'week13.json'
    notes.parent.mkdir()
    notes.write_text(json.dumps(HAND))
    monkeypatch.setenv('FOOTBALL_ROOT', str(tmp_path))
    assert LW._load_starter_changes() == {}
    NL.record_auto(str(notes), 'SF', ['M.Jones', 'Mac Jones', 'Dec 6 2026', True], '2026-12-06T11:40:00-05:00', CHANGES['SF'], week=13)
    assert LW._load_starter_changes()['SF']['to_qb'] == 'Mac Jones'


# ------------------------------------------------------------------------------------------ wiring
def test_pipeline_wiring_reads_merged_notes():
    gen = open(os.path.join(FOOT, 'gen.py')).read()
    assert 'notes_lib' in gen and 'QB_AUTO' in gen and 'STARTER CHANGED' in gen
    assert 'notes_lib' in open(os.path.join(FOOT, 'stale_qb_check.py')).read()
    post = open(os.path.join(FOOT, 'postinactives.py')).read()
    assert 'qb_reconfirm.py --window {A.window}{fa}' in post and '_auto.json' in post
    i = post.index("qb_reconfirm.py --window {A.window}{fa}'")
    assert i < post.index("stale_qb_check.py --strict'") < post.index("inactives_fetch.py --window {A.window}{fa}")
