"""Deterministic why-records: parser, templates, no-market keys, Week 12 Young sample."""
import json, os, sys, tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "football"))
sys.path.insert(0, os.path.join(REPO, "football-db"))
import explain as E
import plain_words as PW
from no_market_guard import banned

FX = os.path.join(os.path.dirname(__file__), "fixtures", "why_w12_car_tb")
FLAGS = os.path.join(REPO, "football", "config", "model_flags.json")


STALE_WRITEUP = (
    "removed in backtest R17",
    "failed the keep rule",
    "display only and do not move",
    "no stadium factor is applied",
    "No sourced chemistry metric",
    "Tendencies are not sourced",
    "2026 NGS, FTN, participation and PFR advanced stats are still 404",
    "Not evaluated, so there is no head-to-head lean",
    "Not sourced. Division-game familiarity",
    "Dropped from team points in backtest R17",
    "Dropped in backtest R17 with the other automated rush",
    "IQ factor F2 is scored 0",
    "Not in the pulled sources",
    "These can appear in the game report when the data exists",
    "Coordinator (OC/DC) names are still not in pulled structured sources",
    "Coordinator (OC/DC) names are not in the pulled structured sources",
    "the layer does not yet consume FTN/PFR columns",
    "Not a same-OL/QB/coach term",
)


def _assert_not_stale(text, label=""):
    for bad in STALE_WRITEUP:
        assert bad not in (text or ""), (label, bad)




def TP(rec):
    """Technical (engineering) player write-up: rule codes and fitted weights stay testable here."""
    return E.render_player_tech(rec)


def TG(rec):
    return E.render_game_tech(rec)


def _recs(asof="Nov 26, 2026 1:05 PM ET (America/New_York)"):
    return E.build_from_files(
        os.path.join(FX, "VOLUME_ALL.md"),
        os.path.join(FX, "PUBLISHED.json"),
        [os.path.join(FX, "CAR_at_TB.md")],
        FLAGS,
        asof=asof,
    )


def test_same_player():
    assert E.same_player("B.Young", "Bryce Young")
    assert E.same_player("Bryce Young", "B.Young")
    assert not E.same_player("B.Young", "B.Mayfield")


def test_pass_att_parser():
    drv = ("plays 63.0 x pass rate 62.3% (base 58.3%; base = F14.17 neutral-state dropback rate 58.8% season / "
           "53.1% last 4 (n=381 snaps), F14.26 60/40, script +0.002, trail pass boost +0.001 (backtest W6 review K1), "
           "R17 pace: TB pass rate faced +0.037 (shrunk, replaces ±0.015 funnel); plays -2.3) = 39.3 db - sacks 3.1 - scr 0.7")
    b, adj = E.parse_volume_driver("pass att", drv)
    assert b["plays"] == 63.0 and abs(b["pass_rate"] - 0.623) < 1e-9
    assert abs(b["value"] - 35.5) < 1e-9
    metrics = [a["metric"] for a in adj]
    assert "game script" in metrics and "R17 opponent pace" in metrics
    assert "expected sacks and scrambles" in metrics


def test_floor_ceiling_model_range():
    fl, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44, vol=dict(model_floor=30.0, model_prediction=35.0, model_ceiling=40.0))
    assert fl["method"] == "model range" and fl["quantile"] == 0.10 and fl["value"] == 25 and "k" not in fl and "tau" not in fl
    assert ce["method"] == "model range" and ce["quantile"] == 0.90 and "z" not in ce
    assert "30 / 35 / 40" in fl["sample"]
    fl, _ = E.floor_ceiling_record("INTs", 1, floor=0, ceiling=2)
    assert "Poisson" in fl["source"]


