"""Plain-football "Why these numbers" write-ups (James, Dec 4 2026): wording only, and no engineering text leaks into it.

Fixture why_w13_dal_sea rebuilds the DAL at SEA card set (Dec 3 2026 7:21 PM ET build) from the live slate text, so the
test exercises the exact game James flagged. Nothing here changes a number: every figure in the plain text must be one the
model already produced.
"""
import json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "football"))
sys.path.insert(0, os.path.join(REPO, "football-db"))
import explain as E
import plain_words as PW
import metric_layer as M

FX = os.path.join(os.path.dirname(__file__), "fixtures", "why_w13_dal_sea")
FLAGS = os.path.join(REPO, "football", "config", "model_flags.json")

FORBIDDEN = (
    "R21", "R17", "R13", "R2)", "F14", "§", "BACKTEST", "IMPROVE", "JUDGMENT", "REFINE", "W6", "K1", "rulebook", "keep rule",
    "opp_pass", "opp_run", "ftn_box", "ngs_ryoe", "pers11", "rush_epa", "kick_stadium", "ref_pen", "ol_cont", "hc_ten",
    "METRICS_APPLIED", "volume.py", "nflverse", "404", "markup", "PFF", "Sharp Football", "{'", "sustained_max", "gust_kick_window",
    "fail-closed", "walk-forward", "out-of-sample", "per SD", "shrunk", "hit rate", "hit-rate", "metric layer", "Elo", "PoP",
    "control only", "control-only", "http",
)


def _build(calibration=None, ml=True):
    vol = E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read())
    raw = json.load(open(os.path.join(FX, "PUBLISHED.json")))
    pub = E.parse_published_triplets(raw)
    game = E.parse_game_markdown(open(os.path.join(FX, "DAL_at_SEA.md")).read())
    game.update(E.parse_published_game(raw, game.get("away"), game.get("home")))
    mla = json.load(open(os.path.join(FX, "METRICS_APPLIED.json"))) if ml else None
    return E.build_records(vol, pub, flags=E.load_flags(FLAGS), games=[game], asof="Dec 03, 2026 7:21 PM ET",
                           metric_layer=mla, calibration=calibration)


def _by(recs, player, stat):
    return next(r for r in recs if r.get("kind") != "game" and r["player"] == player and r["stat"] == stat)


def _game(recs):
    return next(r for r in recs if r.get("kind") == "game")


def test_dal_at_sea_game_reads_like_football():
    g = _game(_build())
    t = g["text"]
    assert t.startswith("Dallas Cowboys at Seattle Seahawks")
    assert "Projected score: Dallas 32.0, Seattle 19.7 (51.7 total)." in t
    assert "The published margin on the board is Dallas by 9.2" in t
    assert "51.7 rounded" in t
    assert "Dallas should control this one" in t
    assert "Dak Prescott's last two games have been better than his season average (+1.5)" in t
    assert "Dallas has 3 extra days of rest" in t and "(+0.8)" in t
    assert "start drives about 7 yards closer to the end zone" in t and "(+1.5)" in t
    assert "Home-field edge for Seattle (+1.5)" in t
    assert "Sam Darnold has cooled off" in t and "(-1.3)" in t
    assert "turnover luck tends to even out" in t
    assert "Minor tweaks" in t                       # the Elo blend is folded into one plain line
    assert "47°F, light wind, 15-20% chance of light rain" in t and "Not bad enough to change our numbers" in t
    assert "Forecast from weather.gov and ESPN, pulled Dec 3, 7:19 PM ET." in t
    assert "## What we can't see yet" in t
    # one short plain gap paragraph, not the old essay
    gap = t.split("## What we can't see yet")[1]
    assert len(gap) < 450


def test_every_model_number_still_appears():
    """Wording only: the projected score, base points, every adjustment and each team's final score are unchanged and visible."""
    recs = _build()
    g = _game(recs)
    t = g["text"]
    for team, d in g["team_scores"].items():
        assert f"{d['score']:.1f} after" in t and f"{d['base']:.1f} before adjustments" in t
    for a in g["adjustments"]:
        if "Elo total blend" in a["metric"]:
            continue                                   # folded into a per-team minor-tweaks total
        assert PW.signed(a["delta"]) in t, a
    dak = _by(recs, "Dak Prescott", "pass yds")
    assert "Floor 170 · Prediction 250 · Ceiling 325" in dak["text"]
    assert "-16.6 yards" in dak["text"]                # Seattle's defense, the biggest mover
    assert "275 to 247.5 before rounding" in dak["text"] and "publishes as 250" in dak["text"]   # starting number, unrounded result, published prediction
    assert dak["prediction"] == 250 and dak["floor"]["value"] == 170 and dak["ceiling"]["value"] == 325


