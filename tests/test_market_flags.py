"""Offline tests for code/notte/football-market-flags (no network, no Netlify, no Linemate call).
Run: pytest tests/test_market_flags.py   or   python3 tests/test_market_flags.py
Fixture: tests/fixtures/linemate_lists_20261203.json = real Linemate public lists (first 100 per list) pulled Dec 3 2026."""
import copy, importlib.util, json, pathlib, time as real_time, types
from datetime import datetime, timedelta
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mf", ROOT / "code/notte/football-market-flags/main.py")
mf = importlib.util.module_from_spec(spec); spec.loader.exec_module(mf)
ET = mf.ET
CFG = mf.CONFIG
FX = json.load(open(ROOT / "tests/fixtures/linemate_lists_20261203.json"))["lists"]
SLATE = json.load(open(ROOT / "tests/fixtures/slate_games_w13_20261203.json"))
def at(s): return datetime.fromisoformat(s).replace(tzinfo=ET)

def rec(market="MONEY_LINE", level="team", team="NYG", opp="SF", outcome="cover", line=None, player=None, vol=0, lt=0, trades=0, ex=None, gid="20261206-SF-NYG"):
    """Build a slim record directly (what slim() returns)."""
    return {"sid": f"{gid}:{market}:{team}:{player}:{line}:{outcome}", "gid": gid, "team": team, "opp": opp, "player": player, "market": market,
            "level": level, "outcome": outcome, "line": line, "agg": {"vol": vol, "trades": trades, "lt": lt}, "ex": ex or {}}
def exr(prob=0.5, vol=0, trades=0, lt=0, move=None, first_ts="2026-12-02T21:47:57.695+00:00"):
    return {"prob": prob, "vol": vol, "trades": trades, "lt": lt, "move": move, "first_ts": first_ts, "split": None}
def labels(r): return sorted(f["label"] for f in mf.eval_flags(r))

def test_config_matches_shared_json_and_is_complete():
    assert CFG == json.load(open(ROOT / "code/notte/_shared/market_flags_config.json"))
    assert set(CFG["labels"]) == set(mf.LABEL_ORDER) == {"high_volume", "large_trade", "big_mover", "exchanges_disagree", "heavy_activity"}
    assert list(CFG["lists"].values()) == ["Most Volume", "Largest Trades", "Biggest Movers", "Markets Split", "Most Activity"]
    for lab in mf.LABEL_ORDER:
        L = CFG["labels"][lab]
        assert L["title"] and L["list"] and L["field"] and L["reads"] and L["why"], lab
        for k in ("game_line", "prop"): assert L[k], (lab, k)

def test_high_volume_thresholds_and_floors():
    g = CFG["labels"]["high_volume"]["game_line"]["min_volume"]; p = CFG["labels"]["high_volume"]["prop"]["min_volume"]
    assert "high_volume" in labels(rec(vol=g)) and "high_volume" not in labels(rec(vol=g - 1))
    assert "high_volume" in labels(rec(market="ANYTIME_TOUCHDOWN", level="player", player="A. Player", outcome="over", line=0.5, vol=p))
    assert "high_volume" not in labels(rec(market="ANYTIME_TOUCHDOWN", level="player", player="A. Player", outcome="over", line=0.5, vol=p - 1))
    f = mf.eval_flags(rec(vol=19_825_173.32))[0]
    assert f["value_text"] == "$19.8M traded" and f["strength"] == "strong"
    assert mf.eval_flags(rec(vol=g))[0]["strength"] == "notable"

def test_large_trade_needs_market_volume_floor():
    t = CFG["labels"]["large_trade"]["game_line"]
    assert "large_trade" in labels(rec(vol=t["min_market_volume"], lt=t["min_trade"], ex={"kalshi": exr(lt=t["min_trade"], vol=t["min_market_volume"])}))
    assert "large_trade" not in labels(rec(vol=t["min_market_volume"] - 1, lt=t["min_trade"]))        # thin market: no alarm
    assert "large_trade" not in labels(rec(vol=10 ** 6, lt=t["min_trade"] - 1))
    pr = CFG["labels"]["large_trade"]["prop"]
    assert "large_trade" not in labels(rec(market="ANYTIME_TOUCHDOWN", level="player", player="X", outcome="over", line=0.5, vol=10 ** 6, lt=25_000))  # Kalshi prop order cap
    assert "large_trade" in labels(rec(market="ANYTIME_TOUCHDOWN", level="player", player="X", outcome="over", line=0.5, vol=pr["min_market_volume"], lt=pr["min_trade"]))
    f = [x for x in mf.eval_flags(rec(vol=900_000, lt=750_000, ex={"kalshi": exr(lt=750_000), "novig": exr(lt=1000)})) if x["label"] == "large_trade"][0]
    assert f["value_text"] == "$750K single trade" and "Kalshi" in f["detail"] and f["strength"] == "strong"

