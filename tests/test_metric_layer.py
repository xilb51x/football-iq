import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import metric_layer as ML  # noqa: E402

AUDIT_ITEMS = ["Depth charts", "Line health", "Career weather splits", "Explosive-play rates", "Game-state role splits (5.5)",
               "People / place / matchup write-ups", "Anytime-TD model", "Per-player distribution floors",
               "Officials / referee crews", "Seconds per play", "OL continuity", "ST penalties", "PROE",
               "Opponent pass/run defense quality", "Opponent points allowed", "Play-caller identity / DC tenure (F2)",
               "Personnel grouping matchups (5.3)", "NGS / FTN / PFF pressure, blitz, coverage", "Head-to-head, same personnel",
               "Situational 8.6", "Stadium kicker adjustment", "QB chemistry / years-together", "3.8 blitz rate",
               "3.9 rush-EPA matchup notch", "Weather 8.1 precipitation effect size"]


def test_registry_covers_every_audit_gap_once():
    audits = [m["audit"] for m in ML.METRICS]
    assert sorted(audits) == sorted(AUDIT_ITEMS)
    assert len(ML.FEATS) == len(set(ML.FEATS))
    for m in ML.METRICS:
        assert m["source"] and m["status"] in ("pbp", "proxy", "partial-data")
        assert not ML.BAN.search(" ".join(m["feats"]))


def test_ban_regex_blocks_betting_columns():
    for c in ["spread_line", "total_line", "away_moneyline", "vegas_wp", "over_under", "kalshi_ticker", "odds"]:
        assert ML.BAN.search(c)
    for c in ["yardline_100", "pass_oe", "referee", "kick_distance", "qb_hit"]:
        assert not ML.BAN.search(c)


def test_combine_cap_and_neutral():
    F = len(ML.FEATS)
    mu, sd = [0.0] * F, [1.0] * F
    beta, shr = [0.0] * F, [1.0] * F
    mult, con = ML.combine({}, beta, mu, sd, shr)
    assert mult == 1.0 and all(v == 0 for v in con.values())
    beta = [1.0] * F
    mult, _ = ML.combine({f: 10.0 for f in ML.FEATS}, beta, mu, sd, shr)
    assert abs(mult - (1 + ML.CAP)) < 1e-12
    shr = [ML.SHRINK] * F
    mult, con = ML.combine({ML.FEATS[0]: 0.04}, [1.0] + [0.0] * (F - 1), mu, sd, shr)
    assert abs(con[ML.FEATS[0]] - 0.01) < 1e-12 and abs(mult - 1.01) < 1e-12


def test_floor_fix_rules():
    assert ML.floor_fix(np.array([22.0]), np.array([40.0]), "rec yds")[0] == 20
    assert ML.floor_fix(np.array([0.2]), np.array([2.0]), "receptions")[0] == 1   # count 1+ never publishes 0
    assert ML.floor_fix(np.array([50.0]), np.array([40.0]), "pass yds")[0] == 40  # never above the prediction
    assert ML.ceil_fix(np.array([3.0]), np.array([3.0]), "receptions")[0] == 4


def test_band_ratio_shrinks_to_position():
    r, n = ML.band_ratio([10, 20, 30, 40], 0.1, 0.5)
    own, _ = ML.own_ratio([10, 20, 30, 40], 0.1)
    assert n == 4 and abs(r - (4 * own + ML.N0 * 0.5) / (4 + ML.N0)) < 1e-12
    r, n = ML.band_ratio([10], 0.1, 0.5)
    assert r == 0.5


def _state():
    F = len(ML.FEATS)
    w = dict(beta=[0.0] * F, mu=[0.0] * F, sd=[1.0] * F, shrink=[1.0] * F, oos={f: 0.0 for f in ML.FEATS})
    w["beta"][ML.FEATS.index("opp_pass")] = 0.05
    w["beta"][ML.FEATS.index("precip")] = -0.02
    x = {f: 0.0 for f in ML.FEATS}
    x["opp_pass"] = 1.0
    return dict(version=1, season=2026, week=13, built="t", fit_through=202612, weights={"pass yds": w},
                rows={"CAR|00-1": dict(team="CAR", gsis="00-1", name="Bryce Young", position="QB", opp="TB", wind_split_raw=0.1,
                                       x_by_stat={"pass yds": x}, band={"pass yds": dict(lo=0.6, hi=1.4, n=10, q=0.1, qh=0.9)})})


def test_live_apply_and_dump(tmp_path):
    L = ML.Live(_state(), 2026, 13)
    out = L.apply("CAR", "B.Young", "pass yds", 200, ctx={"precip": True})
    assert out and abs(out["mult"] - 1.03) < 1e-9
    assert out["pred"] == 205 and out["floor"] == 125 and out["ceiling"] == 290
    assert len(out["metrics"]) == len(ML.FEATS)
    d = {m["feature"]: m for m in out["metrics"]}
    assert d["opp_pass"]["delta"] == 10.0 and d["precip"]["delta"] == -4.0
    p = tmp_path / "M.json"
    L.dump(str(p))
    j = json.load(open(p))
    assert j["ok"] and len(j["lines"]) == 1 and len(j["registry"]) == len(ML.METRICS)
    assert L.apply("CAR", "Nobody Here", "pass yds", 200) is None
    assert L.apply("CAR", "Bryce Young", "rush yds", 20) is None


def test_live_stale_state_is_off():
    L = ML.Live(_state(), 2026, 14)
    assert not L.ok and "week 13" in L.reason
    assert L.apply("CAR", "Bryce Young", "pass yds", 200) is None
    assert not ML.Live(None).ok


def test_load_state_from_path(tmp_path):
    p = tmp_path / "metric_state.json"
    p.write_text(json.dumps(_state()))
    assert ML.load_state(paths=[str(p)])["week"] == 13
    assert ML.load_state(paths=[str(tmp_path / "missing.json")], git_dir=str(tmp_path / "nope")) is None


def test_explain_lists_every_metric_with_delta():
    import explain as EX
    L = ML.Live(_state(), 2026, 13)
    L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"precip": True})
    ml = dict(ok=True, lines=L.why)
    pub = dict(away="CAR", home="TB", team="CAR", player="Bryce Young", player_short="B.Young", stat="pass yds", floor=125, prediction=205, ceiling=290)
    rec = EX.build_records([], [pub], metric_layer=ml)[0]
    assert rec["floor"]["method"] == "per-player band (R21)" and rec["checked_not_applied"] == []
    for m in ML.METRICS:
        if m["feats"]:
            assert m["label"] in rec["text"], m["label"]
    assert "Moved this line +10.0" in rec["text"] and "prediction × 0.600" in rec["text"]
    off = EX.build_records([], [pub], metric_layer=dict(ok=False, reason="stale state"))[0]
    assert any("stale state" in g["reason"] for g in off["checked_not_applied"])
