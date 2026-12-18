"""P1 (Dec 18 2026): gate removal reasons, injured-reserve resolution, dashboard holds, freeze skip list."""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(REPO, "football"))
sys.path.insert(0, os.path.join(REPO, "dashboard"))
sys.path.insert(0, os.path.join(REPO, "football-db"))

import gate_reasons as GR  # noqa: E402
import full_dist as FD  # noqa: E402
import pred_lib as P  # noqa: E402

PULLED = dt.datetime(2026, 12, 17, 9, 0)


def test_reason_groups():
    assert GR.category('Transaction 2026-11-16: "Placed WR Jordan Addison on injured reserve."') == "unresolved transaction"
    assert GR.category("Injury: NFL.com Doubtful, ESPN ['Doubtful']") == "injury report Out/Doubtful/IR"
    assert GR.category("something new") == "other"


def test_ir_placement_resolves_when_rosters_active():
    assert GR.ir_move_resolved("Placed WR Jordan Addison on injured reserve.", "2026-11-16", "Jordan Addison", PULLED)
    assert GR.ir_move_resolved("Designated RB Isiah Pacheco to return from injured reserve.", "2026-12-02", "Isiah Pacheco", PULLED)


def test_ir_resolution_limits():
    # same day as the pull: too fresh
    assert not GR.ir_move_resolved("Placed WR Jordan Addison on injured reserve.", "2026-12-17", "Jordan Addison", PULLED)
    # a release from IR never resolves
    assert not GR.ir_move_resolved("Released WR Jordan Addison from injured reserve.", "2026-11-16", "Jordan Addison", PULLED)
    # not an IR move at all
    assert not GR.ir_move_resolved("Waived WR Jordan Addison.", "2026-11-16", "Jordan Addison", PULLED)
    # another player's trade in the same note does not block this player's IR move
    assert GR.ir_move_resolved("Traded WR Sam Smith. Placed WR Jordan Addison on injured reserve.", "2026-11-16", "Jordan Addison", PULLED)


def test_dashboard_holds_questionable_and_doubtful():
    pub = {"items": [
        {"team": "MIN", "name": "J.Addison", "full": "Jordan Addison", "lines": ["- Jordan Addison: blank, Questionable — wait for inactives"]},
        {"team": "DET", "name": "J.Gibbs", "full": "Jahmyr Gibbs", "lines": ["- Jahmyr Gibbs 62 rush yds (floor 31 / ceiling 98)"]},
        {"team": "NO", "name": "C.Olave", "full": "Chris Olave", "lines": ["- Chris Olave: blank, Doubtful on the injury report"]},
        {"team": "BUF", "name": "K.Shakir", "full": "Khalil Shakir", "lines": ["- Khalil Shakir: blank, receiving yards swing too much"]},
    ]}
    held = FD.held_from_published(pub)
    assert (("MIN", FD.norm_name("Jordan Addison")) in held)
    assert (("NO", FD.norm_name("C.Olave")) in held)
    assert ("DET", FD.norm_name("Jahmyr Gibbs")) not in held
    assert ("BUF", FD.norm_name("Khalil Shakir")) not in held


def test_freeze_skip_list_ignores_blank_lines():
    d = {"items": [
        {"a": "MIN", "h": "NYG", "team": "MIN", "name": "A.Dalton", "full": "Andy Dalton",
         "lines": ["- Andy Dalton: blank, only 1 game with MIN", "- Andy Dalton something unreadable"]},
    ]}
    g, _ = P.parse_game(d, "MIN", "NYG")
    assert g.get("skipped") == ["- Andy Dalton something unreadable"]


def test_freeze_snapshot_has_full_line_set(tmp_path):
    import json
    import pickle
    d = {"items": [
        {"a": "MIN", "h": "NYG", "game": "8:15 PM ET | Minnesota Vikings at New York Giants", "team": "MIN", "name": "J.Addison", "full": "Jordan Addison",
         "lines": ["- Jordan Addison 61 rec yds", "- Jordan Addison: blank, Questionable — wait for inactives"]},
        {"a": "MIN", "h": "NYG", "team": "MIN", "name": None, "full": "Minnesota Vikings", "lines": [],
         "td": ["- Jordan Addison anytime TD (41%)"]},
        {"a": "DAL", "h": "PHI", "team": "DAL", "name": "C.Lamb", "full": "CeeDee Lamb", "lines": ["- CeeDee Lamb 80 rec yds"]},
    ]}
    pub = tmp_path / "PUBLISHED.json"
    pub.write_text(json.dumps(d))
    (tmp_path / "WHY.json").write_text(json.dumps({"records": [{"away": "MIN", "home": "NYG", "stat": "rec yds"},
                                                               {"away": "DAL", "home": "PHI"}]}))
    (tmp_path / "LINE_MATH.json").write_text(json.dumps({"lines": [{"game": "8:15 PM ET | Minnesota Vikings at New York Giants", "pred": 61},
                                                                   {"game": "1:00 PM ET | Dallas Cowboys at Philadelphia Eagles", "pred": 80}]}))
    with open(tmp_path / "US.pkl", "wb") as f:
        pickle.dump({"etd": {("MIN", "J.Addison"): 0.5, ("NYG", "M.Nabers"): 0.6, ("DAL", "C.Lamb"): 0.7}}, f)
    s = P.freeze_snapshot(str(pub), d, "MIN", "NYG")
    assert sum(len(x["lines"]) + len(x["td"]) for x in s["published"]) == 3
    assert {x["team"] for x in s["anytime_td_all"]} == {"MIN", "NYG"}
    assert len(s["why"]) == 1 and len(s["line_math"]) == 1
