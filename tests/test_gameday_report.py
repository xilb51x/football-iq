"""Offline tests for code/notte/football-gameday-report (no network).
Run: pytest tests/test_gameday_report.py   or   python3 tests/test_gameday_report.py [slate.json]
Fixture: FIQ_SLATE_FIXTURE env var, else tests/fixtures/slate_w11_20261122.json (a path argument works only in the direct run)."""
import importlib.util, json, pathlib, sys, copy
from datetime import datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gr", ROOT / "code/notte/football-gameday-report/main.py")
gr = importlib.util.module_from_spec(spec); spec.loader.exec_module(gr)
ET = gr.ET
import os
DEFAULT_FIXTURE = ROOT / "tests/fixtures/slate_w11_20261122.json"
def load_slate(path=None):
    return json.load(open(path or os.environ.get("FIQ_SLATE_FIXTURE") or DEFAULT_FIXTURE))
def at(s): return datetime.fromisoformat(s).replace(tzinfo=ET)
def keys(t): return [x["key"] for x in t]
def run_checks(slate):
    # no 3-hours-before slate report any more (James Nov 22 2:48 PM): nothing planned at 10:00 AM / 5:15 PM slots
    for ts in ("2026-11-22T09:45", "2026-11-22T10:00", "2026-11-23T17:15", "2026-11-19T17:15"):
        assert keys(gr.plan(at(ts), slate, "auto")) == [], (ts, keys(gr.plan(at(ts), slate, "auto")))
    # kind=test -> exactly one [TEST] report for the next window today
    tt = gr.plan(at("2026-11-22T14:50"), slate, "test")
    assert len(tt) == 1 and tt[0]["title"].startswith("[TEST]") and tt[0]["win"] == "late", tt
    # deadline alert: late window not post-inactives frozen at 3:25 PM (first kickoff 4:05)
    s2 = copy.deepcopy(slate)
    for g in s2["games"]:
        if g["kickoff_et"].startswith("2026-11-22T16"): g.update(model_version="published-x", frozen=False, frozen_at_et=None)
    k = keys(gr.plan(at("2026-11-22T15:25"), s2, "auto"))
    assert "alert:20261122:late:missing" in k, k
    assert "alert:20261122:late:missing" not in keys(gr.plan(at("2026-11-22T15:20"), s2, "auto"))
    # post-inactives report once every late game carries a same-day *_post_inactives freeze
    for g in s2["games"]:
        if g["kickoff_et"].startswith("2026-11-22T16"): g.update(model_version="live-abc_post_inactives", frozen=True, frozen_at_et="2026-11-22T14:50:00")
    k = keys(gr.plan(at("2026-11-22T15:00"), s2, "auto"))
    assert "post:20261122:late" in k and "alert:20261122:late:missing" not in k, k
    # render: kickoff order, away first, full names, triplets, no blank lines
    t = [{"type": "post", "games": [g for g in slate["games"] if g["kickoff_et"].startswith("2026-11-22T13")]}]
    body = gr.render(slate, t[0]["games"], "x")
    pt = gr.push_text(t[0], slate, body)
    assert len(pt) <= 1024 and "ARI 16 @ KC 28: KC by 11.4" in pt and "Strongest floors:" in pt, pt
    al = gr.body_for({"type": "run_failed", "title": "FOOTBALL ALERT: x", "run": {"url": "u", "created_et": "c", "step": "Publish",
                      "fail_lines": ["GATE FAIL: ARI QB J.Johnson not confirmed by roster gate"], "win": "1pm"}}, slate)
    pa = gr.push_text({"type": "run_failed"}, slate, al)
    assert "GATE FAIL" in pa and "notes/week11.json" in pa and len(pa) <= 1024, pa
    assert "| Arizona Cardinals at Kansas City Chiefs" in body and " / " in body and "None" not in body
    ap, hp = gr.team_points({"away": "ARI", "home": "KC", "winner": "KC", "margin": 11.4, "total_pts": 44})
    assert round(ap, 1) == 16.3 and round(hp, 1) == 27.7
    assert gr.conf_label(6.9) == "low" and gr.conf_label(7.6) == "medium" and gr.conf_label(11.4) == "high"
    fx = gr.fix_for(["GATE FAIL: ARI QB J.Johnson not confirmed by roster gate"], 11, "1pm")
    assert "notes/week11.json" in fx and "--window 1pm" in fx and "--force-late" in fx
    assert not any(w in open(ROOT / "code/notte/_src/football-gameday-report.py").read().lower() for w in ("kalshi", "spread", "odds\"", "moneyline"))
    return len(body), len(t[0]["games"])
def test_gameday_report():
    run_checks(load_slate())
if __name__ == "__main__":
    n, g = run_checks(load_slate(sys.argv[1] if len(sys.argv) > 1 else None))
    print("gameday-report tests OK;", n, "chars for", g, "games")
