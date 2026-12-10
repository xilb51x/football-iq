#!/usr/bin/env python3
"""FIB-33: listed Kalshi strike VALUES only (no prices) mapped onto slate games."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import kalshi_game_strikes as K

G = [{"game_id": "2026_14_HOU_WAS", "kickoff_et": "2026-12-13T13:00:00", "away": "HOU", "home": "WAS", "winner": "WAS"},
     {"game_id": "2026_14_LA_SF", "kickoff_et": "2026-12-13T16:25:00", "away": "LA", "home": "SF", "winner": "SF"}]
TOT = [{"event_ticker": "KXNFLTOTAL-26DEC13HOUWAS", "ticker": "KXNFLTOTAL-26DEC13HOUWAS-45", "strike_type": "greater", "floor_strike": 44.5, "yes_ask_dollars": "0.51"},
       {"event_ticker": "KXNFLTOTAL-26DEC13LARSF", "ticker": "KXNFLTOTAL-26DEC13LARSF-50", "strike_type": "greater", "floor_strike": 49.5},
       {"event_ticker": "KXNFLTOTAL-26DEC20XXYY", "ticker": "x", "strike_type": "greater", "floor_strike": 40.5}]
SPR = [{"event_ticker": "KXNFLSPREAD-26DEC13HOUWAS", "ticker": "KXNFLSPREAD-26DEC13HOUWAS-WAS8", "strike_type": "greater", "floor_strike": 7.5},
       {"event_ticker": "KXNFLSPREAD-26DEC13HOUWAS", "ticker": "KXNFLSPREAD-26DEC13HOUWAS-HOU3", "strike_type": "greater", "floor_strike": 2.5},
       {"event_ticker": "KXNFLSPREAD-26DEC13LARSF", "ticker": "KXNFLSPREAD-26DEC13LARSF-LAR4", "strike_type": "greater", "floor_strike": 3.5}]


class T(unittest.TestCase):
    def test_map(self):
        out = K.strikes_from_markets(G, TOT, SPR)
        self.assertEqual(out["2026_14_HOU_WAS"], {"total": [44.5], "fav": [7.5], "dog": [2.5]})
        self.assertEqual(out["2026_14_LA_SF"], {"total": [49.5], "fav": [], "dog": [3.5]})

    def test_no_prices_leak(self):
        out = K.strikes_from_markets(G, TOT, SPR)
        flat = str(out)
        self.assertNotIn("0.51", flat)
        for v in out.values():
            self.assertEqual(set(v), {"total", "fav", "dog"})

    def test_fail_soft(self):
        def boom(_):
            raise OSError("down")
        out, note = K.listed_strikes(G, fetch=boom)
        self.assertEqual(out, {})
        self.assertIn("model grid only", note)


if __name__ == "__main__":
    unittest.main()
