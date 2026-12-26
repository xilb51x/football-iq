"""P0 Dec 18 2026: R23 learned-model lines must show the real step-by-step math and end at the exact published number.

Week 15 had 273 lines flagged "Math doesn't add up yet" because the write-ups printed the old factor-layer arithmetic
(for example rush att: factor layer 11, published 13) instead of the R23 step that set the published number."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, os.path.join(HERE, "..", "football-db"))
import explain as E          # noqa: E402
import model_range as MR     # noqa: E402
import plain_words as PW     # noqa: E402
import reconcile as RC       # noqa: E402

DRV = ("team non-QB-designed rushes 22.0 x non-QB carry share 50.0%; published calibration x1.00 "
       "(uncalibrated median 11.0; walk-forward 2026 fit)")


def _vol(stat="rush att", med=11.0, fl=8.0, ce=14.0, n=12, drv=DRV):
    return {"model_floor": fl, "model_prediction": med, "model_ceiling": ce, "n": n, "driver": drv,
            "team": "SF", "player": "Christian McCaffrey", "stat": stat, "away": "SF", "home": "LA"}


def _r23_rec(stat, v0, r3, rng):
    """What thresholds.py writes to R23_APPLIED.json for one line (same arithmetic as _cons_lines)."""
    sc = r3 / float(v0)
    pr = int(round(r3))
    b = MR.band(stat, v0 * sc, rng, scale=sc)
    return dict(game="SF @ LA", team="SF", name="Christian McCaffrey", stat=stat, v0=v0, r23=r3, ratio=sc, clamp=[0.5, 1.8], pred=pr,
                band=list(b), floor=min(b[0], pr), ceiling=max(b[1], pr), range=rng,
                factor_layer=dict(pred_in=v0, mult=1.0, pred=v0, info_only=False), exact=True)


def _ends_at(res, stat, p):
    return any(f"prediction {p}" in ln for ln in RC.chain_lines(res, stat))


def test_r23_count_line_ends_at_published_number():
    rng = dict(kind="normal", p20=8.0, p50=11.0, p80=14.0, n=12)
    r = _r23_rec("rush att", 11, 13.37, rng)
    pub = {"floor": r["floor"], "prediction": 13, "ceiling": r["ceiling"]}
    layer = {"pred_in": 11.0, "mult": 1.0, "pred": 11, "floor": 7, "ceiling": 15, "metrics": [], "cap": {"lo": 0.9, "hi": 1.1}}
    res = RC.reconcile_r23_line("rush att", _vol(), r, layer=layer, pub=pub)
    assert res["ok"], res["issues"]
    assert res["summary"] == "Adds up."
    assert _ends_at(res, "rush att", 13)
    # the old factor-layer arithmetic is shown as replaced, never as the number that was published
    assert not any(i["code"] == "published_differs" for i in res["issues"])
    assert any("Not used" in ln for ln in RC.chain_lines(res, "rush att"))


def test_r23_yards_line_and_wrong_published_number_is_a_break():
    rng = dict(kind="normal", p20=40.0, p50=60.0, p80=80.0, n=10)
    drv = "carries x YPC 4.00 (shrunk 50 car); published calibration x1.00 (uncalibrated median 60.0; walk-forward 2026 fit)"
    vol = _vol("rush yds", med=60.0, fl=40.0, ce=80.0, drv=drv)
    r = _r23_rec("rush yds", 60, 71.6, rng)
    good = RC.reconcile_r23_line("rush yds", vol, r, pub={"floor": r["floor"], "prediction": 72, "ceiling": r["ceiling"]},
                                 sibling={"rush att": {"median": 15.0, "uncal": 15.0}})
    assert good["ok"], good["issues"]
    assert _ends_at(good, "rush yds", 72)
    bad = RC.reconcile_r23_line("rush yds", vol, r, pub={"floor": r["floor"], "prediction": 75, "ceiling": r["ceiling"]},
                                sibling={"rush att": {"median": 15.0, "uncal": 15.0}})
    assert not bad["ok"] and any(i["code"] == "published_differs" for i in bad["issues"])
    worse = RC.reconcile_r23_line("rush yds", vol, r, pub={"floor": r["floor"], "prediction": 72, "ceiling": r["ceiling"] + 10},
                                  sibling={"rush att": {"median": 15.0, "uncal": 15.0}})
    assert not worse["ok"] and any(i["code"] == "range_break" for i in worse["issues"])


def test_r23_ratio_outside_the_guard_is_a_break():
    rng = dict(kind="normal", p20=2.0, p50=3.0, p80=4.0, n=10)
    r = _r23_rec("receptions", 3, 6.2, rng)   # x2.07, above the x1.8 guard
    res = RC.reconcile_r23_line("receptions", None, r, pub={"floor": r["floor"], "prediction": 6, "ceiling": r["ceiling"]})
    assert any(i["code"] == "clamp_break" for i in res["issues"])


def test_r23_rush_rec_line_is_not_checked_as_a_sum():
    rng = dict(kind="normal", p20=50.0, p50=70.0, p80=90.0, n=10)
    r = _r23_rec("rush+rec yds", 70, 84.2, rng)
    res = RC.reconcile_r23_line("rush+rec yds", None, r, pub={"floor": r["floor"], "prediction": 84, "ceiling": r["ceiling"]})
    assert res["ok"], res["issues"]
    assert _ends_at(res, "rush+rec yds", 84)
    assert not any(i["code"] == "sum_break" for i in res["issues"])


def test_older_build_reads_published_medians(tmp_path):
    (tmp_path / "PUBLISHED_MEDIANS.md").write_text(
        "# Model medians\n\n"
        "- SF @ LA | Christian McCaffrey 9 rush att | model 11 rush att (R23 learned-model prediction 13) | Poisson 10th percentile\n"
        "- SF @ LA | Christian McCaffrey 40 rush yds | model 60 rush yds | model range 10th percentile\n")
    r23 = E.load_r23(str(tmp_path))
    assert r23 and len(r23) == 1 and r23[0]["v0"] == 11 and r23[0]["pred"] == 13 and r23[0]["exact"] is False
    pub = {"team": "SF", "player": "Christian McCaffrey", "stat": "rush att", "prediction": 13, "away": "SF", "home": "LA"}
    ln = E.match_r23_line(r23, pub)
    assert ln is not None
    fl, ce = MR.band("rush att", 13.0, dict(kind="normal", p20=8.0, p50=11.0, p80=14.0, n=12), scale=13 / 11)
    res = RC.reconcile_r23_line("rush att", _vol(), ln, pub={"floor": min(fl, 13), "prediction": 13, "ceiling": max(ce, 13)})
    assert res["ok"], res["issues"]
    assert any(i["code"] == "r23_raw_not_saved" and i["severity"] == "note" for i in res["issues"])


def test_build_records_r23_line_is_clean_and_plain():
    rng = dict(kind="normal", p20=8.0, p50=11.0, p80=14.0, n=12)
    r = _r23_rec("rush att", 11, 13.37, rng)
    vol = [dict(_vol(), driver=DRV)]
    pub = [{"team": "SF", "player": "Christian McCaffrey", "player_short": "C.McCaffrey", "stat": "rush att", "prediction": 13,
            "floor": r["floor"], "ceiling": r["ceiling"], "away": "SF", "home": "LA"}]
    ml = {"ok": True, "lines": [{"game": "SF @ LA", "team": "SF", "name": "Christian McCaffrey", "stat": "rush att", "pred_in": 11.0,
                                 "mult": 1.0, "pred": 11, "floor": 7, "ceiling": 15, "metrics": [], "cap": {"lo": 0.9, "hi": 1.1},
                                 "superseded_by": "r23"}], "registry": []}
    recs = E.build_records(vol, pub, metric_layer=ml, r23=[r])
    rec = [x for x in recs if x.get("kind") == "player"][0]
    assert rec["math"]["flag"] is None, rec["math"]
    assert "prediction 13" in rec["text"]
    assert "publishes as 11" not in rec["text"]
    assert PW.find_leaks(rec["text"]) == [], PW.find_leaks(rec["text"])
    json.dumps(rec)


def test_r23_stats_cover_every_stat_the_model_keeps():
    """Dec 26 2026: QB stats were added to r23_model.KEEP_STATS (r23-2) but not to explain.R23_STATS, so the fresh
    write-up check failed 52 QB lines. The two lists must name the same stats."""
    import ast, pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / 'football' / 'r23_model.py').read_text()
    keep = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'KEEP_STATS' for t in n.targets))
    import explain as _E
    assert set(_E.R23_STATS) == set(keep)
