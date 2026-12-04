import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import metric_layer as ML  # noqa: E402
import model_range as MR  # noqa: E402

RNG = dict(kind="normal", p20=160.0, p50=200.0, p80=240.0)  # volume band for the test QB's pass yds

AUDIT_ITEMS = ["Depth charts", "Line health", "Career weather splits", "Explosive-play rates", "Game-state role splits (5.5)",
               "People / place / matchup write-ups", "Anytime-TD model", "Per-player distribution floors",
               "Officials / referee crews", "Seconds per play", "OL continuity", "ST penalties", "PROE",
               "Opponent pass/run defense quality", "Opponent points allowed", "Play-caller identity / DC tenure (F2)",
               "Personnel grouping matchups (5.3)", "NGS / FTN / PFF pressure, blitz, coverage", "Head-to-head, same personnel",
               "Situational 8.6", "Stadium kicker adjustment", "QB chemistry / years-together", "3.8 blitz rate", "FTN charting (play action / RPO / screen / INT-worthy)",
               "3.9 rush-EPA matchup notch", "Weather 8.1 precipitation effect size",
               # Stage 3 free sources
               "Free source: NGS rushing and receiving", "Free source: ESPN trench win rates",
               "Free source: SportsDataVerse defense and situational feeds", "Free source: prior-season participation priors",
               "Free source: Sleeper injury body part and volume projection"]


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
    mult, con, raw = ML.combine({}, beta, mu, sd, shr)
    assert mult == 1.0 and all(v == 0 for v in con.values())
    beta = [1.0] * F
    mult, con, _ = ML.combine({f: 10.0 for f in ML.FEATS}, beta, mu, sd, shr)
    assert abs(mult - (1 + ML.CAP)) < 1e-12 and ML.CAP == 0.10
    assert abs(sum(con.values()) - ML.CAP) < 1e-9  # applied deltas are scaled to the capped change
    shr = [ML.SHRINK] * F
    j = ML.FEATS.index("opp_pass")
    b1 = [0.0] * F; b1[j] = 1.0
    mult, con, _ = ML.combine({"opp_pass": 0.04}, b1, mu, sd, shr)
    assert abs(con["opp_pass"] - 0.01) < 1e-12 and abs(mult - 1.01) < 1e-12


def test_overlap_features_are_controls_only():
    F = len(ML.FEATS)
    for f in ("pace", "proe", "state_split", "wind_split", "opp_pressure", "precip", "line_health", "ol_out"):
        assert not ML.applied_mask("pass yds")[ML.FEATS.index(f)]
    for f in ("opp_pts", "matchup"):
        assert ML.applied_mask("rec yds")[ML.FEATS.index(f)] and not ML.applied_mask("team points")[ML.FEATS.index(f)]
    j = ML.FEATS.index("pace")
    b = [0.0] * F; b[j] = 1.0
    mult, con, raw = ML.combine({"pace": 0.05}, b, [0.0] * F, [1.0] * F, [1.0] * F, mask=ML.applied_mask("pass att"))
    assert mult == 1.0 and con["pace"] == 0.0 and abs(raw["pace"] - 0.05) < 1e-12


def test_shared_cap_with_volume_modifiers():
    lo, hi = ML.bounds(1.20)  # volume modifiers already +20% vs core: the layer may add at most +4.2%
    assert abs(hi - 1.25 / 1.20) < 1e-12 and lo == 1 - ML.CAP
    lo, hi = ML.bounds(0.75)
    assert lo == 1.0 and hi == 1 + ML.CAP
    assert ML.bounds(None) == (1 - ML.CAP, 1 + ML.CAP)