def test_young_writeup():
    recs = _recs()
    young = [r for r in recs if r.get("kind") != "game" and r.get("stat") == "pass att" and E.same_player(r.get("player"), "Bryce Young")]
    assert len(young) == 1
    t = TP(young[0])
    assert "Floor 25 / Prediction 35 / Ceiling 44" in t
    assert "63.0 offensive plays" in t
    assert "58.3%" in t and "53.1%" in t and "58.8%" in t
    assert "model's own range" in t and "10% point" in t and "90% point" in t   # MODEL RANGE floor/ceiling text
    assert "0.72" not in t and "targeted" not in t
    assert "8.1 weather" in t and "3.3 pressure trigger" in t
    assert "betting line" in t.lower()
    assert "kalshi" not in t.lower() and "spread_line" not in t
    assert "8.1 weather" in t and "no usable hourly forecast" in t
    # no raw ESPN URL
    assert "http" not in t and "accuweather" not in t.lower()


def test_game_writeup_no_url():
    recs = _recs()
    g = [r for r in recs if r.get("kind") == "game" and r.get("away") == "CAR"][0]
    assert "CAR 23.0" in TG(g) and "TB 23.4" in TG(g)
    assert "home field" in TG(g).lower() or "Home field" in TG(g) or "TB: home field" in TG(g)
    assert "http" not in TG(g) and "accuweather" not in TG(g).lower()
    assert "not a betting spread" in TG(g)


def test_attach_and_no_market_keys():
    recs = _recs()
    slate = {
        "season": 2026, "week": 12, "rule": "football only",
        "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB", "winner": "TB", "margin": 0.4, "total_pts": 46.4}],
        "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                   "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44}],
    }
    E.attach_to_slate(slate, recs)
    assert slate["lines"][0]["why"]["text"].startswith("Bryce Young")
    assert slate["games"][0]["why"]["text"].startswith("Carolina Panthers at Tampa Bay Buccaneers")
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                assert not banned(k), k
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(slate)


def test_write_why_fail_soft_path(tmp_path=None):
    recs = _recs()
    d = tempfile.mkdtemp()
    path = os.path.join(d, "WHY.json")
    E.write_why(path, recs, asof="test")
    data = json.load(open(path))
    assert data["rule"].startswith("Football metrics only")
    assert any(r.get("stat") == "pass att" for r in data["records"])


def test_no_hit_rate_reasons_in_writeups():
    """James t236u (Nov 30 2026): no write-up gives a hit rate as the reason for a floor."""
    for r in _recs():
        t = (TG(r) if r.get("kind") == "game" else TP(r)) or ""
        for bad in ("targeted a", "hit rate (actual", "refit weekly", "at-or-above target", "conservative published number", "design target"):
            assert bad not in t, (bad, r.get("player"), r.get("stat"))
        if r.get("kind") != "game" and r.get("floor", {}).get("value") is not None:
            assert "model's own range" in t


def test_ceiling_rush_rec_note():
    _, ce = E.floor_ceiling_record("rush+rec yds", 40, floor=30, ceiling=95)
    assert ce["method"] == "model range" and "never below" in E._render_ceiling("rush+rec yds", ce, 40)
    _, ce = E.floor_ceiling_record("pass att", 35, floor=25, ceiling=44)
    assert "never below" not in E._render_ceiling("pass att", ce, 35)


def test_attach_skips_when_numbers_differ():
    recs = _recs()
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 27, "prediction": 38, "ceiling": 48}]}
    E.attach_to_slate(slate, recs)
    # a record built from different numbers is never shown on the line, but the line still gets its own write-up from its own numbers
    assert "Floor 27 · Prediction 38 · Ceiling 48" in slate["lines"][0]["why"]["text"]
    assert slate["lines"][0]["why"]["math"]["flag"] == "gap"


def test_slate_copy_is_slim():
    recs = _recs()
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44}]}
    E.attach_to_slate(slate, recs)
    w = slate["lines"][0]["why"]
    assert set(w) <= {"text", "asof", "math"} and {"text", "asof"} <= set(w)
    # Plain card: no generic source-gap bullets (the Game tab says it once) and no engineering wording.
    assert "Referee crew" not in w["text"].split("## Football factors")[0]
    assert "pass-rush mismatch" in w["text"].lower() and "Weather:" in w["text"]
    # Game tab still tells the reader the crew is missing (fixture is NOT FOUND), in plain words, and carries the technical text.
    g = slate["games"][0]["why"]
    gt = g["text"]
    assert "crew has not been announced" in gt
    assert "What we can't see yet" in gt
    assert "R21 metric layer" in g["tech"] and "fail-closed" in g["tech"]
    for bad in STALE_WRITEUP:
        assert bad not in g["tech"], bad
        assert bad not in gt and bad not in w["text"], bad
    assert PW.find_leaks(gt) == [] and PW.find_leaks(w["text"]) == []


