"""v1.0 (2026-12-18): stale-QB STALE/DRIFT flags are checked against ESPN; a real conflict FAILs, ESPN down never prints a bare OK.
Week 15 case: ARI (Slovis vs Beck), NO (Rattler vs Shough) STALE and WAS DRIFT all printed 'STALE-QB CHECK OK'."""
import os, sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'football')); sys.path.insert(0, os.path.join(REPO, 'tests'))
import stale_qb_check as SQ
from test_qb_notes_auto import scripted, depth_chart, team_id, inj


def team(projected, stale=False, drift=False, status='FLAG'):
    return dict(status=status, why=[], projected=projected, stale=stale, drift=drift, sched_mismatch=False,
                depth_qb1='x', depth_dt='d', qb1_att_l2=0, l2_weeks=[13, 14], l2_passers={}, l2_qb='', l2_qb_full='', sched_qb='', note=True)


def R15():
    return dict(checked='Dec 16 21:01 ET', week=15, fails=[], teams={
        'ARI': team('K.Slovis', stale=True), 'NO': team('S.Rattler', stale=True), 'WAS': team('J.Daniels', drift=True),
        'KC': team('P.Mahomes', status='ok')})


def depth(**by_team):
    return {team_id('WSH' if t == 'WAS' else t): (depth_chart(q) if q is not None else None) for t, q in by_team.items()}


def test_all_confirmed_prints_ok_with_count():
    get = scripted(depth(ARI=[{'full': 'Kedon Slovis'}], NO=[{'full': 'Spencer Rattler'}], WAS=[{'full': 'Jayden Daniels'}]))
    R = SQ.espn_reconcile(R15(), events=[], get=get)
    assert R['fails'] == [] and sorted(R['confirmed']) == ['ARI', 'NO', 'WAS']
    s = SQ.summary(R)
    assert s.startswith('OK, 3 STALE/DRIFT flags confirmed by ESPN') and 'ARI Kedon Slovis' in s
    assert 'ESPN confirms Kedon Slovis' in SQ.identity_text('ARI', R)
    assert not any('depthcharts' in u and team_id('KC') in u for u in get.calls)   # ok teams are not fetched


def test_real_conflict_fails_loudly():
    get = scripted(depth(ARI=[{'full': 'Carson Beck'}, {'full': 'Kedon Slovis'}], NO=[{'full': 'Spencer Rattler'}], WAS=[{'full': 'Jayden Daniels'}]))
    R = SQ.espn_reconcile(R15(), events=[], get=get)
    assert R['fails'] == ['ARI'] and R['teams']['ARI']['status'] == 'FAIL'
    assert 'Carson Beck' in R['teams']['ARI']['why'][0]
    assert SQ.summary(R) == 'FAIL: ARI'
    assert SQ.annotations(R)[0].startswith('::error title=QB starter conflict ARI::')


def test_injured_depth_qb1_is_skipped_before_comparing():
    get = scripted(depth(NO=[{'full': 'Tyler Shough', 'injuries': inj('Out')}, {'full': 'Spencer Rattler'}],
                         ARI=[{'full': 'Kedon Slovis'}], WAS=[{'full': 'Jayden Daniels'}]))
    R = SQ.espn_reconcile(R15(), events=[], get=get)
    assert R['teams']['NO']['espn'] == 'confirmed' and 'skipped Tyler Shough' in R['teams']['NO']['espn_source']


def test_espn_down_is_unverified_not_ok():
    get = scripted(depth(ARI=[{'full': 'Kedon Slovis'}], NO=None, WAS=[{'full': 'Jayden Daniels'}]))
    R = SQ.espn_reconcile(R15(), events=[], get=get)
    assert R['fails'] == [] and R['unverified'] == ['NO']
    s = SQ.summary(R)
    assert s.startswith('UNVERIFIED: NO') and s != 'OK'
    assert any(a.startswith('::warning title=QB not verified NO::') for a in SQ.annotations(R))


def test_team_list_down_marks_every_flag_unverified():
    get = scripted({}, teams={'_error': 'down'})
    R = SQ.espn_reconcile(R15(), events=[], get=get)
    assert sorted(R['unverified']) == ['ARI', 'NO', 'WAS'] and SQ.summary(R).startswith('UNVERIFIED')


def test_skip_switch_says_flags_not_checked(monkeypatch):
    monkeypatch.setenv('QB_ESPN_RECONCILE', '0')
    R = SQ.espn_reconcile(R15(), events=[], get=lambda u: (_ for _ in ()).throw(AssertionError(u)))
    assert SQ.summary(R).startswith('OK with 3 STALE/DRIFT flags NOT checked against ESPN')


def test_game_roster_starter_flag_wins_over_depth_chart():
    tid = team_id('ARI')
    base = scripted(depth(ARI=[{'full': 'Kedon Slovis'}], NO=[{'full': 'Spencer Rattler'}], WAS=[{'full': 'Jayden Daniels'}]))

    def get(url):
        if f'/teams/{tid}/roster' in url:
            return {'athletes': [{'items': [{'id': '7', 'fullName': 'Carson Beck', 'position': {'abbreviation': 'QB'}},
                                            {'id': '8', 'fullName': 'Kedon Slovis', 'position': {'abbreviation': 'QB'}}]}]}
        if f'competitors/{tid}/roster' in url:
            return {'entries': [{'playerId': '7', 'starter': True}, {'playerId': '8', 'starter': False}]}
        return base(url)
    R = SQ.espn_reconcile(R15(), events=[{'eid': '401999', 'a': 'ARI', 'h': 'XXX', 'final': False}], get=get)
    assert R['fails'] == ['ARI'] and 'game-roster starter flag' in R['teams']['ARI']['why'][0]
