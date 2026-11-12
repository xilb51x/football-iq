# Backtest log — walk-forward, 2026 weeks 2-6 (TNF)

## Protocol (no look-ahead)
- To predict week W, the model (backtest/bt.py, a faithful re-implementation of the core of gen.py score model + volume.py volume/share model) sees only pbp with week < W, snap counts with week < W.
- Actives for week W: nflverse weekly roster status ACT for week W (game-day inactives are INA, known ~90 min before kickoff) minus players listed Out/Doubtful on that week's official injury report (nflverse injuries, as of that week). Players whose week-W status is uncertain are therefore resolved with kickoff-time information — flagged proxy.
- QB for week W = the player who threw most passes for that team in week W (proxy for the announced starter; flagged look-ahead proxy, known pre-kickoff in nearly all cases).
- Not reproducible walk-forward, so excluded from the backtest: hand-written QB notes, weather/wind, travel flags, IQ audit / 3.3 pressure check, two-source roster gate. The backtest therefore validates the core model, not those overlays.
- Week 1 skipped: no current-season prior (rulebook current-season-only rule makes it impossible). Week 2 uses a single prior game, so it is extremely noisy.
- Split: TUNE = weeks 2-4 (48 games), HOLDOUT = week 5 + week 6 TNF SEA@DEN (16 games; 15 decided — one tie excluded from winner).
- **Honesty note:** every keep/reject decision below looked at HOLDOUT (as the task instructed: keep only if the holdout does not get worse). That means the holdout was used for selection and is now partially contaminated (the final model's TUNE macro is 0.374 vs 0.378 at baseline while HOLDOUT rose 0.401 -> 0.422, a classic sign of fitting the holdout). A fresh, untouched holdout is week 6 Sunday/Monday (Oct 18-19); it must be scored after those games before any further change.

## Accuracy definitions (fixed before round 0, never relaxed)
- Game winner: straight-up % (ties excluded). Margin hit: |pred - actual| <= 7. Total hit: within 7. Team points: within 4.
- Player hit within: pass yds ±30, rush yds ±15, rec yds ±15, pass att ±4, completions ±3, rush att ±3, receptions ±1. Team sacks ±1 (Poisson median), team total yards ±40.
- Headline = hit rate on PUBLISHED lines (lines that the thresholds.py blank rules would show). MAE and bias (pred - actual; negative = under-projected) reported on the same lines.
- Player lines scored only for players who actually recorded a play in week W (projected players who did not play are counted separately as DNP).
- Macro = unweighted mean of the 13 category hit rates (selection criterion).

## Round-by-round (hit rate, published lines) — TUNE / HOLDOUT
| Round | Change | winner | margin | total | team points | team sacks | team total yards | pass att | completions | pass yds | rush att | rush yds | receptions | rec yds | Macro T/H | Decision |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0_baseline | Production model as of this morning (lower-of-two medians, ppd shrink 0.6, home +1.5) | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.59/0.56 | 0.28/0.25 | 0.32/0.48 | 0.36/0.36 | 0.16/0.20 | 0.49/0.37 | 0.40/0.35 | 0.33/0.38 | 0.31/0.41 | 0.378/0.401 | baseline |
| R1_pr_offset | Add league all-situation minus neutral-state dropback gap to base pass rate (pass att biased low) | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.61/0.56 | 0.32/0.38 | 0.36/0.40 | 0.36/0.32 | 0.12/0.16 | 0.45/0.32 | 0.37/0.35 | 0.33/0.39 | 0.30/0.37 | 0.376/0.393 | rejected (holdout macro not better) |
| R2_pick_mean | Median = method b (projected mean path) instead of lower-of-two (lower-of-two biased every volume stat low) | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.59/0.56 | 0.32/0.38 | 0.32/0.48 | 0.40/0.32 | 0.20/0.16 | 0.42/0.37 | 0.33/0.35 | 0.34/0.41 | 0.35/0.39 | 0.380/0.406 | KEPT |
| R3_pick_avg | Median = average of method a and b | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.59/0.56 | 0.31/0.34 | 0.36/0.36 | 0.32/0.28 | 0.16/0.08 | 0.44/0.38 | 0.38/0.36 | 0.36/0.36 | 0.34/0.37 | 0.379/0.380 | rejected (holdout macro not better) |
| R4_vol_level | R2 + pass-rate offset + mean plays + YPA prior at league | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.61/0.53 | 0.35/0.38 | 0.48/0.36 | 0.44/0.32 | 0.20/0.08 | 0.49/0.37 | 0.42/0.40 | 0.35/0.39 | 0.33/0.39 | 0.411/0.389 | rejected (holdout macro not better) |
| R5_ypa_league | R2 + YPA shrink prior = league YPA (was 95% of league) | 0.54/0.67 | 0.50/0.50 | 0.33/0.44 | 0.29/0.25 | 0.59/0.56 | 0.35/0.41 | 0.32/0.48 | 0.40/0.32 | 0.16/0.16 | 0.42/0.37 | 0.33/0.35 | 0.34/0.41 | 0.35/0.39 | 0.379/0.408 | KEPT |
| R6_score_shrink04 | R5 + team pts/drive regression 0.6 -> 0.4 of deviation | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.62/0.56 | 0.34/0.41 | 0.32/0.48 | 0.44/0.32 | 0.12/0.16 | 0.43/0.38 | 0.33/0.37 | 0.35/0.39 | 0.36/0.39 | 0.382/0.411 | KEPT |
| R7_rush_eff | R6 + YPC prior 50 -> 100 carries, run-D notch 10% -> 5% | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.62/0.56 | 0.33/0.38 | 0.32/0.48 | 0.44/0.32 | 0.12/0.16 | 0.43/0.38 | 0.36/0.37 | 0.35/0.39 | 0.36/0.39 | 0.383/0.409 | rejected (holdout macro not better) |
| R8_redis05 | R6 + injury redistribution 80% -> 50% of vacated share | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.62/0.56 | 0.34/0.41 | 0.32/0.48 | 0.44/0.32 | 0.12/0.16 | 0.43/0.36 | 0.36/0.35 | 0.35/0.38 | 0.36/0.40 | 0.383/0.408 | rejected (holdout macro not better) |
| R9_team_shrink_k2 | R6 + shrink team plays and base pass rate toward league with 2 pseudo-games | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.29/0.38 | 0.28/0.44 | 0.44/0.32 | 0.20/0.16 | 0.43/0.45 | 0.36/0.37 | 0.34/0.43 | 0.32/0.41 | 0.377/0.416 | KEPT |
| R10_share_k1 | R9 + shrink carry AND target shares toward group mean (1 pseudo-game) | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.32/0.38 | 0.28/0.44 | 0.44/0.32 | 0.20/0.16 | 0.47/0.43 | 0.35/0.38 | 0.38/0.41 | 0.27/0.37 | 0.381/0.411 | rejected (holdout macro not better) |
| R11_carry_share_k1 | R9 + shrink carry shares only (1 pseudo-game) | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.32/0.38 | 0.28/0.44 | 0.44/0.32 | 0.20/0.16 | 0.47/0.43 | 0.35/0.38 | 0.34/0.43 | 0.32/0.41 | 0.382/0.415 | rejected (holdout macro not better) |
| R12_pr_offset_again | R9 + pass-rate offset (retest of R1) | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.29/0.34 | 0.32/0.44 | 0.44/0.32 | 0.16/0.12 | 0.40/0.41 | 0.38/0.40 | 0.35/0.43 | 0.36/0.38 | 0.380/0.407 | rejected (holdout macro not better) |
| R13_ypa_l2w025 | R9 + YPA last-2 weight 0.5 -> 0.25 | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.30/0.38 | 0.28/0.44 | 0.44/0.32 | 0.20/0.20 | 0.43/0.45 | 0.36/0.37 | 0.34/0.43 | 0.32/0.41 | 0.378/0.419 | KEPT |
| R14_home20_shrink03 | R9 + pts/drive regression 0.4 -> 0.3, home field +1.5 -> +2.0 | 0.56/0.80 | 0.48/0.50 | 0.31/0.38 | 0.31/0.31 | 0.61/0.56 | 0.29/0.38 | 0.28/0.48 | 0.40/0.32 | 0.20/0.16 | 0.43/0.36 | 0.33/0.35 | 0.35/0.43 | 0.32/0.42 | 0.376/0.419 | KEPT |
| R15_l4w04 | R9 + pass-rate last-4 weight 0.6 -> 0.4 | 0.54/0.73 | 0.48/0.50 | 0.29/0.31 | 0.32/0.34 | 0.60/0.56 | 0.29/0.38 | 0.28/0.44 | 0.44/0.32 | 0.20/0.16 | 0.43/0.45 | 0.36/0.37 | 0.34/0.43 | 0.32/0.41 | 0.377/0.416 | rejected (holdout macro not better) |
| R16_R13+R14 | R9 + R13 + R14 combined | 0.56/0.80 | 0.48/0.50 | 0.31/0.38 | 0.31/0.31 | 0.61/0.56 | 0.30/0.38 | 0.28/0.48 | 0.40/0.32 | 0.16/0.20 | 0.43/0.36 | 0.33/0.35 | 0.35/0.43 | 0.32/0.42 | 0.374/0.422 | FINAL (R13+R14 combined) |

## Final model (R16) vs baseline — HOLDOUT detail
| Category | n | hit (base -> final) | MAE (base -> final) | bias (base -> final) | 2025 noise ceiling* |
|---|---|---|---|---|---|
| winner | 16 | 67% -> 80% | — -> — | — -> — | not computed |
| margin | 16 | 50% -> 50% | 10.7 -> 9.7 | -1.0 -> 1.1 | not computed |
| total | 16 | 44% -> 38% | 10.7 -> 11.1 | -2.5 -> -1.6 | not computed |
| team points | 32 | 25% -> 31% | 7.8 -> 7.5 | -1.3 -> -0.8 | ~36% |
| team sacks | 32 | 56% -> 56% | 1.7 -> 1.7 | -0.8 -> -0.9 | ~62% |
| team total yards | 32 | 25% -> 38% | 73.6 -> 69.2 | -27.6 -> -8.1 | ~43% |
| pass att | 25 | 48% -> 48% | 7.9 -> 7.3 | -4.2 -> -3.4 | ~50% |
| completions | 25 | 36% -> 32% | 5.6 -> 5.0 | -2.9 -> -1.7 | ~56% |
| pass yds | 25 | 20% -> 20% | 76.6 -> 71.9 | -29.2 -> -11.7 | ~44% |
| rush att | 42 | 37% -> 36% | 4.5 -> 4.0 | 1.1 -> 1.7 | ~67% |
| rush yds | 49 | 35% -> 35% | 29.0 -> 27.0 | -3.0 -> 4.0 | ~56% |
| receptions | 139 | 38% -> 43% | 1.7 -> 1.6 | -0.0 -> 0.1 | ~67% |
| rec yds | 95 | 41% -> 42% | 26.0 -> 25.0 | -4.9 -> 1.2 | ~56% |

*Noise ceiling: 2025 season, each player-game predicted with that player's OWN full-season median (an in-sample oracle no real model can beat; backtest/ceiling.py). Team rows use the team's own season mean. Winner/margin/total ceilings not computed (no 2026 market lines in the data); holdout is only 15-16 games, so ±12 pts of sampling noise on those rows.

## Blank decisions (were blanks actually volatile?)
Scored the would-be median of each blanked line against the same tolerances (R16):
- TUNE: published 33.6% hit; blanked 'minor role' 67%, 'change-of-pace' 63%, 'small sample n<3' 44%, 'volatile' 44%, 'trail script' 25%, 'yds/catch' 25%, 'backup QB n<3' 32%.
- HOLDOUT: published 39.2%; 'minor' 63%, 'cop' 50%, 'n<3' 43%, 'volatile' 51%, 'trail' 38%, 'ypc' 40%, 'QB n<3' 48%.
- Verdict: 'trail script' and 'yds/catch' blanks are justified (they miss more than published lines). 'Minor role' and 'volatile' blanks are NOT justified by hit rate: small numbers are easy to hit within a fixed ±15/±1 band, so they hit more often (but their MAE is higher for 'volatile': 20-25 vs 15-17). Kept the blank rules (user's rule: a blank beats a weak number), but this is noted.

## Changes kept and ported to production (gen.py / volume.py)
1. R2 — median = method-b mean path (volume.py `two`, PICK='b'). **This overrides rulebook §11.2 'use the lower of the two methods'**, which the backtest shows biases every volume stat low (pass yds bias -46 on TUNE). `PICK=lower ./run.sh` restores the rulebook rule.
2. R5 — QB YPA shrink prior = league YPA (was 95% of league).
3. R6/R14 — team points per drive: 0.3 x (offense - league) + 0.3 x (opp defense - league) (was 0.6/0.6).
4. R9 — team plays and base pass rate shrunk toward league with 2 pseudo-games.
5. R13 — QB YPA = 75% season / 25% last 2 (was 50/50).
6. R14 — home field +2.0 (was +1.5; rulebook silent, JUDGMENT).

## Rejected
R1/R12 pass-rate offset, R3 average of methods, R4 combined volume fixes, R7 YPC prior/notch, R8 redistribution 50%, R10/R11 share shrink, R15 pass-rate window — each lowered holdout macro (R11 by 0.001 with better MAE; rejected under the strict rule).

## Remaining systematic errors (not fixed)
- Pass att still -3.4 and pass yds -12 (holdout) / -28 (tune) under-projected; workhorse RB carries over-projected (+3 to +4 for 16+ carry projections, mostly regression from small samples).
- Week 2 (1 prior game) dominates TUNE error; small samples are the main limiter.

---
# Round 17 - automated opponent matchup adjustments + ablation (Sat Oct 17, 11:25 PM - 11:45 PM ET)

## Protocol (fixed before running)
- Same walk-forward (data from weeks < W only), same split (TUNE = weeks 2-4; HOLDOUT = week 5 + SEA@DEN TNF), same hit definitions and tolerances as above (unchanged).
- NOTE: the holdout was already used once for keep decisions in R0-R16, so it is no longer clean. The clean test is the published Week 6 Sun/Mon slate (frozen in backtest/week6_published/, scored by score_week6.py after the games).
- Opponent tables are built per week W from pbp weeks < W (bt.py, adj mode):
  - rush: YPC allowed ratio x (1 + rush EPA allowed, capped ±0.10)
  - pass: completion% allowed ratio; yards per target allowed by WR/TE/RB; YPA allowed for the QB
  - pace: opponent median plays allowed (+0.5 x delta vs league) and neutral-state pass rate faced vs league (replaces the ±0.015 funnel)
  - sack: defense sack rate ratio x QB own sack rate
  - pts: opponent points per drive allowed (0.6 x shrunk delta)
  - expl: explosive rate allowed (rush 10+, pass 20+), half weight
  - rest: F14.64 rest differential, 0.25 pts per day, capped ±1.5
  - wx: dome +0.5 pts / 1.02 yards; wind above 10 mph -0.15 pts/mph and -0.6%/mph yards; below 40°F -0.5. Uses nflverse pbp game temp/wind as a FORECAST PROXY (actual game weather, so a mild look-ahead on this item only).
- Shrink: f = 1 + (raw - 1) x n/(n + 3), where n = opponent defensive games before W. All modifiers stay inside the two-notch ±25% cap vs the core (the core contains no opponent terms).
- "core" = R16 with every opponent term removed (no defensive ppd term, no de YPA/YPC factors, no rush-EPA notch, no funnel, QB-only sack rate, team plays = own median).
- Keep rule (fixed in advance): over each adjustment's relevant categories, the mean MAE ratio vs core must be < 1 on BOTH tune AND holdout.

## Keep decisions (mean MAE ratio vs core over relevant categories; <1 = better)
| adj | relevant cats | tune | holdout | decision |
|---|---|---|---|---|
| rush | rush yds, team yds | 1.020 | 1.028 | DROP (hurts both) |
| pass | pass yds, comp, rec, rec yds, team yds | 1.010 | 0.972 | DROP (helps holdout only) |
| pace | pass att, rush att, comp, team yds, team pts | 0.989 | 0.991 | KEEP |
| sack | team sacks, pass att | 1.059 | 1.002 | DROP (hurts both) |
| pts | team pts, margin, total | 1.022 | 0.980 | DROP (helps holdout only) |
| expl | rush/rec/pass yds, team yds | 1.000 | 0.986 | DROP (neutral on tune) |
| rest | team pts, margin, total | 0.989 | 0.997 | KEEP |
| wx | pass/rec yds, pts, total, team yds | 0.999 | 1.000 | DROP (no signal; 2026 max game wind in sample 13 mph) |
| legacy R16 opponent block (unshrunk) | all 12 | 1.030 | 0.977 | fails the rule (tune worse) |

Final = core + pace + rest (opp_k 3). Over all 12 MAE categories, the final model's mean MAE ratio vs core is 0.988 (tune) and 0.990 (holdout).
Post-hoc sensitivity (run AFTER seeing the holdout, so NOT adopted): opp_k=6 with pass added gave 0.987 / 0.980, and with pts added 0.989 / 0.991. Treat these as hypotheses for the clean week-6 test, not as evidence.

## Final vs last round (holdout)
| cat | R16 hit | R17 hit | R16 MAE | R17 MAE |
|---|---|---|---|---|
| winner | 0.80 | 0.67 | - | - |
| margin | 0.50 | 0.50 | 9.7 | 10.1 |
| total | 0.38 | 0.25 | 11.1 | 11.3 |
| team points | 0.31 | 0.34 | 7.5 | 7.4 |
| team sacks | 0.56 | 0.47 | 1.7 | 1.8 |
| team total yards | 0.38 | 0.22 | 69.2 | 73.2 |
| pass att | 0.48 | 0.40 | 7.3 | 7.5 |
| completions | 0.32 | 0.44 | 5.0 | 4.9 |
| pass yds | 0.20 | 0.20 | 71.9 | 71.1 |
| rush att | 0.36 | 0.39 | 4.0 | 4.1 |
| rush yds | 0.35 | 0.29 | 27.0 | 24.7 |
| receptions | 0.43 | 0.42 | 1.6 | 1.6 |
| rec yds | 0.42 | 0.41 | 25.0 | 25.6 |
| MACRO hit | 0.422 | 0.384 | | |
Tune macro hit: R16 0.374 -> R17 0.408; tune MAE is better or equal in 10 of 12 categories (team total yards 75.3 -> 62.1, pass yds 73.0 -> 70.2).
Reading: R16's holdout lead came from changes chosen ON the holdout (the R16 contamination noted above). R17 is better on tune and roughly even on holdout MAE, but worse on holdout hit rate (winner 12/15 -> 10/15). Nothing reaches the noise ceilings; still nowhere near 80%.

## Ported to live code (backups: audit_bak/r17/gen.py, volume.py)
- volume.py: team plays = own median + 0.5 x (opp plays allowed - league) x n/(n+3) (modifier only; core has none); pass rate += opponent neutral pass rate faced vs league x n/(n+3) (replaces the ±0.015 funnel); removed de YPA factor (QB yds, rec yds), de YPC factor + 3.9 rush-EPA notch (RB yds, arrival-RB yds), and defense sack-rate averaging.
- gen.py: ppd = LG + 0.3 x (off - LG) (defensive ppd term removed); drives still average own + opponent (pace); added F14.64 rest diff 0.25 pts/day, cap ±1.5; the 8.2 "opponent off bye" travel flag is no longer scored (it is a rest effect, so there is no double count); sack Poisson λ uses the QB's own rate only.
- Kept hand overlays with no validated automated version: QB-specific EPA, QB form, TO diff, home +2.0, IQ fade, 8.1 wind flag (sustained ≥15 / gusts ~25; the backtest had no game above 13 mph, so it is untested rather than rejected), travel (late West-Coast kickoff, time zones on short week, third road game), short-field edge, INT λ (defense INT rate), TD red-zone factors, longest vs explosive rate allowed (user requirement).

## Week 6 rerun - Oct 17 11:40 PM ET
- ./run.sh: REFRESH OK 23:40 ET; gate 492 checked / 107 removed / 385 passed; GATE VERIFY OK (2454 rows); published to week7/. R16 output saved to audit_bak/THRESHOLDS_r16_1637.md.
- Frozen snapshot: backtest/week6_published/ (THRESHOLDS.md, USER_STATS.md, VP/US/R.pkl, gate.json, FROZEN_AT.txt with sha256). score_week6.py was smoke-tested on the SEA@DEN TNF actuals (scores parse and match pbp: DEN 17-14, Darnold 278 yds); for Sun/Mon it currently exits with "no finished games yet".
- Do not change the model before score_week6.py has been run on the finished week 6.

## Ablation tables (all variants; "final" = core+pace+rest; *_k6 = post-hoc sensitivity)
**Tune (weeks 2-4) - hit**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx   all  final  final_pts_k6  final_pass_k6  all_k6
winner                 0.56  0.56  0.56  0.56  0.56  0.56  0.54  0.56  0.56  0.56  0.67   0.60          0.67           0.60    0.67
margin                 0.48  0.52  0.52  0.52  0.48  0.52  0.50  0.52  0.52  0.52  0.48   0.48          0.46           0.48    0.46
total                  0.31  0.27  0.27  0.27  0.27  0.27  0.29  0.27  0.27  0.27  0.29   0.27          0.31           0.27    0.31
team points            0.31  0.39  0.39  0.39  0.36  0.39  0.32  0.39  0.38  0.39  0.38   0.36          0.38           0.36    0.36
team sacks             0.61  0.61  0.61  0.61  0.61  0.58  0.62  0.61  0.61  0.61  0.55   0.61          0.62           0.61    0.60
team total yards       0.30  0.44  0.41  0.43  0.41  0.42  0.44  0.34  0.44  0.44  0.35   0.41          0.42           0.39    0.39
pass att               0.28  0.36  0.36  0.36  0.40  0.32  0.36  0.36  0.36  0.36  0.36   0.40          0.36           0.40    0.36
completions            0.40  0.40  0.40  0.40  0.40  0.40  0.40  0.40  0.40  0.40  0.32   0.40          0.40           0.36    0.36
pass yds               0.16  0.16  0.16  0.16  0.28  0.20  0.16  0.24  0.16  0.16  0.20   0.28          0.24           0.20    0.24
rush att               0.43  0.43  0.43  0.43  0.40  0.43  0.43  0.43  0.44  0.43  0.41   0.40          0.41           0.43    0.41
rush yds               0.33  0.37  0.32  0.37  0.34  0.37  0.31  0.27  0.37  0.37  0.34   0.34          0.34           0.37    0.29
receptions             0.35  0.37  0.37  0.39  0.37  0.37  0.37  0.37  0.37  0.37  0.39   0.37          0.38           0.40    0.40
rec yds                0.32  0.37  0.37  0.35  0.38  0.38  0.38  0.34  0.37  0.37  0.32   0.38          0.38           0.37    0.32
MACRO                  0.37  0.40  0.40  0.40  0.41  0.40  0.39  0.39  0.40  0.40  0.39   0.41          0.41           0.40    0.40
```

**Tune (weeks 2-4) - mae**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx   all  final  final_pts_k6  final_pass_k6  all_k6
winner                  NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN    NaN           NaN            NaN     NaN
margin                 10.2  10.0  10.0  10.0   9.8  10.0  10.1  10.0   9.8  10.0   9.7    9.6           9.6            9.6     9.6
total                  12.3  12.1  12.1  12.1  12.0  12.1  12.4  12.1  12.1  12.1  12.4   12.0          12.2           12.0    12.2
team points             8.0   7.7   7.7   7.7   7.6   7.7   7.9   7.7   7.6   7.7   7.7    7.5           7.6            7.5     7.6
team sacks              1.3   1.2   1.2   1.2   1.2   1.4   1.2   1.2   1.2   1.2   1.4    1.2           1.2            1.2     1.3
team total yards       75.3  60.8  60.5  63.1  62.2  61.4  60.7  63.5  61.0  60.6  68.4   62.1          61.6           62.9    64.3
pass att                8.4   8.4   8.4   8.4   7.9   8.4   8.4   8.4   8.4   8.4   8.0    7.9           8.1            8.1     8.1
completions             5.6   5.7   5.7   5.8   5.6   5.7   5.7   5.7   5.7   5.7   5.5    5.6           5.6            5.6     5.6
pass yds               73.0  72.3  72.3  73.1  70.4  72.2  73.4  68.7  72.1  72.2  70.2   70.2          71.1           70.5    69.2
rush att                4.1   4.4   4.4   4.4   4.5   4.4   4.4   4.4   4.3   4.4   4.5    4.4           4.4            4.3     4.4
rush yds               26.9  25.3  26.5  25.3  25.9  25.3  25.2  25.5  25.3  25.3  25.8   25.4          25.0           25.1    25.6
receptions              2.0   2.1   2.1   2.1   2.0   2.1   2.0   2.1   2.1   2.1   2.0    2.0           2.0            2.0     2.0
rec yds                29.6  29.9  29.9  29.8  29.9  29.8  29.6  29.8  29.9  29.8  28.1   30.0          29.6           29.6    29.6
```

**Tune (weeks 2-4) - bias**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx   all  final  final_pts_k6  final_pass_k6  all_k6
winner                  NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN    NaN           NaN            NaN     NaN
margin                  1.3   1.3   1.3   1.3   1.7   1.3   0.9   1.3   1.3   1.3   1.4    1.8           1.5            1.8     1.5
total                   0.8   0.6   0.6   0.6   0.7   0.6   0.7   0.6   0.6   0.8   0.9    0.7           0.8            0.7     0.9
team points             0.4   0.3   0.3   0.3   0.4   0.3   0.3   0.3   0.3   0.4   0.5    0.4           0.4            0.4     0.5
team sacks             -0.3  -0.2  -0.2  -0.2  -0.2  -0.3  -0.2  -0.2  -0.2  -0.2  -0.3   -0.2          -0.2           -0.3    -0.3
team total yards       -7.7  -8.5  -8.8  -8.5  -8.5  -8.6  -8.3  -8.9  -8.5  -7.7  -7.4   -8.5          -8.5           -8.6    -7.9
pass att               -4.0  -4.2  -4.2  -4.2  -4.1  -4.3  -4.0  -4.2  -4.2  -4.2  -3.9   -4.1          -4.0           -4.2    -4.0
completions            -2.1  -2.2  -2.2  -2.3  -2.2  -2.2  -2.1  -2.2  -2.2  -2.2  -2.1   -2.2          -2.1           -2.2    -2.2
pass yds              -28.2 -25.6 -25.6 -27.4 -25.3 -26.0 -24.2 -24.6 -25.7 -24.7 -23.2  -25.3         -24.5          -26.8   -24.0
rush att                1.0   1.4   1.4   1.4   1.2   1.4   1.5   1.4   1.3   1.4   1.1    1.1           1.1            1.0     1.1
rush yds                8.0   7.8   8.1   7.8   7.3   7.8   8.3   7.6   7.8   7.8   7.2    7.1           7.2            7.1     7.1
receptions             -0.3  -0.3  -0.3  -0.2  -0.3  -0.3  -0.3  -0.3  -0.3  -0.3  -0.3   -0.3          -0.3           -0.2    -0.2
rec yds                -1.6  -2.9  -2.9  -3.2  -2.4  -2.9  -2.7  -2.7  -2.8  -2.8   1.0   -2.4          -2.4           -3.0    -2.0
```

**Holdout (week 5 + SEA@DEN; ALREADY USED ONCE in R0-R16) - hit**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx   all  final  final_pts_k6  final_pass_k6  all_k6
winner                 0.80  0.47  0.47  0.47  0.73  0.47  0.53  0.47  0.53  0.47  0.67   0.67          0.73           0.67    0.73
margin                 0.50  0.38  0.38  0.38  0.50  0.38  0.56  0.38  0.38  0.38  0.56   0.50          0.56           0.50    0.56
total                  0.38  0.25  0.25  0.25  0.25  0.25  0.38  0.25  0.25  0.25  0.31   0.25          0.31           0.25    0.25
team points            0.31  0.25  0.25  0.25  0.34  0.25  0.28  0.25  0.31  0.25  0.28   0.34          0.34           0.34    0.31
team sacks             0.56  0.47  0.47  0.47  0.47  0.50  0.47  0.47  0.47  0.47  0.47   0.47          0.47           0.47    0.50
team total yards       0.38  0.28  0.34  0.34  0.22  0.31  0.31  0.34  0.28  0.28  0.34   0.22          0.25           0.28    0.34
pass att               0.48  0.48  0.48  0.48  0.36  0.48  0.48  0.48  0.48  0.48  0.36   0.40          0.40           0.40    0.40
completions            0.32  0.40  0.40  0.40  0.44  0.40  0.40  0.40  0.40  0.40  0.48   0.44          0.44           0.48    0.44
pass yds               0.20  0.20  0.20  0.28  0.20  0.16  0.24  0.24  0.20  0.24  0.20   0.20          0.20           0.28    0.32
rush att               0.36  0.37  0.37  0.37  0.38  0.37  0.32  0.37  0.37  0.37  0.39   0.39          0.36           0.39    0.36
rush yds               0.35  0.27  0.25  0.27  0.29  0.27  0.27  0.25  0.27  0.27  0.33   0.29          0.27           0.29    0.29
receptions             0.43  0.43  0.43  0.44  0.42  0.42  0.42  0.43  0.43  0.43  0.42   0.42          0.40           0.41    0.41
rec yds                0.42  0.42  0.42  0.40  0.41  0.41  0.41  0.41  0.42  0.41  0.41   0.41          0.40           0.41    0.41
MACRO                  0.42  0.36  0.36  0.37  0.39  0.36  0.39  0.36  0.37  0.36  0.40   0.38          0.39           0.40    0.41
```

**Holdout (week 5 + SEA@DEN; ALREADY USED ONCE in R0-R16) - mae**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx   all  final  final_pts_k6  final_pass_k6  all_k6
winner                  NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN    NaN           NaN            NaN     NaN
margin                  9.7  10.9  10.9  10.9  10.2  10.9  10.4  10.9  10.8  10.9   9.6   10.1           9.7           10.1     9.7
total                  11.1  11.3  11.3  11.3  11.3  11.3  11.1  11.3  11.3  11.3  11.2   11.3          11.1           11.3    11.2
team points             7.5   7.6   7.6   7.6   7.5   7.6   7.6   7.6   7.6   7.6   7.5    7.4           7.5            7.4     7.5
team sacks              1.7   1.8   1.8   1.8   1.8   1.8   1.8   1.8   1.8   1.8   1.8    1.8           1.8            1.8     1.8
team total yards       69.2  71.7  71.4  68.1  73.2  71.5  71.5  67.8  71.5  71.2  69.5   73.2          72.6           70.2    68.0
pass att                7.3   7.5   7.5   7.5   7.5   7.5   7.7   7.5   7.5   7.5   7.6    7.5           7.6            7.5     7.6
completions             5.0   5.0   5.0   4.8   4.9   5.0   5.2   5.0   5.0   5.0   4.8    4.9           5.1            4.8     4.9
pass yds               71.9  70.6  70.6  67.9  71.3  70.2  71.3  68.1  70.6  70.5  71.7   71.1          70.8           67.8    68.6
rush att                4.0   4.2   4.2   4.2   4.1   4.2   4.2   4.2   4.2   4.2   4.2    4.1           4.2            4.1     4.2
rush yds               27.0  25.7  27.2  25.7  24.7  25.7  25.3  26.5  25.5  25.7  27.1   24.7          24.9           24.6    26.4
receptions              1.6   1.6   1.6   1.6   1.6   1.6   1.6   1.6   1.6   1.6   1.6    1.6           1.6            1.6     1.6
rec yds                25.0  25.0  25.0  24.6  25.6  25.0  25.1  25.0  25.0  25.1  25.8   25.6          25.5           25.2    25.3
```

**Holdout (week 5 + SEA@DEN; ALREADY USED ONCE in R0-R16) - bias**
```
                  R16_repro  core  rush  pass  pace  sack   pts  expl  rest    wx  all  final  final_pts_k6  final_pass_k6  all_k6
winner                  NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN   NaN  NaN    NaN           NaN            NaN     NaN
margin                  1.1   1.2   1.2   1.2   1.4   1.2   0.8   1.2   1.2   1.2  0.9    1.4           1.1            1.4     1.1
total                  -1.6  -1.6  -1.6  -1.6  -1.5  -1.6  -1.7  -1.6  -1.6  -1.3 -1.4   -1.5          -1.6           -1.5    -1.3
team points            -0.8  -0.8  -0.8  -0.8  -0.7  -0.8  -0.9  -0.8  -0.8  -0.6 -0.7   -0.7          -0.8           -0.7    -0.7
team sacks             -0.9  -0.9  -0.9  -0.9  -0.9  -1.0  -0.9  -0.9  -0.9  -0.9 -0.9   -0.9          -0.9           -0.9    -1.0
team total yards       -8.1  -7.5  -7.4  -8.0  -8.6  -7.8  -7.3  -8.8  -7.4  -6.0 -7.1   -8.7          -8.2           -8.8    -7.7
pass att               -3.4  -3.3  -3.3  -3.3  -3.5  -3.4  -3.1  -3.3  -3.3  -3.3 -3.5   -3.5          -3.4           -3.5    -3.5
completions            -1.7  -1.6  -1.6  -1.6  -1.7  -1.7  -1.5  -1.6  -1.6  -1.6 -1.7   -1.7          -1.6           -1.7    -1.7
pass yds              -11.7 -12.9 -12.9 -11.7 -14.7 -13.7 -11.8 -11.5 -12.8 -11.4 -9.3  -14.6         -13.7          -13.6   -10.4
rush att                1.7   1.9   1.9   1.9   1.8   1.9   1.6   1.9   1.9   1.9  1.6    1.9           1.6            1.9     1.6
rush yds                4.0   4.7   5.1   4.7   3.3   4.7   3.9   4.3   4.7   4.7  2.7    4.1           3.0            4.0     2.8
receptions              0.1   0.1   0.1   0.1   0.1   0.1   0.1   0.1   0.1   0.1  0.1    0.1           0.1            0.1     0.1
rec yds                 1.2   1.9   1.9   1.9   1.7   1.7   2.0   1.8   1.9   2.1  1.8    1.7           1.9            1.7     2.1
```
## Oct 18 morning refresh (9:41-10:00 AM ET) - live output only, model unchanged (R17)
- week7/ republished. backtest/week6_published/ NOT touched (sha256 d33c0fb8... unchanged) and remains the clean holdout scored by score_week6.py.
- Inputs: nflverse weekly rosters now list Saturday activations/elevations as ACT. gate.py now resolves an older negative transaction when a later ESPN news item reports elevation or activation AND the ESPN roster plus nflverse both show the player active (this fixed Justin Watson, KC).
- CHI QB switched Bagent -> Caleb Williams (ESPN + NFL Network/NFL.com both report he starts). Weather/roof refreshed: DAL@GB wind flag dropped; IND roof open; ATL roof closed.

## Oct 18 inactives re-check (11:40-11:50 AM ET) - live output only
- week7/ republished via run.sh (gate passed: 492 checked, 108 removed, 384 passed; verify OK 2516 rows). backtest/week6_published/ NOT touched (THRESHOLDS sha256 d33c0fb8... unchanged).
- Official 90-min inactives for all 1 PM ET games compiled into inactives/official_inactives.csv (2+ same-day sources per skill player: team-site/beat-writer posts on X, CBS live tracker, PFT, ESPN injuries API). gate.py now fails any player on that list and treats "not listed" as active for released teams; late games keep the questionable flag.
- NOTE: ESPN core API competitor-roster `didNotPlay` is NOT a usable inactives source (it marked Caleb Williams, DeVonta Smith, Jalen Coker, Tylan Wallace etc. inactive when they were active). Do not use it.
- New outs: Judkins (CLE), Warren (IND), Sarratt (BAL), Singleton + Granson (TEN), Tucker (TB), Hollywood Brown (PHI), Ja'Tavion Sanders (CAR), Heidenreich (PIT), plus 3rd QBs. Caleb Williams officially active (PFT 11:34, CBS 11:36, Bears beat).
- volume.py fixes [JUDGMENT, not yet backtested]: (1) vacated CARRY share is redistributed only to active RB/FB (was proportional to every carrier incl. WR sweeps/punter fakes); if no active RB has team carries, gate-passed backup RBs take the full vacated share. (2) A backup RB is listed when his projected carries reach 2 (was historical carries/g only). Triggered by CLE: Judkins out left CLE at 52 team rush yds with McLaughlin unlisted. Small RB bumps elsewhere (CHI Swift +3 yds, HOU Marks +4, PHI Pierce +5, TEN Pollard +10 incl. Singleton share). Add to the next backtest round.
- Weather re-pulled 11:45 ET (NWS): no material change. Tampa gusts 28 / sustained 16; KC gusts 20; Lambeau gusts 21 in SNF window; Santa Clara (MNF) gusts 21. Roofs: IND open (Titans.com Jim Wyatt 11:37 AM ET), ATL closed.

## Oct 19 3:50-4:05 PM ET - MNF (WAS@SF) rulebook audit + rerun (rule fixes, no model re-tuning)
- Q-leak root cause: thresholds.py tested `'QUESTIONABLE' in flags` (exact list membership); the Oct 18 AM gate changed the flag text to 'QUESTIONABLE (late game; inactives pending)', so every pending-Q player got numbers from the 11:49 build on (DJ Moore BUF, Stefon Diggs WAS, Mike Evans SF; Josh Palmer BUF blanked for another reason). Fixed (prefix test) + verify.py now fails on any pending-Q player with a number/pick (negative test passed).
- Applied rules that were printed but not applied: 4.2 QB DECLINING -> 3.3 as triggered (Purdy); count notches (§0 one count, §11.4 cap 2): 3.3 opp sacks +1 / QB INT +1, 7.3 starting pass rusher out -> that D sacks -1 (Bosa; Omenihu is RDE2 so no notch), 3.5 only for a strong-rush trigger; 3.3 pass-TD cap moved into the published team-TD model; 8.2 East Coast team at an 8 PM ET West Coast kickoff now flagged (was excluded by an `not startswith('8')` clause); 7.3 WLB out -> WAS RB receiving +1 notch (mods73.json, JUDGMENT).
- Text fixes: PROE (was mean pass_oe over dropbacks only, ~+28 for every team), 3.9 notch marked not applied (R17), YPA 75/25 (R13) and method-b (R2) labels, home +2.0 label, data-pulled header, suspensions in §7, replacements skip unavailable players, game-file pass TD row = published λ.
- run.sh now publishes only non-Final game files (Sunday files in week7/ untouched; Sun 13:05 copy in audit_bak/mnf_1550/week7_sun1305).

## Oct 19 4:06-4:20 PM ET - NEW RULE (candidate, UNTESTED): 8.2 circadian westward night game
- Trigger (general, gen.py travel_flags): away team >=3 time zones east of the host (Eastern at a Pacific venue), kickoff 8 PM ET or later. Replaces (does not stack on) the plain "East Coast team at late West Coast kickoff" flag. Cap stays 8.2's -3 pts / one notch.
- Size: team -1.5 pts (was -1); player efficiency x0.93 on YPA, QB/RB YPC, yards per target (volume untouched, script decides volume); the -1.5 is removed from 2nd-half drives only in the thresholds quarter sim (mean points unchanged by the reweighting).
- Sources: [REDACTED in the repo copy, Nov 12 2026: this note quoted a study result measured against betting spreads (James's Oct 27 2026 rule: never cite betting/line data). Papers: Smith, Efron, Mah & Malhotra, SLEEP 2013;36(12):1999; Smith, Guilleminault & Efron, SLEEP 1997;20(5):362 (MNF win pct WC .635 vs EC .365); Roy & Forest, J Sleep Res 2018;27(1):86. Original line stays in /workspace/football/backtest/LOG.md.]
- Backtest: cannot be validated on 2026 data (current-season-only rule; WAS@SF wk6 is the first qualifying game). Grade after the game and accumulate qualifying games before keeping it.

---
# Week 6 review: clean-holdout score + model round W6 (Tue Oct 20 2026, 7:16-8:00 AM ET)

## 1. Clean holdout score (scored BEFORE any change)
- nflverse pbp (play_by_play_2026.csv.gz, downloaded Tue ~7:17 AM ET) has all 14 Week 6 games final. `score_week6.py` on the frozen snapshot (backtest/week6_published, Sat Oct 17 11:42 PM ET) gives: backtest/w6final/WEEK6_SCORE.md. Winner 6/13 (46%), margin 54%, total 31%, team points 38%, team sacks 46%, team yds 38%, pass att 38%, completions 52%, pass yds 29%, rush att 57%, rush yds 51%, receptions 48%, rec yds 44%.
- Previous holdout (week 5 + SEA@DEN, R17 final, backtest): macro 0.384, winner 10/15.
- Line-by-line (ESPN boxes, every published line incl. props, three versions): backtest/WEEK6_FINAL_REVIEW.md. LOG-tolerance numeric lines: frozen 194/438 (44%), post-inactives 187/411 (45%), as published 205/455 (45%). Winners: frozen 6/13, post-inactives 7/12, as published 7/13.
- Label note: model/data = NFL Week 6; output folder is named week7/.

## 2. Protocol (fixed before running)
- Same walk-forward bt.py/ev.py (weeks < W only), same tolerances. Week 6 Sun/Mon (13 games) added as a NEW set: backtest/w6data/all_w6.pkl = all.pkl (weeks 1-5 + SEA@DEN, unchanged) + the 13 new games from the nflverse download (old weeks identical in the new download: 0 games revised). bt.py now reads BT_PBP; ev.py week code '6n' = Week 6 minus SEA@DEN. PYTHONHASHSEED=0.
- Base = R17 production (core + pace + rest, k=3, home +2.0). Repro check: base HOLD MAE identical to abl/D_final_HOLD.pkl in every category.
- Metric = mean over the 12 numeric categories of (MAE / tolerance) on published lines (nMAE). Keep only if nMAE is lower on TUNE (wks 2-4) AND old HOLD (wk 5 + SEA@DEN) AND NEW (wk 6 Sun/Mon). One combination (K1 = the three individual keeps) was tested after them; no parameter value was tuned on NEW beyond picking between the pre-listed values.

## 3. Results (nMAE, macro hit in parentheses; d = change vs base)
```
label                  TUNE:nMAE(hit)  HOLD:nMAE(hit)  NEW:nMAE(hit)
base                   1.7619(0.408) d+0.0000  1.7326(0.384) d+0.0000  1.4949(0.456) d+0.0000  reject
c1_pass_k6             1.7605(0.403) d-0.0014  1.7133(0.398) d-0.0193  1.5107(0.456) d+0.0158  reject
c1b_teamk4             1.7626(0.410) d+0.0008  1.7272(0.390) d-0.0054  1.4817(0.455) d-0.0132  reject
c1c_pass_k6_tk4        1.7590(0.409) d-0.0029  1.7018(0.399) d-0.0308  1.5038(0.463) d+0.0089  reject
c2_rbredis             1.7642(0.413) d+0.0024  1.7383(0.393) d+0.0057  1.4997(0.455) d+0.0047  reject
c3_home10              1.7526(0.414) d-0.0093  1.7330(0.394) d+0.0004  1.4894(0.430) d-0.0056  reject
c3b_home15             1.7584(0.406) d-0.0035  1.7278(0.394) d-0.0047  1.4876(0.453) d-0.0073  KEEP
c4_trail3              1.7561(0.407) d-0.0058  1.7248(0.387) d-0.0078  1.4895(0.452) d-0.0054  KEEP
c4b_trail5             1.7531(0.408) d-0.0088  1.7183(0.393) d-0.0143  1.4957(0.454) d+0.0008  reject
c4c_script10           1.7728(0.406) d+0.0109  1.7352(0.388) d+0.0026  1.5069(0.448) d+0.0120  reject
c5_rb1s                1.7634(0.409) d+0.0015  1.7345(0.387) d+0.0019  1.4954(0.458) d+0.0004  reject
c6_smalln1             1.7702(0.410) d+0.0083  1.7410(0.381) d+0.0084  1.5073(0.444) d+0.0124  reject
c9_recy                1.7613(0.408) d-0.0006  1.7297(0.384) d-0.0029  1.4894(0.457) d-0.0056  KEEP
c10_qbrun              1.7621(0.408) d+0.0002  1.7320(0.384) d-0.0006  1.4950(0.456) d+0.0000  reject
K1_home15_trail3_recy  1.7535(0.408) d-0.0083  1.7152(0.395) d-0.0174  1.4785(0.457) d-0.0165  KEEP
```
| id | change | decision / why |
|---|---|---|
| c1 | opponent pass-D terms back, opp shrink k=6 (the R17 post-hoc hypothesis) | REJECT - helps tune/old holdout, worse on the new week (+0.016) |
| c1b | team plays/pass-rate shrink 2 -> 4 pseudo-games | REJECT - tune worse |
| c1c | c1 + c1b | REJECT - new week worse |
| c2 | vacated carries redistributed to RBs only | REJECT - worse on all three |
| c3 | home field +1.0 | REJECT - old holdout slightly worse; winner hit on new week 0.62 -> 0.54 |
| c3b | home field +1.5 | KEEP (all three better) |
| c4 | trailing team pass rate +0.003 per point behind (cap +0.05) | KEEP (all three better) |
| c4b | same at +0.005 | REJECT - new week worse |
| c4c | symmetric script 0.006 -> 0.010 | REJECT - worse on all three |
| c5 | lead RB carries scale with margin (±1%/pt, cap 15%) | REJECT - worse on all three |
| c6 | shrink shares of players with ≤2 games (k=1) (Jordan James case) | REJECT - worse on all three |
| c9 | receiving yards reconciled to QB pass yds | KEEP - already in production since the Mon Oct 19 MNF fix (volume.py RECON); backtest confirms it |
| c10 | QB designed runs cut when trailing (4%/pt) | REJECT - tune worse, new week flat |
| K1 | c3b + c4 + c9 | **KEEP**: tune -0.0083, old holdout -0.0174, new week -0.0165 |

K1 per-stat detail: backtest/w6final/k1_table.md. Winner: tune 29/48 -> 27/48, old holdout 10/15 -> 11/15, new 8/13 -> 8/13. Gains are small (about 1% of error); nothing here fixes the big trailing-QB misses.

## 4. Blank rules (would-be numbers vs published lines, base model; nMAE / hit)
- minor role (<1.5 catches): TUNE 1.02/0.62 vs published same stats 2.02/0.37; HOLD 1.03/0.69 vs 1.66/0.41; NEW 0.78/0.72 vs 1.75/0.35. Live Week 6 files: 27 of 32 minor-role blanks would have hit. **KEPT: minor-role receiving lines now published** (thresholds.py lines 127, 154; '1 reception' singular; rec yds forced to 0 when catches round to 0. That consistency rule was not in the backtest). Parsers updated (verify.py, score_week6.py, track_week6.py, full_review_w6.py). Unlisted pass-catchers below the listing threshold (RECON 'unlisted') are not in the backtest, so they stay blank.
- 'volatile', 'n<3' and 'trail script' blanks also had lower error than published lines on all three sets, but these are exactly the standing "a blank beats a weak number" rule. Live Week 6 volatile blanks split 20 would-hit / 24 would-miss. NOT changed; left for the user to decide.
- change-of-pace (old holdout worse) and backup QB n<3 (new week worse): blanks justified.

## 5. Not backtestable / process items (no model change)
- Circadian rule (CIRC_PTS -1.5, CIRC_EFF 0.93): one qualifying game. Washington scored 17 (projected 21 with the -1.5) and Daniels had 300 pass yds (projected 185 with x0.93). Points went the rule's way, efficiency went the other way, and Washington won the 2nd half 14-3. One game can't support either a full notch or removing the rule. Kept as is, still UNTESTED.
- Inactives misses: DJ Moore (BUF, INA) missed practice all week with no game designation, and his 4:25 PM inactives came after the 11:49 AM build. Recommendation: rebuild late games after their 90-minute inactives, and blank all-week-DNP players with no designation. Skattebo (NYG) and Helm (TEN) have no plays, but nflverse weekly roster says ACT, so the cause isn't confirmed.
- Score model reading inactives (MNF inact_delta), target share normalization, longest >= average: production fixes from Oct 19, not in bt.py. On MNF: WAS points 21 vs 17 actual (hit; the Sunday version's 23 missed), Diggs longest 15 vs 13 actual (hit).
- Prop markets (as published, 13 games): most receiving yds 3 hits vs 6.7 expected from the published percentages (overconfident; next candidate: widen the rec-yds simulation spread). First TD scorer 1 vs 2.9 expected (within noise), most rushing yds 7/12 vs 8.2, first TD team 8/13 vs 7.3, anytime TD 12/22 vs 13.8.

## 6. Ported to production (backup: audit_bak/pre_w6_review/)
- gen.py: home field +2.0 -> +1.5.
- volume.py: trailing-team pass boost min(0.05, 0.003 x points behind), modifier only (core unchanged).
- thresholds.py: minor-role receiving lines published.
- verify.py: accepts '1 reception'.
- Check build (no publish): OUT=week7_w6check, gate.py -> verify.py with order.json as of Mon 7:13 PM ET. GATE built (367 passed), SYNC OK, GATE VERIFY OK (1485 rows). That build used Tuesday's live rosters, so its numbers are only a code check. week7/ was not touched. Root pickles (R/VP/VPB/VPN/US/RECON/gate.json) were restored to the Mon 7:13 PM state after the check. GATE_LOG.md now holds the Tue 7:28 AM check log (copy at backtest/w6final/GATE_LOG_w6check.md; the Mon 7:13 PM version wasn't backed up, and the nearest copy is audit_bak/pre_mnf_rescript/GATE_LOG.md, 6:55 PM).

## New-model backtest, weeks 2-6 (Oct 20 2026 ~09:00-09:15 ET)
- Scripts: bt_newmodel.py (old=base, new=K1 + minor-role published) -> newmodel/D_old.pkl, D_new.pkl; bt_newmodel_report.py -> BACKTEST_NEWMODEL.md. Reproduces abl2 TUNE nMAE exactly (1.76188 / 1.75355).
- All 77 games: winners 47/76 -> 46/76, hit 39.8% -> 42.6% (1742 -> 1926 lines), nMAE 1.670 -> 1.626. Like-for-like lines: hit 39.8 -> 40.0%, nMAE 1.670 -> 1.656.
- Worse week: W3 (winners 11 -> 9 from two home-field coin flips SEA@WAS, PHI@CHI; nMAE +0.003). W2 even/better; W4-W6 better on all three.
- Note: gate_src/rw.csv was refreshed 08:51 ET (corrected SF MNF statuses), so week-6 numbers differ slightly from the morning review.

## Refinement rounds R1-R3 (Oct 20 2026 ~09:45-10:12 ET)
- Backup: audit_bak/pre_refine_r2/ (backtest code, LOG, BACKTEST_NEWMODEL, rulebook, pipeline files, root_state/).
- Harness: ev2.py (all 77 games with game ids, minor-role published), sc2.py (nMAE, tolerance hit, winners, standard-rung side-of-line + high-confidence), oracle2.py, calib_w6.py, r2_tables.py, r2_extra.py; candidate pickles in r2/. bt.py gained r2 params (all off = previous model; base reproduces D_new nMAE 1.6257 exactly).
- Sets: TUNE wk2-4, HOLD wk5 + SEA@DEN, W6 = other 13 wk6 games. Keep = nMAE better on all three AND combined winners not lower.
- R1 kept: pr_off (all-situation pass-rate offset), neutral (schedule neutral site -> no home field), home_div 0.5. ALL nMAE 1.6257 -> 1.6053 (-1.25%), winners 46 -> 47. Rejected (single): script variance (holdout worse once stacked), YPA prior 50/200, completion prior 75, TD-share shrink 10/25, points-from-yards 0.3 (winners -3), plays k3 (holdout), sack blends/defense factor/missing-rusher cut/sack mean, travel flags, margin shrink, RB carry recency/snap trend, inactives score adj (holdout +0.020), YPC prior 100.
- R2 kept: pl_k 2 (second plays shrink), ypa_w 0.5, cp_prior 300. ALL 1.6053 -> 1.5963 (-0.56%), winners 47.
- R3: 17 candidates, none kept (incl. cp_lg rule-compliance swap: +0.0001). Rounds stop (no kept change).
- Final vs this morning: TUNE 1.7163->1.6904, HOLD 1.6921->1.6649, W6 1.4525->1.4137, ALL 1.6257->1.5963; winners 46->47/76; tolerance hit 42.6%->42.6%; nearest-rung side 57.5%->57.4%; HC-over 74.6%->75.3%.
- Live code (no rebuild of week7/): volume.py PRGAP offset, second plays shrink, comp prior 300, YPA 50/50; gen.py neutral from schedule, division home -0.5. Check build in scratch_refine_check/ (fixture order, week<=6 roster): gate + verify OK (2669 rows). Root state restored; week7/ unchanged.
- Also: DST-aware ET (ZoneInfo) in inactives_fetch/practice_rule/practice_log; week_check.py (+ run.sh --fix hook) advances week.json the day after MNF.

## Oct 20 2026 ~10:35–11:00 ET — Variance pass + Week 7 setup (backup: audit_bak/pre_variance/)
- User decisions applied: #2 completion-rate prior uses the 2026 league completion rate (volume.py LGCP; bt cp_lg); #3 inactives score adjustment stays ON (bt inact_pts). #1 probability recalibration NOT applied (pending approval). Baseline F0 = R2 + cp_lg + inact_pts: ALL 1.5963 → 1.5913, holdout worse, winners 47 → 46 (user-directed, recorded, not keep-rule tested).
- Variance analysis (va.py → r2/VA_F0.json, VA_V1.json; write-up VARIANCE_ANALYSIS.md): oracle shares removed: perfect efficiency 18.1%, perfect volume 17.4%, own-median 16.0% (≈84% of error is single-game noise), game script 3.5%, stat bias 0.1%, walk-forward bias correction −1.1%.
- KEPT: lead_k 0.5 (ALL 1.5913 → 1.5870, all three sets better, winners 46); + ypt_k 40 (→ 1.5852). V1 vs F0: tune 1.6856 → 1.6733, holdout 1.6771 → 1.6719, W6 1.3958 → 1.3934, winners 46 → 46. Live: volume.py leading-script shift ×0.5, target-share prior 40.
- REJECTED: lead_k 0 / 0.25-on-top, leadf 0 (±lead_k), ts_snap 0.5/1, ypt_k 10/60, cr_k 10/40, cs_snap 0.5, scr_sd 10, trail 0, script 0.004, walk-forward bias correction (pass stats worse; rush stats fail tune = unchanged).
- Headline V1 (ALL): winners 46/76, exact hit 42.6%, scaled error 1.585, nearest standard rung 57.4%, high-confidence over 75.0% (n 1132), high-confidence both sides 75.1%. BACKTEST_NEWMODEL.md regenerated on V1 (bt_newmodel_report3.py).
- Week 7 setup: gen.py reads week.json + order.json + schedule (no hard-coded game list); gate.py teams from order.json and roster week from week.json (bye teams JAX/LAC/BUF/WAS no longer fail the gate); volume.py game list from R.pkl, BAL@CLE single file Week-6 only; TN/TNM team names completed (CIN/DEN/DET/MIA/MIN/SEA); headers from pub_lib.week_label(); slate.py generic header/footer outside Week 6; order_lib shows the day on non-Sunday first games (Thu); refresh.py detects NFL.com still serving last week's report → writes empty nfl_inj.csv and skips the practice log (removed 376 mislabelled week-7 practice rows that were really the Week-6 page; backup audit_bak/pre_variance/practice_log.csv).
- Week 7 check build (scratch_week7_check/, not published): GATE FAIL — QB not confirmed: TB Mayfield, BAL L.Jackson, NYG Dart, PHI Hurts (ESPN still lists Out / IR-or-Out; Week 7 NFL.com report not posted). Diagnostic copy /workspace/fb_diag with those 4 QBs force-passed builds all 14 games and verify passes (3147 rows) — the remaining blocker is data, not code. week7/ unchanged (23 files identical to audit_bak/pre_process_changes/week7).

## Week 7 TNF review — NE @ CHI (Fri Oct 23 2026, ~12:45-12:55 PM ET; no model change)
- Actuals: ESPN summary event 401873010 (Final: CHI 30, NE 24; NE 0-14-7-3, CHI 10-10-7-3), cached backtest/w7tnf/espn/; cross-checked vs nflverse pbp (2026_07_NE_CHI, downloaded ~12:45 PM ET): score and all player yards/catches match. PFR blocked (403), not used.
- Version scored: week7/THRESHOLDS.md NE@CHI block (post-inactives, Oct 22 18:56 ET build; identical to week7_window_tnf/ and audit_bak/window_20261022_185643/). Scripts: review_w7tnf.py + render_w7tnf.py (reuse full_review_w6/final_review_w6 unchanged, same tolerances).
- Grades: winner correct (CHI); margin 0.7 vs 6 (err -5.3, hit); total 42 vs 54 (err -12, miss); NE pts 20 vs 24 (hit), CHI 21 vs 30 (miss). LOG-tolerance lines 22/50 (44%), provisional 20/41 (49%), picks 12/17 (71%), all 54/108 (50%). Blanks 19: 10 missed opportunity, 6 justified, 3 no number.
- Biggest misses: QB pass yds (Maye 190 vs 321, Williams 170 vs 308; attempts right -> YPA; IQ fade + 3.3 floor-band pull cut Maye's core 253 by 25% and Williams' 208 to 171), Burden 35 vs 130 (4/4 catches, all 22+ yds; 3 NE CBs out got only +1 notch), Stevenson rec 15 vs 93, R. Johnson 9 carries vs 2 (vacated Monangai share split pro-rata; Swift got 22/24 RB carries), CHI FGs 1 vs 3.
- Results stored: backtest/week7_tracking.csv (week6_tracking.csv schema, 51 rows), backtest/w7tnf/lines.csv (all lines), backtest/WEEK7_TNF_REVIEW.md. Week 7 not yet merged into a w7data/all_w7.pkl (do once the week is final).
- Suggestions (NOT applied; backtest first): 3.3 as fixed notch instead of floor-band pull when triggered only via 4.2; tighter combined QB-yds cap; lead-back-weighted redistribution of vacated RB carries; numeric notch for LB-out TE/RB coverage chain; CB-out notch scaled by count; blank leader picks when |margin|<0.5.

## Oct 23 2026 — TNF refinement backtest (see TNF_FIXES_BACKTEST.md)
- C1 PASS: QB overlay cap .15 and decline cut .03 are now live via model_flags.json.
- C2–C5 FAIL.
- The overlay as a whole trails V1 on every set. Test removing it separately.

## Oct 24 2026 ~10 PM ET — improvement round (backtest/IMPROVE_20261024.md)
- Kept: cand 3 published-number calibration (player rec yds ×.94, receptions ×.94, rush att ×.95, rush yds ×.91; walk-forward, shrunk, never raises). nMAE −.0123/−.0123/−.0120/−.0057 (TUNE/HOLD/W6/W7), winners 47→47, James hit ALL7 .544→.573. Shrinkage idea: book 457803256. Live via model_flags.json publish_calibration (volume.py + thresholds.py disclosure). Scratch build + gate + verify OK.
- Rejected: cand 1 trailing-team carry cut (6 variants; TUNE or W7 worse), cand 2 first-TD base-rate model (best M5 14/77 vs 8/77 hits but worse TNF log-prob), cand 4 overlay removal (HOLD +.0004, hit .544→.524, conflicts §3.3/§10), cand 5 logistic winner model (book 727245377; 41–43/77 vs 47).
- Multiple-comparison caution (F14.58): ~30 variants tried in total. No ./run.sh; week7/ not republished. Backups: audit_bak/pre_improve_20261024/.

## Oct 24 2026 ~10:50 PM ET — improvement round 2 (backtest/IMPROVE_ROUND2_20261024.md)
- Kept: nk8to09 = ppd shrink by games played games/(games+8) (idea: Holman shrinkage, 457803256) plus TO-differential term ×0.9 (TO regression sources). Calibrated nMAE −.0045/−.0010/−.0026/−.0134 (TUNE/HOLD/W6/W7). Winners 47→50. James hit ALL7 .573→.573 (margin .513→.551). Uncalibrated passes too. Live via model_flags.json score_model plus gen.py. Backups audit_bak/pre_improve_round2_20261024/.
- Rejected: YPC prior 300, team-YPC prior, TO ×0/×.5/×.9 alone, EPA blend .5/.25, aDOT YPT prior, air-yards share .3, rest .1, home 2.0, jet lag, return-from-injury haircut, W/L streak, ppd k 5/12, k8+TO .75 (calibrated HOLD), k8+TO .6. Knife-edge air-yards share .15 stacks not shipped.
- Scratch build /workspace/fb_improve bld_r2: gate OK, stale-QB OK, verify OK (2542 rows). No ./run.sh; week7/ untouched.

## Week 7 PIT @ NO review (Paris, Sun Oct 25 2026 9:30 AM ET; reviewed ~12:37–12:45 PM ET; no model change)
- Actuals: ESPN summary 401873011, Final PIT 16 – NO 10 (PIT 3-10-3-0, NO 0-10-0-0), cached at w7pitno/espn/. nflverse pbp did not have the game yet (file modified 9:43 AM ET; only NE_CHI for wk7). Cross-checked against ESPN play-by-play text instead (score, Warren/Dowdle rushing, Dowdle/Olave/Bernard/Kamara receiving all reconcile).
- Version scored: the 8:13 AM ET post-inactives PIT@NO block (audit_bak/window_20261025_113816/THRESHOLDS.md, identical to week7/THRESHOLDS.md). Blank would-be numbers come from the 8:13 PIT_at_NO.md, not root VP.pkl (the 11:39 rebuild had already dropped CJ Donaldson after his in-game injury).
- James's rule: all 44/79 (56%); player stats 30/53 (57%); team stats 3/8; game picks 11/18. Winner hit; margin hit both ways (PIT by 0.2 vs 6); total miss both ways (46 vs 26). Blanks: 6 (1 missed opportunity: Barion Brown 3/57; 4 justified; 1 no number). Donaldson 2 lines dnp.
- Root causes: only 13 total drives (game flow; plays and points per drive were normal) → total and both team-points lines missed. NO rushing collapse (17 for 18). PIT ran 30 times while leading, so Rodgers threw 30 and the TEs/Bernard missed. INT λ 1.54/1.79 vs both QBs' 0.83/g season rate.
- Calibration: re-graded 34 calibrated lines with uncalibrated medians, 0 grades flipped. score_model k8 + TO×0.9: rough reconstruction (no re-run) of the old model gives PIT about 23.8 – NO about 22.8; no graded change, except "even" half picks might have flipped (unverifiable).
- Display bugs noted, not fixed: the ppd text still says 0.3x; the 1st-quarter line prints "New Orleans by 0.0" instead of "even".
- Candidates (NOT applied): INT λ cap at the shrunk season rate; game-level drive count; pick a side instead of "even" for periods; first-TD pass-TD weighting; lead-scaled script shift; trailing RB target share.
- Files: WEEK7_PITNO_REVIEW.md, review_w7pitno.py, w7pitno/lines.csv, w7pitno/res.pkl. 49 rows appended to week7_tracking.csv (run "2026-10-25 12:40 ET"; backup w7pitno/week7_tracking.csv.bak_pre_append). No run.sh; week7/ untouched.

## Oct 25 2026 2:10–3:00 PM ET — improvement round 3 (backtest/IMPROVE_ROUND3_20261025.md)
- LIVE 2:30 PM ET (keep rule passed): INT model I4 (no count notch; λ blended 50/50 with QB season INTs + 4-game league prior); 1st-quarter/half "by 0.0" now reads even; pts/drive label shows the real shrink.
- Rejected: drive model (all variants fail HOLD), red-zone TD regression, lead-scaled rush, rb1 script, trailing-RB targets, leaders cut 0.05 (worse on W7/PNO), first-TD weighting, total-points constant bias, size-binned conservative k.
- No-model baselines: model beats season average on 11/12 categories (nMAE), beats last-3 and noise on all; winners .641 vs home team .487.
- LIVE 2:58 PM ET (James 2:47/2:50 PM instruction, hit = actual ≥ published): conservative publishing — model_flags publish_conservative (walk-forward k per category, fit through W6; Poisson 75% for INT/pass TD/FG; count floor 1), thresholds.py + published_sync.py, PUBLISHED_MEDIANS.md. Stat-row hit .593 → .774 all weeks, .562 → .825 out of sample; MAE 15.5 → 20.2. Picks unchanged. Scratch bld_r3c: GATE VERIFY OK 2472 rows. Backups audit_bak/pre_improve_round3_20261025/ (+ pre_r3c_1500/). No ./run.sh; week7/ not rebuilt by me.

## Oct 25 2026 — Round 4 "Keep optimizing" (see IMPROVE_ROUND4_20261025.md)
- Graded the W7 1 PM games (11:39 AM ET version, medians). Winners 3/7, margin vs own number 2/7, total 6/7, numeric stat rows 51%. 274 rows appended to week7_tracking.csv (backup in w7_1pm/ and audit_bak/pre_improve_round4_20261025/).
- Root causes: two favorites lost outright (CAR -8.4, HOU -11.6), blowout scripts cut QB volume (TB 11 att, IND 22 att), and the "even" period calls missed.
- True out-of-sample check of the round-3 k on the 1 PM games: every category .67–.86, none at 90%.
- LIVE 4:32 PM ET: publish_conservative refit through wk7, with tau .92 for pass att, pass yds, rush att and team total yards and .90 for team points. Walk-forward warm-up is now minrows 20. Pooled OOS stat hit .808 → .838. Completions, pass att, rush att and team points are ≥.90 OOS; pass yds is .89 and team total yards .90. Scratch gate verify passed (2455 rows). No run.sh; week7/ untouched; the 6:55 PM rebuild picks it up.
- Model-side ideas tested: drv_m .10/.25, sack_w .25, cr_k 40, old LIVE → all REJECT. Period even-cut 0.05 is +10 pts over 86 games but fails single-game W7/PNO, so it goes to James as a decision.
- Cannot honestly reach 90%: receptions (~85%, zero-catch cap), rec yds (~81%), rush yds (~77%), rush+rec (~75%), team sacks (84% max with a flat 1), and the winner/leader picks. Inactive 90% k values are stored in alt_k_tau90_not_live.
- Next: game-script volume model, P(0 catches) model, recency-weighted k, refit after MNF/wk8, grade the 4 PM/SNF games.

## Oct 25 2026 6:06 PM ET — James chose the 0.05 cut for quarter/half leaders (answer to round-4 widget)
- LIVE: thresholds.py _lead0/_lead now print "even" only when |margin| < 0.05 (was 0.5). Backup audit_bak/pre_even_cut_1806/. Overrides the strict keep rule (fails W7 TNF and PIT@NO single-game sets) by James's explicit choice. Rollback: restore thresholds.py from backup.

## Oct 25 2026 6:08–6:19 PM ET — Round 5: home/venue/head-to-head signals (James 6:07 PM; backtest/IMPROVE_ROUND5_20261025.md)
- History (nflverse schedules 2005–2026 wk6, walk-forward Elo-style baseline, no market columns; eval 2015–26 n 3121): team-specific HFA FAIL (+.008 margin MAE), H2H FAIL (+.011–.013), division rematch FAIL, primetime/TNF FAIL, team home/road volume/sack/TO splits FAIL (year-to-year r ≈ 0). Venue totals PASS small: dome +0.9…+2.1, grass −0.8…−1.5, wind ≥15 −3.3, stadium residual ×.29 (package −.036 total MAE). Rest diff confirms live .25/day.
- 2026 harness (bt.py `ven` param, off by default, backup bt.py.pre_r5): r5A–r5E, r5W all REJECT (W7 TNF and/or W7E worse; r5D lowers winners 53→52). James hit .571 → ≤.571.
- Nothing live. model_flags/gen/thresholds/week7 untouched; no run.sh. Candidates for James: venue total package, wind −3.3, dome pass factor, HFA re-test after wk8.

## Oct 26 2026 8:40–8:56 AM ET — Floor / prediction / ceiling display (James 8:40 AM; backtest/TRIPLET_FORMAT_20261026.md)
- Ceiling = pred + z·sqrt(pred·s), walk-forward z per category (tau .85); Poisson p80 for INT/pass TD/FG. OOS coverage .870 (n 1457); fresh 4 PM+SNF Oct 25 .89 (n 145).
- Installed DEFAULT OFF (model_flags publish_triplet.enabled false; output_flags include_stats = category list). Floors and grading unchanged. Backup audit_bak/pre_triplet_20261026/. Scratch gate+verify OK both ways. No run.sh, week7 untouched.

## Oct 26 2026 8:57 AM ET — publish_triplet ENABLED (all 14 categories) per James's 8:40 AM request (floor/prediction/ceiling for all stat lines); checkbox card unanswered so default = all lines. Switch off: model_flags.json publish_triplet.enabled=false.

## Oct 26 2026 9:21–9:45 AM ET — Triplet backtest, all weeks (James 9:21 AM; backtest/TRIPLET_BACKTEST_20261026.md)
- Graded 2,659 floor/pred/ceiling lines (W2–W7 SNF; MNF excluded, not final) + 654 picks. CSVs: triplet_backtest_lines_20261026.csv, triplet_backtest_picks_20261026.csv. Fitted pooled 86/59/86, in-range 71 (n 2,538); OOS W5+ 85/57/87/72.
- 2026 wk1 and 2023–25 not possible in the harness (2026-only). Historical Poisson-rule check 2023–25: pass TD 91/71/88, INT 100/74/88, FG 84/63/89.
- LIVE ~9:35 AM ET: model_flags publish_triplet z pass yds 2.30→2.45, rush att 1.40→1.85, rush yds 1.50→1.75, team points 1.95→2.15 (+tau_by_cat, z_change_20261026 note). OOS ceiling .872→.888, no OOS set worse; floors and winners unchanged. Backup audit_bak/pre_triplet_backtest_20261026/. Scratch gate+verify OK (2,116 rows). No run.sh; week7/ untouched.
- Rejected: floor tau .90 for rush yds/rec yds/rush+rec/receptions/sacks (floors collapse toward 0).
- ~9:45 AM ET re-check (second executor): CSV and tweak.py reproduce. Live z tweak ties W7 TNF (.840 = .840), so it fails a strict "every set improves" keep rule. Flagged to James; not reverted. Rollback: restore audit_bak/pre_triplet_backtest_20261026/model_flags.json.

## Oct 26 2026 ~10:05–10:25 AM ET — Round 6 (scheduled run; backtest/IMPROVE_ROUND6_20261026.md)
- No new finished games (MNF tonight). Tested on the W2–W7 SNF triplet set, walk-forward: (A) recency-weighted conservative k (×1.5/×2/×3 last 2 weeks, half-life 2/3 wks) and (B) game-script-conditional k (fav/close/dog, cuts 3/5/7, rush-only, pass-only, volume-only). All REJECT: no variant better on every OOS set (W5, W6, W7 early, W7 late) without lowering published numbers. Nothing live; no run.sh; week7/ untouched. Scripts: improve_round6_20261026/.

## 2026-10-26 round 7 (self-improvement; NO live changes)
- Notes: backtest/IMPROVE_ROUND7_20261026.md, hypothesis ledger backtest/HYPOTHESES.md (R7-01..R7-38), scripts in backtest/improve_round7_20261026/ (elo7.py, tg.py, scenarios.py [not live], win_hist.py, tiers.py, tiers2.py, sacks_hist.py).
- Harness-only edits: /workspace/fb_improve/backtest/bt.py gained elo_w=0, qb_new_pts=None, qb_cap=3 (defaults reproduce LIVE3 exactly; backup bt.py.pre_r7).
- Winners unchanged live (.629, 56/89). Candidates pending James: pick-only Elo blend .15 (60/89), team-total-yds k recal (.988 OOS), sacks P(≥1)≥.90 flag rule.

## 2026-10-26 round 8 (PREPARED; NO live changes)
- Notes: backtest/IMPROVE_ROUND8_20261026.md; ready-to-apply: backtest/round8_prepared/apply_after_mnf.sh (team total yds k .65 + pick-only Elo blend .15), revert_r8.sh; scenarios v2 + mnf_scenarios.sh; FLAG_DRAFT.md; HYPOTHESES R8-01..22.
- Harness-only: fb_improve/backtest/bt.py press_* and q_* params (default off; backup bt.py.pre_r8).

## 2026-10-26 round 9 (PREPARED-ONLY; NO live changes)
- Notes: backtest/IMPROVE_ROUND9_20261026.md; HYPOTHESES R9-01..59 (119 total). Nothing passed KEEP → round8_prepared/apply_after_mnf.sh unchanged.
- Harness-only bt.py params q_src/qbsk_* (default off; backups bt.py.pre_r9, .pre_r9wx). New data: improve_round9_20261026/inj, snaps, TGX.pkl, X9.pkl, X9i.pkl, INJ9.pkl.

## 2026-10-26 12:05 EDT LOWER PROBABILITY ▽ flag LIVE (display only)
- James's rule after 119 hypotheses: receptions .84, rec yds .81, rush yds .77, rush+rec .74, team sacks ~.85 (P(>=1)<.90 only), winner 56/89 (60/89 after round 8) are tagged ▽ with the measured rate. The rates are in model_flags.json lower_probability. Numbers are unchanged (scratch A/B/C identical after strip; graded floors identical; verify OK). Notes: backtest/FLAG_LIVE_20261026.md. Backup audit_bak/pre_flag_20261026_115138/. Takes effect on the next ./run.sh.

## 2026-10-26 23:55 EDT round 8 APPLIED (apply_after_mnf.sh)
- (a) model_flags publish_conservative team total yards k 0.70 -> 0.65 (tau label 0.96); backtest hit .933 -> .967, every set >= .948.
- (b) winner_elo_blend w 0.15 + elo_pick.py: published winner/winning margin (thresholds.py, user_stats.py, slate.py) = 0.85 model + 0.15 walk-forward Elo; player stats/score/script unchanged. Backtest winners 56 -> 60 of 89.
- Backup: audit_bak/round8_20261026_235511/ ; undo: bash backtest/round8_prepared/revert_r8.sh 20261026_235511 . Notes: backtest/IMPROVE_ROUND8_20261026.md. Takes effect on the next ./run.sh.

## Oct 26 2026 11:55 PM–Oct 27 12:05 AM ET: post-MNF steps 1–2 (MNF final DAL 38, PHI 21)
- Round 8 applied: apply_after_mnf.sh (ESPN STATUS_FINAL), stamp 20261026_235511, backup audit_bak/round8_20261026_235511/. The dry run shows no pick flips (DAL@PHI published DAL by 3.9, model 5.3).
- data_refresh.py ran: pre-backup audit_bak/pre_data_refresh_20261026_235528/ (sched/pbp/snaps/depth/players and all *.pkl), plus the script's own audit_bak/data_20261026_2355/. sched.csv now has all 14 Week 7 scores (DAL 38–PHI 21), elo_pick.stale_games() is empty, and stats.py is OK.
- Scratch build /workspace/fb_r13 (tar copy, no audit_bak/backtest data; build.sh, OUT=bld_r8, no fetch/no publish): INJURY FRESHNESS OK, GATE 536 checked/150 removed/386 passed, STALE-QB OK, SYNC OK, GATE VERIFY OK (1707 rows). THRESHOLDS shows the round-8 header and "Dallas by 3.9 ▽ 67% (60 of 89)". week7/ untouched; no run.sh.

## Oct 27 2026 12:13–12:35 AM ET: post-MNF steps 3–5 (MNF grade, Round 13, display labels)

### Backups
- audit_bak/pre_r13_20261027_0013/ holds:
  - thresholds.py, triplet_lib.py, verify.py, model_flags.json, run.sh;
  - published_sync.py, slate.py, td_live.py;
  - backtest/grading.py, HYPOTHESES.md, LOG.md.
- Also: improve_round13_20261027/HYPOTHESES.pre_r13.bak, w7_mnf/week7_tracking.csv.bak_pre_append, and audit_bak/pre_mnf_review_20261027/.

### MNF graded
- backtest/WEEK7_MNF_REVIEW.md. 33 rows appended to week7_tracking.csv.
- Players 26/33, team 6/8, game picks 17/19, all 49/60 (82%). Winner DAL right. Week 7 winners 9/14.

### Round 13
- Write-up: backtest/WEEK7_MNF_SELF_ANALYSIS.md. HYPOTHESES rows R13-01..05.
- **R13-02 APPLIED:** model_flags publish_conservative.sack_poisson_tau .85. thresholds.py _cons_lines uses the Poisson floor for team sacks, and PUBLISHED_MEDIANS shows "Poisson rule".
  - Off switch: set sack_poisson_tau to 0 or null.
  - The lower_probability team-sacks rate (~85%) is not refit.
- **R13-01 Elo total blend:** near-pass, not applied. Recommended to James.

### Display-only labels
New model_flags block display_r13, which requires lower_probability:
- **(a) anytime_td_model** (cut .50, show_max .70)
  - Adds a "TD model picks" line per team block and a ▽ TD model NN% suffix on anytime-TD bullets.
  - run.sh has a new td13() step before thresholds.py on both build lines: /usr/bin/python3 td_live.py → td_model_probs.csv. On failure it skips with "TD MODEL SKIPPED".
- **(b) questionable_tag:** ▽ suffix on stat lines of players whose gate flag says "was QUESTIONABLE".
- **(c) winner_star:** ★ on the winning-margin line when Elo win prob ≥ .75.

Other details:
- PUBLISHED.json gains display_r13 (emitted games only).
- verify.py checks td_display, and the tag check strips the ★/Q suffix.
- Label texts avoid "(" and ";" because of the MESSAGE.md parser.
- Off switches: display_r13.enabled, or each sub-block's enabled flag.

### Scratch builds in /workspace/fb_r13
All builds passed GATE and VERIFY.

| Build | Flags | Rows | Result |
|---|---|---|---|
| A | all off | 1707 | identical to bld_r8 |
| B | labels on, sack off | 1709 | graded lines/td and floor_form bullets identical to bld_r8 |
| C | production | | vs B, only Dallas sacks 3 → 2 (PHI stays 1) |
| D | star .5 / TD .3 | | TD-pick lines and Q tags shown |
| E | star 0 | | ★ path exercised |

- fb_r13/model_flags.json was restored to production (flags_C).
- week7/ untouched. ./run.sh not run. The changes take effect on the next build.

## Oct 27 2026 5:40–5:55 AM ET: R13-01 applied by James's decision
- James (5:40 AM ET, "Yes, apply R13-01"): apply the Elo total blend although it narrowly fails the strict keep rule (team-points floor ratio .459 vs .464 at hit tie .907; total MAE better on every set, ALL 11.35 vs 11.59, MNF 17.88 vs 20.00).
- **Change.** gen.py score model, after the team scores and before margin/total/script: game total = 0.75 x model total + 0.25 x walk-forward Elo total (elo_pick.elo_total(a, h, season, week); football results only, no betting lines). Each team's points are scaled by its model share (same as backtest/improve_round13_20261027/r13_total.py). The shift shows as an "R13-01 Elo total blend" adjustment line in each game file's score section. Downstream (team points floors/ceilings, total, quarter/half leaders, margin magnitude, player sims) follows the new team scores. The winner can't flip: both scores scale by the same factor, so the margin keeps its sign.
- **Off switch:** model_flags.json total_elo_blend.enabled=false (weight 0.25). **Backup + revert:** audit_bak/r13_01_20261027_054123/ (gen.py, model_flags.json, backtest/LOG.md, HYPOTHESES.md); revert with `bash audit_bak/r13_01_20261027_054123/revert.sh`.
- **Scratch verification (/workspace/fb_r13, week 7 data, no fetch/no publish):**
  - Flag off (bld_r1301_off): GATE 536/150/386, STALE-QB OK, SYNC OK, GATE VERIFY OK (1709 rows). All numbers are identical to bld_r13C (production before). The only differences are build timestamps and the display_r13 TD/Q label lists, because build.sh does not run td13.
  - Flag on (bld_r1301_on): same checks all OK. For all 14 week-7 games, total_on = 0.75 x total_off + 0.25 x Elo exactly (max diff 0.0). The Elo totals equal the R13-01 backtest values for the same games (e.g. DAL@PHI 47.48, CIN@BAL 50.53). Total shift -1.96 to +2.24, mean -0.07. No favourite or script flips. Margins change by at most 0.3.
  - DAL@PHI published lines: total 39 → 41, Dallas team points 11/22/32 → 12/23/33, Philadelphia 8/17/26 → 9/18/27, winning margin Dallas by 3.9 → 4.2, J.Williams anytime TD 58% → 61%, Goedert rec yds 25/55/120 → 30/60/125. Comparison table: /workspace/fb_r13/r1301_compare.csv.
- week7/ not touched; ./run.sh not run. Takes effect on the next build. lower_probability rates are not refit: the winner rate is unchanged (no pick flips), and the team-points/total rates should be refit at the next weekly refit.

## Oct 27 2026 5:41–5:56 AM ET: betting/line data purged (HARD RULE from James)
- Rule: never look at or use spreads, totals, odds, DraftKings, market lines or implied totals anywhere. Predictions come only from football metrics. Added as rulebook §0.0 [NB-1] (football/rules, fb_improve/rules, /workspace/football-analysis-rulebook.md; there §5.10 underdog gate now uses our model margin, and §9.6 1H wording no longer refers to the market).
- Data: 445 files stripped of the market columns (sched/pbp/pickles/round data/r10data/r11data) and ESPN pickcenter/odds/againstTheSpread keys; quarantined in audit_bak/no_market_20261027_054948/ (do not read).
- Code: new market_guard.py; data_refresh.py strips on download; stats.py/gen.py strip on load; gen.py runs NO-MARKET CHECK (fails the build on any market field). Round 12 market batches and grading_bak_market_20261023 scripts now raise SystemExit (BARRED).
- HYPOTHESES.md: 222 Round 12 rows marked "INVALID: betting data barred by James". INVALID banners on IMPROVE_ROUND12, WEEK7_TNF_REVIEW, FOOTBALL_MECHANISM_AUDIT.
- Verified: scratch build fb_r13/bld_nomkt prints NO-MARKET CHECK OK, GATE 536/150/386, VERIFY OK 1709. Output is identical to bld_r1301_on apart from timestamps (no model output depended on market fields). week7/ untouched; run.sh not run.
- Open flag: gen.py CIRC_PTS=-1.5 was sized from a study measured against the spread (reads no line data itself); James to decide whether to re-size it from points-based evidence.

## Oct 27 2026 10:05-10:25 AM ET: self-improvement round 14
- No games since the MNF review; nothing new to grade.
- Write-up: backtest/IMPROVE_ROUND14_20261027.md. HYPOTHESES rows R14-01..03 (4 tests).
- **R14-01 APPLIED:** receptions floor = Poisson quantile at tau .91 of the model median (model_flags publish_conservative.receptions_poisson_tau; off switch 0/null). 2026 hit .843 -> .881 on every set >=, ratio .388 vs matched frontier .329; history 2022-25 .874 -> .892 every season. lower_probability receptions rate .84 -> .88.
- pub_lib.py: singular "reception" now parsed (USER_STATS Rec cell no longer blanked for 1-catch floors).
- Backup/revert audit_bak/r14_01_20261027_100758/. Scratch fb_r13/bld_r1401b: all checks OK, only receptions lines differ. week7/ untouched, run.sh not run.
NOTE Oct 28 10:19: box rollback ~10:12 AM wiped IMPROVE_ROUND15_20261028.md and R15-10 FAIL row; re-run round 15 tests (overdispersed NB floors for receptions/sacks failed history check; per-position yardage multipliers failed) in next daily round.

## Oct 29 2026 8:40-8:47 AM ET: football DB support (plan changed 8:42: Technology owns the DuckDB store at /workspace/football/db)
- /workspace/football-db (reference prototype, no ingestion): FIELDS-FOR-CTO.md (field spec + DROP list + gaps vs db/schema.json), no_market_guard.py (fails on any betting/line column or table; self-test OK; planted spread_line -> exit 1), floor_hitrate.py (Round 13/14 harness logic; --csv / --db / --export-duckdb; --cat, --weeks).
- Check: floor_hitrate.py reproduces IMPROVE_ROUND14 live rates 14/14 (receptions .881 Poisson .91, sacks .826 Poisson .85, rec yds .809, rush yds .774, rush+rec .750, FGs .870, cmp .917, att .917, pass yds .903, rush att .923, team pts .907, total yds .977, INT .952, pass TD .936), same result from a DuckDB export; output floor_check_csv.md.
- No model files/flags/week7 touched; run.sh not run. No betting data read.

## Oct 29 2026 08:56 ET — Week 8 standing build + TNF (CAR@GB) + survivor (go-ahead 8:46 AM ET)
- Backups: audit_bak/pre_week8_20261029_0847/ (week.json, model_flags.json, week7_build*, week7_window_tnf, inactives/, notes/, sha256 of week7/ and model files). week7/ verified unchanged; model files unchanged. Only refresh.py changed (below).
- week.json -> week 8 (week_check.py). data_refresh.py OK (NO-MARKET CHECK OK; nfl_game_pull.py not used). nfl_injury_watch baseline inactives/inj_state_w8.json (800 rows).
- refresh.py PARSER FIX (backup audit_bak/refresh.py.bak_20261029_noinj): "No Injuries Reported" teams absorbed the next team's table (LAC got LA rows, PHI got WAS rows) and were not counted -> REFRESH FAIL. Regex now stops at the next team header; no-injury teams (LAC, PHI, CHI, SEA) count toward coverage.
- notes/week8.json: QB notes for BAL (L.Jackson, provisional, Q), PHI (T.McKee, Hurts IR), TB (B.Mayfield returning); CAR Young / GB Love confirmed.
- ./run.sh --pub week8 rc=0: gate 443/532 passed, NO-MARKET CHECK OK, GATE VERIFY OK 4672 rows; published week8/ (archive audit_bak/publish_20261029_085040/). rg vegas_wp|overUnder|moneyline on week*_build + week8: none.
- week8/FINAL_TNF.md (pre-inactives; CAR 23.6 - GB 24.2, GB by 1.4 published, total 48). Official-inactives rebuild: ./run_tnf_window_w8.sh [inactives/manual_tnf.csv] after ~6:45 PM ET (extras kept in week8_extras/ because publish retires unbuilt files).
- week8/SURVIVOR.md: JAX (vs IND, by 9.4, Elo 77%), backup DAL. survivor/used.csv created from user list.

## 2026-10-29 09:14 ET - football.duckdb built (Football IQ owns /workspace/football-db/)
- update.py --full rc=0 (09:05 ET): 32 tables, 8 views, 3 macros. pbp 1,020,899; games 5,970 (`total` renamed to game_total_points before the market drop; result kept); team_game 11,610; player_usage 108,764; backtest_lines 2,700 (our projections vs actuals).
- no_market_guard OK (0 betting/line fields), self-test OK; floor_hitrate.py --db football.duckdb: ROUND14 CHECK OK 14/14.
- Idempotency: --week 7 --no-fetch run twice and --week 8 --light: identical row counts.
- Fixes: officials game_id mapped from old_game_id; manual inactives (all Week 7 content) labeled week 7 by official-name match. QUALITY.md lists stale wx.json, missing 2026 participation (404), partial FTN W7, 42 of 107 2026 games without referee, ngs_pass/pp .csv.gz "Not Found".

## 2026-10-29 ~09:45 ET - Round 16 model improvement (backtest/IMPROVE_ROUND16_20261029.md)
- Housekeeping: wx.py + update.py --week 8 --light DONE 09:15 ET; Week 8 files unchanged.
- 8 tests run. Formal KEEP passes: R16-01 (receptions NB tau .88), R16-05a (rec yds opp yds/target), R16-05d (rush+rec opp mix). Each is +1 hit on 2026, so all held for Week 8 shadow grading. Everything else failed.
- Nothing went live; model_flags.json untouched.
- DB: added the book_features table (football-only, guard OK); revert audit_bak/book_features_20261029/revert.sh. Doc backups and revert: audit_bak/r16_docs_20261029/.

## 2026-10-29 10:10 ET - daily self-improvement routine
- Round 16 already ran today (~09:45 ET); no games finished since (Week 8 TNF CAR@GB is tonight, inactives rebuild pending 6:50 PM). Nothing new to grade or test; R16-01/05a/05d stay held for Week 8 shadow grading. No model/flag/week8 changes; run.sh not run.

## 2026-10-30 05:20 ET - nightly review (Week 8 TNF CAR@GB)
- CTO overnight jobs did not run: no update_/grade_/game_script logs for Oct 30 in /workspace/football-db/logs; football.duckdb last written Oct 29 23:46. Per routine, retried grade.py --week 8 once at 05:18 ET (logs/grades_20261030.md). update.py/game_script.py NOT run (CTO-owned).
- Final GB 27-CAR 19 (GB by 8, total 46).
  - live-4f3e31725750 (pre-inactives): winner GB OK; margin err 6.6 (vs 10.62 baseline, better); total err 2.0 (vs 10.82, better).
  - live-4f3e31725750_post_inactives: winner GB OK; margin err 7.4 (better); total err 4.0 (better). Post-inactives rebuild moved margin/total the wrong way this game (GB 1.4->0.6, total 48->50); one game, no conclusion.
- Player lines (56 / 54) all ungraded: no Week 8 player_week stat rows because update.py has not loaded TNF box scores. Floor/pred/TD hit rates pending.
- Miss review: no game-level miss. Player-level causes pending stats.
- Walk-forward test: none run (1 game, no player stats; R16-01/05a/05d shadow grading needs the stat rows). Nothing went live; model_flags.json untouched.

## 2026-10-30 10:10 ET - self-improvement round 17 (backtest/IMPROVE_ROUND17_20261030.md)
- DB reloaded 07:38 ET with TNF box score; grade.py --week 8 re-run 10:08 ET. CAR@GB published (post-inactives) floor hit 41/45 (91.1%), pre-inactives 38/42 (90.5%); misses Lloyd rush yds (in-game injury), Strong receptions (role), Metchie and Waller rush+rec (GB D stingy vs WR/TE).
- Shadow: R16-01 no change; R16-05a no change; R16-05d proxy would flip both near-misses. Still held for the full Week 8 slate. Nothing went live; model_flags.json untouched; week8/ untouched; run.sh not run.

## 2026-10-31 ~10:05 ET - self-improvement round 18 (backtest/IMPROVE_ROUND18_20261031.md)
- No games since TNF (Week 8 resumes Sun Nov 1); nothing to grade. R16-01/05a/05d still held for full Week 8.
- R18-01 snap-share-CV usage-volatility floors (r18/r18_volfloor.py): beat a random-lines control only on W7 (p .00-.02), not TUNE or W5-6 -> FAIL keep rule; held as a Week 8 shadow check. Nothing went live; model_flags.json, week8/ untouched; run.sh not run. No betting data read.
