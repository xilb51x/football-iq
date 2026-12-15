"""merge-status keeps every graded game across grade runs (no catch-up ping-pong) and writes the dashboard status file."""
import json, pathlib, sys, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import football_grade as fg


def _game(d, gid, at, wr, fh):
    (d / "games").mkdir(parents=True, exist_ok=True)
    (d / "games" / f"{gid}.json").write_text(json.dumps(dict(game_id=gid, graded_at_et=at, winner_right=wr, n_lines=fh[1],
        floor_hit=dict(rate=fh[0], n=fh[1]), pred_hit=dict(rate=0.5, n=fh[1]), within_range=dict(rate=0.8, n=fh[1]))))


def test_union_and_status(tmp_path):
    w = tmp_path / "week14"; w.mkdir()
    # the newest run graded only the Sunday games; MNF was graded by an earlier run (its games/ file is still on the branch)
    (w / "summary.json").write_text(json.dumps(dict(season=2026, week=14, generated_at_et="2026-12-15 12:54", graded_game_ids=["2026_14_ATL_CLE"], pending=[])))
    _game(w, "2026_14_ATL_CLE", "2026-12-15 12:54", True, (1.0, 10))
    _game(w, "2026_14_PIT_JAX", "2026-12-14 23:30", False, (0.5, 10))
    out = fg.merge_status(tmp_path, now=dt.datetime(2026, 12, 15, 13, 0))
    summ = json.loads((w / "summary.json").read_text())
    assert summ["graded_game_ids"] == ["2026_14_ATL_CLE", "2026_14_PIT_JAX"]
    assert summ["games_graded_total"] == 2
    st = json.loads((tmp_path / "grades_status.json").read_text())
    wk = st["weeks"][0]
    assert wk["week"] == 14 and wk["winner_right"] == "1/2"
    assert wk["totals"]["floor_hit"] == {"rate": 0.75, "n": 20}
    assert wk["last_graded_at_et"] == "2026-12-15 12:54"
    assert set(wk["games"]) == {"2026_14_ATL_CLE", "2026_14_PIT_JAX"}
    assert out == st


def test_ids_without_game_files_are_kept(tmp_path):
    w = tmp_path / "week13"; w.mkdir()
    (w / "summary.json").write_text(json.dumps(dict(season=2026, week=13, graded_game_ids=["2026_13_A_B"])))
    fg.merge_status(tmp_path)
    assert json.loads((w / "summary.json").read_text())["graded_game_ids"] == ["2026_13_A_B"]


def test_no_betting_fields(tmp_path):
    w = tmp_path / "week14"; w.mkdir()
    _game(w, "2026_14_X_Y", "2026-12-15 12:54", True, (1.0, 3))
    txt = (tmp_path / "grades_status.json").read_text() if fg.merge_status(tmp_path) else ""
    for bad in ("odds", "spread_line", "moneyline", "vegas", "implied"):
        assert bad not in txt


def test_write_game_records(tmp_path):
    import pandas as pd
    G = pd.DataFrame([dict(game_id="2026_14_PIT_JAX", model_version="live-x_r7_post_inactives", pred_winner="JAX", actual_winner="JAX",
                           winner_right=True, margin_abs_err=3.21, total_abs_err=5.0)])
    LL = pd.DataFrame([dict(game_id="2026_14_PIT_JAX", floor_hit=1.0, pred_hit=0.0, within_range=1.0, td_hit=None),
                       dict(game_id="2026_14_PIT_JAX", floor_hit=0.0, pred_hit=1.0, within_range=None, td_hit=None)])
    fg.write_game_records(tmp_path, G, LL, {"2026_14_PIT_JAX": {"kind": "post_inactives"}}, dt.datetime(2026, 12, 14, 23, 30))
    r = json.loads((tmp_path / "games" / "2026_14_PIT_JAX.json").read_text())
    assert r["winner_right"] is True and r["margin_abs_err"] == 3.2 and r["n_lines"] == 2
    assert r["floor_hit"] == {"rate": 0.5, "n": 2} and r["within_range"] == {"rate": 1.0, "n": 1} and r["td_hit"]["n"] == 0
    assert r["graded_at_et"] == "2026-12-14 23:30" and r["source"] == "post_inactives"
