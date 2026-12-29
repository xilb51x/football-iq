"""sync_duckdb_to_ncb v2.1: --season/--week scope (Dec 28 2026 MNF: the window sync re-sent every week, 34 min)."""
import importlib.util, pathlib, sys, types
P = pathlib.Path(__file__).resolve().parents[1] / "box" / "sync_duckdb_to_ncb.py"
sys.modules.setdefault("no_market_guard", types.SimpleNamespace(banned=lambda *_: []))
spec = importlib.util.spec_from_file_location("sync", P); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def test_scope():
    assert m.SYNC_VERSION == "2.1"
    assert m.in_scope({"season": 2026, "week": 16}, 2026, 16)
    assert not m.in_scope({"season": 2026, "week": 7}, 2026, 16)
    assert not m.in_scope({"season": 2025, "week": 16}, 2026, 16)
    assert m.in_scope({"row_key": "x"}, 2026, 16)          # no week column: not filtered
    assert m.in_scope({"season": 2026, "week": 7}, None, None)
    assert not m.in_scope({"season": 2026, "week": None}, 2026, 16)