def test_multi_window_whys_attach_text_field_app_js_reads():
    """Full-week WHY.json + a later window WHY.json: both games keep write-ups; the slate carries why.text (what app.js reads)."""
    import time
    recs = _recs()
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, "week12", "post_inactives", "mnf"))
    for r in recs:
        r["asof"] = "full"
    E.write_why(os.path.join(root, "week12", "WHY.json"), recs, asof="full")
    time.sleep(0.01)
    other = json.loads(json.dumps(recs))
    for r in other:  # a later window whose numbers changed for Young: the full-week record must still not leak onto it
        if r.get("kind") != "game" and r.get("stat") == "pass att":
            r["prediction"] = 36; r["floor"]["value"] = 26; r["ceiling"]["value"] = 45; r["asof"] = "mnf"
    E.write_why(os.path.join(root, "week12", "post_inactives", "mnf", "WHY.json"), other, asof="mnf")
    paths = E.find_whys(12, [root])
    assert len(paths) == 2 and paths[0].endswith("mnf/WHY.json")
    loaded = E.load_whys(paths)
    slate = {"season": 2026, "week": 12, "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "a", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44},
                       {"line_id": "b", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 26, "prediction": 36, "ceiling": 45}]}
    E.attach_to_slate(slate, loaded)
    a, b = slate["lines"]
    assert a["why"]["text"] and a["why"]["asof"] == "full"   # older file still used when its numbers match
    assert b["why"]["text"] and b["why"]["asof"] == "mnf"    # newest file wins when numbers match
    assert slate["games"][0]["why"]["text"]



def _metric_layer_payload():
    """Minimal METRICS_APPLIED.json-shaped payload for Bryce Young pass att (CAR @ TB)."""
    def feat(metric, metric_id, feature, input, weight, shrink, applied, delta, status="pbp", covered_by=None, fitted_delta=None, oos=None):
        return dict(metric=metric, metric_id=metric_id, feature=feature, input=input, weight=weight, shrink=shrink,
                    applied=applied, covered_by=covered_by, delta=delta,
                    fitted_delta=fitted_delta if fitted_delta is not None else delta,
                    oos=oos, status=status)
    metrics = [
        feat("Opponent pass/run defense", "opp_defense", "opp_pass", 0.0734, 0.02194, 1.0, True, 0.8),
        feat("Opponent pass/run defense", "opp_defense", "opp_run", -0.4173, 0.00515, 0.25, True, 0.1, oos=-0.001),
        feat("Pass rate over expected (PROE)", "proe", "proe", 2.222, -0.01922, 1.0, False, 0.0,
             covered_by="volume.py neutral-state pass rate (F14.17 / F14.26) and opponent pass rate faced", fitted_delta=-0.4),
        feat("Referee crew tendencies", "referee_crew", "ref_pen", 0.0, 0.00533, 0.25, True, 0.0),
        feat("Referee crew tendencies", "referee_crew", "ref_plays", 0.0, 0.00124, 0.25, True, 0.0),
        feat("QB-receiver chemistry", "qb_chemistry", "chem", 0.0, 0.0, 1.0, True, 0.0),
        feat("Stadium kicking factor", "stadium_kicker", "kick_stadium", -0.0161, 0.00412, 0.25, True, -0.1),
    ]
    line = dict(game="2026_12_CAR_TB", team="CAR", name="Bryce Young", stat="pass att",
                pred_in=35.0, mult=1.02, pred=36, floor=25, ceiling=44,
                cap=dict(layer=0.10, shared=0.25, vol_ratio=1.0, lo=0.9, hi=1.1),
                range=dict(method="model_range", floor_q=0.10, ceil_q=0.90, kind="normal"),
                metrics=metrics, asof="2026-11-30 21:21 UTC", weights_through=202612)
    return dict(ok=True, reason=None, built="2026-11-30 21:21 UTC", fit_through=202612, lines=[line],
                rule="Football metrics only. No betting, line, odds or Kalshi data.")


