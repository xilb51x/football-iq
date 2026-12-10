#!/usr/bin/env python3
"""Unit tests for dashboard/game_bets.py (model-only game markets)."""
import math, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import game_bets as G

class TestGameBets(unittest.TestCase):
    def setUp(self):
        self.g = {"game_id": "2026_11_MIN_SF", "away": "MIN", "home": "SF",
                  "winner": "SF", "margin": 6.5, "total_pts": 45.0, "p_win": 0.685}

    def test_phi_symmetry(self):
        self.assertAlmostEqual(G.phi(0), 0.5)
        self.assertAlmostEqual(G.phi(1) + G.phi(-1), 1.0, places=12)

    def test_game_winner_uses_slate_p_win(self):
        bets = G.make_game_bets(self.g)
        ml = {b["team"]: b for b in bets if b["stat"] == "game winner"}
        self.assertEqual(set(ml), {"SF", "MIN"})
        self.assertEqual(ml["SF"]["model_p"], 0.685)
        self.assertEqual(ml["MIN"]["model_p"], 0.315)
        self.assertEqual(ml["SF"]["threshold"], 1)
        self.assertEqual(ml["SF"]["side"], "over")
        self.assertTrue(ml["SF"]["line_id"].startswith("2026_11_MIN_SF|game|"))

    def test_spread_at_model_margin_is_even(self):
        bets = G.make_game_bets(self.g)
        mid = [b for b in bets if b["stat"] == "spread" and b["threshold"] == 6.5]
        self.assertEqual({b["side"] for b in mid}, {"over", "under"})
        self.assertTrue(all(b["team"] == b["player"] == "SF" for b in mid))
        fav = next(b for b in mid if b["side"] == "over")
        dog = next(b for b in mid if b["side"] == "under")
        self.assertEqual(fav["label"], "SF -6.5")
        self.assertEqual(dog["label"], "MIN +6.5")
        self.assertAlmostEqual(fav["model_p"], 0.5, places=3)
        self.assertAlmostEqual(dog["model_p"], 0.5, places=3)
        self.assertIn("|6.5", fav["line_id"])

    def test_spread_grid_covers_both_teams_within_10(self):
        fav, dog = G.spread_grid(6.5)
        self.assertEqual(fav[0], 0.5); self.assertEqual(fav[-1], 16.5)
        self.assertEqual(dog, [0.5, 1.5, 2.5, 3.5])
        bets = G.make_game_bets(self.g)
        th = sorted({b["threshold"] for b in bets if b["stat"] == "spread" and b["team"] == "SF"})
        self.assertEqual(th, fav)
        overs = {b["threshold"]: b["model_p"] for b in bets if b["stat"] == "spread" and b["side"] == "over" and b["team"] == "SF"}
        self.assertGreater(overs[4.5], overs[8.5])
        d = next(b for b in bets if b["stat"] == "spread" and b["team"] == "MIN" and b["side"] == "over" and b["threshold"] == 2.5)
        self.assertEqual(d["label"], "MIN -2.5")
        self.assertAlmostEqual(d["model_p"], round(G.phi((-2.5 - 6.5) / 13.5), 4), places=4)
        self.assertTrue(d["line_id"].endswith("|game|spread|MIN|over|2.5"))

    def test_margin_zero_gets_spreads_both_sides(self):
        g = {"game_id": "2026_14_HOU_WAS", "away": "HOU", "home": "WAS", "winner": "WAS", "margin": 0, "total_pts": 46, "p_win": 0.5}
        bets = [b for b in G.make_game_bets(g) if b["stat"] == "spread"]
        self.assertEqual({b["team"] for b in bets}, {"WAS", "HOU"})
        was = {b["threshold"]: b["model_p"] for b in bets if b["team"] == "WAS" and b["side"] == "over"}
        hou = {b["threshold"]: b["model_p"] for b in bets if b["team"] == "HOU" and b["side"] == "over"}
        self.assertEqual(sorted(was), sorted(hou))
        self.assertAlmostEqual(was[3.5], hou[3.5], places=4)

    def test_listed_strikes_are_added_as_thresholds(self):
        listed = {"total": [30.5, 44.5, 70.5], "fav": [20.5], "dog": [13.5]}
        bets = G.make_game_bets(self.g, listed=listed)
        tot = {b["threshold"] for b in bets if b["stat"] == "total pts"}
        self.assertTrue({31, 45, 71} <= tot)
        self.assertIn(20.5, {b["threshold"] for b in bets if b["stat"] == "spread" and b["team"] == "SF"})
        self.assertIn(13.5, {b["threshold"] for b in bets if b["stat"] == "spread" and b["team"] == "MIN"})
        o = next(b for b in bets if b["stat"] == "total pts" and b["threshold"] == 45 and b["side"] == "over")
        self.assertEqual(o["label"], "Over 44.5")

    def test_per_game_total_sd_moves_with_football_inputs(self):
        lo, _ = G.game_total_sd(13.91, 38, 7, dome=False, wind_mph=5)
        hi, st = G.game_total_sd(13.91, 54, 1, dome=False, wind_mph=20)
        self.assertLess(lo, 13.91); self.assertGreater(hi, lo)
        self.assertTrue(st["shipped"]); self.assertAlmostEqual(st["sd"], round(13.91 * st["factor"], 2), places=1)
        calm, _ = G.game_total_sd(13.91, 54, 1, dome=False, wind_mph=5)
        self.assertGreater(hi, calm)   # wind 15+ widens
        domed, _ = G.game_total_sd(13.91, 54, 1, dome=True, wind_mph=25)
        self.assertLess(domed, hi)     # wind ignored indoors

    def test_canon_thr_normalizes_whole_numbers(self):
        self.assertEqual(G.canon_thr(7), "7")
        self.assertEqual(G.canon_thr(7.0), "7")
        self.assertEqual(G.canon_thr("7.0"), "7")
        self.assertEqual(G.canon_thr(6.5), "6.5")
        a = G._bet("g", "spread", "SF", "over", 7.0, 0.5, "SF -7")
        b = G._bet("g", "spread", "SF", "over", 7, 0.5, "SF -7")
        self.assertEqual(a["line_id"], b["line_id"])
        self.assertTrue(a["line_id"].endswith("|7"))

    def test_totals_are_whole_numbers_plus_minus_10(self):
        bets = G.make_game_bets(self.g)
        overs = [b for b in bets if b["stat"] == "total pts" and b["side"] == "over"]
        th = [b["threshold"] for b in overs]
        self.assertEqual(th, list(range(35, 56)))
        mid = next(b for b in overs if b["threshold"] == 45)
        self.assertGreater(mid["model_p"], 0.45)
        self.assertLess(mid["model_p"], 0.55)
        self.assertGreater(overs[0]["model_p"], overs[-1]["model_p"])

    def test_no_bets_without_projection(self):
        self.assertEqual(G.make_game_bets({"game_id": "x", "away": "A", "home": "B"}), [])

    def test_keys_are_not_market_column_names(self):
        sys.path.insert(0, os.path.join(HERE, "..", "..", "football-db"))
        from no_market_guard import banned
        bets = G.make_game_bets(self.g)
        for b in bets:
            for k in b:
                self.assertFalse(banned(k), k)

    def test_attach(self):
        games = {"g": dict(self.g)}
        flat = G.attach_game_bets(games, 13.91, 33, ctx={"g": {"dome": False, "wind_mph": 8}})
        self.assertEqual(games["g"]["bets"], flat)
        # 2 game-winner + (17 fav + 4 dog) spread strikes x 2 sides + 21 totals x 2 sides = 86
        self.assertEqual(len(flat), 86)
        self.assertEqual(games["g"]["margin_sd"], 13.5)
        self.assertNotEqual(games["g"]["total_sd"], 13.91)
        self.assertEqual(games["g"]["sd_math"]["level_n"], 33)

    def test_total_sd_fallback_without_db(self):
        sd, n = G.total_sd_from_grades(None, 2026, 11)
        # con.execute will fail on None -> default
        # actually we need a dummy; the function tries con.execute and excepts
        self.assertEqual(sd, G.TOTAL_SD_DEFAULT)

if __name__ == "__main__":
    # total_sd_from_grades(None) - patch: it will throw AttributeError on None.execute, caught, returns default
    unittest.main()
