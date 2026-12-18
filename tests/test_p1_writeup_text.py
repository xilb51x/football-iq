"""P1 item 5 (Dec 18 2026): confirmed starters no longer say 'Not yet confirmed'; UTC times print as Eastern."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
import plain_words as PW  # noqa: E402
import line_why as LW  # noqa: E402

MD = ("**ARI: Kedon Slovis** — QB identity: stale-QB check Wk15: FLAG (stale) - projected K.Slovis; depth-chart QB1 J.Brissett; "
      "injury status: none | QB note: Kedon Slovis starts (ESPN game-roster starter flag true, event 401772999, pulled Sun Dec 20 2026 11:40 AM ET). "
      "Matches projection Kedon Slovis.\n"
      "**NYJ: Tyrod Taylor** — QB identity: dated QB note (Dec 17); injury status: none | QB note: Tyrod Taylor starts, team site Dec 17.\n")


def test_qb_note_starter_flag_counts_as_confirmed():
    fr = PW.parse_freshness_from_markdown(MD)
    assert fr["starting_qb"]["teams"]["ARI"]["source"] == "confirmed"
    assert fr["starting_qb"]["teams"]["NYJ"]["source"] == "note"


def test_stale_check_espn_confirm_counts_as_confirmed():
    md = ("**JAX: Quinn Ewers** — QB identity: stale-QB check Wk15: FLAG (drift) - projected Q.Ewers; "
          "ESPN confirms Quinn Ewers (ESPN game-roster starter flag (event 401772888)); injury status: none\n")
    assert PW.parse_freshness_from_markdown(md)["starting_qb"]["teams"]["JAX"]["source"] == "confirmed"


def test_unverified_is_not_confirmed():
    md = ("**JAX: Quinn Ewers** — QB identity: stale-QB check Wk15: FLAG (drift) - projected Q.Ewers; "
          "NOT VERIFIED by ESPN (no game-roster starter flag yet); injury status: none\n")
    assert PW.parse_freshness_from_markdown(md)["starting_qb"]["teams"]["JAX"]["source"] != "confirmed"


def test_confirmed_game_does_not_say_not_yet_confirmed():
    rec = {"kind": "game", "away": "NYJ", "home": "ARI", "qbs": {"ARI": "Kedon Slovis"},
           "freshness": PW.parse_freshness_from_markdown(MD.splitlines()[0] + "\n")}
    PW.enrich_freshness(rec)
    t = "\n".join(PW.render_freshness(rec))
    assert "Not yet confirmed" not in t and "confirmed from the ESPN game-roster starter flag" in t


def test_utc_slate_time_prints_as_eastern():
    assert LW._asof_txt("2026-12-17T02:05:00+00:00") == "Dec 16, 2026 9:05 PM ET"
    assert LW._asof_txt("2026-12-17T02:05:00Z") == "Dec 16, 2026 9:05 PM ET"
    assert LW._asof_txt("2026-12-05T14:00:35") == "Dec 05, 2026 2:00 PM ET"   # no offset = Eastern build clock
    assert LW._asof_txt("Dec 3, 7:19 PM ET") == "Dec 3, 7:19 PM ET"