def test_game_and_player_without_metrics_applied_are_honest():
    """No METRICS_APPLIED.json: write-ups must say the layer is wired-but-off, not the stale pre-R21 'not sourced' list."""
    recs = _recs()
    young = [r for r in recs if r.get("kind") != "game" and r.get("stat") == "pass att"][0]
    game = [r for r in recs if r.get("kind") == "game"][0]
    for rec in (young, game):
        _assert_not_stale(TG(rec) if rec.get("kind") == "game" else TP(rec), rec.get("kind"))
        mets = [g["metric"] for g in rec.get("checked_not_applied") or []]
        assert "R21 metric layer" in mets
        assert "true personnel groupings and coverage shells (2026 participation)" in mets
        assert "PFF unit grades" in mets
        assert "offensive- and defensive-coordinator identity" not in mets
        assert "opponent pass/run defense quality" not in mets
        assert "stadium kicker adjustment" not in mets
        assert "QB chemistry / years-together terms" not in mets
    assert "are wired in the R21 metric layer, but were not applied" in TP(young)
    assert "METRICS_APPLIED.json missing" in TP(young)
    assert "Other notes and remaining source gaps:" in TG(game)
    assert "fail-closed" in TG(game)
    assert "The R21 metric layer was applied" not in TG(game)


def test_game_and_player_with_metric_layer_on():
    """Layer on with METRICS_APPLIED.json: player card shows applied / control-only / shrunk / assignment-missing;
    Game tab summarizes the layer and lists only genuine remaining gaps, not the stale pre-R21 list."""
    # build_from_files only loads METRICS_APPLIED.json from the published dir; inject the payload via build_records.
    vol = E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read())
    pub = E.parse_published_triplets(json.load(open(os.path.join(FX, "PUBLISHED.json"))))
    game = E.parse_game_markdown(open(os.path.join(FX, "CAR_at_TB.md")).read())
    recs = E.build_records(vol, pub, flags=E.load_flags(FLAGS), games=[game], asof="test",
                           metric_layer=_metric_layer_payload())
    young = [r for r in recs if r.get("kind") != "game"][0]
    game = [r for r in recs if r.get("kind") == "game"][0]
    t = TP(young)
    _assert_not_stale(t, "player")
    _assert_not_stale(TG(game), "game")
    assert young.get("metric_layer")
    assert "Every football metric we track" in t
    assert "control only, not applied" in t
    assert "shrunk ×0.25" in t
    assert "assignment missing or neutral 0" in t
    assert "Moved this line" in t
    assert "no hit-rate target is involved" in t
    assert "are wired in the R21 metric layer, but were not applied" not in t
    mets = [g["metric"] for g in young.get("checked_not_applied") or []]
    assert "R21 metric layer" not in mets
    assert "PFF unit grades" in mets
    assert "true personnel groupings and coverage shells (2026 participation)" in mets
    assert "offensive- and defensive-coordinator identity" not in mets
    assert "The R21 metric layer was applied to 1 player line" in TG(game)
    assert "Metrics actively used" in TG(game)
    assert "OC/DC play-caller tenure" in TG(game)
    assert "same-personnel H2H" in TG(game)
    assert "FTN blitz" in TG(game)
    assert "Control-only (already in the volume/game model)" in TG(game)
    assert "PFF unit grades" in TG(game)
    assert "fail-closed" in TG(game)  # fixture crew is still NOT FOUND
    # Slate copy keeps the layer section and still does not dump stale bullets.
    slate = {"season": 2026, "week": 12,
             "games": [{"game_id": "2026_12_CAR_TB", "away": "CAR", "home": "TB"}],
             "lines": [{"line_id": "x", "game_id": "2026_12_CAR_TB", "team": "CAR", "player": "Bryce Young",
                        "stat": "pass att", "floor": 25, "prediction": 35, "ceiling": 44}]}
    E.attach_to_slate(slate, recs)
    slim = slate["lines"][0]["why"]["text"]
    _assert_not_stale(slim, "slim")
    assert "football factors" in slim and "Seattle" not in slim
    assert "Tampa Bay's pass and run defense" in slim          # opponent named in plain words
    assert PW.find_leaks(slim) == []
    assert "PFF" not in slim                                   # generic remaining gaps stay on the Game tab
    _assert_not_stale(slate["games"][0]["why"]["text"], "game-slate")
    assert "R21 metric layer" in slate["games"][0]["why"]["tech"]