def test_big_mover_needs_exchange_volume_and_trades():
    t = CFG["labels"]["big_mover"]["game_line"]
    ok = exr(prob=0.60, vol=t["min_exchange_volume"], trades=t["min_exchange_trades"], move=t["min_move"])
    assert "big_mover" in labels(rec(ex={"kalshi": ok}))
    assert "big_mover" not in labels(rec(ex={"kalshi": dict(ok, move=t["min_move"] - 0.001)}))
    assert "big_mover" not in labels(rec(ex={"kalshi": dict(ok, vol=t["min_exchange_volume"] - 1)}))      # thin exchange
    assert "big_mover" not in labels(rec(ex={"kalshi": dict(ok, trades=t["min_exchange_trades"] - 1)}))
    f = [x for x in mf.eval_flags(rec(ex={"kalshi": dict(ok, prob=0.57, move=-0.12)})) if x["label"] == "big_mover"][0]
    assert f["value_text"] == "-12 pts" and "69% to 57%" in f["detail"] and "since" in f["detail"], f

def test_exchanges_disagree_needs_two_funded_exchanges():
    t = CFG["labels"]["exchanges_disagree"]["game_line"]; v = t["min_exchange_volume"]
    two = {"kalshi": exr(0.54, v), "novig": exr(0.54 + t["min_gap"], v)}
    assert "exchanges_disagree" in labels(rec(ex=two))
    assert "exchanges_disagree" not in labels(rec(ex={"kalshi": exr(0.54, v), "novig": exr(0.54 + t["min_gap"] - 0.01, v)}))
    assert "exchanges_disagree" not in labels(rec(ex={"kalshi": exr(0.54, v), "novig": exr(0.80, v - 1)}))       # thin exchange does not count
    assert "exchanges_disagree" not in labels(rec(ex={"kalshi": exr(0.54, 10 ** 7)}))                          # only one exchange
    f = [x for x in mf.eval_flags(rec(ex={"kalshi": exr(0.62, v), "novig": exr(0.50, v), "polymarket": exr(0.51, 5)})) if x["label"] == "exchanges_disagree"][0]
    assert f["value_text"] == "12 pts apart" and f["detail"] == "Kalshi 62% vs Novig 50%", f   # Polymarket ignored: under the floor

def test_heavy_activity_needs_volume_floor():
    t = CFG["labels"]["heavy_activity"]["game_line"]
    assert "heavy_activity" in labels(rec(vol=t["min_market_volume"], trades=t["min_trades"]))
    assert "heavy_activity" not in labels(rec(vol=t["min_market_volume"] - 1, trades=10 ** 6))                # many tiny trades: no alarm
    assert "heavy_activity" not in labels(rec(vol=10 ** 6, trades=t["min_trades"] - 1))
    f = [x for x in mf.eval_flags(rec(vol=10 ** 6, trades=114_437, ex={"kalshi": exr(vol=1, trades=114_437)})) if x["label"] == "heavy_activity"][0]
    assert f["value_text"] == "114,437 trades" and f["strength"] == "strong"

def test_decided_markets_and_empty_books_are_ignored():
    ex = {"kalshi": exr(0.99, 9e6, 5000, 4e5, 0.5), "novig": exr(0.985, 9e6, 5000, 4e5, 0.4)}
    assert mf.eval_flags(rec(vol=2e7, lt=5e5, trades=1e5, ex=ex)) == []
    ex["kalshi"]["prob"] = 0.62                     # one exchange still live: not decided
    assert mf.eval_flags(rec(vol=2e7, lt=5e5, trades=1e5, ex=ex))

def test_subject_text_is_plain_english():
    assert mf.subject(rec()) == "NYG to win"
    assert mf.subject(rec(market="SPREAD", line=-6.5)) == "NYG -6.5 spread"
    assert mf.subject(rec(market="SPREAD", line=2.5)) == "NYG +2.5 spread"
    assert mf.subject(rec(market="GAME_TOTAL", level="game", outcome="over", line=48.5)) == "Over 48.5 total points"
    assert mf.subject(rec(market="ANYTIME_TOUCHDOWN", level="player", player="Saquon Barkley", outcome="over", line=0.5)) == "Saquon Barkley anytime touchdown"
    assert mf.subject(rec(market="RECEIVING_YARDS", level="player", player="A. St. Brown", outcome="under", line=69.5)) == "A. St. Brown Under 69.5 receiving yards"
    assert mf.subject(rec(market="SPREAD_1H", line=-3.5)) == "NYG -3.5 spread (1st half)"

