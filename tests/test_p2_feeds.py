"""P2 item 7 (Dec 18 2026): this season's feed status on metric records and in the registry (display only)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import metric_layer as ML  # noqa: E402
import feed_check as FC  # noqa: E402
from test_metric_layer import _state, RNG  # noqa: E402


def _feeds(**kw):
    base = {k: {"status": "available"} for k in FC.FEEDS}
    base["participation"] = {"status": "missing"}
    for k, v in kw.items():
        base[k] = {"status": v}
    return base


def test_feed_check_marks_missing_and_stale_metrics():
    ms = FC.metric_status(_feeds(ngs_rushing="missing", ftn_charting="stale"))
    assert ms["ngs_rush_rec"] == {"status": "unavailable", "missing": ["ngs_rushing"]}
    assert ms["ftn_charting"]["status"] == "stale" and ms["blitz_38"]["status"] == "stale"
    assert ms["participation_priors"]["status"] == "stale"          # its live FTN stand-in is behind
    assert FC.metric_status(_feeds())["participation_priors"]["status"] == "prior only"
    assert ms["proe"]["status"] == "available"


def test_classify_weeks():
    assert FC.classify(0, None, 14) == "missing"
    assert FC.classify(100, 14, 14) == "available" and FC.classify(100, 13, 14) == "available"
    assert FC.classify(100, 12, 14) == "stale"


def test_every_registered_metric_has_a_feed_mapping():
    ids = {m["id"] for m in ML.METRICS}
    missing = ids - set(FC.METRIC_FEEDS) - {"player_bands", "play_caller_tenure", "situational", "weather_precip",
                                             "opp_points_allowed", "espn_trench_win_rates", "sdv_defense_situational",
                                             "sleeper_context"}
    assert not missing, missing


def test_live_labels_unavailable_feed_without_changing_numbers(tmp_path):
    st = _state()
    base = ML.Live(st, 2026, 13).apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": 1.0, "range": RNG})
    st2 = dict(st, feeds={"opp_defense": {"status": "unavailable", "missing": ["pbp"]}})
    L = ML.Live(st2, 2026, 13)
    out = L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": 1.0, "range": RNG})
    assert (out["pred"], out["floor"], out["ceiling"], out["mult"]) == (base["pred"], base["floor"], base["ceiling"], base["mult"])
    d = {m["feature"]: m for m in out["metrics"]}
    assert d["opp_pass"]["status"] == "unavailable" and d["opp_pass"]["feed"] == "unavailable" and d["opp_pass"]["delta"] == 10.0
    assert d["proe"]["status"] == "pbp" and "feed" not in d["proe"]
    p = tmp_path / "M.json"
    L.dump(str(p))
    reg = {r["id"]: r for r in json.load(open(p))["registry"]}
    assert reg["opp_defense"]["feed"] == "unavailable" and "earlier-season" in reg["opp_defense"]["feed_note"]
    # control-only features name the rule that already carries them, so they are not read as unwired
    for mid in ("depth_chart_ol_out", "line_health", "career_weather_split", "game_state_split", "seconds_per_play", "proe", "weather_precip"):
        assert reg[mid].get("carried_by"), mid
    for mid in ("explosive", "unit_matchup", "opp_points_allowed"):
        assert reg[mid].get("carried_by_team_points"), mid


def test_feed_status_from_json_file(tmp_path):
    p = tmp_path / "FEEDS.json"
    p.write_text(json.dumps({"metrics": {"ftn_charting": {"status": "stale"}}}))
    assert ML.load_feed_status({}, paths=[str(p)]) == {"ftn_charting": {"status": "stale"}}
    assert ML.load_feed_status({"feeds": {"x": {"status": "available"}}}) == {"x": {"status": "available"}}
    assert ML.load_feed_status({}, paths=[str(tmp_path / "none.json")]) == {}


def test_feed_check_without_week_uses_newest_pbp_week(monkeypatch):
    import feed_check as FC
    weeks = {"pbp": 15, "ftn": 14, "pfr_pass": 11}
    def fake_fetch(url):
        return (b"x", 200) if "participation" not in url else (None, 404)
    monkeypatch.setattr(FC, "fetch", fake_fetch)
    order = iter(FC.FEEDS)
    def nw(blob, season, all_seasons):
        k = next(order)
        return 100, weeks.get(k, 14)
    monkeypatch.setattr(FC, "newest_week", nw)
    out = FC.check(2026)
    assert out["last_completed_week"] == 15 and out["week"] == 16
    st = {k: v["status"] for k, v in out["feeds"].items()}
    assert st["pbp"] == "available"
    if "pfr_pass" in st:
        assert st["pfr_pass"] == "stale"


def test_unused_metrics_never_print_internal_ids():
    import explain as EX
    import plain_words as PW
    ml = {"registry": [{"id": "sleeper_context", "label": "x"}, {"id": "proe", "label": "Pass rate"}, {"id": "zz_new", "label": "New thing"}],
          "lines": []}
    u = EX.unused_metrics(ml)
    assert "New thing" in u and not any("sleeper" in x.lower() for x in u)
    assert all(PW.find_leaks(x) == [] for x in u)