def test_no_rule_codes_variable_names_or_source_notes_in_user_text():
    recs = _build()
    for r in recs:
        for key in ("text",):
            t = r[key]
            assert PW.find_leaks(t) == [], (r.get("player") or "game", PW.find_leaks(t))
            for bad in FORBIDDEN:
                assert bad not in t, (r.get("player") or "game", bad)
    # a build with no metric layer and no forecast is clean too
    for r in _build(ml=False):
        assert PW.find_leaks(r["text"]) == [], r.get("player") or "game"


def test_technical_text_is_kept_behind_the_game_only_tech_field():
    recs = _build()
    g = _game(recs)
    assert "R21 metric layer" in g["tech_text"] and "F14.64" in g["tech_text"]
    slate = {"season": 2026, "week": 13,
             "games": [{"game_id": "2026_13_DAL_SEA", "away": "DAL", "home": "SEA"}],
             "lines": [{"line_id": "x", "game_id": "2026_13_DAL_SEA", "team": "DAL", "player": "Dak Prescott",
                        "stat": "pass yds", "floor": 170, "prediction": 250, "ceiling": 325}]}
    E.attach_to_slate(slate, recs)
    assert set(slate["lines"][0]["why"]) <= {"text", "asof", "math"}          # player cards stay small (6 MB slate limit): text + a tiny math flag
    w = slate["games"][0]["why"]
    assert w["tech"] and "R21" in w["tech"] and PW.find_leaks(w["text"]) == []


def test_no_hit_rate_language_even_when_graded_history_is_supplied():
    cal = {"pass yds": {"n": 40, "p_floor": 0.91, "source": "graded"}}
    recs = _build(calibration=cal)
    dak = _by(recs, "Dak Prescott", "pass yds")
    assert dak["hit_rate"] and "hit" not in dak["text"].lower().replace("hits and sacks", "")
    assert "91%" not in dak["text"]


def test_every_metric_has_plain_wording():
    """A new metric added to metric_layer.METRICS must get plain wording (or be explicitly skipped) before it can ship."""
    for m in M.METRICS:
        if m["id"] in PW.FACTOR_SKIP:
            continue
        assert m["id"] in PW.FACTORS, f"add plain wording for metric {m['id']} in football/plain_words.py FACTORS"
    for mid, (theme, name, what, elsewhere) in PW.FACTORS.items():
        assert theme in PW.THEME_ORDER
        for txt in (name, what, elsewhere or ""):
            assert PW.find_leaks(PW._fmt_tmpl(txt, "SEA")) == [] and PW.find_leaks(PW._fmt_tmpl(txt)) == [], (mid, txt)


def test_adjustment_names_from_the_game_script_all_have_plain_wording():
    samples = [
        ("4.2 QB form (L2 vs season, 50/50)", 1.5), ("9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2)", -0.1),
        ("F14.64 rest diff 11-8 days x0.25 (cap ±1.5; BACKTEST R17 kept)", 0.8), ("§2.3 short-field edge 6.9 yds", 1.5),
        ("home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1)", 1.5),
        ("home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1; division game -0.5 (REFINE R1, 8.6 division familiarity, schedule-sourced))", 1.0),
        ("R13-01 Elo total blend: game total 0.75x model 51.4 + 0.25x Elo 52.6 = 51.7, split by model share", 0.2),
        ("8.2 travel flags ['CIRCADIAN: East Coast team, 3-time-zone westward trip, kickoff 8 PM ET or later (body clock ~11 PM-midnight by 2nd half)'] [circadian -1.5]", -1.5),
        ("8.2 travel flags ['West Coast team at 1 PM ET kickoff', 'third straight road game']", -2.0),
        ("8.1 wind (sustained>=15 or gusts~25+): team score -1", -1), ("§10 IQ fade (score 2): margin shift 3 toward defense", -2.0),
        ("§10 opponent IQ fade -> +1 to this team", 1.0), ("§10 favors offense (score<=-2)", 1.0),
        ("4.4/QB-specific EPA adj (dropback EPA delta x ~35 db x0.6)", -1.0),
    ]
    for raw, d in samples:
        sent, kind = PW.plain_team_adjustment(raw, d, "DAL", "SEA", {"DAL": "Dak Prescott"})
        assert sent != "Other game-specific factor", raw
        assert PW.find_leaks(sent) == [], (raw, sent)


