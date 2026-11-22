"""Offline tests for code/notte/football-gameday-report (no network). Run: python3 tests/test_gameday_report.py [slate.json]"""
import importlib.util, json, pathlib, sys, copy
from datetime import datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gr", ROOT / "code/notte/football-gameday-report/main.py")
gr = importlib.util.module_from_spec(spec); spec.loader.exec_module(gr)
ET = gr.ET
slate = json.load(open(sys.argv[1] if len(sys.argv) > 1 else ROOT / "tests/fixtures/slate_w11_20261122.json"))
def at(s): return datetime.fromisoformat(s).replace(tzinfo=ET)
def keys(t): return [x["key"] for x in t]
# Sun 9:45 AM: nothing; 10:00 AM: slate report with every Sunday game
assert keys(gr.plan(at("2026-11-22T09:45"), slate, "auto")) == [], keys(gr.plan(at("2026-11-22T09:45"), slate, "auto"))
t = gr.plan(at("2026-11-22T10:00"), slate, "auto")
assert keys(t) == ["slate:20261122"], keys(t)
assert len(t[0]["games"]) == len([g for g in slate["games"] if g["kickoff_et"].startswith("2026-11-22")])
# Mon 5:15 PM / Thu 5:15 PM (TNF 8:15) slate slots
assert keys(gr.plan(at("2026-11-23T17:15"), slate, "auto"))[:1] == ["slate:20261123"]
assert keys(gr.plan(at("2026-11-19T17:15"), slate, "auto"))[:1] == ["slate:20261119"]
assert "slate:20261119" not in keys(gr.plan(at("2026-11-19T20:30"), slate, "auto"))   # never after kickoff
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
body = gr.render(slate, t[0]["games"], "x")
assert "| Arizona Cardinals at Kansas City Chiefs" in body and " / " in body and "None" not in body
ap, hp = gr.team_points({"away": "ARI", "home": "KC", "winner": "KC", "margin": 11.4, "total_pts": 44})
assert round(ap, 1) == 16.3 and round(hp, 1) == 27.7
assert gr.conf_label(6.9) == "low" and gr.conf_label(7.6) == "medium" and gr.conf_label(11.4) == "high"
fx = gr.fix_for(["GATE FAIL: ARI QB J.Johnson not confirmed by roster gate"], 11, "1pm")
assert "notes/week11.json" in fx and "--window 1pm" in fx and "--force-late" in fx
assert not any(w in open(ROOT / "code/notte/_src/football-gameday-report.py").read().lower() for w in ("kalshi", "spread", "odds\"", "moneyline"))
print("gameday-report tests OK;", len(body), "chars for", len(t[0]["games"]), "games")
