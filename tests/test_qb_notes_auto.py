"""Automatic weekly QB notes from ESPN depth charts, with manual notes winning when fresh."""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOOT = os.path.join(REPO, 'football')
sys.path.insert(0, FOOT)
import qb_notes_auto as A
import stale_qb_check as SQ

ET = ZoneInfo('America/New_York')
NOW = dt.datetime(2026, 12, 2, 18, 0, tzinfo=ET)
ESPN = ['ARI', 'ATL', 'BAL', 'BUF', 'CAR', 'CHI', 'CIN', 'CLE', 'DAL', 'DEN', 'DET', 'GB',
        'HOU', 'IND', 'JAX', 'KC', 'LV', 'LAC', 'LAR', 'MIA', 'MIN', 'NE', 'NO', 'NYG',
        'NYJ', 'PHI', 'PIT', 'SF', 'SEA', 'TB', 'TEN', 'WSH']


def team_id(abbr):
    return str(1000 + ESPN.index(abbr) + 1)


def teams_body():
    teams = []
    for i, ab in enumerate(ESPN, 1):
        teams.append({'team': {'abbreviation': ab, 'id': str(1000 + i), 'displayName': f'Team {ab}'}})
    return {'sports': [{'leagues': [{'teams': teams}]}]}


def depth_chart(qbs, ts='2026-12-04T00:18:14Z'):
    athletes = []
    for q in qbs:
        athletes.append({
            'displayName': q['full'],
            'id': q.get('id', '1'),
            'shortName': q['full'],
            'injuries': q.get('injuries') or [],
        })
    return {
        'timestamp': ts,
        'depthchart': [
            {'name': 'Base 4-3 D', 'positions': {'lde': {'athletes': [{'displayName': 'Edge Rusher', 'id': '9'}]}}},
            {'name': '3WR 1TE', 'positions': {'qb': {'athletes': athletes}}},
        ],
    }


def inj(status):
    return [{'status': status, 'type': {'description': status}}]


def scripted(depth_by_id, league=None, teams=None, fail_substr=None):
    calls = []

    def get(url):
        calls.append(url)
        if fail_substr and fail_substr in url:
            return {'_error': 'down'}
        if 'depthcharts' in url:
            for tid, body in depth_by_id.items():
                if f'/teams/{tid}/depthcharts' in url:
                    return json.loads(json.dumps(body)) if body is not None else {'_error': 'down'}
            return {'_404': True}
        if '/injuries' in url:
            body = {'injuries': []} if league is None else league
            return json.loads(json.dumps(body))
        if url == A.TEAMS_URL:
            return json.loads(json.dumps(teams if teams is not None else teams_body()))
        raise AssertionError(url)

    get.calls = calls
    return get


def dated(team_short, full, when='Dec 02 2026'):
    return [team_short, full, f'{full} starts. Confirmed {when} from the team site.', False, 'returning']


def test_note_is_fresh_rules():
    fresh = (NOW - dt.timedelta(hours=6)).isoformat()
    edge = (NOW - dt.timedelta(hours=48)).isoformat()
    stale = (NOW - dt.timedelta(hours=48, seconds=1)).isoformat()
    notes = {'checked_iso': fresh, 'QB': {'KC': dated('P.Mahomes', 'Patrick Mahomes')}}
    assert A.note_is_fresh('KC', notes, NOW, 48)
    assert not A.note_is_fresh('ARI', notes, NOW, 48)
    notes['checked_iso'] = edge
    assert A.note_is_fresh('KC', notes, NOW, 48)
    notes['checked_iso'] = stale
    assert not A.note_is_fresh('KC', notes, NOW, 48)
    notes['QB']['KC'][2] = 'no calendar date in this sentence'
    notes['checked_iso'] = fresh
    assert not A.note_is_fresh('KC', notes, NOW, 48)
    notes['QB']['KC'] = dated('P.Mahomes', 'Patrick Mahomes')
    notes['checked_iso'] = stale
    notes['QB_CHECKED'] = {'KC': fresh}
    assert A.note_is_fresh('KC', notes, NOW, 48)
    assert not A.note_is_fresh('ARI', {'QB': {}, 'checked_iso': fresh}, NOW, 48)
    assert SQ.note_checked_iso('KC', notes) == fresh


