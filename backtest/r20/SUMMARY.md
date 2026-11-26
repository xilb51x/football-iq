# Round 20 backtests: summary (for CTO review)

Approved by James on Nov 26 2026 (t222u, "All"). Ran on GitHub Actions only, never on the box: [run 45878001307](https://github.com/xilb51x/football-iq/actions/runs/45878001307), about 1 minute.
Data: public nflverse play-by-play, snap counts and players for 2021–2026 regular season. 2021 is warm-up only. No betting or line columns are used; the script asserts this.
Walk-forward: every week is tuned only on earlier weeks. Verdicts use the held-out seasons 2023, 2024, 2025 and 2026 W1–11. 2022 is reported but not gated.
Keep rule:
- **Floors:** each held-out season needs hit ≥ control − 0.005 AND a tighter floor (higher sum floor / sum prediction).
- **Ceilings:** each held-out season needs coverage ≥ control − 0.005 AND a lower ceiling ratio.
- **B (opponent defense):** each held-out season needs lower MAE, and floor hit and ratio no worse.

Trials: control k 96, A1 z 81, A2 q 26, ceiling z 81, A2 qhi 26; B w-grid 7 each.

## A. Per-player floors/ceilings vs the live formula
Candidates:
- **A1:** prediction − z·(player's own SD), using the player's CV shrunk toward the pooled CV.
- **A2:** the player's own game-log quantile ratio.

Table cells show (hit Δ / floor-ratio Δ) vs control, for 2023 | 2024 | 2025 | 2026.

| Stat | A1 floor | A2 floor | Verdict |
|---|---|---|---|
| rec yds | -.002/+.092 · +.005/+.069 · +.013/+.067 · +.022/+.051 | +.006/+.108 · +.029/+.059 · +.011/+.096 · +.014/+.086 | **PASS (both)**. Floor rises from 25% to ~32–36% of the prediction with equal or better hit. |
| rush att | +.013/+.016 · +.002/+.045 · +.005/+.038 · **-.006**/+.045 | mixed (2023 looser) | FAIL. A1 is a near-miss: 2026 hit is 0.001 under the tolerance. |
| rush yds | hit ↑, ratio −.015…+.006 | hit ↑, looser | FAIL (not tighter) |
| rush+rec yds | mixed | mixed | FAIL |
| receptions | ±.00x | looser | FAIL (no gain over the Poisson .91 floor) |
| pass att / completions / pass yds | looser | looser | FAIL |

**Ceilings:** both candidates FAIL for every stat. They reach more coverage only by setting higher ceilings; none is tighter at equal coverage.

## B. Opponent-defense adjustments (MAE control → adjusted)
- **R15-06** (receiver depth/location vs opponent allowed): FAIL for both stats.
  - rec yds: 2023 23.41→23.35, 2024 23.08→23.14, 2025 23.12→23.15, 2026 23.75→23.75.
  - receptions: ±0.01.
- **R15-07** (RB gap vs opponent YPC by gap), rush yds: FAIL.
  - Improves 2023 (24.88→24.56), 2024 (25.73→25.64) and 2026 (26.08→25.87).
  - Worsens 2025 (26.27→26.33).
- **R15-12** (defensive starters out): FAIL for every stat.
  - Walk-forward always picked weight 0, so it produced no signal.

## Recommendation
- **Rec yds per-player floor (A1 or A2)** is the only candidate that passes. It still needs a port into thresholds.py, a shadow week, CTO review and James's OK before it goes live.
- **R15-07** is close enough to re-test with more history or a better prior. Everything else is dropped.

## Caveats
- **Prediction proxy:** a trailing 8-game mean, not the live volume model. Gains are relative to the same proxy for both arms.
- **R15-12 "out":** means absent from that game's defensive snaps, a proxy for inactive.
- **Precip trigger (PR #38):** its effect size is still untested.