def test_game_matching_handles_linemate_team_codes():
    games = mf.slate_games({"games": [{"game_id": "2026_13_WAS_LA", "away": "WAS", "home": "LA", "kickoff_et": "2026-12-06T13:00:00"}]})
    r = rec(gid="20261206-WSH-LAR", vol=3e5)          # Linemate spells them WSH / LAR
    b = mf.build_blob(None, at("2026-12-05T12:00"), games, [r], {}, 900, "x", None, 2026, 13)
    assert b["games"]["2026_13_WAS_LA"]["tracked"] == 1 and b["games"]["2026_13_WAS_LA"]["counts"]["high_volume"] == 1

def test_cadence_30_midweek_15_game_day_5_in_last_90_min():
    games = mf.slate_games(SLATE)                      # TNF Dec 3 8:15 PM, Sunday Dec 6 1:00 PM / 4:05 / 4:25 / 8:20, MNF Dec 7
    assert mf.cadence(at("2026-12-01T10:00"), games) == (1800, "midweek")
    assert mf.cadence(at("2026-12-03T10:00"), games) == (900, "game_day")     # TNF day, kickoff 8:15 PM is > 90 min away
    assert mf.cadence(at("2026-12-03T18:44"), games) == (900, "game_day")
    assert mf.cadence(at("2026-12-03T18:45"), games) == (300, "kickoff_window")   # exactly 90 min before 8:15 PM
    assert mf.cadence(at("2026-12-06T09:00"), games) == (900, "game_day")
    assert mf.cadence(at("2026-12-06T11:30"), games) == (300, "kickoff_window")
    assert mf.cadence(at("2026-12-06T13:30"), games) == (900, "game_day")        # 1 PM games kicked off; next kickoff 4:05 PM is 2 h 35 min away
    assert mf.cadence(at("2026-12-06T14:35"), games) == (300, "kickoff_window")   # 4:05 PM is 90 min away
    assert mf.cadence(at("2026-12-05T20:00"), games) == (1800, "midweek")

def test_is_due_uses_cadence_with_tolerance():
    prev = {"fetched_at": "2026-12-06T11:00:00-05:00"}
    assert not mf.is_due(at("2026-12-06T11:04"), prev, 300)
    assert mf.is_due(at("2026-12-06T11:04:20"), prev, 300)           # within the 45 s tolerance of a 5-min slot
    assert mf.is_due(at("2026-12-06T11:05"), prev, 300)
    assert mf.is_due(at("2026-12-06T11:00"), None, 300)

def _games_two():
    return mf.slate_games({"games": [
        {"game_id": "2026_13_SF_NYG", "away": "SF", "home": "NYG", "kickoff_et": "2026-12-06T13:00:00"},
        {"game_id": "2026_13_CIN_CLE", "away": "CIN", "home": "CLE", "kickoff_et": "2026-12-06T16:25:00"}]})

def test_freeze_at_kickoff_keeps_last_pre_kickoff_flags():
    games = _games_two()
    r = rec(vol=4e5, trades=5000, lt=0)
    t1 = at("2026-12-06T12:50")
    b1 = mf.build_blob(None, t1, games, [r], {}, 300, "kickoff_window", None, 2026, 13)
    g1 = b1["games"]["2026_13_SF_NYG"]
    assert not g1["frozen"] and len(g1["flags"]) == 2 and g1["as_of"] == mf.iso_et(t1)
    # kickoff passes; a later pull has MUCH bigger numbers (live betting) but the game must not change
    r2 = rec(vol=9e7, trades=900000, lt=9e6)
    t2 = at("2026-12-06T13:05")
    b2 = mf.build_blob(b1, t2, games, [r2], {}, 300, "kickoff_window", None, 2026, 13)
    g2 = b2["games"]["2026_13_SF_NYG"]
    assert g2["frozen"] and g2["frozen_at"] == mf.iso_et(t1) and g2["flags"] == g1["flags"], g2
    # the other game (4:25 PM) is still live and updated
    assert not b2["games"]["2026_13_CIN_CLE"]["frozen"] and b2["games"]["2026_13_CIN_CLE"]["as_of"] == mf.iso_et(t2)
    # frozen stays frozen on later builds (never un-freezes, frozen_at is kept)
    b3 = mf.build_blob(b2, at("2026-12-06T14:00"), games, [r2], {}, 300, "x", None, 2026, 13)
    assert b3["games"]["2026_13_SF_NYG"]["frozen_at"] == mf.iso_et(t1) and b3["games"]["2026_13_SF_NYG"]["flags"] == g1["flags"]

