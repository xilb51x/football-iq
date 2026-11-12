# Week 7 MNF self-analysis and Round 13 tests (DAL 38, PHI 21)

Written Tue Oct 27 2026, about 12:30 AM ET.

**KEEP rule:** a candidate must improve on ALL test sets, must not lower published winners, can't use look-ahead data, and can't use betting-market lines, totals or spreads as inputs.

**Test sets:**
- 2026 sets: W5, W6, W7 early, W7 late, MNF.
- History: walk-forward 2022-25 for the floor rules, and 2015-25 Elo for the total and star tiers.

**Harness:** backtest/improve_round13_20261027/ (data13.py, r13.py, r13_total.py, r13_tpfloor.py, r13_totpick.py, r13_hist.py, plus the pkl results).

## Each miss: root cause or variance

| Miss | Cause | Verdict |
|---|---|---|
| Total 38 vs 59 | **Efficiency, not volume.** DAL ran a normal number of plays at 6.4 yards per play. The model's points-per-drive inputs were low for both offenses, especially PHI with McKee. The Elo total (48) was closer. | Model bias. Tested as R13-01. |
| DAL sacks floor 3 (actual 2) | k .74 × median 4 gives 3, which sits above the Poisson 85% point for λ 4. A count stat needs a distribution floor, not a multiplier. | Rule flaw. R13-02 fixes it. |
| PHI sacks floor 1 (actual 0) | DAL allowed 0 sacks. A floor of 1 is the minimum count. | Variance. |
| J. Williams 0 rec, Goodson 0 rec | Lead script: 25 carries, and the RB check-down role disappeared. | Script-driven. Tested as R13-03 and R13-04. The segment is too small to beat live. |
| Ferguson 0 rec / 0 yds | Targets concentrated on Lamb, Pickens and Flournoy. No injury or role flag beforehand. | Variance, with no pregame signal found. |
| Dak 15 completions (floor 16) | Attempts landed exactly at the 27 floor, and the completion floor wasn't tied to the attempt floor. | Rule gap. Tested as R13-05. |
| First TD team / first TD scorer | 53% and 19% calls. | Variance. |
| TD model under-level | Brier .288 vs .248 for the base rate. It assumed a 38-point game, but 7 TDs were scored. Ranking was good: the top 6 caught 5 of 6 scorers. | Total-driven. It inherits R13-01. |

## Lessons
1. **Total level drives everything.** A 21-point total miss pulled down TD probabilities, receiving yards and completions together. R13-01 (Elo total blend) is the best lever. It failed only on the team-points floor ratio.
2. **Count stats need distribution floors.** The Poisson sack rule (R13-02) lifts hit rate on every 2026 set and every history season at an equal or better floor ratio.
3. **Lead-script RB receiving is a real effect.** It doesn't show up in a large enough sample to beat the live k yet. Keep collecting.
4. **Completions should respect the attempt floor.** The rule works on 2026 but fails on history, so it is not adopted.
5. **The TD model ranks well but is under-calibrated in shootouts.** Show its p as display only (step 5a) until the total level improves.

## Round 13 candidates

| ID | Metric | Rule | Result | Verdict |
|---|---|---|---|---|
| **R13-01** | game total | Blend the published total with the walk-forward Elo total, w .25 | MAE improves on every set (ALL 11.35 vs 11.59; MNF 17.88 vs 20.00). History: w .25 and .5 beat the proxy in every season. Within-7 .352 vs .33. **But** the team-points floor ratio drops (.459 vs .464) with hit tied at .907. | **FAIL (strict KEEP), near-pass.** Not applied. Recommend to James. |
| **R13-02** | team sacks | Floor = largest n with Poisson P(X≥n \| λ = median) ≥ .85, replacing k .74. count_floor_1 kept. | 2026 ALL hit .767 → .826 at ratio .473 vs matched frontier .458. By set: W5 .933, W6 .714, W7e .833, W7l .875, MNF .5 (was 0/2). History 2022-26: hit up every season. Mean A .724 → .845, ratio .458 vs frontier .459 (tie). Mean D .740 → .852, .454 vs .448. Also passed: tau .80 (.791/.542), tau .90 (.826/.468), cap-2 (.791/.527). | **PASS, APPLIED** (tau .85) |
| R13-03 | RB rush/rec | Segment k for RBs in a projected lead script | Segment too small. No set improves on all splits. | FAIL |
| R13-04a | receptions | Segment k for pred ≤ 3 | Identical to live on all sets. | FAIL |
| R13-04b | receptions | Floor cap 1 for pred ≤ 3 | 2026 .856/.457 vs matched .858/.442. History identical to live. | FAIL |
| R13-05 | completions | Floor = attempt floor × comp% quantile (q .10 / .20) | q .10 passes 2026 (.958/.591 vs .538) but fails history (.966/.549 vs frontier .561). q .20 is worse. | FAIL |

**Effect of the applied change:** on the MNF rebuild, the only number that changes is Dallas sacks 3 → 2. Under the new rule the actual 2 would have been a hit, so MNF team sacks would grade 1/2.

## Display-only labels (step 5)
Numbers unchanged. The off switches are in model_flags.json display_r13.

- **(a) TD model pick line.**
  - Shown per team for published players with model p ≥ .50.
  - Text: "model p 50%+ tier scored: 53% hist / 63% 2026".
- **(b) Questionable-now-active tag on stat lines.**
  - Text: "lines hit 72% in 2026". The 72% figure is from Round 11.
- **(c) ★ on the winner when Elo win prob ≥ .75.**
  - Right 77% in 2015-25 (416 of 539, 17.9% of games) and 13 of 17 in 2026.

No MNF item qualified for (a) or (c). Those paths were exercised in scratch builds with lowered cuts.