def test_blocking_status_keeps_questionable():
    assert A.blocking_status('Questionable') is None
    assert A.blocking_status('Active') is None
    assert A.blocking_status('probable') is None
    assert A.blocking_status('') is None
    assert A.blocking_status('Out') == 'Out'
    assert A.blocking_status('Doubtful') == 'Doubtful'
    assert A.blocking_status('Injured Reserve') == 'Injured Reserve'


def test_choose_starter_skips_unavailable_and_keeps_questionable():
    qbs = A.parse_depth_qbs(depth_chart([
        {'full': 'Justin Herbert', 'injuries': inj('Questionable')},
        {'full': 'DJ Uiagalelei'},
    ]))
    starter, skipped = A.choose_starter(qbs, [])
    assert starter['full'] == 'Justin Herbert' and skipped == []

    qbs = A.parse_depth_qbs(depth_chart([
        {'full': 'Carson Beck', 'injuries': inj('Doubtful')},
        {'full': 'Kedon Slovis'},
        {'full': 'Gardner Minshew II', 'injuries': inj('Injured Reserve')},
    ]))
    starter, skipped = A.choose_starter(qbs, [])
    assert starter['full'] == 'Kedon Slovis'
    assert starter['short'] == 'K.Slovis'
    assert [q['full'] for q, _ in skipped] == ['Carson Beck']
    assert qbs[-1]['short'] == 'G.Minshew'
    assert starter['formation'] == '3WR 1TE'
    assert starter['rank'] == 2


def test_league_injury_out_overrides_a_clean_depth_chart_row():
    qbs = A.parse_depth_qbs(depth_chart([
        {'full': 'Drake Maye'},
        {'full': 'Tommy DeVito'},
    ]))
    league = [{'full': 'Drake Maye', 'status': 'Out'}]
    starter, skipped = A.choose_starter(qbs, league)
    assert starter['short'] == 'T.DeVito'
    assert skipped[0][0]['full'] == 'Drake Maye' and skipped[0][1] == 'Out'


def test_choose_starter_fails_when_everyone_is_unavailable():
    qbs = A.parse_depth_qbs(depth_chart([
        {'full': 'Tyler Shough', 'injuries': inj('Out')},
        {'full': 'Spencer Rattler', 'injuries': inj('Injured Reserve')},
    ]))
    starter, skipped = A.choose_starter(qbs, [])
    assert starter is None and len(skipped) == 2


def test_parse_depth_qbs_rejects_a_failed_feed_and_an_empty_chart():
    assert A.parse_depth_qbs({'_error': 'down'}) is None
    assert A.parse_depth_qbs({'_404': True}) is None
    assert A.parse_depth_qbs({'depthchart': [{'name': 'Base 4-3 D', 'positions': {'lde': {'athletes': []}}}]}) == []
    nested = {'depthchart': [{'name': 'Offense', 'positions': {'qb': {'athletes': [
        {'rank': 1, 'athlete': {'displayName': 'J.J. McCarthy', 'id': '42', 'injuries': []}}
    ]}}}]}
    qbs = A.parse_depth_qbs(nested)
    assert qbs[0]['short'] == 'J.McCarthy' and qbs[0]['rank'] == 1


def test_parse_teams_maps_rams_and_commanders_and_rejects_a_short_list():
    ids, names = A.parse_teams(teams_body())
    assert ids['LA'] == team_id('LAR')
    assert ids['WAS'] == team_id('WSH')
    assert ids['KC'] == team_id('KC')
    assert names['Team KC'] == 'KC'
    assert A.parse_teams({'_error': 'down'}) == (None, None)
    short = teams_body()
    short['sports'][0]['leagues'][0]['teams'] = short['sports'][0]['leagues'][0]['teams'][:10]
    assert A.parse_teams(short) == (None, None)


