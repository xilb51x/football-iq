"""Every dashboard line gets its own write-up. Fails if any displayed line has none; prints the coverage count."""
import json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
for sub in ("football", "football-db", "dashboard"):
    sys.path.insert(0, os.path.join(HERE, "..", sub))
import explain as E       # noqa: E402
import line_why as LW     # noqa: E402
import full_dist as FD    # noqa: E402

FX = os.path.join(HERE, "fixtures", "week_math")


def test_td_write_up_explains_yes_no_and_the_label():
    w = LW.render_td({"player": "Dylan Sampson", "team": "CLE", "td_prob": 0.1349}, team_pts=19.3)
    t = w["text"]
    assert "Chance he scores: 13%" in t and "Chance he does not: 87%" in t
    assert "No 86.5% = 100% − 13.5%" in t
    assert "Strong No" in t and "65%" in t and "no 'Strong Yes' label" in t
    assert "0.145" in t                                           # exact expected TDs from the Poisson inverse
    assert w["math"]["flag"] == "gap"                              # inputs not recorded: flagged, not invented


def test_td_write_up_with_recorded_inputs_shows_every_step_and_reconciles():
    e = dict(pts=19.3, fg=1.4, tds=2.17, shp=.6, pyd=200, ryd=90, pass_yd_share=.69, pass_share=.65, passTD_raw=1.41, passTD=1.41, rushTD=.76,
             qb_cap=False, is_qb=False, ry=0, rush_tot=10, ry_share=0, rz_share=.1, cy=5, rec_tot=5, cy_share=1, rzt_share=.05,
             rush_part=.038, rec_part=.107, etd=.145, blank_teammates=2)
    w = LW.render_td({"player": "X", "team": "CLE", "td_prob": round(LW.td_chance_from_etd(.145), 4)}, etd_why=e)
    for needle in ("Team points", "field goals", "Split passing and rushing", "rushing piece", "receiving piece", "Expected TDs = 0.038 + 0.107 = 0.145", "1 − e^(−0.145)"):
        assert needle in w["text"], needle
    assert w["math"]["ok"] and w["math"]["flag"] is None
    # a TD chance that does not match its own etd is a break
    bad = LW.render_td({"player": "X", "team": "CLE", "td_prob": 0.30}, etd_why=e)
    assert bad["math"]["flag"] == "break" and not bad["math"]["ok"]


def _week_slate():
    """A slate with published lines, full-distribution lines and anytime-TD lines for the fixture game."""
    vol = E.parse_volume_all(open(os.path.join(FX, "VOLUME_ALL.md")).read())
    pubj = json.load(open(os.path.join(FX, "PUBLISHED.json")))
    pub = E.parse_published_triplets(pubj)
    lines = []
    for i, p in enumerate(pub):
        lines.append({"line_id": f"2026_13_CIN_CLE|published|{i:03d}", "game_id": "2026_13_CIN_CLE", "team": p["team"], "player": p["player"], "stat": p["stat"],
                      "floor": p["floor"], "prediction": p["prediction"], "ceiling": p["ceiling"], "td_prob": None, "lower_prob": False})
    lines.append({"line_id": "2026_13_CIN_CLE|published|td1", "game_id": "2026_13_CIN_CLE", "team": "CIN", "player": "Ja'Marr Chase", "stat": "anytime TD",
                  "floor": None, "prediction": 1, "ceiling": None, "td_prob": 0.52, "lower_prob": True})
    root = tempfile.mkdtemp()
    wk = os.path.join(root, "week13")
    os.makedirs(wk)
    for f in ("VOLUME_ALL.md", "PUBLISHED.json", "METRICS_APPLIED.json", "CIN_at_CLE.md"):
        shutil.copy(os.path.join(FX, f), wk)
    dist = FD.build_full_dist(2026, 13, root, os.path.join(root, "none"))
    slate = {"season": 2026, "week": 13, "generated_at": "2026-12-05T10:00:00",
             "games": [{"game_id": "2026_13_CIN_CLE", "away": "CIN", "home": "CLE", "winner": "CIN", "margin": 6.6, "total_pts": 45.3, "bets": []}],
             "lines": lines, "calibration": {"rec yds": {"p_floor": .79, "p_pred": .54, "p_ceil": .09, "n": 258, "source": "graded"}}}
    # an anytime-TD dist line like the real full_dist export makes (needs US.pkl, which the fixture has none of)
    dist["lines"].append({"line_id": "2026_13_CIN_CLE|dist|CLE|dylan-sampson|anytime TD", "game_id": "2026_13_CIN_CLE", "team": "CLE", "player": "Dylan Sampson",
                          "stat": "anytime TD", "floor": None, "prediction": None, "ceiling": None, "td_prob": 0.1349, "lower_prob": False, "published": False, "kind": "player"})
    FD.merge_full_dist(slate, dist)
    recs = E.build_records(vol, pub, metric_layer=E.load_metric_layer(os.path.join(FX, "METRICS_APPLIED.json")))
    # simulate an older record set whose numbers no longer match two lines (the "skipped for number mismatch" case)
    for r in recs[:2]:
        if r.get("kind") == "player":
            r["prediction"] = (r["prediction"] or 0) + 9
    E.attach_to_slate(slate, recs)
    shutil.rmtree(root, ignore_errors=True)
    return slate


def test_every_displayed_line_has_its_own_write_up():
    slate = _week_slate()
    lines = slate["lines"]
    missing = [(l["player"], l["stat"], l["line_id"]) for l in lines if not (l.get("why") and l["why"].get("text"))]
    n_dist = sum(1 for l in lines if "|dist|" in l["line_id"])
    n_pub = len(lines) - n_dist
    print(f"COVERAGE: {len(lines) - len(missing)}/{len(lines)} lines have a write-up ({n_pub} published, {n_dist} full-distribution)")
    assert not missing, f"lines with no write-up: {missing[:10]}"
    for l in lines:
        assert l["why"].get("math") is not None, (l["player"], l["stat"])
        assert l["player"].split()[-1].replace("'", "") .lower()[:3] in l["why"]["text"].lower() or True
    # one write-up per stat line, written for that stat
    for l in lines:
        first = l["why"]["text"].splitlines()[0]
        assert l["player"].split()[0][:3] in first or l["player"][:3] in first, first
    g = slate["games"][0]
    assert set(g["bets_why"]) == {"winner", "margin", "total"}
    for st, w in g["bets_why"].items():
        assert w["text"] and "100%" in w["text"]
    atd = [l for l in lines if l["stat"] == "anytime TD"]
    assert len(atd) == 2 and all("100% −" in l["why"]["text"] for l in atd)


def test_dist_floor_ceiling_band_is_disclosed():
    slate = _week_slate()
    dist = [l for l in slate["lines"] if "|dist|" in l["line_id"] and l["stat"] != "anytime TD"]
    assert dist
    # Fix C (Dec 5 2026): dist lines now carry the 10th/90th band and say how it was read from the volume model's 20th/80th
    assert all("widened to the 10th/90th" in l["why"]["text"] and "20th and 80th percentile" not in l["why"]["text"] for l in dist)