def test_floor_fix_rules():
    assert ML.floor_fix(np.array([22.0]), np.array([40.0]), "rec yds")[0] == 20
    assert ML.floor_fix(np.array([0.2]), np.array([2.0]), "receptions")[0] == 0   # count_floor_1 (hit-rate override) retired: rounding only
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
    out = L.apply("CAR", "B.Young", "pass yds", 200, ctx={"precip": True, "vol_ratio": 1.0, "range": RNG})
    assert out and abs(out["mult"] - 1.05) < 1e-9          # precip is an 8.1 overlap: fitted, shown, NOT applied
    # MODEL RANGE: floor / ceiling = the model's own 10th / 90th percentile around the adjusted prediction (no band ratio, no target)
    assert out["pred"] == 210 and (out["floor"], out["ceiling"]) == MR.band("pass yds", 210.0, RNG, scale=1.05)
    assert (out["floor"], out["ceiling"]) == (145, 275) and out["range"]["method"] == MR.METHOD
    assert len(out["metrics"]) == len(ML.FEATS)
    d = {m["feature"]: m for m in out["metrics"]}
    assert d["opp_pass"]["delta"] == 10.0 and d["opp_pass"]["applied"]
    assert d["precip"]["delta"] == 0.0 and d["precip"]["fitted_delta"] == -4.0 and not d["precip"]["applied"]
    capped = L.apply("CAR", "B.Young", "pass yds", 200, ctx={"vol_ratio": 1.22, "range": RNG})
    assert abs(capped["mult"] - 1.25 / 1.22) < 1e-4
    p = tmp_path / "M.json"
    L.dump(str(p))
    j = json.load(open(p))
    assert j["ok"] and len(j["lines"]) == 2 and len(j["registry"]) == len(ML.METRICS)
    assert L.apply("CAR", "Nobody Here", "pass yds", 200) is None
    assert L.apply("CAR", "Bryce Young", "rush yds", 20) is None
    assert L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": 1.0}) is None   # no model range -> fail closed


def test_live_stale_state_is_off():
    L = ML.Live(_state(), 2026, 14)
    assert not L.ok and "week 13" in L.reason
    assert L.apply("CAR", "Bryce Young", "pass yds", 200) is None
    assert not ML.Live(None).ok
    off = ML.Live(_state(), None, None)          # week.json missing -> fail closed
    assert not off.ok and "week.json" in off.reason


def test_td_int_floor_never_raised():
    st = _state()
    st["weights"]["INTs"] = st["weights"]["pass yds"]
    st["rows"]["CAR|00-1"]["x_by_stat"]["INTs"] = st["rows"]["CAR|00-1"]["x_by_stat"]["pass yds"]
    st["rows"]["CAR|00-1"]["band"]["INTs"] = dict(lo=0.9, hi=2.0, n=10, q=0.4, qh=0.9)
    L = ML.Live(st, 2026, 13)
    assert L.apply("CAR", "Bryce Young", "INTs", 1.4, ctx={"old_floor": 0, "range": dict(kind="poisson", lam=1.4)})["floor"] == 0


def test_load_state_from_path(tmp_path):
    p = tmp_path / "metric_state.json"
    p.write_text(json.dumps(_state()))
    assert ML.load_state(paths=[str(p)])["week"] == 13
    assert ML.load_state(paths=[str(tmp_path / "missing.json")], git_dir=str(tmp_path / "nope")) is None


