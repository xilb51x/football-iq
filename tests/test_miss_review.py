"""tools/miss_review.py v1.0 (Dec 26 2026): weekly 'why we missed' review, plain code."""
import csv, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import miss_review as M

F = ["game_id", "team", "player", "stat", "floor", "prediction", "ceiling", "actual", "status", "tags", "cause_summary"]


def _week(d, wk, rows):
    p = d / f"week{wk:02d}"; p.mkdir(parents=True, exist_ok=True)
    with open(p / "grades_lines.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, F); w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in F} | {"status": "ok"})


def _rows(n, stat, team, actual, floor=10, pred=20, ceil=30):
    return [dict(game_id=f"g{i}", team=team, player=f"P{i}", stat=stat, floor=floor, prediction=pred, ceiling=ceil, actual=actual(i)) for i in range(n)]


def test_repeat_over_ceiling_is_flagged(tmp_path):
    for wk in (12, 13, 14, 15):
        _week(tmp_path, wk, _rows(10, "rec yds", "BUF", lambda i: 40 if i < 3 else 20) + _rows(10, "receptions", "DEN", lambda i: 20))
    R = M.review(str(tmp_path))
    assert R["week"] == 15 and R["by_stat"]["rec yds"]["above"] == 0.3
    assert any(f["name"] == "rec yds" and f["side"] == "above" for f in R["patterns"])
    assert not any(f["name"] == "receptions" for f in R["patterns"])


def test_two_bad_weeks_is_not_a_pattern(tmp_path):
    for wk, bad in ((13, True), (14, False), (15, True)):
        _week(tmp_path, wk, _rows(10, "rush yds", "KC", lambda i, b=bad: 0 if (b and i < 4) else 20))
    assert M.review(str(tmp_path))["patterns"] == []


def test_biggest_miss_order_and_td_lines_skipped(tmp_path):
    rows = _rows(3, "rec yds", "ATL", lambda i: [35, 90, 20][i]) + [dict(game_id="g9", team="ATL", player="X", stat="anytime TD", floor=0, prediction=0, ceiling=1, actual=2)]
    _week(tmp_path, 16, rows)
    R = M.review(str(tmp_path))
    assert [b["actual"] for b in R["biggest"]] == [90, 35] and R["n_lines"] == 3


def test_legs_by_bucket(tmp_path):
    _week(tmp_path, 16, _rows(2, "completions", "DEN", lambda i: 28))
    legs = [dict(game_id="g0", player="P0", stat="completions", side="under", threshold=28, model_p=0.87),
            dict(game_id="g1", player="P1", stat="completions", side="over", threshold=20, model_p=0.55)]
    R = M.review(str(tmp_path), legs=legs)
    assert R["legs"]["High"] == dict(n=1, hit=0, expected=0.9, hit_rate=0.0) and R["legs"]["Low"]["hit"] == 1
    assert R["leg_misses"][0]["player"] == "P0" and R["leg_misses"][0]["actual"] == 28


def test_cli_writes_files_and_status(tmp_path):
    _week(tmp_path, 15, _rows(10, "rec yds", "BUF", lambda i: 40 if i < 3 else 20))
    (tmp_path / "grades_status.json").write_text(json.dumps({"weeks": []}))
    assert M.main(["--results", str(tmp_path)]) == 0
    assert (tmp_path / "week15" / "MISS_REVIEW.md").read_text().startswith("# Why we missed: Week 15")
    st = json.loads((tmp_path / "grades_status.json").read_text())
    assert st["miss_review"]["week"] == 15 and st["miss_review"]["version"] == M.VERSION == "1.0"