def test_game_never_captured_before_kickoff_is_frozen_empty_not_filled_later():
    games = _games_two()
    b = mf.build_blob(None, at("2026-12-06T13:10"), games, [rec(vol=9e7)], {}, 300, "x", None, 2026, 13)
    g = b["games"]["2026_13_SF_NYG"]
    assert g["frozen"] and g["frozen_at"] is None and g["flags"] == [] and "before kickoff" in g["note"]

def test_failed_pull_keeps_previous_flags_and_marks_error_without_new_timestamp():
    games = _games_two()
    b1 = mf.build_blob(None, at("2026-12-06T11:00"), games, [rec(vol=4e5)], {}, 900, "game_day", None, 2026, 13)
    err = {"at": "x", "message": "linemate volume: HTTP 502"}
    b2 = mf.build_blob(b1, at("2026-12-06T11:15"), games, None, {}, 900, "game_day", err, 2026, 13)
    assert b2["fetched_at"] == b1["fetched_at"] and b2["last_error"] == err
    assert b2["games"]["2026_13_SF_NYG"]["flags"] == b1["games"]["2026_13_SF_NYG"]["flags"]

def test_stale_after_is_2_5x_cadence_with_a_floor():
    games = _games_two()
    for cad_s, want in ((1800, 4500), (900, 2250), (300, 900)):
        assert mf.build_blob(None, at("2026-12-06T11:00"), games, [], {}, cad_s, "x", None, 2026, 13)["stale_after_s"] == want

def test_cap_per_label_and_counts_keep_the_true_total():
    games = _games_two()
    rs = [rec(team=t, vol=3e5 + i * 1e4, gid="20261206-SF-NYG", market="SPREAD", line=float(i)) for i, t in enumerate(["SF", "NYG", "SF", "NYG", "SF"])]
    g = mf.build_blob(None, at("2026-12-06T11:00"), games, rs, {}, 900, "x", None, 2026, 13)["games"]["2026_13_SF_NYG"]
    assert g["counts"]["high_volume"] == 5 and len([f for f in g["flags"] if f["label"] == "high_volume"]) == CFG["max_per_label_per_game"]
    vols = [f["value"] for f in g["flags"] if f["label"] == "high_volume"]; assert vols == sorted(vols, reverse=True)

def test_real_linemate_data_sunday_games_and_nothing_projection_like():
    games = mf.slate_games(SLATE)
    recs = [mf.slim(e) for rows in FX.values() for e in rows]
    assert "books" not in json.dumps(recs)                                   # sportsbook odds blob is dropped
    now = at("2026-12-03T23:25")
    b = mf.build_blob(None, now, games, recs, {}, 900, "game_day", None, 2026, 13)
    assert b["games"]["2026_13_KC_LA"]["frozen"] and b["games"]["2026_13_KC_LA"]["flags"] == []     # TNF already kicked off, nothing captured before
    sf = b["games"]["2026_13_SF_NYG"]
    assert not sf["frozen"] and {f["label"] for f in sf["flags"]} >= {"high_volume", "heavy_activity"}
    assert any(f["subject"] == "SF to win" and f["value_text"] == "8,770 trades" and f["strength"] == "notable" for f in sf["flags"] if f["label"] == "heavy_activity")
    assert any(f["subject"] == "NYG to win" and f["value_text"] == "$415K traded" for f in sf["flags"] if f["label"] == "high_volume")
    assert b["display_only"] is True and "do not change our projections" in b["disclaimer"]
    banned = {"floor", "prediction", "ceiling", "model_p", "p_win", "winner", "margin", "total_pts", "bets", "lines"}
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                assert k not in banned, k
                walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(b)

# ---- run(): everything through fake network wrappers ----
class Fake:
    def __init__(self, now_slate=None, prev=None, fail_lists=False):
        self.puts, self.gets, self.fetches = [], [], []
        self.slate = json.dumps(now_slate or {"season": 2026, "week": 13, "games": SLATE["games"]})
        self.prev = json.dumps(prev) if prev else None
        self.fail_lists = fail_lists
    def blob_get(self, tok, store, key):
        self.gets.append((store, key))
        if (store, key) == (mf.SLATE_STORE, mf.SLATE_KEY): return self.slate
        if (store, key) == (mf.OUT_STORE, mf.OUT_KEY): return self.prev
        raise AssertionError((store, key))
    def blob_put(self, tok, store, key, text): self.puts.append((store, key, text))
    def fetch_list(self, sort_by, limit):
        self.fetches.append((sort_by, limit))
        if self.fail_lists: raise RuntimeError("linemate %s: HTTP 502" % sort_by)
        return [mf.slim(e) for e in FX[sort_by]]
