"""box/sync_duckdb_to_ncb.py inactives (Dec 11 2026, P0): port of Notte v1.1 (no row_key on NCB inactives, window ->
inactive_window, natural-key upsert) and loud failure instead of a green run with 1,334 errors."""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('sync_ncb', os.path.join(ROOT, 'box', 'sync_duckdb_to_ncb.py'))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


class FakeNCB:
    dry = False

    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def read_all(self, table, filters=None, max_pages=200):
        return list(self.rows)

    def _req(self, method, path, body=None):
        if 'row_key' in (body or {}):
            raise RuntimeError("400 Unknown column 'row_key' in 'field list'")
        self.calls.append((method, path, body))


ROW = {'row_key': '2026|14|MIN|Jordan Addison|official|espn', 'season': 2026, 'week': 14, 'team': 'MIN',
       'name': 'Jordan Addison', 'pos': 'WR', 'sources': 'espn', 'window': 'official', 'src': 'espn'}


def test_inactives_definition_matches_notte_v11():
    d = S.DEFS['inactives']
    assert d['ncb_drop'] == ['row_key'] and d['ncb_rename'] == {'window': 'inactive_window'}
    assert d['ncb_natural_key'] == ['season', 'week', 'team', 'name', 'inactive_window', 'src']


def test_to_ncb_drops_row_key_and_renames_window():
    rec = S.to_ncb(ROW, S.DEFS['inactives'])
    assert 'row_key' not in rec and 'window' not in rec and rec['inactive_window'] == 'official'


def test_natural_upsert_creates_then_updates_newest():
    d = S.DEFS['inactives']; nat = d['ncb_natural_key']; rec = S.to_ncb(ROW, d)
    ncb = FakeNCB([])
    assert S.natural_upsert(ncb, 'inactives', nat, rec, S.natural_index(ncb, 'inactives', nat)) == 'created'
    assert ncb.calls[0][:2] == ('POST', '/create/inactives')
    ncb = FakeNCB([dict(rec, id=5), dict(rec, id=9)])
    assert S.natural_upsert(ncb, 'inactives', nat, rec, S.natural_index(ncb, 'inactives', nat)) == 'updated'
    assert ncb.calls[0][:2] == ('PUT', '/update/inactives/9')


def test_refreeze_and_runner_fail_loudly_on_ncb_errors():
    r = open(os.path.join(ROOT, 'box', 'refreeze_post_inactives.sh')).read()
    assert 'if ! NCB_APPLY_CONFIRMED=1' in r and 'FOOTBALL ALERT: NCB sync failed' in r
    p = open(os.path.join(ROOT, 'box', 'publish_runner.sh')).read()
    assert p.index('FAIL NCB sync') > p.index('slate push')
    s = open(os.path.join(ROOT, 'box', 'sync_duckdb_to_ncb.py')).read()
    assert 'NCB SYNC FAIL' in s
