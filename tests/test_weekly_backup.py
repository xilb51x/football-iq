"""Offline tests for code/notte/football-weekly-backup/main.py (ESPN, GitHub and NCB faked; no network)."""
import importlib.util, json, pathlib, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
ROOT = pathlib.Path(__file__).resolve().parents[1]
P = ROOT / "code/notte/football-weekly-backup/main.py"
sys.path.insert(0, str(ROOT / "football"))
import weekly_schedule as WS  # noqa: E402


def load():
    spec = importlib.util.spec_from_file_location("fwb", P); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def t(s): return datetime.fromisoformat(s).replace(tzinfo=ET)


def ev(a, h, ko, final=False): return {"away": a, "home": h, "kickoff_et": t(ko), "final": final, "eid": "1", "away_tid": "1", "home_tid": "2"}


W13 = [ev("DET", "ATL", "2026-12-06T13:00"), ev("SF", "NYG", "2026-12-06T13:00"), ev("LV", "DEN", "2026-12-06T16:05"),
       ev("HOU", "PIT", "2026-12-06T20:20"), ev("KC", "BAL", "2026-12-07T20:15")]


def names(cs): return sorted((c["name"], c["at"].strftime("%a %H:%M")) for c in cs)


def test_due_window_matches_weekly_schedule():
    m = load()
    start = t("2026-12-06T08:00")
    for k in range(0, 4 * 30):
        now = start + timedelta(minutes=15 * k)
        a = m.due_window(now, W13)
        b = WS.due_window(now, W13)
        assert (a or {}).get("publish_window") == (b or {}).get("publish_window"), now


def test_candidates():
    m = load()
    c = m.candidate_slots(t("2026-12-05T14:25"), 20, 60, 8, 20)
    assert ("saturday_final", "Sat 14:00") in names(c) and ("gameday_tick", "Sat 14:15") in names(c)
    assert m.candidate_slots(t("2026-12-05T14:15"), 20, 60, 8, 20) == [] or "saturday_final" not in [x["name"] for x in m.candidate_slots(t("2026-12-05T14:15"), 20, 60, 8, 20)]
    assert "saturday_final" not in [x["name"] for x in m.candidate_slots(t("2026-12-05T15:05"), 20, 60, 8, 20)]
    # one tick per check at :10/:25/:40/:55
    for hm in ("11:10", "11:25", "11:40", "11:55"):
        ticks = [x for x in m.candidate_slots(t(f"2026-12-06T{hm}"), 20, 60, 8, 20) if x["kind"] == "tick"]
        assert len(ticks) == 1, (hm, names(ticks))
    # Sunday evening 8:10 PM EST is 01:10 UTC Monday: still a GitHub interval tick
    assert [x["name"] for x in m.candidate_slots(t("2026-12-06T20:10"), 20, 60, 8, 20)] == ["gameday_tick"]
    # Wednesday daytime: GitHub has no interval cron (UTC dow 3)
    assert m.candidate_slots(t("2026-12-09T13:10"), 20, 60, 8, 20) == []
    # EDT Saturday 10 AM slot
    assert ("saturday_injury_am", "Sat 10:00") in names(m.candidate_slots(t("2026-09-12T10:30"), 20, 60, 8, 20))


def test_covered():
    m = load()
    c = {"kind": "fixed", "name": "saturday_final", "slot": "final", "at": t("2026-12-05T14:00")}
    run = {"id": 1, "created": t("2026-12-05T14:51")}
    now = t("2026-12-05T14:55")
    assert m.covered(c, [run], now, lambda r: "skipped")["covered"] is False      # interval run that skipped
    assert m.covered(c, [run], now, lambda r: "ran")["covered"] is True
    assert m.covered(c, [run], now, lambda r: "pending")["covered"] is True
    old = {"id": 2, "created": t("2026-12-05T13:40")}
    assert m.covered(c, [old], now, lambda r: "ran")["covered"] is False
    tick = {"kind": "tick", "name": "gameday_tick", "slot": "window", "at": t("2026-12-06T11:30")}
    assert m.covered(tick, [{"id": 3, "created": t("2026-12-06T11:33")}], t("2026-12-06T11:40"), None)["covered"] is True
    assert m.covered(tick, [{"id": 3, "created": t("2026-12-06T11:20")}], t("2026-12-06T11:40"), None)["covered"] is False


