# "Lower probability" flag — DRAFT (round 8, Oct 26 2026; NOT live)
Rule (James, 10:58 AM ET): after ~100 hypotheses per metric, keep the best rule and flag metrics that stay under 90% with their measured hit rate.
Hit = actual ≥ floor. Rates = 2026 walk-forward backtest, weeks 2–7 (TUNE wk2-4, HOLD wk5, W6, W7 TNF, PIT@NO, W7 1 PM), current live k.

| Metric | Floor hit rate (2026 backtest) | Flag? | Tag text |
|---|---|---|---|
| completions | 93% | no | — |
| pass att | 92% | no | — |
| rush att | 92% | no | — |
| team points | 91% | no | — |
| pass yds | 90% | no | — |
| team total yds | 93% now → 97% after round-8 k 0.65 | no | — |
| receptions | 84% | yes | `lower probability: floor reached 84% of the time` |
| rec yds | 81% | yes | `lower probability: floor reached 81% of the time` |
| team sacks | 79% overall; 90% when P(≥1 sack) ≥ .90 (≈half of games), ~85% otherwise | yes, only on non-qualifying games | `lower probability: floor reached about 85% of the time` |
| rush yds | 77% | yes | `lower probability: floor reached 77% of the time` |
| rush+rec yds | 74% | yes | `lower probability: floor reached 74% of the time` |
| winner pick | 63% now; 67% (60/89) with the round-8 Elo blend | yes (target 75%) | `lower probability: projected winner right 67% of the time (60 of 89)` |

## How it would display (mock, using today's DAL@PHI lines format)
Legend line, added once under the THREE NUMBERS header:
> LOWER PROBABILITY (Oct 2026): lines tagged ▽ are the best rule found after testing (see backtest/HYPOTHESES.md) but their floor is still reached less than 90% of the time; the tag shows the measured 2026 rate. Untagged lines reach their floor at least 90% of the time.

Per line (tag after the triplet; numbers unchanged):
```
- Winning margin: Dallas by 2.3 ▽ winner right 67% of the time (60 of 89)
- Dallas: team total yards floor 210 / prediction 325 / ceiling 425
- Philadelphia: team sacks floor 1 / prediction 2 / ceiling 4 ▽ floor reached ~85%
- CeeDee Lamb: receptions floor 3 / prediction 6 / ceiling 9 ▽ floor reached 84%
- CeeDee Lamb: rec yds floor 35 / prediction 75 / ceiling 125 ▽ floor reached 81%
- Saquon Barkley: rush yds floor 30 / prediction 60 / ceiling 100 ▽ floor reached 77%
- Saquon Barkley: rush+rec yds floor 55 / prediction 80 / ceiling 125 ▽ floor reached 74%
```
(player numbers above are illustrative of the format only.)

Implementation when approved: thresholds.py line emit — append `f" ▽ floor reached {RATE[cat]:.0%}"` for cat in RATE (rates kept in model_flags.json `lower_probability` and refreshed by the weekly refit); team sacks: tag only if Poisson P(X≥floor) < .90 under the live team-sacks model; winner tag on the "Winning margin" line. PUBLISHED.json strings would carry the tag, so published_sync/grading must strip it (`line.split(' ▽')[0]`) before parsing.