def test_player_adjustment_names_from_the_volume_model_all_have_plain_wording():
    recs = _build()
    for r in recs:
        if r.get("kind") == "game":
            continue
        for a in r["adjustments"]:
            sent, _ = PW.plain_volume_adjustment(a, r)
            assert sent != "Other game-specific adjustment", a
            assert PW.find_leaks(sent) == [], (a, sent)
    # every name parse_volume_driver can emit
    names = ["game script", "trailing-team pass boost (Week 6 review K1)", "4.4 backup or new starter", "R17 opponent pace", "8.1 weather",
             "expected sacks and scrambles", "3.3 pressure or IQ fade", "Football IQ fade (score 2+)", "Football IQ fade", "8.2 circadian travel",
             "7.3/7.4 official inactives", "3.3 pressure trigger", "3.3 pressure trigger (via 4.2 QB decline)", "IQ + 3.3 stacked-cut cap",
             "injury redistribution", "published-number calibration", "3.7 check-down (pressure or IQ fade)",
             "team receptions reconciled to the QB completions prediction", "team receiving yards reconciled to the QB passing-yards prediction"]
    rec = {"stat": "pass yds", "team": "DAL", "away": "DAL", "home": "SEA"}
    for n in names:
        sent, _ = PW.plain_volume_adjustment({"metric": n, "input": "x0.95 -0.10 sacks 1.0, scrambles 2.0 +3 RB/TE"}, rec)
        assert sent != "Other game-specific adjustment", n
        assert PW.find_leaks(sent) == [], (n, sent)


def test_weather_lines():
    raw = open(os.path.join(FX, "DAL_at_SEA.md")).read().split("- Weather: ")[1].split("\n")[0]
    w = PW.parse_weather(raw, "Mon, 8:15 PM ET, Lumen Field, fieldturf, outdoors")
    s = PW.weather_sentence(w)
    assert "{" not in s and "sustained" not in s and "PoP" not in s
    assert PW.weather_small_print(w).endswith("pulled Dec 3, 7:19 PM ET.")
    assert "indoors" in PW.weather_sentence(PW.parse_weather("dome", "x, dome")).lower()
    missing = PW.parse_weather("Raymond James Stadium: weather.gov hourly NOT FOUND (run wx.py); ESPN: {'temperature': 68, 'gust': 8, 'precipitation': 43}")
    assert "no usable game-time forecast" in PW.weather_sentence(missing).lower()
    windy = PW.parse_weather(raw.replace("wind 2 mph", "wind 18 mph") + " -> **WEATHER FLAG (8.1)** (wind)")
    assert "trimmed passing yards and receiving yards 5%" in PW.weather_sentence(windy) and "by 1 point" in PW.weather_sentence(windy) and "windy" in PW.weather_sentence(windy)


def test_how_it_plays_out_uses_only_model_numbers():
    g = _game(_build())
    s = PW.play_out_sentence(g)
    assert s.startswith("Dallas should control this one.")
    close = dict(g, margin=0.4, fav="DAL")
    assert "toss-up" in PW.play_out_sentence(close)
    assert PW.confidence_sentence("low").startswith("Low confidence")


def test_player_without_metric_layer_says_so_plainly():
    r = _by(_build(ml=False), "Dak Prescott", "pass att")
    assert "was not attached to this line in this build" in r["text"]
    assert PW.find_leaks(r["text"]) == []


def test_dashboard_renders_headings_and_tech_toggle():
    js = open(os.path.join(REPO, "dashboard", "web", "app.js")).read()
    assert "renderWhyText" in js and "Technical details" in js and "g.why.tech" in js
    assert "textContent" in js                         # still text-only rendering, no innerHTML of write-up text
    assert "innerHTML" not in js.split("function renderWhyText")[1].split("function closeWhy")[0]


def test_whats_not_final_yet_preliminary_dal_sea():
    """DAL at SEA was a Thursday-evening preliminary write-up of a Monday night game."""
    g = _game(_build())
    t = g["text"]
    assert "## What's not final yet" in t
    # section sits near the top, after the score and before how points were built
    assert t.index("## What's not final yet") < t.index("## How each team's points were built")
    assert "This write-up is preliminary" in t
    assert "Weather: preliminary forecast (not the game-time hourly forecast yet)" in t
    assert "Last checked Dec 3, 7:19 PM ET" in t
    assert "Official inactive list: not out yet" in t
    assert "about 90 minutes before kickoff" in t
    assert "Injury report: final designations are not in yet" in t
    assert "Saturday's final injury report (usual for Monday games) is still ahead" in t
    assert "Dak Prescott (Dallas) and Sam Darnold (Seattle) are the projected starters" in t
    assert "Not yet confirmed from the ESPN game-roster starter flag" in t
    assert "Late news (a suspension, arrest, illness, or late scratch)" in t
    assert "last checked Dec 3, 7:21 PM ET" in t
    assert "rebuilds automatically before kickoff if the official inactive list or the weather changes in a material way" in t
    assert "All final" not in t
    dak = _by(_build(), "Dak Prescott", "pass yds")
    assert "This is a preliminary write-up: the official inactive list and the game-time forecast are not in yet" in dak["text"]
    assert PW.find_leaks(t) == []
    assert PW.find_leaks(dak["text"]) == []


