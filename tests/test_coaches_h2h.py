"""Stage 2.4 / 2.5: OC/DC play-caller tenure and same-personnel H2H."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "football"))

import coaches as CO  # noqa: E402
import personnel_h2h as H2H  # noqa: E402
import metric_layer as ML  # noqa: E402


def test_table_has_all_32_teams_and_no_betting_columns():
    path = ROOT / "football" / "data" / "coaches_2026.csv"
    header = path.read_text().splitlines()[0]
    assert CO.BAN.search(header) is None
    tab = CO.load_table(path)
    teams = {t for (t, s) in tab if s == 2026}
    assert len(teams) == 32
    assert "CAR" in teams and "TB" in teams
    # mid-season changes are stored as extra week-ranged rows, not a second team
    assert len(tab[("CAR", 2026)]) == 2
    assert len(tab[("ARI", 2026)]) == 2
    header_cols = header.split(",")
    assert "week_from" in header_cols and "week_to" in header_cols


def test_car_tb_play_caller_tenure_week12():
    tab = CO.load_table()
    car = CO.staff_for(tab, "CAR", 2026, week=12)
    tb = CO.staff_for(tab, "TB", 2026, week=12)
    assert car["oc"] == "Brad Idzik" and car["dc"] == "Todd Wash"
    assert car["off_play_caller"] == "Brad Idzik" and car["def_play_caller"] == "Todd Wash"
    assert tb["oc"] == "Zac Robinson"
    assert tb["def_play_caller"] == "Todd Bowles" and tb["def_play_caller_role"] == "HC"
    # seasons including 2026
    assert CO.tenure(car["off_pc_since"], 2026) == 3
    assert CO.tenure(car["def_pc_since"], 2026) == 1
    assert CO.tenure(tb["off_pc_since"], 2026) == 1
    assert CO.tenure(tb["def_pc_since"], 2026) == 8  # defensive play-caller since 2019
    assert CO.tenure(tb["hc_since"], 2026) == 5     # HC only since 2022 — F2 is no longer HC-only

    # CAR@TB: CAR's offensive PC vs TB's defensive PC
    feat = CO.feature_pair(tab, "CAR", "TB", 2026, week=12)
    assert feat["off_play_caller"] == "Brad Idzik" and feat["off_pc_ten_raw"] == 3
    assert feat["def_play_caller_opp"] == "Todd Bowles" and feat["opp_dc_ten_raw"] == 8
    assert feat["hc_ten"] == pytest.approx(math.log1p(3))
    assert feat["opp_hc_ten"] == pytest.approx(math.log1p(8))
    # the reverse side (TB offense vs CAR defense)
    rev = CO.feature_pair(tab, "TB", "CAR", 2026, week=12)
    assert rev["off_play_caller"] == "Zac Robinson" and rev["off_pc_ten_raw"] == 1
    assert rev["def_play_caller_opp"] == "Todd Wash" and rev["opp_dc_ten_raw"] == 1


def test_hc_fallback_when_team_or_season_missing():
    tab = CO.load_table()
    assert CO.staff_for(tab, "CAR", 2021) is None  # table is 2026-only
    fb = CO.play_caller_tenure(tab, "CAR", 2021, "off", hc_tenure_fallback=4)
    assert fb["source"] == "hc_fallback" and fb["tenure"] == 4
    assert CO.play_caller_tenure({}, "XX", 2026, "def") is None
    feat = CO.feature_pair({}, "CAR", "TB", 2026, hc_ten=3, opp_hc_ten=5)
    assert feat["hc_ten"] == pytest.approx(math.log1p(3))
    assert feat["opp_hc_ten"] == pytest.approx(math.log1p(5))
    assert feat["off_source"] == "hc_fallback"


def test_same_personnel_h2h_weights_qb_coach_and_ol():
    # two prior meetings: one with fully matching personnel (weight 4), one with none (weight 1)
    events = [
        dict(gsis="P1", opp="TB", gkey=202507, r=0.40, qb_id="QB1", coach="Coach A",
             ol_key=frozenset({"OL1", "OL2", "OL3", "OL4", "OL5"})),
        dict(gsis="P1", opp="TB", gkey=202407, r=-0.20, qb_id="QB2", coach="Coach B",
             ol_key=frozenset({"X1", "X2", "X3", "X4", "X5"})),
    ]
    query = [dict(gsis="P1", opp="TB", gkey=202612, qb_id="QB1", coach="Coach A",
                  ol_key=frozenset({"OL1", "OL2", "OL3", "OL4", "OL5"}))]
    # num = 4*0.40 + 1*(-0.20) = 1.40; den = 4+1=5; 1.40/(5+4)=1.40/9
    got = H2H.h2h_weighted(events, query, k=4.0)
    assert got[0] == pytest.approx(1.40 / 9.0)
    # unweighted (all weight 1) would be (0.40-0.20)/(2+4)=0.20/6 — the match boosts the recent game
    unweighted = (0.40 + -0.20) / (2 + 4)
    assert got[0] > unweighted
    # no look-ahead: a later event is ignored
    events_future = events + [dict(gsis="P1", opp="TB", gkey=202612, r=9.0, qb_id="QB1",
                                   coach="Coach A", ol_key=query[0]["ol_key"])]
    assert H2H.h2h_weighted(events_future, query, k=4.0)[0] == pytest.approx(got[0])
    # small sample shrinks toward 0
    one = H2H.h2h_weighted([events[0]], query, k=4.0)[0]
    assert one == pytest.approx(4 * 0.40 / (4 + 4))
    assert abs(one) < abs(events[0]["r"])
    # unknown personnel still returns a defined 0 when there is no history
    assert H2H.h2h_weighted([], query, k=4.0)[0] == 0.0
    assert H2H.meeting_weight(True, True, 0.8) == 4.0
    assert H2H.meeting_weight(False, False, 0.4) == 1.0
    assert H2H.ol_overlap({"A", "B", "C", "D", "E"}, {"A", "B", "C", "D", "X"}) == pytest.approx(0.8)


def test_metric_layer_sources_mention_play_callers_and_same_personnel():
    m = ML.METRIC_BY_ID["play_caller_tenure"]
    assert "offensive play-caller" in m["source"] and "defensive play-caller" in m["source"]
    assert "falls back" in m["source"].lower() or "fallback" in m["source"].lower()
    h = ML.METRIC_BY_ID["h2h"]
    assert "qb" in h["source"].lower() and "coach" in h["source"].lower() and "OL" in h["source"]
    # caps unchanged; no new overlap controls
    assert ML.CAP == pytest.approx(0.10) and ML.SHARED_CAP == pytest.approx(0.25)



def test_car_dc_evero_week5_vs_wash_week12_no_midseason_leak():
    """CAR interim DC Todd Wash (named 2026-10-30, after Week 8) must not apply to Week 5."""
    tab = CO.load_table()
    w5 = CO.staff_for(tab, "CAR", 2026, week=5)
    w8 = CO.staff_for(tab, "CAR", 2026, week=8)
    w9 = CO.staff_for(tab, "CAR", 2026, week=9)
    w12 = CO.staff_for(tab, "CAR", 2026, week=12)
    assert w5["dc"] == "Ejiro Evero" and w5["def_play_caller"] == "Ejiro Evero"
    assert w8["def_play_caller"] == "Ejiro Evero"
    assert w9["def_play_caller"] == "Todd Wash" and w12["def_play_caller"] == "Todd Wash"
    # tenure: Evero since 2023 -> 4 seasons in 2026; Wash since 2026 -> 1
    assert CO.tenure(w5["def_pc_since"], 2026) == 4
    assert CO.tenure(w12["def_pc_since"], 2026) == 1
    # feature_pair at W5 uses Evero on the defensive side; W12 uses Wash
    f5 = CO.feature_pair(tab, "TB", "CAR", 2026, week=5)
    f12 = CO.feature_pair(tab, "TB", "CAR", 2026, week=12)
    assert f5["def_play_caller_opp"] == "Ejiro Evero" and f5["opp_dc_ten_raw"] == 4
    assert f12["def_play_caller_opp"] == "Todd Wash" and f12["opp_dc_ten_raw"] == 1
    # gkey path agrees (2026 week 5 == 202605)
    assert CO.staff_for(tab, "CAR", None, gkey=202605)["def_play_caller"] == "Ejiro Evero"
    assert CO.staff_for(tab, "CAR", None, gkey=202612)["def_play_caller"] == "Todd Wash"
    # ARI: Rallis weeks 1-11 (fired 2026-11-23 after Week 11), Austin from Week 12
    assert CO.staff_for(tab, "ARI", 2026, week=11)["dc"] == "Nick Rallis"
    assert CO.staff_for(tab, "ARI", 2026, week=12)["dc"] == "Teryl Austin"
    # r21 must pass week into feature_pair
    src = (ROOT / "backtest" / "r21" / "r21_bt.py").read_text()
    assert "feature_pair(_COACH_TAB, t, o, s, week=w" in src


def test_query_ol_ignores_current_game_snaps():
    """Query OL must use the previous game (or pre-kickoff depth chart), never this game's snaps."""
    prev = frozenset({"OL1", "OL2", "OL3", "OL4", "OL5"})
    curr = frozenset({"LEAK", "OL2", "OL3", "OL4", "OL5"})
    ol_sets = {("CAR", 202611): prev, ("CAR", 202612): curr}
    q = H2H.ol_set_for_query(ol_sets, "CAR", 202612)
    assert q == prev
    assert "LEAK" not in q
    # a pre-kickoff depth-chart set wins over any snap list
    pre = frozenset({"DC1", "DC2", "DC3", "DC4", "DC5"})
    assert H2H.ol_set_for_query(ol_sets, "CAR", 202612, depth_set=pre) == pre
    # no earlier game and no depth chart -> empty (neutral), still not current snaps
    assert H2H.ol_set_for_query({("CAR", 202612): curr}, "CAR", 202612) == frozenset()
    # completed historical events may keep that game's own snaps
    assert H2H.ol_set_for_event(ol_sets, "CAR", 202612) == curr
    assert H2H.ol_set_for_event(ol_sets, "CAR", 202611) == prev
    src = (ROOT / "backtest" / "r21" / "r21_bt.py").read_text()
    assert "ol_set_for_query" in src and "ol_key_q" in src
    assert "ol_set_for_event" in src