def test_input_audit_no_stale_unwired_claims():
    text = open(os.path.join(REPO, "football", "input_audit.py")).read()
    _assert_not_stale(text, "input_audit")
    assert "R21 metric layer" in text
    assert "pbp_participation_2026" in text
    assert "DISPLAY ONLY in the game file (PR #27)" not in text
    assert "NOT AVAILABLE (nflverse 404 / paid)" not in text
    assert "## Still unsourced or incomplete" in text or "Still unsourced or incomplete" in text
    assert "ftn_charting" in text or "FTN charting" in text
    assert "ngs_passing" in text or "NGS passing" in text
    assert "PFR" in text and "times_pressured" in text
    assert "OC/DC play-caller tenure" in text
    assert "same-personnel" in text
    assert "NOT IN PULLED STRUCTURED SOURCES" not in text
    # remaining gaps are only genuine leftovers, not wired Stage 2 feeds
    start = text.index("REMAINING_GAPS")
    end = text.index("rep['not_used']", start)
    gaps = text[start:end]
    assert "pbp_participation_2026" in gaps and "PFF unit grades" in gaps
    assert "offensive- and defensive-coordinator" not in gaps
    assert "FTN" not in gaps or "participation" in gaps  # FTN may be mentioned as a used proxy in the participation gap reason



if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("ALL OK")


def test_game_tab_counts_applied_lines_in_this_game_only():
    """The Game-tab summary must count metric-layer lines in THIS game, not the whole slate."""
    def rec(away, home, team, player, n=1):
        # minimal player row that build_records will treat as a published line
        return {"away": away, "home": home, "team": team, "player": player, "player_short": player,
                "stat": "pass yds", "prediction": 200, "floor": 150, "ceiling": 250}

    # two games on one published slate
    published = [
        rec("CAR", "TB", "CAR", "Bryce Young"),
        rec("CAR", "TB", "TB", "Baker Mayfield"),
        rec("CHI", "DET", "CHI", "Caleb Williams"),
        rec("CHI", "DET", "DET", "Jared Goff"),
        rec("CHI", "DET", "DET", "Amon-Ra St. Brown"),
    ]
    # metric layer matches every published row
    ml = {
        "ok": True,
        "reason": None,
        "lines": [
            {"game": f"{r['away']}@{r['home']}", "team": r["team"], "name": r["player"], "stat": r["stat"],
             "pred_in": 200, "pred": 204, "mult": 1.02, "floor": 150, "ceiling": 250,
             "metrics": [], "asof": "test", "weights_through": "test"}
            for r in published
        ],
    }
    games = [
        {"away": "CAR", "home": "TB", "adjustments": [], "checked_not_applied": []},
        {"away": "CHI", "home": "DET", "adjustments": [], "checked_not_applied": []},
    ]
    recs = E.build_records([], published, flags=E.load_flags(FLAGS),
                           games=games, asof="test", metric_layer=ml)
    game_recs = [r for r in recs if r.get("kind") == "game"]
    assert len(game_recs) == 2
    by = {(r["away"], r["home"]): r for r in game_recs}
    car = by[("CAR", "TB")]["metric_layer_summary"]
    chi = by[("CHI", "DET")]["metric_layer_summary"]
    assert "applied to 2 player lines in this game" in car
    assert "applied to 3 player lines in this game" in chi
    assert "applied to 5 player lines" not in car and "applied to 5 player lines" not in chi


