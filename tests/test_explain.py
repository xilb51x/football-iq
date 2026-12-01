"""Deterministic why-records: parser, templates, no-market keys, Week 12 Young sample."""
import json, os, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "football"))
sys.path.insert(0, os.path.join(REPO, "football-db"))
import explain as E
from no_market_guard import banned

FX = os.path.join(os.path.dirname(__file__), "fixtures", "why_w12_car_tb")
FLAGS = os.path.join(REPO, "football", "config", "model_flags.json")


def _recs(asof="Nov 26, 2026 1:05 PM ET (America/New_York)"):
    return E.build_from_files(
        os.path.join(FX, "VOLUME_ALL.md"),
        os.path.join(FX, "PUBLISHED.json"),
        [os.path.join(FX, "CAR_at_TB.md")],
        FLAGS,
        asof=asof,
    )


def test_same_player():
    assert E.same_player("B.Young", "Bryce Young")
    assert E.same_player("Bryce Young", "B.Young")
    assert not E.same_player("B.Young", "B.Mayfield")


def test_pass_att_parser():
    drv = ("plays 63.0 x pass rate 62.3% (base 58.3%; base = F14.17 neutral-state dropback rate 58.8% season / "
           "53.1% last 4 (n=381 snaps), F14.26 60/40, script +0.002, trail pass boost +0.001 (backtest W6 review K1), "
           "R17 pace: TB pass rate faced +0.037 (shrunk, replaces ±0.015 funnel); plays -2.3) = 39.3 db - sacks 3.1 - scr 0.7")
    b, adj = E.parse_volume_driver("pass att", drv)
    assert b["plays"] == 63.0 and abs(b["pass_rate"] - 0.623) < 1e-9
    assert abs(b["value"] - 35.5) < 1e-9
    metrics = [a["metric"] for a in adj]
    assert "game script" in metrics and "R17 opponent pace" in metrics
    assert "expected sacks and scrambles" in metrics


def test_floor_ceiling_model_range():
    fl, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44, vol=dict(model_floor=30.0, model_prediction=35.0, model_ceiling=40.0))
    assert fl["method"] == "model range" and fl["quantile"] == 0.10 and fl["value"] == 25 and "k" not in fl and "tau" not in fl
    assert ce["method"] == "model range" and ce["quantile"] == 0.90 and "z" not in ce
    assert "30 / 35 / 40" in fl["sample"]
    fl, _ = E.floor_ceiling_record("INTs", 1, floor=0, ceiling=2)
    assert "Poisson" in fl["source"]


def test_young_writeup():
    recs = _recs()
    young = [r for r in recs if r.get("kind") != "game" and r.get("stat") == "pass att" and E.same_player(r.get("player"), "Bryce Young")]
    assert len(young) == 1
    t = young[0]["text"]
    assert "Floor 25 / Prediction 35 / Ceiling 44" in t
    assert "63.0 offensive plays" in t
    assert "58.3%" in t and "53.1%" in t and "58.8%" in t
    assert "model's own range" in t and "10% point" in t and "90% point" in t   # MODEL RANGE floor/ceiling text
    assert "0.72" not in t and "targeted" not in t
    assert "8.1 weather" in t and "3.3 pressure trigger" in t
    assert "betting line" in t.lower()
    assert "kalshi" not in t.lower() and "spread_line" not in t
    assert "8.1 weather" in t and "no usable hourly forecast" in t
    # no raw ESPN URL
    assert "http" not in t and "accuweather" not in t.lower()


def test_game_writeup_no_url():
    recs = _recs()
    g = [r for r in recs if r.get("kind") == "game" and r.get("away") == "CAR"][0]
    assert "CAR 23.0" in g["text"] and "TB 23.4" in g["text"]
    assert "home field" in g["text"].lower() or "Home field" in g["text"] or "TB: home field" in g["text"]
    assert "http" not in g["text"] and "accuweather" not in g["text"].lower()
    assert "not a betting spread" in g["text"]


