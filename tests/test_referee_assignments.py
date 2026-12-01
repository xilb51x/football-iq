"""Referee assignment loader + R21 tendency wiring (Stage 2.2). Offline fixtures only."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "referee"
# football/ is already on the path when tests import football.* via repo layout;
# tests typically add football/ themselves or rely on conftest.
import sys
sys.path.insert(0, str(ROOT / "football"))

import referee_assignments as RA  # noqa: E402
import metric_layer as ML  # noqa: E402
import input_metrics as IM  # noqa: E402


W12 = (FIX / "zebras_week12.html").read_text()
W8 = (FIX / "zebras_week8.html").read_text()
HIST = FIX / "crew_history.csv"

# Verified offline from 2024–2026 REG PBP + games.csv referee, strictly before 2026 week 12.
BLAKEMAN_PEN = 1.1549484997760864
BLAKEMAN_PLAYS = -0.6508060904612734
BLAKEMAN_N = 36


def test_normalize_name_strips_substitution_and_titles():
    assert RA.normalize_name("Clete Blakeman") == "Clete Blakeman"
    assert RA.normalize_name("Shawn ⇅Hochuli") == "Shawn Hochuli"
    assert RA.normalize_name("Alex Moore") == "Alex Moore"
    assert RA.normalize_name("Referee Bill Vinovich") == "Bill Vinovich"
    assert RA.normalize_name("") is None
    assert RA.normalize_name("?") is None


def test_parse_zebras_week12_car_at_tb_is_clete_blakeman():
    recs = RA.parse_zebras_html(W12, 2026, 12)
    assert len(recs) == 16
    car = [r for r in recs if r["game_id"] == "2026_12_CAR_TB"]
    assert car == [{
        "away": "CAR", "home": "TB", "referee": "Clete Blakeman",
        "source": "football_zebras", "matchup": "Panthers at Buccaneers",
        "season": 2026, "week": 12, "game_id": "2026_12_CAR_TB",
    }]
    # Monday night slot in the fixture
    assert any(r["referee"] == "Clete Blakeman" and r["away"] == "CAR" for r in recs)


def test_parse_zebras_week8_strips_substitution_mark_and_keeps_blakeman():
    recs = RA.parse_zebras_html(W8, 2026, 8)
    assert len(recs) == 14
    kc = [r for r in recs if r["game_id"] == "2026_08_KC_DEN"]
    assert kc and kc[0]["referee"] == "Clete Blakeman"
    # "Alex ⇅Moore" in the raw HTML must become "Alex Moore"
    assert any(r["referee"] == "Alex Moore" and r["game_id"] == "2026_08_NE_MIA" for r in recs)
    assert any(r["referee"] == "Shawn Hochuli" for r in recs)


def test_parse_espn_referee():
    html = '<div>Officials</div><span>Referee: Bill Vinovich</span>'
    assert RA.parse_espn_referee(html) == "Bill Vinovich"
    assert RA.parse_espn_referee("no officials here") is None


def test_resolve_prefers_games_csv_then_zebras_then_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("REF_ASSIGN_OFFLINE", "1")
    monkeypatch.setenv("REF_ASSIGN_CACHE", str(tmp_path / "cache.json"))
    games = tmp_path / "games.csv"
    games.write_text("game_id,referee\n2026_12_CAR_TB,Bill Vinovich\n")
    got = RA.resolve(2026, 12, "CAR", "TB", games_csv=games, officials_csv=tmp_path / "missing.csv",
                     zebras_html=W12, offline=True)
    assert got["referee"] == "Bill Vinovich"
    assert got["source"] == "games.csv"

    # empty games.csv referee -> Zebras fixture
    games.write_text("game_id,referee\n2026_12_CAR_TB,\n")
    got = RA.resolve(2026, 12, "CAR", "TB", games_csv=games, officials_csv=tmp_path / "missing.csv",
                     zebras_html=W12, offline=True)
    assert got["referee"] == "Clete Blakeman"
    assert got["source"] == "football_zebras"

    # no sources -> fail closed
    assert RA.resolve(2026, 12, "CAR", "TB", games_csv=tmp_path / "missing.csv",
                      officials_csv=tmp_path / "missing.csv", offline=True) is None


def test_resolve_officials_csv_and_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("REF_ASSIGN_OFFLINE", "1")
    cache = tmp_path / "cache.json"
    monkeypatch.setenv("REF_ASSIGN_CACHE", str(cache))
    officials = tmp_path / "officials.csv"
    officials.write_text("game_id,off_pos,official_id,name\n"
                         "2026_12_CAR_TB,R,BlakCl0r,Clete Blakeman\n"
                         "2026_12_CAR_TB,U,SomeUm0r,Some Umpire\n")
    got = RA.resolve(2026, 12, "CAR", "TB", games_csv=tmp_path / "missing.csv",
                     officials_csv=officials, offline=True)
    assert got["referee"] == "Clete Blakeman"
    assert got["source"] == "officials.csv"

    # Cache a previous Zebras parse and reuse it with no html / no network
    RA._save_cache(str(cache), {"pages": {}, "games": {
        "2026_12_XXX_YYY": {"referee": "Clay Martin", "source": "football_zebras",
                            "season": 2026, "week": 12},
    }})
    got = RA.resolve(2026, 12, "XXX", "YYY", games_csv=tmp_path / "missing.csv",
                     officials_csv=tmp_path / "missing.csv", cache_path=str(cache), offline=True)
    assert got["referee"] == "Clay Martin"
    assert got["source"] == "football_zebras"


def test_fill_referees_on_list_and_dataframe(tmp_path, monkeypatch):
    pytest.importorskip("pandas")
    import pandas as pd
    monkeypatch.setenv("REF_ASSIGN_OFFLINE", "1")
    rows = [
        {"game_id": "2026_12_CAR_TB", "season": 2026, "week": 12, "away": "CAR", "home": "TB", "referee": ""},
        {"game_id": "2026_12_SEA_TEN", "season": 2026, "week": 12, "away": "SEA", "home": "TEN", "referee": "Scott Novak"},
    ]
    filled = RA.fill_referees(rows, zebras_html=W12, offline=True,
                              games_csv=tmp_path / "missing.csv", officials_csv=tmp_path / "missing.csv")
    assert filled[0]["referee"] == "Clete Blakeman"
    assert filled[0]["referee_source"] == "football_zebras"
    assert filled[1]["referee"] == "Scott Novak"  # already populated, left alone
    df = pd.DataFrame(rows)
    out = RA.fill_referees(df, zebras_html=W12, offline=True,
                           games_csv=tmp_path / "missing.csv", officials_csv=tmp_path / "missing.csv")
    assert out.loc[0, "referee"] == "Clete Blakeman"
    assert out.loc[1, "referee"] == "Scott Novak"


def test_blakeman_week12_tendencies_match_verified_priors():
    hist = RA.load_history(HIST)
    feat = RA.tendencies_asof(hist, "Clete Blakeman", 202612)
    assert feat is not None
    assert feat["n"] == BLAKEMAN_N
    assert feat["ref_pen"] == pytest.approx(BLAKEMAN_PEN, rel=0, abs=1e-12)
    assert feat["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS, rel=0, abs=1e-12)
    # fail-closed: unknown crew or no history before asof
    assert RA.tendencies_asof(hist, "Nobody In Particular", 202612) is None
    assert RA.tendencies_asof(hist, "Clete Blakeman", 202001) is None


def test_features_for_game_car_tb_week12_is_nonzero():
    full = RA.features_for_game(2026, 12, "CAR", "TB", history=RA.load_history(HIST),
                                zebras_html=W12, offline=True,
                                games_csv=FIX / "no-such.csv", officials_csv=FIX / "no-such.csv")
    assert full["applied"] is True
    assert full["referee"] == "Clete Blakeman"
    assert full["assignment_source"] == "football_zebras"
    assert full["n"] == BLAKEMAN_N
    assert full["ref_pen"] == pytest.approx(BLAKEMAN_PEN)
    assert full["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS)
    # no assignment -> fail closed (None), never a guessed crew or made-up tendency
    miss = RA.features_for_game(2026, 12, "ZZ", "YY", history=RA.load_history(HIST),
                                offline=True, games_csv=FIX / "no-such.csv",
                                officials_csv=FIX / "no-such.csv")
    assert miss is None


def test_no_network_when_offline(monkeypatch, tmp_path):
    monkeypatch.setenv("REF_ASSIGN_OFFLINE", "1")
    monkeypatch.setenv("REF_ASSIGN_CACHE", str(tmp_path / "cache.json"))

    def boom(*_a, **_k):
        raise AssertionError("network was used in offline mode")

    monkeypatch.setattr(RA.urllib.request, "urlopen", boom)
    assert RA.fetch_zebras_week(2026, 12, offline=True) == []
    assert RA.resolve(2026, 12, "CAR", "TB", zebras_html=None, offline=True,
                      games_csv=tmp_path / "missing.csv", officials_csv=tmp_path / "missing.csv") is None


def test_metric_layer_live_fill_from_priors_and_from_history(tmp_path, monkeypatch):
    monkeypatch.setenv("REF_ASSIGN_OFFLINE", "1")
    monkeypatch.setenv("REF_ASSIGN_CACHE", str(tmp_path / "cache.json"))
    x = {"ref_pen": 0.0, "ref_plays": 0.0, "pace": 0.1}
    state = {"season": 2026, "week": 12, "referee_priors": {
        "Clete Blakeman": {"ref_pen": BLAKEMAN_PEN, "ref_plays": BLAKEMAN_PLAYS, "n": BLAKEMAN_N},
    }}
    row = {"team": "CAR", "opp": "TB"}
    ctx = {"zebras_html": W12, "offline": True}
    ML._fill_live_referee(x, state, row, ctx)
    assert x["ref_pen"] == pytest.approx(BLAKEMAN_PEN)
    assert x["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS)

    # already non-zero — do not overwrite
    x2 = {"ref_pen": 0.5, "ref_plays": -0.2}
    ML._fill_live_referee(x2, state, row, ctx)
    assert x2["ref_pen"] == 0.5

    # no priors: fall back to shipped / fixture history
    x3 = {"ref_pen": 0.0, "ref_plays": 0.0}
    state3 = {"season": 2026, "week": 12, "referee_priors": {}}
    ctx3 = {"zebras_html": W12, "offline": True, "history_path": str(HIST)}
    ML._fill_live_referee(x3, state3, row, ctx3)
    assert x3["ref_pen"] == pytest.approx(BLAKEMAN_PEN)
    assert x3["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS)


def test_format_officials_line_no_longer_says_tendencies_not_sourced():
    line = IM.format_officials_line("Referee Bill Vinovich")
    assert "Bill Vinovich" in line
    assert "single source" in line
    assert "wired in the R21 metric layer" in line
    assert "tendencies not sourced" not in line
    applied = IM.format_officials_line("Clete Blakeman", tendencies={
        "applied": True, "ref_pen": BLAKEMAN_PEN, "ref_plays": BLAKEMAN_PLAYS, "n": BLAKEMAN_N,
    })
    assert "R21 tendencies applied" in applied
    assert "Clete Blakeman" in applied
    assert "+1.155" in applied or "+1.154" in applied
    missing = IM.format_officials_line("")
    assert "fail-closed" in missing
    assert "NOT FOUND" in missing


def test_history_and_source_have_no_betting_columns():
    text = HIST.read_text()
    assert RA.BAN.search(text) is None
    src = Path(RA.__file__).read_text()
    assert "No betting, line, odds, or Kalshi" in src or "no betting, line, odds, or Kalshi" in src
    assert RA.BAN.search("spread_line") and RA.BAN.search("kalshi_ticker")
    # shipped copy used by Live.apply
    shipped = ROOT / "football" / "data" / "referee_history.csv"
    assert shipped.is_file()
    assert RA.BAN.search(shipped.read_text()) is None
    h = RA.load_history(shipped)
    feat = RA.tendencies_asof(h, "Clete Blakeman", 202612)
    assert feat["n"] == BLAKEMAN_N
    assert feat["ref_pen"] == pytest.approx(BLAKEMAN_PEN)



def test_resolve_is_memoized_per_game_and_negative_fetches_are_cached(tmp_path, monkeypatch):
    RA.clear_memo()
    monkeypatch.delenv("REF_ASSIGN_OFFLINE", raising=False)
    cache = tmp_path / "cache.json"
    monkeypatch.setenv("REF_ASSIGN_CACHE", str(cache))
    calls = {"n": 0}

    def boom(*_a, **_k):
        calls["n"] += 1
        raise TimeoutError("zebras down")

    monkeypatch.setattr(RA.urllib.request, "urlopen", boom)
    # first resolve: network is attempted, fails, caches the miss
    assert RA.resolve(2026, 12, "CAR", "TB", games_csv=tmp_path / "missing.csv",
                      officials_csv=tmp_path / "missing.csv", cache_path=str(cache),
                      offline=False, live=True, timeout=5, tries=1) is None
    first = calls["n"]
    assert first >= 1
    # in-process memo: no more urlopen
    assert RA.resolve(2026, 12, "CAR", "TB", games_csv=tmp_path / "missing.csv",
                      officials_csv=tmp_path / "missing.csv", cache_path=str(cache),
                      offline=False, live=True, timeout=5, tries=1) is None
    assert calls["n"] == first
    # even after clearing the in-process memo, the on-disk negative cache holds
    RA.clear_memo()
    assert RA.resolve(2026, 12, "CAR", "TB", games_csv=tmp_path / "missing.csv",
                      officials_csv=tmp_path / "missing.csv", cache_path=str(cache),
                      offline=False, live=True, timeout=5, tries=1) is None
    assert calls["n"] == first
    stored = RA._load_cache(str(cache))
    assert any(v.get("negative") or v.get("assignments") == [] for v in (stored.get("pages") or {}).values())


def test_live_ctx_feeds_mlctx_and_gen_wiring():
    """live_ctx is what thresholds.py spreads into _MLCTX; gen.py must use features_for_game."""
    import football.referee_assignments as unused  # noqa: F401
    src_th = (ROOT / "football" / "thresholds.py").read_text()
    src_gen = (ROOT / "football" / "gen.py").read_text()
    assert "live_ctx(" in src_th and "_MLCTX.update" in src_th
    assert "ref_pen" in src_th or "live_ctx" in src_th
    assert "features_for_game(" in src_gen
    assert "format_officials_line(_crew,_spull,tendencies=_feat)" in src_gen.replace(" ", "")
    RA.clear_memo()
    ctx = RA.live_ctx(2026, 12, "CAR", "TB", zebras_html=W12, history=RA.load_history(HIST),
                      offline=True, games_csv=FIX / "no-such.csv", officials_csv=FIX / "no-such.csv")
    assert ctx["referee"] == "Clete Blakeman"
    assert ctx["ref_pen"] == pytest.approx(BLAKEMAN_PEN)
    assert ctx["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS)
    assert ctx.get("applied") is True


def test_fill_live_referee_uses_mlctx_without_network(monkeypatch, tmp_path):
    RA.clear_memo()
    monkeypatch.setattr(RA.urllib.request, "urlopen", lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("network")))
    x = {"ref_pen": 0.0, "ref_plays": 0.0}
    state = {"season": 2026, "week": 12, "referee_priors": {}}
    row = {"team": "CAR", "opp": "TB"}
    ctx = {"referee": "Clete Blakeman", "ref_pen": BLAKEMAN_PEN, "ref_plays": BLAKEMAN_PLAYS, "live": True, "offline": True}
    ML._fill_live_referee(x, state, row, ctx)
    assert x["ref_pen"] == pytest.approx(BLAKEMAN_PEN)
    assert x["ref_plays"] == pytest.approx(BLAKEMAN_PLAYS)