def test_all_final_section_says_so():
    rec = {
        "kind": "game", "away": "KC", "home": "LA", "away_pts": 24.6, "home_pts": 24.1,
        "fav": "KC", "margin": 0.4, "total": 48.7,
        "kickoff": "Thu Dec 3 2026, 8:15 PM ET, SoFi Stadium, turf, indoors",
        "asof": "Dec 03, 2026 7:31 PM ET", "model_version": "live-abc_post_inactives",
        "frozen": True, "frozen_at_et": "2026-12-03T19:31:16",
        "qbs": {"KC": "Patrick Mahomes", "LA": "Matthew Stafford"},
        "weather": {"found": True, "indoors": True, "pulled": "Dec 03 19:19 ET"},
        "freshness": {
            "inactives": {"status": "released", "released_at": "2026-12-03 18:40"},
            "starting_qb": {
                "status": "confirmed",
                "teams": {"KC": {"name": "Patrick Mahomes", "source": "confirmed"},
                          "LA": {"name": "Matthew Stafford", "source": "confirmed"}},
                "checked_at": "2026-12-03T19:25:00",
            },
        },
    }
    PW.enrich_freshness(rec)
    assert rec["freshness"]["all_final"] is True
    t = "\n".join(PW.render_freshness(rec))
    assert t.startswith("## What's not final yet")
    assert "All final: inactives and game-time weather are in." in t
    assert "Weather: played indoors" in t
    assert "Official inactive list: released" in t
    assert "Injury report: final designations are in" in t
    assert "confirmed from the ESPN game-roster starter flag" in t
    assert "rebuilds automatically before kickoff" in t
    assert PW.find_leaks(t) == []
    rec["freshness"]  # still structured
    assert PW.freshness_player_note(rec) == "Inactives and game-time weather are in."


def test_unknown_status_says_unknown():
    rec = {"kind": "game", "away": "CAR", "home": "TB",
           "kickoff": "Mon Nov 30 2026, 8:15 PM ET, Raymond James Stadium, grass, outdoors"}
    PW.enrich_freshness(rec)
    t = "\n".join(PW.render_freshness(rec))
    assert "We could not tell from this build" in t
    assert t.count("status unknown in this build") >= 3
    assert "last check time unknown in this build" in t
    assert "This write-up is preliminary" not in t
    assert "All final" not in t
    assert PW.find_leaks(t) == []


def test_published_margin_explained_when_it_differs():
    """The board's 9.2 / 52 is the published margin and rounded total; 12.3 / 51.7 is the raw score. Both belong in the write-up."""
    g = _game(_build())
    assert g["margin"] == 12.3 and g["total"] == 51.7
    assert g["published_margin"] == 9.2 and g["published_total"] == 52
    t = g["text"]
    assert "Dallas by 9.2" in t and "12.3-point score difference" in t
    assert "long-run team ratings" in t
    assert "The published total is 52, which is 51.7 rounded." in t
    assert "The team scores and player numbers are not changed by that blend." in t
    # attaching a slate game with the board numbers re-renders the same explanation
    slate = {"season": 2026, "week": 13,
             "games": [{"game_id": "2026_13_DAL_SEA", "away": "DAL", "home": "SEA",
                        "winner": "DAL", "margin": 9.2, "total_pts": 52,
                        "published_at_et": "2026-12-03T19:21:54", "frozen": False,
                        "model_version": "published-33cd7bc55d28", "kickoff_et": "2026-12-07T20:15:00"}],
             "lines": []}
    E.attach_to_slate(slate, [g])
    assert "Dallas by 9.2" in slate["games"][0]["why"]["text"]
    assert slate["games"][0]["why"]["published_margin"] == 9.2


def test_charters_typo_is_fixed():
    assert "charters call" not in PW.FACTORS["ftn_charting"][2]
    assert "charting services call interception-worthy" in PW.FACTORS["ftn_charting"][2]


def test_fix_d_printed_modifiers_are_read_by_reconcile():
    """Fix D (Dec 5 2026): the rush-yds script / lead-cut / circadian factors and the 3.3 pull size are read, not flagged as unnumbered."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "football"))
    import reconcile as RC
    d = RC.parse_driver("rush yds", "carries x YPC 4.15 (shrunk 50 car); script TRAIL x0.97; IQ lead-cut x0.92; 8.2 circadian x0.93")
    assert [round(m["factor"], 2) for m in d["mods"]] == [0.97, 0.92, 0.93]
    assert "script TRAIL" not in d["no_number"]
    p = RC.parse_driver("pass yds", "att x YPA 6.90 (75/25) 1.00; 3.3 median pulled to floor band 253 -> 216 (-15%)")
    assert p["pull"] == (253.0, 216.0)
    old = RC.parse_driver("rush yds", "carries x YPC 4.15; script TRAIL")
    assert "script TRAIL" in old["no_number"]
