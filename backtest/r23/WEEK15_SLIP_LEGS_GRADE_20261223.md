# New model vs Week 15 Kalshi slip legs, MNF included (v1.0, Dec 23 2026)

James (Dec 23): "Did you grade your new scoring model against our kalshi slips for week 15 and MNF?"

Distinct settled slip legs with a box-score result: 946; 573 are yards, catches or attempts with all four chances below
(TD, INT and pass TD legs are not changed by R23). Every chance uses only games before Week 15. Aggregates only (no slip rows).

| Legs | n | hit | Brier: chance at purchase | live now (chance 2.1) | chance 2.2 (R23 spread) | R23 predictions + extra metrics (PRs 192/194/195) |
|---|---|---|---|---|---|---|
| all | 573 | 76.1% | .1759 | .1764 | .1753 | .1767 |
| High (purchase chance 78%+) | 380 | 81.3% | .1529 | .1513 | .1499 | .1518 |
| MNF NE@KC | 39 | 79.5% | .1551 | .1693 | .1634 | .1679 |
| runner stats | 91 | 82.4% | .1529 | .1608 | .1514 | .1480 |

- One week: every version is within .001 of the others on all legs. The multi-week walk-forward tests (R23_EXTRA_20261223.md,
  CHANCE_V22_EVERY_WEEK_20261222.md) are the real evidence; this week neither confirms nor contradicts them.
- MNF was worse for every new version (39 legs).
- As a filter: of the 380 High legs, the 279 the new model still rates 78%+ hit 84.6%; the 101 it drops hit 72.3%.
- Slips: 64 fully graded, 3 won. Expected wins: 8.38 at purchase chances, 6.93 with the new model. Both too high; long slips
  were the main loss (HIGH_CHANCE_LEG_REVIEW_20261222.md).