def test_auto_writes_missing_notes_and_marks_new_vs_returning(tmp_path):
    path = tmp_path / 'notes' / 'week14.json'
    get = scripted({
        team_id('ARI'): depth_chart([
            {'full': 'Carson Beck', 'injuries': inj('Doubtful')},
            {'full': 'Kedon Slovis'},
        ]),
        team_id('KC'): depth_chart([{'full': 'Patrick Mahomes'}]),
    })
    R = A.run(
        now=NOW, get=get, notes={}, notes_path=str(path), week=14, write=True, max_age_h=48,
        teams=['ARI', 'KC'], l2_passers={'ARI': 'J.Johnson', 'KC': 'P.Mahomes'},
    )
    assert R['ok'], R['message']
    assert R['wrote'] == ['ARI', 'KC']
    out = json.load(open(path))
    assert out['QB']['ARI'][0] == 'K.Slovis'
    assert out['QB']['ARI'][3] is True
    assert len(out['QB']['ARI']) == 4  # new starter, no returning role
    assert 'Carson Beck (Doubtful)' in out['QB']['ARI'][2]
    assert '2026-12-02' in out['QB']['ARI'][2]
    assert SQ.DATE.search(out['QB']['ARI'][2])
    assert '2026-12-04T00:18:14Z' in out['QB']['ARI'][2]
    assert out['QB']['KC'][0] == 'P.Mahomes'
    assert out['QB']['KC'][3] is False and out['QB']['KC'][4] == 'returning'
    assert out['QB_CHECKED']['ARI'].startswith('2026-12-02T18:00')
    assert out['checked_iso'].startswith('2026-12-02T18:00')
    assert out['ROOF'] == {}
    # second pass sees fresh notes and does not call ESPN again
    def boom(url):
        raise AssertionError(url)
    R2 = A.run(now=NOW, get=boom, notes=out, notes_path=str(path), week=14, write=True,
               teams=['ARI', 'KC'], max_age_h=48)
    assert R2['ok'] and R2['wrote'] == [] and R2['kept'] == ['ARI', 'KC']


def test_fresh_manual_note_wins_over_depth_chart_and_file_timestamp_stays(tmp_path):
    fresh = (NOW - dt.timedelta(hours=6)).isoformat()
    path = tmp_path / 'week14.json'
    manual = {
        '_note': 'beat writer',
        'checked_iso': fresh,
        'checked_by': 'desk',
        'ROOF': {'KC': 'retractable'},
        'QB': {'KC': dated('J.Fields', 'Justin Fields', 'Dec 02 2026')},
    }
    # depth chart still lists Mahomes; the fresh manual note must stay Fields
    get = scripted({
        team_id('ARI'): depth_chart([{'full': 'Kedon Slovis'}]),
        team_id('KC'): depth_chart([{'full': 'Patrick Mahomes'}]),
    })
    R = A.run(
        now=NOW, get=get, notes=manual, notes_path=str(path), week=14, write=True, max_age_h=48,
        teams=['KC', 'ARI'], l2_passers={'ARI': 'K.Slovis', 'KC': 'P.Mahomes'},
    )
    assert R['ok'], R['message']
    assert R['wrote'] == ['ARI'] and R['kept'] == ['KC']
    out = json.load(open(path))
    assert out['QB']['KC'][0] == 'J.Fields'
    assert out['QB']['KC'][1] == 'Justin Fields'
    assert out['checked_iso'] == fresh
    assert out['checked_by'] == 'desk'
    assert out['_note'] == 'beat writer'
    assert out['ROOF'] == {'KC': 'retractable'}
    assert out['QB']['ARI'][0] == 'K.Slovis'
    assert out['QB']['ARI'][4] == 'returning'  # matches last-two passer
    assert SQ.note_checked_iso('KC', out) == fresh
    assert SQ.note_checked_iso('ARI', out).startswith('2026-12-02T18:00')
    assert all(f'/teams/{team_id("KC")}/' not in u for u in get.calls)


def test_stale_manual_note_is_replaced(tmp_path):
    stale = (NOW - dt.timedelta(hours=60)).isoformat()
    notes = {
        'checked_iso': stale,
        'QB': {'NO': dated('T.Shough', 'Tyler Shough', 'Nov 20 2026')},
    }
    get = scripted({team_id('NO'): depth_chart([
        {'full': 'Tyler Shough', 'injuries': inj('Out')},
        {'full': 'Spencer Rattler'},
    ])})
    R = A.run(now=NOW, get=get, notes=notes, notes_path=str(tmp_path / 'week14.json'), week=14,
              teams=['NO'], l2_passers={'NO': 'T.Shough'}, write=True, max_age_h=48)
    assert R['ok'], R['message']
    assert R['notes']['QB']['NO'][0] == 'S.Rattler'
    assert R['notes']['QB']['NO'][3] is True
    assert R['notes']['checked_iso'] == stale  # file stamp not bumped
    assert R['notes']['QB_CHECKED']['NO'].startswith('2026-12-02T18:00')


