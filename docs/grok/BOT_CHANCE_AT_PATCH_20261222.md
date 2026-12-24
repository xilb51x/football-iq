# Trade bot: price legs with the page's chance (v1.1, Dec 24 2026, Claude -> Grok)

v1.1: live as bot 2.7.0 (Notte v20261224_200549, rollback v20261219_221202). Notte refuses `lambda`, so `clamp` is a nested def.

For: the Notte football slip bot (live 2.6.6; newest GitHub copy box-data-mirror notte/football-trade-bot/cloud/slip_bot_cloud_live.py
2.6.2). Bump to **2.7.0**. No change to orders, sizing, combo rules or the cash/400 rule. Football metrics only.

## Why
`leg_model_p()` ends with `return p if abs(p - leg["model_p"]) <= 0.02 else p`, so it always replaces the intake's model_p
with its own copy of the old three-anchor curve, even when the strike did not snap. Since chance v2 (PR 189) the intake prices
each leg from the player's own recent games; the bot throws that away. Week 15 review: High legs hit 81.1%, the old curve said
86.8%, chance v2 says 83.7% (backtest/HIGH_CHANCE_LEG_REVIEW_20261222.md).

From football-iq slips.mjs 1.1 each player leg carries `model.chance_at`: chance v2 points `[[x, P(stat >= x)], ...]` from
threshold - 6 to threshold + 6 plus one point each side (anytime TD: 1-3 TDs). Legs from an older page have none.

## Change
Replace `def leg_model_p(...)` (keep `p_at_least` as it is) with:

```python
def chance_at_p(lad, x):
    """P(stat >= x) from the leg's chance v2 points [[x, p], ...] (slip intake Dec 22 2026), read like the page's chanceAt().
    None when x is outside the points the leg carries, so the caller falls back to the old curve."""
    try:
        pts = [(float(a), float(b)) for a, b in lad]
    except (TypeError, ValueError):
        return None
    if not pts:
        return None
    def clamp(p):   # Notte rejects lambda ("Forbidden AST node: Lambda", Dec 24 2026), so a nested def
        return min(0.99, max(0.01, p))
    if x < pts[0][0] - 1e-9:
        return None
    for (x0, p0), (x1, p1) in zip(pts, pts[1:]):
        if x <= x1 + 1e-9:
            return clamp(p0 + (p1 - p0) * (x - x0) / (x1 - x0)) if x1 > x0 else clamp(p1)
    if abs(x - pts[-1][0]) < 1e-9 or pts[-1][1] <= 0.01:
        return clamp(pts[-1][1])
    return None

def leg_model_p(leg, threshold=None):
    """Model P(side) at threshold (default: the slip's requested line). Pass the matched strike after a snap.
    3.0 (Dec 22 2026): the requested line keeps the intake's model_p (chance v2); a snapped strike reads leg.model.chance_at,
    and only a leg without those points uses the old three-anchor curve."""
    x = leg["threshold"] if threshold is None else threshold
    snapped = threshold is not None and abs(float(threshold) - float(leg["threshold"])) > 1e-9
    if not snapped:
        return leg["model_p"]
    model = leg.get("model") or {}
    p = chance_at_p(model.get("chance_at"), float(x)) if model.get("chance_at") else None
    if p is None:
        p = p_at_least(model, leg["stat"], x)
    if p is None:
        return leg["model_p"]
    return p if leg["side"] == "over" else 1 - p
```

## Test (all must print ok)

```python
import importlib.util, sys
spec = importlib.util.spec_from_file_location("bot", "slip_bot_cloud_live.py"); B = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(B)
except Exception as e:
    print("import note:", type(e).__name__, e)
lad = [[10, 0.8], [15, 0.6], [20, 0.4], [25, 0.2], [30, 0.01]]
leg = dict(threshold=20, side="over", stat="rec yds", model_p=0.4,
           model=dict(floor=8, prediction=18, ceiling=30, p_floor=0.8, p_pred=0.5, p_ceil=0.15, chance_at=lad))
ok = lambda c, m: print(("ok   " if c else "FAIL ") + m) or c
r = [ok(B.leg_model_p(leg) == 0.4, "requested line keeps the intake model_p"),
     ok(abs(B.leg_model_p(leg, 15) - 0.6) < 1e-9, "Over snapped to 15 reads chance_at (60%)"),
     ok(abs(B.leg_model_p({**leg, "side": "under", "threshold": 20, "model_p": 0.6}, 25) - 0.8) < 1e-9, "Under snapped to 25 = 1 - 20%"),
     ok(abs(B.leg_model_p(leg, 17.5) - 0.5) < 1e-9, "between two points: straight line"),
     ok(abs(B.leg_model_p(leg, 40) - 0.01) < 1e-9, "past the last 1% point: 1%"),
     ok(B.leg_model_p(leg, 5) == B.leg_model_p({**leg, "model": {k: v for k, v in leg["model"].items() if k != "chance_at"}}, 5), "outside the points: old curve"),
     ok(abs(B.leg_model_p({**leg, "model": {k: v for k, v in leg["model"].items() if k != "chance_at"}}, 18) - 0.5) < 1e-9, "no chance_at: old curve at the prediction = p_pred")]
sys.exit(0 if all(r) else 1)
```

## Also
- Back up the live bot source to GitHub on every change (box-data-mirror has 2.6.2; the slips ran 2.6.6).
- Report: bot version, md5 of the deployed file, and the test output, as a CLAUDE-SYNC through the bridge.
