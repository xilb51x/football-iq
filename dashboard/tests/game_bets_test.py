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
        sp = {b["team"]: b for b in bets if b["stat"] == "spread"}
        self.assertEqual(sp["SF"]["threshold"], 6.5)
        self.assertEqual(sp["MIN"]["threshold"], 6.5)
        self.assertEqual(sp["SF"]["label"], "SF -6.5")
        self.assertEqual(sp["MIN"]["label"], "MIN +6.5")
        self.assertAlmostEqual(sp["SF"]["model_p"], 0.5, places=3)
        self.assertAlmostEqual(sp["MIN"]["model_p"], 0.5, places=3)

    def test_totals_are_whole_numbers_around_model_total(self):
        bets = G.make_game_bets(self.g)
        overs = [b for b in bets if b["stat"] == "total pts" and b["side"] == "over"]
        th = [b["threshold"] for b in overs]
        self.assertEqual(th, [43, 44, 45, 46, 47])
        mid = next(b for b in overs if b["threshold"] == 45)
        self.assertGreater(mid["model_p"], 0.45)
        self.assertLess(mid["model_p"], 0.55)
        # farther overs are less likely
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
        flat = G.attach_game_bets(games)
        self.assertEqual(games["g"]["bets"], flat)
        self.assertEqual(len(flat), 14)

    def test_total_sd_fallback_without_db(self):
        sd, n = G.total_sd_from_grades(None, 2026, 11)
        # con.execute will fail on None -> default
        # actually we need a dummy; the function tries con.execute and excepts
        self.assertEqual(sd, G.TOTAL_SD_DEFAULT)

if __name__ == "__main__":
    # total_sd_from_grades(None) - patch: it will throw AttributeError on None.execute, caught, returns default
    unittest.main()
