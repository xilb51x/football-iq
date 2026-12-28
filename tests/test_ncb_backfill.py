"""tools/ncb_backfill.py 1.0 pure parts (no network, no NCB)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import ncb_backfill as B


def test_row_key_and_r23_records():
    H = {"version": "r23-hist-2", "built": "x", "rows": [[2026, 5, "2026_05_A_B", "A", "Joe Burrow Jr.", "pass att", 33.123, 35.0],
                                                         [2026, 5, "2026_05_A_B", "A", "Joe Burrow Jr.", "pass att", 33.1, 35.0]]}
    r = B.r23_records(H, "t")
    assert r[0]["row_key"] == "2026|5|2026_05_A_B|A|joeburrow|pass att|r23-walkforward"
    assert r[0]["prediction"] == 33.123 and r[0]["actual"] == 35.0 and r[0]["source"] == "r23-walkforward"
    assert len(B.dedupe(r)) == 1


def test_history_only_filters_low_volume():
    def g(s, w, **k):
        row = {"season": str(s), "week": str(w), "game_id": f"{s}_{w:02d}_X_Y", "team": "X", "player_display_name": "Ann Back"}
        row.update({key: str(v) for key, v in k.items()}); return (s, w, row)
    hist = {"annback": [g(2025, 17, carries=12, rushing_yards=50), g(2026, 1, carries=10, rushing_yards=40),
                         g(2026, 2, carries=15, rushing_yards=70)],
            "tinyguy": [g(2025, 17, carries=1), g(2026, 1, carries=1)]}
    hist["tinyguy"] = [(s, w, dict(r, player_display_name="Tiny Guy")) for s, w, r in hist["tinyguy"]]
    out = B.history_only_records(hist, "t")
    keys = {(r["player"], r["week"], r["stat"]) for r in out}
    assert ("Ann Back", 1, "rush att") in keys and ("Ann Back", 2, "rush yds") in keys
    assert not any(r["player"] == "Tiny Guy" for r in out)
    r = next(x for x in out if x["week"] == 2 and x["stat"] == "rush att")
    assert r["actual"] == 15.0 and r["source"] == "history-only" and 10 < r["prediction"] < 12
