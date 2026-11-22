"""Offline tests for code/notte/football-publish-dispatch/main.py (no network: ESPN, GitHub and NCB are faked)."""
import importlib.util, json, pathlib, sys
from datetime import datetime
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
P = pathlib.Path(__file__).resolve().parents[1] / "code/notte/football-publish-dispatch/main.py"

def load():
    spec = importlib.util.spec_from_file_location("pd", P); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def ev(a, h, y, mo, d, hh, mm):
    return {"away": a, "home": h, "kickoff_et": datetime(y, mo, d, hh, mm, tzinfo=ET), "final": False, "eid": "1", "away_tid": "1", "home_tid": "2"}

W11 = [ev("MIA","BUF",2026,11,22,13,0), ev("PIT","PHI",2026,11,22,13,0), ev("NYJ","LAC",2026,11,22,16,5),
       ev("JAX","NYG",2026,11,22,16,25), ev("MIN","SF",2026,11,22,20,20), ev("CIN","WAS",2026,11,23,20,15)]

def t(now): return datetime.fromisoformat(now).replace(tzinfo=ET)

def test_decide():
    m = load()
    assert m.decide(t("2026-11-18T21:00"), W11, "auto")["action"] == "full"
    assert m.decide(t("2026-11-18T20:59"), W11, "auto")["action"] == "none"
    d = m.decide(t("2026-11-22T11:30"), W11, "auto"); assert d["action"] == "window" and d["publish_window"] == "1pm" and len(d["games"]) == 2, d
    assert m.decide(t("2026-11-22T11:00"), W11, "auto")["action"] == "none"          # 120 min out: too early
    assert m.decide(t("2026-11-22T12:00"), W11, "auto")["action"] == "none"          # 60 min out: past the lead window, late games not due
    d = m.decide(t("2026-11-22T14:40"), W11, "auto"); assert d["publish_window"] == "late" and len(d["games"]) == 2, d
    d = m.decide(t("2026-11-22T18:50"), W11, "auto"); assert d["publish_window"] == "snf" and d["games"] == [("MIN","SF")], d
    d = m.decide(t("2026-11-23T18:45"), W11, "auto"); assert d["publish_window"] == "mnf" and d["games"] == [("CIN","WAS")], d
    assert m.decide(t("2026-11-20T18:00"), W11, "full")["action"] == "full"

def test_watchdog():
    m = load()
    assert m.watchdog(t("2026-11-19T11:00"), [], 2026, 11) == ""
    assert m.watchdog(t("2026-11-19T12:00"), [], 2026, 11) == "slate_missing"
    assert m.watchdog(t("2026-11-20T12:00"), [{"note": json.dumps({"request_key": "2026w11:full"})}], 2026, 11) == ""
    assert m.watchdog(t("2026-11-17T12:00"), [], 2026, 11) == ""

def test_run_dry_and_auto_dedupe():
    m = load()
    m.scoreboard = lambda s, w: {}
    m.events = lambda sb: W11
    m.live_week = lambda s, w: 11
    store = {"load_log": []}
    calls = []
    def fake_ncb(method, path, params=None, body=None):
        if method == "GET":
            rows = [r for r in store["load_log"] if all(r.get(k) == v for k, v in (params or {}).items() if k in ("tbl",))]
            return {"data": rows, "metadata": {"hasMore": False}}
        store["load_log"].append(dict(body, id=len(store["load_log"]) + 1)); return {"status": "success"}
    m._ncb = fake_ncb
    m.dispatch = lambda *a, **k: calls.append(a) or 204
    r = m.run(mode="dry", now_override="2026-11-22T11:30:00-05:00", ncb_api_key="k", ncb_instance="x_footballdb")
    assert r["decision"] == "window" and "would_dispatch" in r and not calls and not store["load_log"], r
    r = m.run(mode="auto", gh_token="t", now_override="2026-11-22T11:30:00-05:00", ncb_api_key="k", ncb_instance="x_footballdb")
    assert r["dispatch_status"] == 204 and len(calls) == 1 and len(store["load_log"]) == 1, r
    r = m.run(mode="auto", gh_token="t", now_override="2026-11-22T11:45:00-05:00", ncb_api_key="k", ncb_instance="x_footballdb")
    assert r.get("skip", "").startswith("already dispatched") and len(calls) == 1, r
    r = m.run(mode="auto", gh_token="t", ncb_api_key="k", ncb_instance="x_tradingdb", now_override="2026-11-22T11:30:00-05:00")
    assert r["ok"] is False and len(calls) == 1          # refuses a non-football NCB instance

if __name__ == "__main__":
    for f in (test_decide, test_watchdog, test_run_dry_and_auto_dedupe): f(); print("PASS", f.__name__)
