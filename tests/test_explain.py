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


def test_floor_ceiling_k_and_z():
    fl, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44)
    assert fl["method"] == "k x prediction" and fl["k"] == 0.72 and fl["value"] == 25
    assert ce["method"].startswith("prediction + z") and ce["z"] == 1.55 and ce["s"] == 1


def test_young_writeup():
    recs = _recs()
    young = [r for r in recs if r.get("kind") != "game" and r.get("stat") == "pass att" and E.same_player(r.get("player"), "Bryce Young")]
    assert len(young) == 1
    t = young[0]["text"]
    assert "Floor 25 / Prediction 35 / Ceiling 44" in t
    assert "63.0 offensive plays" in t
    assert "58.3%" in t and "53.1%" in t and "58.8%" in t
    assert "0.72" in t and "1.55" in t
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


def test_floor_honesty_a2_and_mismatch():
    # rec yds floor that the k formula cannot produce -> labelled A2, with the k value shown for comparison
    fl, _ = E.floor_ceiling_record("rec yds", 40, floor=10, ceiling=95)
    assert fl["method"] == "A2_game_log_quantile" and fl["value"] == 10 and "k" not in fl
    assert "20" in fl["note"]  # k formula 0.49 x 40 -> 20
    # rec yds floor that matches the k formula stays k
    fl, _ = E.floor_ceiling_record("rec yds", 40, floor=20, ceiling=95)
    assert fl["method"] == "k x prediction"
    # a non-rec-yds mismatch is reported, not explained away
    fl, _ = E.floor_ceiling_record("pass yds", 200, floor=60, ceiling=250)
    assert fl["method"] == "published number" and "does not match" in fl["note"]


def test_ceiling_rush_rec_raise_note():
    _, ce = E.floor_ceiling_record("rush+rec yds", 40, floor=30, ceiling=95)
    assert ce["formula_value"] == 75 and "never set below" in ce["note"]
    _, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44)
    assert "note" not in ce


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("ALL OK")
