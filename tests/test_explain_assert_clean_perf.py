"""Dec 13 2026 (P0): explain._assert_clean hung the Week 14 1 PM window publish.

It re-imported the no-market guard (sys.path.insert + import) on every node of the WHY payload; in the post-inactives
scratch copy the import always failed, so the work grew with nodes^2 and the 9-game window ran past the 60-minute limit.
"""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import explain as E  # noqa: E402


def _payload(n):
    return {"asof": "x", "records": [{"team": "KC", "name": f"P{i}", "stat": "rec yds", "why": {"factors": [{"id": "pace", "w": 0.1}] * 5,
                                       "text": ["a", "b"]}} for i in range(n)]}


def test_guard_resolved_once_and_sys_path_untouched():
    before = list(sys.path)
    E._assert_clean(_payload(50))
    E._assert_clean(_payload(50))
    assert sys.path == before
    assert len(E._BANNED) == 1


def test_large_payload_is_fast():
    t0 = time.time()
    E._assert_clean(_payload(20000))   # ~300k nodes; a 15-game WHY.json is ~700 records
    assert time.time() - t0 < 10


def test_banned_keys_still_refused_at_any_depth():
    with pytest.raises(ValueError):
        E._assert_clean({"records": [{"why": {"deep": [{"spread_line": 3}]}}]})
    with pytest.raises(ValueError):
        E._assert_clean({"moneyline": 1})


def test_clean_payload_passes():
    E._assert_clean({"records": [{"team": "KC", "stat": "pass yds", "pred": 250, "range": [200, 300]}], "n": [1, [2, {"ok": True}]]})


def test_scratch_copy_without_sibling_football_db_still_loads_real_guard(tmp_path, monkeypatch):
    """Post-inactives scratch dir has no sibling football-db/: FOOTBALL_DB points at the real guard."""
    monkeypatch.setattr(E, "_BANNED", [])
    monkeypatch.setenv("FOOTBALL_DB", os.path.join(os.path.dirname(__file__), "..", "football-db"))
    fn = E._banned_fn()
    assert fn("implied_total") and fn("away_spread_odds") and not fn("rec yds")