def test_assigned_crew_note_is_rendered_on_the_game_tab():
    md = "# CAR @ TB, Mon 8:15\n\n- Weather: NOT FOUND\n- Referee crew: Clete Blakeman [ESPN]\n"
    rec = E.parse_game_markdown(md)
    assert rec.get("crew_status") == "assigned"
    assert rec.get("crew_note")
    text = E.render_game_tech(rec)
    assert "Referee crew was listed" in text
    assert "The crew is set (Clete Blakeman)" in E.render_game(rec)
    assert "true 0" in text
    missing = E.parse_game_markdown("# CAR @ TB, Mon 8:15\n\n- Referee crew: NOT FOUND\n")
    assert missing.get("crew_status") == "missing"
    assert any(x.get("metric") == "referee crew tendencies" for x in missing["checked_not_applied"])



def test_assigned_crew_zero_is_not_called_assignment_missing_on_player_card():
    """CTO #60 nit: a known crew with a true 0 prior must not say 'assignment missing or neutral 0'."""
    md = "# CAR @ TB, Mon 8:15\n\n- Weather: indoor\n- Referee crew: Clete Blakeman [ESPN]\n"
    game = E.parse_game_markdown(md)
    assert game.get("crew_status") == "assigned"
    vol = E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read())
    pub = E.parse_published_triplets(json.load(open(os.path.join(FX, "PUBLISHED.json"))))
    recs = E.build_records(vol, pub, flags=E.load_flags(FLAGS), games=[game], asof="test",
                           metric_layer=_metric_layer_payload())
    young = [r for r in recs if r.get("kind") != "game"][0]
    assert young.get("crew_status") == "assigned"
    assert "assignment missing or neutral 0" not in TP(young)
    assert "Referee crew tendencies" in TP(young)
    # missing crew still gets the fail-closed phrase
    missing = E.parse_game_markdown("# CAR @ TB, Mon 8:15\n\n- Referee crew: NOT FOUND\n")
    recs2 = E.build_records(vol, pub, flags=E.load_flags(FLAGS), games=[missing], asof="test",
                            metric_layer=_metric_layer_payload())
    young2 = [r for r in recs2 if r.get("kind") != "game"][0]
    assert young2.get("crew_status") == "missing"
    assert "assignment missing or neutral 0" in TP(young2)


def test_game_tab_lists_metrics_actively_used_and_only_genuine_gaps():
    recs = E.build_records(
        E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read()),
        E.parse_published_triplets(json.load(open(os.path.join(FX, "PUBLISHED.json")))),
        flags=E.load_flags(FLAGS),
        games=[E.parse_game_markdown(open(os.path.join(FX, "CAR_at_TB.md")).read())],
        asof="test",
        metric_layer=_metric_layer_payload(),
    )
    game = [r for r in recs if r.get("kind") == "game"][0]
    text = TG(game)
    assert text.index("Metrics actively used") < text.index("Other notes and remaining source gaps:")
    for label in (
        "opponent pass/run defense", "opponent points allowed", "rush EPA",
        "stadium kicker factor", "situational spots", "OL continuity / depth-chart starters",
        "special-teams penalties", "PROE / pace", "QB-WR chemistry", "referee crew tendencies",
        "FTN blitz / box / backfield / PA / RPO / screen / INT-worthy",
        "PFR pressure / blitz", "NGS passing metrics", "OC/DC play-caller tenure",
        "same-personnel H2H",
    ):
        assert label in text, label
    mets = [g["metric"] for g in game.get("checked_not_applied") or []]
    assert "PFF unit grades" in mets
    assert "true personnel groupings and coverage shells (2026 participation)" in mets
    assert all("coordinator" not in m.lower() for m in mets)
    assert all("FTN" not in m and "NGS" not in m and "PFR" not in m for m in mets)
    # layer off: no active-metrics section
    off = E.build_records(
        E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read()),
        E.parse_published_triplets(json.load(open(os.path.join(FX, "PUBLISHED.json")))),
        flags=E.load_flags(FLAGS),
        games=[E.parse_game_markdown(open(os.path.join(FX, "CAR_at_TB.md")).read())],
        asof="test",
        metric_layer=None,
    )
    off_game = [r for r in off if r.get("kind") == "game"][0]
    assert "Metrics actively used" not in TG(off_game)
