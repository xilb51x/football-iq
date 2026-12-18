#!/usr/bin/env python3
"""P2 item 6 (Dec 18 2026): team lines and game props in slate.json (dashboard/export_slate.py v1.0 team lines)."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "football"))
import export_slate as E  # noqa: E402
import plain_words as PW  # noqa: E402

LINES = [
    {"team": "SF", "player": None, "stat": "team sacks", "floor": 1, "prediction": 3, "ceiling": 5},
    {"team": "SF", "player": None, "stat": "team points", "floor": 17, "prediction": 26, "ceiling": 35},
    {"team": "MIN", "player": None, "stat": "team total yards", "floor": 260, "prediction": 330, "ceiling": 400},
    {"team": "MIN", "player": None, "stat": "team FGs", "floor": 0, "prediction": 2, "ceiling": 3},
    {"team": "SF", "player": "Brock Purdy", "stat": "pass yds", "floor": 200, "prediction": 250, "ceiling": 300},
    {"team": None, "player": None, "stat": "game total", "floor": 38, "prediction": 46, "ceiling": 54},
]


class TestTeamLines(unittest.TestCase):
    def test_only_team_stats_in_fixed_order(self):
        tl = E.team_lines_from(LINES)
        self.assertEqual([(x["team"], x["stat"]) for x in tl],
                         [("MIN", "team FGs"), ("MIN", "team total yards"), ("SF", "team points"), ("SF", "team sacks")])
        self.assertEqual(tl[2]["prediction"], 26)

    def test_why_fallback_is_plain_and_counted_as_unmatched(self):
        games = {"g": {"away": "MIN", "home": "SF", "team_lines": E.team_lines_from(LINES)}}
        n = E.attach_team_why(games, [])
        self.assertEqual(n, 0)
        for tl in games["g"]["team_lines"]:
            txt = tl["why"]["text"]
            self.assertIn(tl["team"], txt)
            self.assertIn("10th and 90th percentile", txt)
            self.assertEqual(PW.find_leaks(txt), [], txt)

    def test_why_never_uses_a_record_with_other_numbers(self):
        games = {"g": {"away": "MIN", "home": "SF", "team_lines": E.team_lines_from(LINES)}}
        stale = {"kind": "player", "team": "SF", "stat": "team points", "away": "MIN", "home": "SF",
                 "prediction": 31, "floor": {"value": 22}, "ceiling": {"value": 40}}
        n = E.attach_team_why(games, [stale])
        self.assertEqual(n, 0)
        pts = next(x for x in games["g"]["team_lines"] if x["stat"] == "team points")
        self.assertIn("prediction 26", pts["why"]["text"])

    def test_leaky_build_writeup_is_held_back(self):
        games = {"g": {"away": "MIN", "home": "SF", "team_lines": E.team_lines_from(LINES)}}
        rec = {"kind": "player", "team": "SF", "stat": "team points", "away": "MIN", "home": "SF",
               "prediction": 26, "floor": {"value": 17}, "ceiling": {"value": 35}}
        import explain as EX
        orig = EX.slim_text
        EX.slim_text = lambda r: "SF: team points. Set by opp_points_allowed in the R21 layer."
        try:
            n = E.attach_team_why(games, [rec])
        finally:
            EX.slim_text = orig
        self.assertEqual(n, 0)
        pts = next(x for x in games["g"]["team_lines"] if x["stat"] == "team points")
        self.assertEqual(PW.find_leaks(pts["why"]["text"]), [])
        self.assertTrue(any(b == "team points" for _, b, _, _ in E.LAST_LEAKS))

    def test_field_goals_label_is_plain(self):
        games = {"g": {"away": "MIN", "home": "SF", "team_lines": E.team_lines_from(LINES)}}
        E.attach_team_why(games, [])
        fg = next(x for x in games["g"]["team_lines"] if x["stat"] == "team FGs")
        self.assertIn("MIN field goals:", fg["why"]["text"])
        self.assertNotIn("fgs", fg["why"]["text"].lower())

    def test_no_market_words_in_team_line_keys(self):
        games = {"g": {"away": "MIN", "home": "SF", "team_lines": E.team_lines_from(LINES)}}
        E.attach_team_why(games, [])
        for tl in games["g"]["team_lines"]:
            self.assertFalse([k for k in tl if E.banned(k)])


if __name__ == "__main__":
    unittest.main()
