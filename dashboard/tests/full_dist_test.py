#!/usr/bin/env python3
"""Tests for dashboard/full_dist.py: parse frozen-run VOLUME_ALL, etd, merge without changing published lines."""
import math, os, pickle, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import full_dist as F

VOL = """# VOLUME — ALL GAMES

## MIN @ SF — projected MIN 18.8 – SF 27.6 (SF by 8.8)

**MIN** (TRAIL)

| Player | Stat | Floor | Median | Ceiling | n | Method used | Method a (20/50/80) | Method b (mean±0.84sd) | Key driver |
|---|---|---|---|---|---|---|---|---|---|
| Aaron Jones | rush yds | 12 | 27 | 42 | 9 | b | 13/24/51 | 14/30/46 | carries |
| Aaron Jones | rec yds | 1 | 11 | 21 | 9 | b | 0/4/22 | 1/12/22 | targets |
| Justin Jefferson | rec yds | 53 | 72 | 91 | 7 | b | 52/66/88 | 56/76/95 | targets |

**SF** (LEAD)

| Player | Stat | Floor | Median | Ceiling | n | Method used | Method a (20/50/80) | Method b (mean±0.84sd) | Key driver |
|---|---|---|---|---|---|---|---|---|---|
| B.Purdy | pass yds | 201 | 255 | 308 | 9 | b | 196/243/269 | 201/255/308 | att |
| Christian McCaffrey | rush yds | 25 | 50 | 90 | 9 | b | 20/48/88 | 25/50/90 | carries |
"""