def patched(fake):
    mf.blob_get, mf.blob_put, mf.fetch_list = fake.blob_get, fake.blob_put, fake.fetch_list
    mf.time = types.SimpleNamespace(time=real_time.time, sleep=lambda s: None)   # module-local shim; never patch the real time.sleep
    mf.ERRORS.clear()

def test_run_dry_writes_nothing_and_never_echoes_the_token():
    f = Fake(); patched(f)
    out = mf.run(netlify_token="SECRET-TOKEN-123", mode="dry", now_override="2026-12-06T11:30:00-05:00")
    assert out["ok"] and not out["wrote"] and f.puts == [] and len(f.fetches) == 5
    assert "SECRET-TOKEN-123" not in json.dumps(out)
    assert [x[0] for x in f.fetches] == list(CFG["lists"]) and all(x[1] == CFG["list_limit"] for x in f.fetches)

def test_run_auto_writes_only_the_market_flags_blob():
    f = Fake(); patched(f)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:30:00-05:00")
    assert out["ok"] and out["wrote"] and len(f.puts) == 1
    store, key, text = f.puts[0]
    assert (store, key) == ("site:market-flags", "market_flags.json") and store != mf.SLATE_STORE
    b = json.loads(text); assert b["schema"] == 1 and b["cadence_s"] == 300 and b["fetched_at"].startswith("2026-12-06T11:30")
    assert all(s == mf.SLATE_STORE or s == mf.OUT_STORE for s, _ in f.gets)          # reads: slate (games+kickoffs only) and its own blob

def test_run_skips_when_not_due_and_when_nothing_is_live():
    f = Fake(); patched(f)
    mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:30:00-05:00")
    prev = json.loads(f.puts[0][2])
    f2 = Fake(prev=prev); patched(f2)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:33:00-05:00")
    assert out["skipped"] == "not due yet" and f2.fetches == [] and f2.puts == []
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:35:00-05:00")
    assert out.get("wrote") and len(f2.fetches) == 5
    f3 = Fake(prev=prev); patched(f3)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-09T11:00:00-05:00")        # everything kicked off, already frozen
    assert out["ok"] and f3.fetches == []

def test_run_freezes_a_game_the_moment_it_kicks_off_even_if_pull_is_not_due():
    f = Fake(); patched(f)
    mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T12:58:00-05:00")
    prev = json.loads(f.puts[0][2])
    assert not prev["games"]["2026_13_SF_NYG"]["frozen"]
    f2 = Fake(prev=prev); patched(f2)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T13:01:00-05:00")        # only 3 min since last pull, but 1:00 PM games kicked off
    assert out["wrote"]
    b = json.loads(f2.puts[0][2])
    assert b["games"]["2026_13_SF_NYG"]["frozen"] and b["games"]["2026_13_SF_NYG"]["frozen_at"] == prev["games"]["2026_13_SF_NYG"]["as_of"]

def test_run_all_lists_failing_keeps_old_numbers_and_records_error():
    f = Fake(); patched(f)
    mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:00:00-05:00")
    prev = json.loads(f.puts[0][2])
    f2 = Fake(prev=prev, fail_lists=True); patched(f2)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:16:00-05:00")        # game-day cadence is 15 min
    b = json.loads(f2.puts[0][2])
    assert b["fetched_at"] == prev["fetched_at"] and b["last_error"]["message"] and "HTTP 502" in b["last_error"]["message"]
    assert b["games"]["2026_13_SF_NYG"]["flags"] == prev["games"]["2026_13_SF_NYG"]["flags"]

def test_run_new_week_ignores_last_weeks_blob():
    f = Fake(); patched(f)
    mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:00:00-05:00")
    prev = json.loads(f.puts[0][2]); prev["week"] = 12
    f2 = Fake(prev=prev); patched(f2)
    out = mf.run(netlify_token="t", mode="auto", now_override="2026-12-06T11:01:00-05:00")        # not due vs last week's blob would have skipped
    assert out["wrote"]

def test_run_without_token_or_slate_fails_loudly():
    f = Fake(); patched(f)
    out = mf.run(netlify_token="", mode="auto", now_override="2026-12-06T11:00:00-05:00")
    assert not out["ok"] and f.puts == []

if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_") and callable(v):
            v(); n += 1; print("ok  ", k)
    print(n, "passed")