def test_explain_lists_every_metric_with_delta():
    import explain as EX
    L = ML.Live(_state(), 2026, 13)
    L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"precip": True, "vol_ratio": 1.0, "range": RNG})
    ml = dict(ok=True, lines=L.why)
    pub = dict(away="CAR", home="TB", team="CAR", player="Bryce Young", player_short="B.Young", stat="pass yds", floor=145, prediction=210, ceiling=275)
    rec = EX.build_records([], [pub], metric_layer=ml)[0]
    assert rec["floor"]["method"] == "model range" and rec["floor"]["quantile"] == 0.10
    # Wired R21 features are in the layer section, not in checked_not_applied. Genuine remaining gaps stay listed.
    assert "R21 metric layer" not in [g["metric"] for g in rec["checked_not_applied"]]
    assert {g["metric"] for g in rec["checked_not_applied"]} == {g["metric"] for g in EX.GENUINE_GAPS}
    tech = EX.render_player_tech(rec)   # engineering detail: labels, weights and rule codes live here
    for m in ML.METRICS:
        if m["feats"]:
            assert m["label"] in tech, m["label"]
    assert "Moved this line +10.0" in tech and "10% point" in tech and "moves only the prediction" in tech
    for bad in ("hit rate (actual", "targeted a", "refit weekly", "at-or-above target"):
        assert bad not in tech, bad
    assert "control only, not applied" in tech and "8.1 weather rule" in tech
    # Plain card: every wired factor is still listed (by football name), with no rule codes or variable names.
    import plain_words as PW
    for m in ML.METRICS:
        if m["feats"]:
            assert PW.factor_text(m["id"], "TB")["name"] in rec["text"], m["id"]
    assert PW.find_leaks(rec["text"]) == []
    off = EX.build_records([], [pub], metric_layer=dict(ok=False, reason="stale state"))[0]
    assert any(g["metric"] == "R21 metric layer" and "stale state" in g["reason"] for g in off["checked_not_applied"])
    assert any(g["metric"] == "PFF unit grades" for g in off["checked_not_applied"])


def test_missing_vpc_fixes_volume_mult_at_one(tmp_path):
    """CTO 6120213011: VPC.pkl missing or unreadable -> no ratio -> volume-stat multiplier 1.0 (combined move <= 25%)."""
    assert ML.load_vpc(str(tmp_path / "VPC.pkl")) == {}
    bad = tmp_path / "bad.pkl"
    bad.write_bytes(b"not a pickle")
    assert ML.load_vpc(str(bad)) == {}
    assert ML.vol_ratio_lookup({}, "CAR", "Bryce Young", "pass yds") is None
    for st in ML.VOL_STATS:
        assert ML.bounds(None, st) == (1.0, 1.0)
        assert ML.bounds(float("nan"), st) == (1.0, 1.0) and ML.bounds(0, st) == (1.0, 1.0)
    assert ML.bounds(None, "team points") == (1 - ML.CAP, 1 + ML.CAP)  # game-model stat: no volume modifiers
    L = ML.Live(_state(), 2026, 13)
    out = L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": None, "range": RNG})
    assert out["mult"] == 1.0 and out["pred"] == 200 and out["cap"]["no_vol_ratio"]
    assert all(m["delta"] == 0 for m in out["metrics"])
    assert (out["floor"], out["ceiling"]) == MR.band("pass yds", 200.0, RNG)  # the model range still applies


def test_vpc_name_miss_fixes_volume_mult_at_one():
    vpc = {("CAR", "Bryce Young", "pass yds"): 1.10, ("CAR", "Chuba Hubbard", "rush yds"): 0.95}
    assert ML.vol_ratio_lookup(vpc, "CAR", "Bryce Young", "pass yds") == 1.10
    assert ML.vol_ratio_lookup(vpc, "CAR", "Andy Dalton", "pass yds") is None       # name miss
    assert ML.vol_ratio_lookup(vpc, "NYG", "Bryce Young", "pass yds") is None       # team miss
    assert ML.vol_ratio_lookup(vpc, "CAR", "Bryce Young", "rush yds") is None       # stat miss
    vr = ML.vol_ratio_lookup(vpc, "CAR", "Andy Dalton", "pass yds")
    L = ML.Live(_state(), 2026, 13)
    out = L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": vr, "range": RNG})
    assert out["mult"] == 1.0 and out["pred"] == 200
    ok = L.apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": ML.vol_ratio_lookup(vpc, "CAR", "Bryce Young", "pass yds"), "range": RNG})
    assert abs(ok["mult"] - 1.05) < 1e-9 and ok["mult"] * 1.10 <= 1.25 + 1e-9
