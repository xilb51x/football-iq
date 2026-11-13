"""r19-followups (CTO round-2 review F1-F4 + nits). Run from the repo root: python3 -m pytest -q tests"""
import ast, json, os, re, subprocess, sys, datetime as dt
from zoneinfo import ZoneInfo
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo('America/New_York'); UTC = dt.timezone.utc

def src(path): return open(os.path.join(REPO, path)).read()
def funcs(code, names, glb):
    tree = ast.parse(code); keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    exec(compile(ast.Module(body=keep, type_ignores=[]), 'x', 'exec'), glb); return glb

def ko(iso): return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(ET).replace(tzinfo=None)
WIN = {
    'postinactives': funcs(src('football/postinactives.py'), {'win'}, {})['win'],
    'inactives_fetch': funcs(src('football/inactives_fetch.py'), {'win'}, {})['win'],
    'notte_gate': funcs(src('code/notte/_src/football-post-inactives-gate.py'), {'window_of'}, {'datetime': dt.datetime})['window_of'],
    'notte_sunday_inactives_staged': funcs(src('code/notte/_src/football-sunday-inactives.py'), {'window_of'}, {'datetime': dt.datetime})['window_of'],
}
GAMES = [  # (UTC kickoff, ET wall time, window)
    ('2026-11-26T01:00Z', '2026-11-25 20:00', 'wed'),        # F1 W12 Wed GB@LA 8:00 PM
    ('2026-11-26T17:30Z', '2026-11-26 12:30', 'thu_early'),  # F2 Thanksgiving
    ('2026-11-26T21:30Z', '2026-11-26 16:30', 'thu_late'),
    ('2026-11-27T01:20Z', '2026-11-26 20:20', 'tnf'),
    ('2026-11-27T20:00Z', '2026-11-27 15:00', 'fri_early'),  # Black Friday 3:00 PM
    ('2026-12-19T22:00Z', '2026-12-19 17:00', 'sat_late'),   # F3 Sat Dec 19 5:00 PM
    ('2026-12-20T01:20Z', '2026-12-19 20:20', 'sat'),        #              8:20 PM
    ('2026-12-25T18:00Z', '2026-12-25 13:00', 'fri_early'),  # F3 Christmas 1:00 PM
    ('2026-12-25T21:30Z', '2026-12-25 16:30', 'fri_late'),   #           4:30 PM
    ('2026-12-26T01:15Z', '2026-12-25 20:15', 'fri'),        # F4        8:15 PM
    ('2026-11-15T18:00Z', '2026-11-15 13:00', '1pm'), ('2026-11-16T01:20Z', '2026-11-15 20:20', 'snf'),
    ('2026-11-17T01:15Z', '2026-11-16 20:15', 'mnf'), ('2026-11-15T14:30Z', '2026-11-15 09:30', 'early'),
]

@pytest.mark.parametrize('iso,local,window', GAMES)
@pytest.mark.parametrize('impl', sorted(WIN))
def test_window_split_all_copies(impl, iso, local, window):
    k = ko(iso); assert k.strftime('%Y-%m-%d %H:%M') == local
    assert WIN[impl](k) == window

def _choices(path):
    m = re.search(r"\[('early'[^\]]*)\]", src(path)); return set(ast.literal_eval('[' + m.group(1) + ']'))

def test_every_window_is_a_valid_choice_everywhere():
    want = {w for _, _, w in GAMES}
    pi, fe = _choices('football/postinactives.py'), _choices('football/inactives_fetch.py')
    assert pi == fe and want <= pi
    for f in ('box/refreeze_post_inactives.sh', 'football/run.sh'):
        line = next(l for l in src(f).splitlines() if 'thu_early' in l)
        assert all(w in line for w in want), f

def test_sunday_inactives_is_staged_not_deployed():
    s = src('code/notte/_src/football-sunday-inactives.py')
    assert 'STAGED, not redeployed' in s
    ids = subprocess.run(['git', '-C', REPO, 'diff', '--quiet', 'improve-r19', '--', 'code/notte/FUNCTION-IDS.json',
                          'code/notte/football-sunday-inactives/schedule.json'])
    assert ids.returncode == 0          # function ids and the (CTO-owned) schedule are untouched

# ---------- Notte gate crons: every special game's inactives band is covered, no minute fires twice ----------
DOW = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
def _rng(f, lo, hi):
    if f in ('*', '?'): return set(range(lo, hi + 1))
    out = set()
    for part in f.split(','):
        if '/' in part: a, st = part.split('/'); out |= set(range(int(a), hi + 1, int(st)))
        elif '-' in part: a, b = part.split('-'); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(part))
    return out
def fires(cron, t):
    mi, hr, dom, mon, dow, yr = cron.split()
    return t.minute in _rng(mi, 0, 59) and t.hour in _rng(hr, 0, 23) and DOW[t.weekday()] in dow.split(',')
SCHED = json.loads(src('code/notte/football-post-inactives-gate/schedule.json'))

def test_gate_still_disabled():
    assert SCHED['state'] == 'disabled' and SCHED['schedules'] == []

@pytest.mark.parametrize('iso,local,window', [g for g in GAMES if g[2] in ('wed', 'tnf', 'fri', 'fri_early', 'fri_late', 'sat', 'sat_late', 'thu_early', 'thu_late', 'snf', 'mnf')])
def test_gate_cron_covers_auto_band(iso, local, window):
    k = dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(UTC)
    band = [k - dt.timedelta(minutes=m) for m in range(60, 101)]        # auto mode: games kicking off in 60-100 min
    hits = [t for t in band if any(fires(s['cron'], t) for s in SCHED['proposed_schedules'])]
    assert hits, (window, iso)

