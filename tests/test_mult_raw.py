"""Dec 18 2026 (Week 15 Shedeur Sanders pass yds): the publish re-ran the model range with the factor layer's 4-decimal multiplier,
while the layer used the exact one. When the floor edge lands on .5, the two round apart (162.497 -> 160, 162.503 -> 165) and the
write-up math check fails. The layer now saves mult_raw and the publish uses it."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "football"))
sys.path.insert(0, HERE)
import metric_layer as ML  # noqa: E402
import model_range as MR  # noqa: E402
from test_metric_layer import _state  # noqa: E402

SANDERS = dict(kind="normal", p20=191.537, p50=242.452, p80=293.367, n=3)


def test_rounded_multiplier_can_flip_a_floor():
    # the Week 15 numbers: a 4-decimal multiplier and the exact one straddle the .5 edge of the floor
    hits = []
    for k in range(-500, 500):
        exact = 1.0011 + k * 1e-8
        a = MR.band("pass yds", 240 * exact, SANDERS, scale=exact)
        b = MR.band("pass yds", 240 * round(exact, 4), SANDERS, scale=round(exact, 4))
        if a != b:
            hits.append((exact, a, b))
    assert hits, "expected the 4-decimal multiplier to give another floor for some exact multipliers near 1.0011"


def test_layer_saves_exact_multiplier_and_publish_uses_it():
    out = ML.Live(_state(), 2026, 13).apply("CAR", "Bryce Young", "pass yds", 200, ctx={"vol_ratio": 1.0, "range": SANDERS})
    assert "mult_raw" in out and round(out["mult_raw"], 4) == out["mult"]
    fl, ce = MR.band("pass yds", 200 * out["mult_raw"], SANDERS, scale=out["mult_raw"])
    assert (out["floor"], out["ceiling"]) == (min(fl, out["pred"]), max(ce, out["pred"]))   # the publish's formula gives the layer's numbers
    src = open(os.path.join(HERE, "..", "football", "thresholds.py")).read()
    assert re.search(r"_sc=float\(_mlx\.get\('mult_raw',_mlx\['mult'\]\)\)", src)
    rec = open(os.path.join(HERE, "..", "football", "reconcile.py")).read()
    assert 'layer.get("mult_raw", layer["mult"])' in rec