class TestFullDist(unittest.TestCase):
    def test_parse_volume_all(self):
        rows = F.parse_volume_all(VOL)
        self.assertEqual(len(rows), 5)
        aj = next(r for r in rows if r["player_raw"] == "Aaron Jones" and r["stat"] == "rec yds")
        self.assertEqual(aj["team"], "MIN")
        self.assertEqual(aj["away"], "MIN")
        self.assertEqual(aj["home"], "SF")
        # Fix C: VOLUME_ALL's 20th/80th band (1 / 11 / 21) is widened to the 10th/90th the published lines use
        self.assertEqual((aj["floor"], aj["prediction"], aj["ceiling"]), (0, 11.0, 26))
        self.assertEqual(next(r for r in rows if r["player_raw"] == "B.Purdy")["team"], "SF")

    def test_band_p10_p90(self):
        # yards: median 50, 20/80 band 25..90 -> 10/90 = 50 -/+ 1.2816 x (25 / 0.84, 40 / 0.84)
        self.assertEqual(F.band_p10_p90("rush yds", 25.0, 50.0, 90.0), (12, 111))
        # counts keep 0.1 precision; a floor already at 0 stays 0
        self.assertEqual(F.band_p10_p90("receptions", 1.6, 3.0, 4.3), (0.9, 5.0))
        self.assertEqual(F.band_p10_p90("rush att", 0.0, 3.1, 5.2), (0.0, 6.3))

    def test_p_td(self):
        self.assertAlmostEqual(F.p_td(0), 0.0)
        self.assertAlmostEqual(F.p_td(math.log(2)), 0.5, places=6)
        self.assertGreater(F.p_td(1.166), 0.68)
        self.assertLess(F.p_td(0.441), 0.40)

    def test_name_map_and_etd(self):
        names = F.name_map_from_published({"items": [
            {"team": "SF", "name": "B.Purdy", "full": "Brock Purdy"},
            {"team": "MIN", "name": "Aaron Jones", "full": "Aaron Jones"},
        ]})
        self.assertEqual(F.resolve_player("SF", "B.Purdy", names), "Brock Purdy")
        us = {"etd": {("SF", "Christian McCaffrey"): 1.166, ("MIN", "Justin Jefferson"): 0.441}}
        etd = F.etd_map(us)
        self.assertIn(("SF", F.norm_name("Christian McCaffrey")), etd)

    def test_merge_keeps_published_numbers(self):
        published = {"line_id": "pub-1", "game_id": "2026_11_MIN_SF", "team": "MIN",
                     "player": "Aaron Jones", "stat": "rush yds", "floor": 15, "prediction": 30, "ceiling": 60,
                     "td_prob": None, "lower_prob": True}
        dist = {"lines": [
            {"line_id": "d1", "game_id": "2026_11_MIN_SF", "team": "MIN", "player": "Aaron Jones",
             "stat": "rush yds", "floor": 12, "prediction": 27, "ceiling": 42, "td_prob": None},
            {"line_id": "d2", "game_id": "2026_11_MIN_SF", "team": "MIN", "player": "Aaron Jones",
             "stat": "rec yds", "floor": 1, "prediction": 11, "ceiling": 21, "td_prob": None},
            {"line_id": "d3", "game_id": "2026_11_MIN_SF", "team": "MIN", "player": "Justin Jefferson",
             "stat": "anytime TD", "floor": None, "prediction": None, "ceiling": None, "td_prob": 0.357},
        ]}
        slate = {"lines": [dict(published)]}
        F.merge_full_dist(slate, dist)
        rush = next(l for l in slate["lines"] if l["stat"] == "rush yds")
        self.assertEqual(rush["prediction"], 30)
        self.assertEqual(rush["line_id"], "pub-1")
        rec = next(l for l in slate["lines"] if l["stat"] == "rec yds")
        self.assertEqual(rec["prediction"], 11)
        atd = next(l for l in slate["lines"] if l["stat"] == "anytime TD")
        self.assertEqual(atd["td_prob"], 0.357)
        self.assertEqual(slate["full_dist_added"], 2)

    def test_build_from_artifact_dirs(self):
        with tempfile.TemporaryDirectory() as td:
            week = os.path.join(td, "football", "week11")
            os.makedirs(week)
            open(os.path.join(week, "VOLUME_ALL.md"), "w").write(VOL)
            json_pub = os.path.join(week, "PUBLISHED.json")
            import json
            json.dump({"items": [{"team": "SF", "name": "B.Purdy", "full": "Brock Purdy",
                                   "a": "MIN", "h": "SF"}]}, open(json_pub, "w"))
            us = {"etd": {("SF", "Christian McCaffrey"): 1.166, ("MIN", "Aaron Jones"): 0.390,
                          ("MIN", "Justin Jefferson"): 0.441, ("SF", "B.Purdy"): 0.116}}
            pickle.dump(us, open(os.path.join(td, "football", "US.pkl"), "wb"))
            dist = F.build_full_dist(2026, 11, os.path.join(td, "football"), os.path.join(td, "missing"))
            players = {(l["team"], l["player"], l["stat"]) for l in dist["lines"]}
            self.assertIn(("SF", "Brock Purdy", "pass yds"), players)
            self.assertIn(("MIN", "Aaron Jones", "rec yds"), players)
            self.assertIn(("MIN", "Aaron Jones", "anytime TD"), players)
            cmc = next(l for l in dist["lines"] if l["player"] == "Christian McCaffrey" and l["stat"] == "anytime TD")
            self.assertGreater(cmc["td_prob"], 0.65)
            self.assertLess(cmc["td_prob"], 0.72)
            jj = next(l for l in dist["lines"] if l["player"] == "Justin Jefferson" and l["stat"] == "anytime TD")
            self.assertLess(jj["td_prob"], 0.5)  # the No side is the strong pick

    def test_td_lines_get_a_display_only_range(self):
        import json
        e = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "tests", "fixtures", "etd_why_v2_taylor_w11.json")))
        with tempfile.TemporaryDirectory() as td:
            week = os.path.join(td, "football", "week11")
            os.makedirs(week)
            open(os.path.join(week, "VOLUME_ALL.md"), "w").write(VOL)
            json.dump({"items": []}, open(os.path.join(week, "PUBLISHED.json"), "w"))
            etd = -math.log(1 - e["v2"]["p"])
            us = {"etd": {("SF", "Christian McCaffrey"): etd}, "etd_why": {("SF", "Christian McCaffrey"): dict(e, etd=etd)}}
            pickle.dump(us, open(os.path.join(td, "football", "US.pkl"), "wb"))
            dist = F.build_full_dist(2026, 11, os.path.join(td, "football"), os.path.join(td, "missing"), total_sd=13.7)
            cmc = next(l for l in dist["lines"] if l["player"] == "Christian McCaffrey" and l["stat"] == "anytime TD")
            self.assertEqual(cmc["band"], "p10_p90")
            self.assertLess(cmc["td_floor"], cmc["td_prob"])
            self.assertGreater(cmc["td_ceiling"], cmc["td_prob"])
            self.assertEqual((cmc["floor"], cmc["prediction"], cmc["ceiling"]), (None, None, None))   # no stat-line range, grading unchanged
            self.assertAlmostEqual(cmc["td_prob"], round(e["v2"]["p"], 4), places=3)
            self.assertIn("Range", (cmc.get("why") or {}).get("text", "Range"))

    def test_blanked_player_is_not_sendable(self):
        published = {"line_id": "pub-1", "game_id": "2026_11_MIN_SF", "team": "MIN",
                     "player": "Aaron Jones", "stat": "receptions", "floor": 1, "prediction": 2, "ceiling": 4}
        dist = {"season": 2026, "week": 11, "lines": [
            {"line_id": "2026_11_MIN_SF|dist|MIN|aaron-jones|rec yds", "game_id": "2026_11_MIN_SF",
             "team": "MIN", "player": "Aaron Jones", "stat": "rec yds", "floor": 1, "prediction": 11, "ceiling": 21},
            {"line_id": "2026_11_MIN_SF|dist|MIN|kirk-cousins|pass yds", "game_id": "2026_11_MIN_SF",
             "team": "MIN", "player": "Kirk Cousins", "stat": "pass yds", "floor": 172, "prediction": 244, "ceiling": 315},
        ]}
        slate = {"season": 2026, "week": 11, "lines": [published]}
        F.merge_full_dist(slate, dist)
        aj = next(l for l in slate["lines"] if l["stat"] == "rec yds")
        self.assertTrue(aj["sendable"])
        self.assertFalse(aj["role_uncertain"])
        kc = next(l for l in slate["lines"] if l["player"] == "Kirk Cousins")
        self.assertFalse(kc["sendable"])
        self.assertTrue(kc["role_uncertain"])

    def test_us_near_stays_in_run_folder(self):
        with tempfile.TemporaryDirectory() as td:
            parent, run = os.path.join(td, "root"), os.path.join(td, "root", "build")
            os.makedirs(run)
            pickle.dump({"etd": {}}, open(os.path.join(parent, "US.pkl"), "wb"))
            self.assertIsNone(F._us_near(run))
            pickle.dump({"etd": {}}, open(os.path.join(run, "US.pkl"), "wb"))
            self.assertEqual(F._us_near(run), os.path.join(run, "US.pkl"))

if __name__ == "__main__":
    unittest.main()