def test_feed_failures_write_nothing(tmp_path):
    path = tmp_path / 'week14.json'
    original = {'checked_iso': '2026-11-01T00:00:00-05:00', 'QB': {'ARI': ['X', 'X', 'no date here', True]}}
    path.write_text(json.dumps(original))
    before = path.read_text()

    R = A.run(now=NOW, get=scripted({}, teams={'_error': 'down'}), notes=json.loads(before),
              notes_path=str(path), week=14, teams=['ARI'], write=True, max_age_h=48)
    assert R['ok'] is False and 'team list' in R['message']
    assert path.read_text() == before

    R = A.run(now=NOW, get=scripted({}, league={'_error': 'down'}), notes=json.loads(before),
              notes_path=str(path), week=14, teams=['ARI'], write=True, max_age_h=48)
    assert R['ok'] is False and 'injury report' in R['message']
    assert path.read_text() == before

    R = A.run(now=NOW, get=scripted({team_id('ARI'): None}), notes=json.loads(before),
              notes_path=str(path), week=14, teams=['ARI'], write=True, max_age_h=48)
    assert R['ok'] is False and 'depth chart could not be fetched' in R['message']
    assert path.read_text() == before

    R = A.run(now=NOW, get=scripted({team_id('ARI'): {'depthchart': []}}), notes=json.loads(before),
              notes_path=str(path), week=14, teams=['ARI'], write=True, max_age_h=48)
    assert R['ok'] is False and 'no QB' in R['message']
    assert path.read_text() == before

    R = A.run(now=NOW, get=scripted({team_id('ARI'): depth_chart([
        {'full': 'Tyler Shough', 'injuries': inj('Out')},
    ])}), notes=json.loads(before), notes_path=str(path), week=14, teams=['ARI'], write=True, max_age_h=48)
    assert R['ok'] is False and 'unavailable' in R['message']
    assert path.read_text() == before


def test_one_team_feed_failure_does_not_write_the_other(tmp_path):
    path = tmp_path / 'week14.json'
    get = scripted({
        team_id('ARI'): depth_chart([{'full': 'Kedon Slovis'}]),
        team_id('KC'): {'_error': 'down'},
    })
    R = A.run(now=NOW, get=get, notes={}, notes_path=str(path), week=14, write=True,
              teams=['ARI', 'KC'], max_age_h=48)
    assert R['ok'] is False and 'KC' in R['message']
    assert not path.exists()


def test_league_feed_matches_team_display_name():
    payload = {'injuries': [{'displayName': 'Team ARI', 'injuries': [
        {'athlete': {'displayName': 'Carson Beck', 'position': {'abbreviation': 'QB'}}, 'status': 'Doubtful'},
        {'athlete': {'displayName': 'Not A QB', 'position': {'abbreviation': 'WR'}}, 'status': 'Out'},
    ]}]}
    _, names = A.parse_teams(teams_body())
    parsed = A.parse_league_injuries(payload, names)
    assert parsed['ARI'] == [{'full': 'Carson Beck', 'status': 'Doubtful'}]
    assert A.parse_league_injuries({'_error': 'x'}, names) is None
    assert A.parse_league_injuries({'nope': []}, names) is None


def test_missing_week_file_fails_before_any_fetch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def boom(url):
        raise AssertionError(url)

    R = A.run(now=NOW, get=boom, write=True)
    assert R['ok'] is False and 'week.json' in R['message']


def test_publish_paths_run_auto_notes_before_the_strict_gate():
    run_sh = open(os.path.join(FOOT, 'run.sh')).read()
    assert run_sh.index('python qb_notes_auto.py') < run_sh.index('python stale_qb_check.py --strict')
    post = open(os.path.join(FOOT, 'postinactives.py')).read()
    i_auto = post.index(".venv/bin/python qb_notes_auto.py")
    i_re = post.index(".venv/bin/python qb_reconfirm.py --window")
    i_stale = post.index(".venv/bin/python stale_qb_check.py --strict")
    assert i_auto < i_re < i_stale
    yml = open(os.path.join(REPO, '.github/workflows/football-publish.yml')).read()
    assert yml.index('qb_notes_auto.py') < yml.index('stale_qb_check.py --strict')
    runner = open(os.path.join(REPO, 'box/publish_runner.sh')).read()
    assert 'qb_notes_auto.py will fill starters' in runner


