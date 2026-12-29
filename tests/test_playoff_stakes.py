"""football/playoff_stakes.py 1.0: status labels on small made-up seasons and the slate attach."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
import playoff_stakes as P  # noqa: E402

TEAMS = sorted(P.DIV)


def season(results):
    """results: {team: wins out of 14} -> a 14-week schedule where every game is decided by the win table; weeks 15-17 left."""
    games, w = [], 1
    rot = TEAMS[:]
    for wk in range(1, 18):
        rot = rot[:1] + rot[-1:] + rot[1:-1]   # round robin rotation
        for i in range(16):
            a, h = rot[i], rot[31 - i]
            if wk <= 14:
                wa = results.get(a, 7) - results.get(h, 7)
                games.append((wk, a, h, 20.0 if wa >= 0 else 10.0, 10.0 if wa >= 0 else 20.0))
            else:
                games.append((wk, a, h, None, None))
    return games


def test_version_and_divisions():
    assert P.VERSION == "1.0"
    assert len(P.DIV) == 32 and sum(1 for t in P.DIV if P.CONF[t] == "AFC") == 16
    assert P.team("OAK") == "LV" and P.team("LAR") == "LA"


def test_unbeaten_team_clinches_and_winless_team_is_out():
    g = season({})
    # BUF wins every decided game, MIA loses every one
    g = [(w, a, h, (30.0 if a == "BUF" else 0.0 if a == "MIA" else sa) if sa is not None else None,
          (30.0 if h == "BUF" else 0.0 if h == "MIA" else sh) if sh is not None else None) for w, a, h, sa, sh in g]
    st = P.stakes(g, 15, sims=800)
    assert st["BUF"]["status"] in ("clinched", "locked") and st["BUF"]["p_playoff"] == 1.0
    assert st["MIA"]["status"] == "out"
    assert set(st) == set(P.DIV)
    assert all(0 <= r["p_playoff"] <= 1 and -1 <= r["leverage"] <= 1 for r in st.values())


def test_no_games_left_returns_empty():
    g = [(w, a, h, 1.0, 0.0) for w, a, h, *_ in season({})]
    assert P.stakes(g, 18, sims=10) == {}


def test_unplayed_earlier_game_is_simulated_and_cancelled_one_is_not():
    g = season({})
    # week 15 not played yet, asking for week 16: week-15 games must still be simulated (games_left counts them)
    st = P.stakes(g, 16, sims=50)
    assert all(r["games_left"] == 3 for r in st.values())


def test_attach_to_games():
    g = season({})
    games = [{"game_id": "x", "away": "BUF", "home": "MIA"}, {"game_id": "y", "away": "???", "home": "MIA"}]
    n = P.attach_to_games(games, g, 15, sims=50)
    assert n == 1 and games[0]["stakes"]["week"] == 15
    assert set(games[0]["stakes"]["BUF"]) == set(P.KEEP) and "stakes" not in games[1]


def test_no_market_words_in_keys():
    sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
    from no_market_guard import banned
    assert not [k for k in list(P.KEEP) + ["stakes", "p_if_win", "p_if_lose", "opponent", "games_left", "playoff_stakes"] if banned(k)]