def test_gate_crons_never_double_fire():
    t0 = dt.datetime(2026, 11, 23, tzinfo=UTC)
    for i in range(7 * 24 * 60):
        t = t0 + dt.timedelta(minutes=i)
        assert sum(fires(s['cron'], t) for s in SCHED['proposed_schedules']) <= 1, t

def test_gate_has_wed_and_christmas_slots():
    crons = [s['cron'] for s in SCHED['proposed_schedules']]
    assert any('WED' in c for c in crons)
    sat_hours = set().union(*[_rng(c.split()[1], 0, 23) for c in crons if 'SAT' in c.split()[4]])
    assert {0, 1} <= sat_hours      # Christmas Fri 8:15 PM ET = Sat 01:15 UTC

# ---------- nits ----------
def test_v_injuries_by_week_drops_postgame_dnp():
    duckdb = pytest.importorskip('duckdb')
    s = src('football-db/update.py')
    m = re.search(r'create or replace view v_injuries_by_week as.*?;', s, re.S)
    con = duckdb.connect()
    con.execute("create table injuries(season int, week int, team varchar, full_name varchar, position varchar, report_status varchar, report_primary_injury varchar, practice_status varchar)")
    con.execute("create table injuries_nflcom(season int, week int, team varchar, name varchar, pos varchar, game_status varchar, inj varchar, practice varchar, pulled_et varchar)")
    con.execute('create table inactives(team varchar, name varchar, pos varchar, sources varchar, season int, week int, "window" varchar, src varchar)')
    con.execute("insert into inactives values ('NYG','A','RB','espn',2026,10,'tnf','x'),('NYG','B','WR','espn',2026,10,'postgame_dnp','y'),('NYG','C','TE','m',2026,10,null,'z')")
    con.execute(m.group(0))
    assert sorted(r[0] for r in con.execute("select name from v_injuries_by_week where status='Inactive'").fetchall()) == ['A', 'C']

def test_grade_ignores_postgame_dnp():
    duckdb = pytest.importorskip('duckdb')
    line = next(l for l in src('football-db/grade.py').splitlines() if 'from inactives' in l and 'ia=' in l)
    sql = ast.literal_eval(re.search(r'con\.execute\((".*?[^\\]")', line).group(1))
    con = duckdb.connect()
    con.execute('create table inactives(team varchar, name varchar, pos varchar, sources varchar, season int, week int, "window" varchar, src varchar)')
    con.execute("insert into inactives values ('NYG','A','RB','e',2026,10,'1pm','x'),('NYG','B','WR','e',2026,10,'postgame_dnp','y')")
    assert [r[0] for r in con.execute(sql, [2026, 10, 'NYG']).fetchall()] == ['A']

def test_ncb_schema_has_no_row_key_upsert():
    s = src('docs/NCB-SCHEMA.md')
    assert 'key `row_key`' not in s and 'upsert key = ' not in s
    assert 'inactive_window' in s

def _mk(d, extra):
    os.makedirs(d, exist_ok=True)
    order = [{'header': '## Sun 1:00 PM: AAA at BBB', 'a': 'AAA', 'h': 'BBB'}, {'header': '## Sun 4:25 PM: CCC at DDD', 'a': 'CCC', 'h': 'DDD'}]
    for fn in ('THRESHOLDS.md', 'USER_STATS.md', 'SLATE_SUMMARY.md'):
        open(f'{d}/{fn}', 'w').write('# t\n\n' + '\n'.join(o['header'] + '\n- x' for o in order))
    open(f'{d}/VOLUME_ALL.md', 'w').write('# v\n## AAA @ BBB x\n- v\n## CCC @ DDD x\n- v')
    for fn in ('INDEX.md', 'MESSAGE.md'): open(f'{d}/{fn}', 'w').write('x')
    it = [{'a': a, 'h': h, 'game': 'g', 'lines': []} for a, h in (('AAA', 'BBB'), ('CCC', 'DDD'))]
    json.dump(dict(order=order, items=it, **extra), open(f'{d}/PUBLISHED.json', 'w'))

@pytest.mark.parametrize('new,pub,ok', [({'triplet': {'tau': .85}}, {'triplet': {'tau': .85}}, True),
                                         ({'triplet': {'tau': .85}}, {}, False), ({}, {'triplet': {'tau': .85}}, False), ({}, {}, True)])
def test_window_merge_line_format_check(tmp_path, new, pub, ok):
    _mk(tmp_path / 'new', new); _mk(tmp_path / 'pub', pub)
    json.dump({'window': '1pm', 'pulled': 'x', 'games': [['AAA', 'BBB']]}, open(tmp_path / 'w.json', 'w'))
    (tmp_path / 'wm.py').write_text(src('football/window_merge.py'))
    env = dict(os.environ, NEW=str(tmp_path / 'new'), PUB=str(tmp_path / 'pub'), MERGED=str(tmp_path / 'm'), WINDOW=str(tmp_path / 'w.json'))
    r = subprocess.run([sys.executable, 'wm.py'], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert (r.returncode == 0) is ok, r.stderr
    if not ok: assert 'line format differs' in r.stderr