class Fake:
    def __init__(self, runs): self.runs, self.dispatches, self.ncb_rows = runs, [], []


def wire(m, fk):
    m.espn = lambda url, params=None: {"season": {"year": 2026}, "week": {"number": 13}}
    m.events = lambda sb: W13

    def gh(method, path, token, params=None, body=None):
        if method == "POST":
            fk.dispatches.append(body); return {}
        if path.endswith("/jobs"):
            return {"jobs": [{"name": "decide", "status": "completed", "conclusion": "success"}, {"name": "publish", "status": "completed", "conclusion": "skipped"}]}
        return {"workflow_runs": fk.runs}
    m.gh = gh
    m.ncb_read_all = lambda table, filters=None, max_pages=40: [r for r in fk.ncb_rows if r["tbl"] == (filters or {}).get("tbl")]

    def _ncb(method, path, params=None, body=None):
        fk.ncb_rows.append(dict(body, id=len(fk.ncb_rows) + 1)); return {}
    m._ncb = _ncb


def test_run_dry_auto_dedupe():
    m = load(); fk = Fake([]); wire(m, fk)
    r = m.run(gh_token="x", ncb_api_key="k", ncb_instance="football_x", mode="dry", now_override="2026-12-06T11:40:00-05:00")
    s = [x for x in r["slots"] if x["name"] == "gameday_tick"][0]
    assert r["ok"] and s["result"].startswith("DROPPED: would") and s["dispatch_inputs"] == {"slot": "window", "season": "2026", "publish_window": "1pm"}, r
    assert fk.dispatches == [] and fk.ncb_rows == []
    r = m.run(gh_token="x", ncb_api_key="k", ncb_instance="football_x", mode="auto", now_override="2026-12-06T11:40:00-05:00")
    assert r["ok"] and len(fk.dispatches) == 1 and fk.dispatches[0]["inputs"]["publish_window"] == "1pm" and len(fk.ncb_rows) == 1, r
    assert json.loads(fk.ncb_rows[0]["note"])["request_key"] == "backup:gameday_tick:2026-12-06T16:30Z"
    r = m.run(gh_token="x", ncb_api_key="k", ncb_instance="football_x", mode="auto", now_override="2026-12-06T11:40:00-05:00")
    assert len(fk.dispatches) == 1 and "already handled" in r["slots"][0]["result"], r


def test_run_fired_no_dispatch():
    m = load()
    fk = Fake([{"id": 9, "event": "schedule", "status": "completed", "conclusion": "success", "created_at": "2026-12-06T16:34:00Z"}]); wire(m, fk)
    r = m.run(gh_token="x", ncb_api_key="k", ncb_instance="football_x", mode="auto", now_override="2026-12-06T11:40:00-05:00")
    assert r["slots"][0]["result"] == "fired" and fk.dispatches == [], r


def test_run_after_kickoff_and_idle():
    m = load(); fk = Fake([]); wire(m, fk)
    r = m.run(mode="auto", gh_token="x", ncb_api_key="k", ncb_instance="football_x", now_override="2026-12-06T13:05:00-05:00")
    assert fk.dispatches == [] and "kickoff already passed" in r["slots"][0]["result"], r
    r = m.run(mode="auto", now_override="2026-12-09T13:10:00-05:00")
    assert r["skip"] == "no slot in its check window" and r["stats"]["espn_calls"] == 0
    r = m.run(mode="auto", test_assume_due="1", now_override="2026-12-06T13:10:00-05:00")
    assert r["ok"] is False and fk.dispatches == []
