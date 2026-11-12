# Round 10: lagging metrics, game-analysis features, edge catalog, familiarity (2026-10-26)
Code and data: backtest/improve_round10_20261026/ (venv /workspace/r10venv). Hypotheses R10-01..R10-36 are in HYPOTHESES.md.
Nothing went live. week7/, run.sh and apply_after_mnf.sh were not touched. model_flags.json `lower_probability` is unchanged, so the ▽ rates need no refit.

## Best result per metric
| Metric (baseline) | Best R10 result | Status |
|---|---|---|
| Winners (.674 b15) | No classifier or edge beats Elo picks (LR .639, GBM .641 vs Elo .642 history). Confidence tier "Elo p≥.75": history hit .769 on 15% of games; 2026 13/89 at .769. With Elo and the model agreeing: 12/89 at .750 | Pick unchanged; tier PREPARED (display only) |
| Receptions (.848 on these lines) | P(hit) tier: .890 at 61% coverage; top-40% .909 pooled, but HOLD .89 | Miss (narrow) |
| Rec yds (.815) | Tier .917 at 23% coverage; fails PNO, W7 and W7E (small n) | Miss |
| Rush yds (.768) | Top-20% tier .903 pooled; HOLD .82 | Miss |
| Rush+rec (.697) | Top-20% .85 | Miss |
| Team sacks (.733) | NB publish-if-P≥.90: .947 at 10.6% coverage, but fails W6 with a Poisson variant; refit floors are 58% zeros | Miss (R7-36 still the reference) |

## Edges (which are real, and how large)
See edge_catalog.md for the full list. Strongest player effects:
- returning from ≥2 missed games: rec yds −25%, pass yds −34%
- top target teammate out: +11–13% targets/receptions/yds
- revenge game for receivers: +6–11%
- RB vs weak run D: +12%
- RB on a ≥7-pt favorite: +9%
- cold/wind: −6 to −9% passing, +5 to +9% RB rushing

Not supported: QB revenge, defenders vs former team, player-vs-team career splits, and every team, coach, place and referee factor for winners.

## Ready to apply
Nothing passes KEEP for the model or for floor publishing.

Display-only candidates James could approve (no live change made):
1. The winner confidence tier from Elo probability (p≥.75, optionally with the model agreeing).
2. The edge scan (edges.py → edge_scan_wk8.md) as an "analysis" block in the message.

If (1) replaces the current winner flag rule, refit the `lower_probability` rates with a backup first.

## Week 8 familiarity / revenge (data-based; 1-game attributions filtered as noise)
- Geno Smith (NYJ) vs LV: first meeting since leaving. The QB revenge effect is NOT supported.
- T.J. Hockenson (MIN) at DET: old move. He played 19 games under Campbell (receptions +3%, tiny).
- Tyler Conklin (DET) vs MIN: old move, effect small.
- Defenders: D.J. Wonnum (DET) vs MIN, Joshua Uche (MIA) vs NE, Poona Ford (LA) vs LAC. Effect not supported.
- DAL@PHI tonight (Mon 10/26, 8:15 PM ET): no qualifying familiarity matchups for relevant-role players, and no measured edges active. Forecast 59F, wind 5 mph.
- Files: familiarity_wk8_clean.csv, edge_scan_wk8.md, edge_scan_DAL_PHI.md.