def test_attach_and_no_market_keys():
    recs = _recs()
    slate = {
        "season": 2026, "week": 12, "rule": "football only",
        "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB", "winner": "TB", "margin": 0.4, "total_pts": 46.4}],
        "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                   "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44}],
    }
    E.attach_to_slate(slate, recs)
    assert slate["lines"][0]["why"]["text"].startswith("Bryce Young")
    assert slate["games"][0]["why"]["text"].startswith("CAR at TB")
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                assert not banned(k), k
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(slate)


def test_write_why_fail_soft_path(tmp_path=None):
    recs = _recs()
    d = tempfile.mkdtemp()
    path = os.path.join(d, "WHY.json")
    E.write_why(path, recs, asof="test")
    data = json.load(open(path))
    assert data["rule"].startswith("Football metrics only")
    assert any(r.get("stat") == "pass att" for r in data["records"])


def test_no_hit_rate_reasons_in_writeups():
    """James t236u (Nov 30 2026): no write-up gives a hit rate as the reason for a floor."""
    for r in _recs():
        t = r.get("text") or ""
        for bad in ("targeted a", "hit rate (actual", "refit weekly", "at-or-above target", "conservative published number", "design target"):
            assert bad not in t, (bad, r.get("player"), r.get("stat"))
        if r.get("kind") != "game" and r.get("floor", {}).get("value") is not None:
            assert "model's own range" in t


def test_ceiling_rush_rec_note():
    _, ce = E.floor_ceiling_record("rush+rec yds", 40, floor=30, ceiling=95)
    assert ce["method"] == "model range" and "never below" in E._render_ceiling("rush+rec yds", ce, 40)
    _, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44)
    assert "never below" not in E._render_ceiling("pass att", ce, 35)


def test_attach_skips_when_numbers_differ():
    recs = _recs()
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 27, "prediction": 38, "ceiling": 48}]}
    E.attach_to_slate(slate, recs)
    assert "why" not in slate["lines"][0]


def test_slate_copy_is_slim():
    recs = _recs()
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44}]}
    E.attach_to_slate(slate, recs)
    w = slate["lines"][0]["why"]
    assert set(w) == {"text", "asof"}
    assert "referee crew tendencies" not in w["text"] and "Game tab" in w["text"]
    assert "3.3 pressure trigger" in w["text"] and "8.1 weather" in w["text"]
    assert "referee crew tendencies" in slate["games"][0]["why"]["text"]


def test_multi_window_whys_attach_text_field_app_js_reads():
    """Full-week WHY.json + a later window WHY.json: both games keep write-ups; the slate carries why.text (what app.js reads)."""
    import time
    recs = _recs()
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, "week12", "post_inactives", "mnf"))
    for r in recs:
        r["asof"] = "full"
    E.write_why(os.path.join(root, "week12", "WHY.json"), recs, asof="full")
    time.sleep(0.01)
    other = json.loads(json.dumps(recs))
    for r in other:  # a later window whose numbers changed for Young: the full-week record must still not leak onto it
        if r.get("kind") != "game" and r.get("stat") == "pass att":
            r["prediction"] = 36; r["floor"]["value"] = 26; r["ceiling"]["value"] = 45; r["asof"] = "mnf"
    E.write_why(os.path.join(root, "week12", "post_inactives", "mnf", "WHY.json"), other, asof="mnf")
    paths = E.find_whys(12, [root])
    assert len(paths) == 2 and paths[0].endswith("mnf/WHY.json")
    loaded = E.load_whys(paths)
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "a", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44},
                       {"line_id": "b", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 26, "prediction": 36, "ceiling": 45}]}
    E.attach_to_slate(slate, loaded)
    a, b = slate["lines"]
    assert a["why"]["text"] and a["why"]["asof"] == "full"   # older file still used when its numbers match
    assert b["why"]["text"] and b["why"]["asof"] == "mnf"    # newest file wins when numbers match
    assert slate["games"][0]["why"]["text"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("ALL OK")