def test_depth_mismatch_without_note_is_filled():
    checked = {'fails': ['ARI'], 'teams': {
        'ARI': {'note': False, 'projected': 'K.Murray', 'depth_qb1': 'Jacoby Brissett'},
        'CLE': {'note': False, 'projected': 'D.Watson', 'depth_qb1': 'Shedeur Sanders'},   # Week 14 publish blocker
        'NO': {'note': False, 'projected': 'T.Shough', 'depth_qb1': 'Tyler Shough'},
        'LAC': {'note': True, 'projected': 'J.Herbert', 'depth_qb1': 'Trey Lance'},        # a note already covers it
        'HOU': {'note': False, 'projected': 'C.Stroud', 'depth_qb1': 'C.J. Stroud'},
        'XYZ': {'note': False, 'projected': 'A.Smith', 'depth_qb1': 'NOT FOUND'},
    }}
    assert A.depth_mismatch_teams(checked) == ['CLE']


def _checked(**teams):
    out = {}
    for t, (proj, note) in teams.items():
        out[t] = dict(status='ok', projected=proj, note=note, depth_qb1=proj, l2_qb=proj, stale=False, drift=False)
    return dict(fails=[], teams=out)


def test_injured_projected_qb_with_no_note_is_filled_from_espn(tmp_path, monkeypatch):
    """Week 15: JAX projected T.Lawrence, ESPN Out; the gate held him and gen.py stopped the full publish."""
    monkeypatch.setattr(SQ, 'run', lambda write=False, espn=False: _checked(JAX=('T.Lawrence', False), KC=('P.Mahomes', False)))
    league = {'injuries': [{'displayName': 'Team JAX', 'team': {'abbreviation': 'JAX'},
                            'injuries': [{'status': 'Out', 'athlete': {'displayName': 'Trevor Lawrence', 'position': {'abbreviation': 'QB'}}}]}]}
    get = scripted({team_id('JAX'): depth_chart([{'full': 'Trevor Lawrence'}, {'full': 'Nick Mullens'}])}, league=league)
    r = A.run(now=NOW, get=get, notes={}, week=15, write=False)
    assert r['ok'] and r['wrote'] == ['JAX']
    assert r['notes']['QB']['JAX'][1] == 'Nick Mullens'
    assert 'Out/Doubtful/IR' in r['message'] and 'JAX' in r['message']


def test_gate_mode_espn_down_with_nothing_needed_warns_not_fails(monkeypatch):
    monkeypatch.setattr(SQ, 'run', lambda write=False, espn=False: _checked(KC=('P.Mahomes', False)))
    r = A.run(now=NOW, get=scripted({}, teams={'_error': 'down'}), notes={}, week=15, write=False)
    assert r['ok'] and r['wrote'] == [] and 'WARN' in r['message']


def test_roster_ir_qb_is_skipped_even_when_depth_chart_lists_him(tmp_path):
    """Dec 20 2026: MIA Malik Willis (IR since Dec 11) stayed QB1 on ESPN's depth chart and off the injury report."""
    base = scripted({team_id('MIA'): depth_chart([{'full': 'Malik Willis'}, {'full': 'Kyle McCord'}])})
    roster = {'athletes': [{'position': 'offense', 'items': [{'fullName': 'Kyle McCord'}]},
                           {'position': 'injuredReserveOrOut', 'items': [{'fullName': 'Malik Willis'}]}]}

    def get(url):
        return json.loads(json.dumps(roster)) if url.endswith('/roster') else base(url)
    R = A.run(now=NOW, get=get, notes={}, notes_path=str(tmp_path / 'week15.json'), week=15, write=False,
              max_age_h=48, teams=['MIA'], l2_passers={'MIA': 'K.McCord'})
    assert R['ok'], R['message']
    assert R['notes']['QB']['MIA'][1] == 'Kyle McCord'
    assert 'Malik Willis' in R['notes']['QB']['MIA'][2]
    assert A.roster_out_names({'_error': 'down'}) == set()


