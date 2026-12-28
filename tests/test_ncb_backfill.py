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


def test_published_records(tmp_path):
    d = tmp_path / "week16"; d.mkdir()
    (d / "grades_lines.csv").write_text("game_id,team,player,stat,floor,prediction,ceiling,actual,status,model_version\n"
                                        "2026_16_CIN_IND,IND,Tyler Warren,receptions,2.0,4.0,7.0,7.0,ok,published-1\n"
                                        "2026_16_CIN_IND,IND,Pending Guy,receptions,2.0,4.0,7.0,,pending,published-1\n")
    r = B.published_records(str(tmp_path), [16, 15], "t")
    assert len(r) == 1 and r[0]["source"] == "published" and r[0]["actual"] == 7.0 and r[0]["week"] == 16
    assert r[0]["row_key"] == "2026|16|2026_16_CIN_IND|IND|tylerwarren|receptions|published"