def test_nflverse_reserve_qb_is_skipped(tmp_path, monkeypatch):
    """Dec 20 2026: the roster gate removed MIA Malik Willis on nflverse status RES; qb_notes_auto now skips him too."""
    (tmp_path / 'gate_src').mkdir()
    (tmp_path / 'gate_src' / 'rw.csv').write_text('week,team,status,full_name,position\n15,MIA,RES,Malik Willis,QB\n15,MIA,ACT,Kyle McCord,QB\n')
    monkeypatch.chdir(tmp_path)
    get = scripted({team_id('MIA'): depth_chart([{'full': 'Malik Willis'}, {'full': 'Kyle McCord'}])})
    R = A.run(now=NOW, get=get, notes={}, notes_path=str(tmp_path / 'week15.json'), week=15, write=False,
              max_age_h=48, teams=['MIA'], l2_passers={'MIA': 'K.McCord'})
    assert R['ok'], R['message']
    assert R['notes']['QB']['MIA'][1] == 'Kyle McCord'
    assert A.nflverse_reserve_names('MIA', 15) == {'Malik Willis'}
    assert A.nflverse_reserve_names('MIA', 15, path='missing.csv') == set()


def test_practice_squad_qb1_is_kept_as_the_named_starter(tmp_path):
    """Dec 26 2026 (v1.1): ATL named Daniel Jones the Week 16 starter while he was still on the practice squad.
    He was skipped, the note said A.Dalton, the ESPN check said Jones, and TB@ATL dropped off the slate."""
    base = scripted({team_id('ATL'): depth_chart([{'full': 'Daniel Jones'}, {'full': 'Andy Dalton'}])})
    roster = {'athletes': [{'position': 'offense', 'items': [{'fullName': 'Andy Dalton'}]},
                           {'position': 'practiceSquad', 'items': [{'fullName': 'Daniel Jones'}]}]}

    def get(url):
        return json.loads(json.dumps(roster)) if url.endswith('/roster') else base(url)
    R = A.run(now=NOW, get=get, notes={}, notes_path=str(tmp_path / 'week16.json'), week=16, write=False,
              max_age_h=48, teams=['ATL'], l2_passers={'ATL': 'A.Dalton'})
    assert R['ok'], R['message']
    assert R['notes']['QB']['ATL'][1] == 'Daniel Jones'


def test_practice_squad_qb2_stays_skipped(tmp_path):
    """Only the depth-chart QB1 counts: a practice-squad QB listed first behind nobody else is QB1, one listed second is not."""
    assert A.ps_qb1([{'full': 'Andy Dalton'}, {'full': 'Daniel Jones'}], {'Daniel Jones'}) is None
    assert A.ps_qb1([{'full': 'Daniel Jones'}, {'full': 'Andy Dalton'}], {'Daniel Jones'}) == 'Daniel Jones'
    assert A.ps_qb1([], {'Daniel Jones'}) is None
    assert A.roster_ps_names({'_error': 'down'}) == set()
    assert A.VERSION == '1.1'


def test_ir_qb1_is_still_skipped_when_a_practice_squad_qb_is_listed(tmp_path):
    """The practice-squad exception must not bring back an IR QB1 (Dec 20 Malik Willis case)."""
    base = scripted({team_id('MIA'): depth_chart([{'full': 'Malik Willis'}, {'full': 'Kyle McCord'}])})
    roster = {'athletes': [{'position': 'offense', 'items': [{'fullName': 'Kyle McCord'}]},
                           {'position': 'injuredReserveOrOut', 'items': [{'fullName': 'Malik Willis'}]},
                           {'position': 'practiceSquad', 'items': [{'fullName': 'Some Rookie'}]}]}

    def get(url):
        return json.loads(json.dumps(roster)) if url.endswith('/roster') else base(url)
    R = A.run(now=NOW, get=get, notes={}, notes_path=str(tmp_path / 'week15.json'), week=15, write=False,
              max_age_h=48, teams=['MIA'], l2_passers={'MIA': 'K.McCord'})
    assert R['notes']['QB']['MIA'][1] == 'Kyle McCord'
