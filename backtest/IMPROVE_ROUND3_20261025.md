# Improvement round 3 — Oct 25 2026 (request 2:10 PM ET, "Pretty horrible predictions")

Backup: audit_bak/pre_improve_round3_20261025/ (gen.py, thresholds.py, model_flags.json, volume.py).
Working area: /workspace/fb_improve (scratch mirror). Harness: walk-forward, no look-ahead, no market lines, at-or-above = hit.
Keep rule: error better on TUNE (wk2-4), HOLD (wk5 + SEA@DEN), W6, W7 (TNF NE@CHI) and PNO (PIT@NO), winners not lower.
W7E (Week 7 1 PM games) = extra holdout, reported separately (see bottom).

## Baseline (live model after round 2, calibrated), mean nMAE across categories
| set | TUNE | HOLD | W6 | W7 | PNO | ALL |
|---|---|---|---|---|---|---|
| model | 1.6662 | 1.6582 | 1.3998 | 1.4527 | 1.3352 | 1.5738 |
Winners 31/10/8/1/0 = 50/78 (.641). James ALLCATS hit .572.

## Candidates (each alone; calibrated Δ nMAE, negative = better; uncalibrated showed the same pattern)
| candidate | run | TUNE | HOLD | W6 | W7 | PNO | result |
|---|---|---|---|---|---|---|---|
| 2 drive-count model | d50 | +.0001 | +.0080 | −.0006 | −.0048 | −.0097 | FAIL (HOLD) |
| | d50k16 (best) | −.0016 | +.0056 | −.0043 | −.0022 | −.0245 | FAIL (HOLD) |
| | d25 / d25k8 / d50k8 / d75k16 / d100 | | +.0051 / +.0045 / +.0066 / +.0072 / +.0143 | | | | FAIL (HOLD; d75k16, d100 also cut winners to 49) |
| 2 red-zone TD regression | tdr4 / tdr10 | | | | +.0046 / +.0100 | | FAIL (W7; tdr10 winners 48) |
| 3 total-points bias | — | | | | | | FAIL: overall bias ≈ 0 with opposite-signed errors by set, a constant shift cannot help |
| 6 lead-scaled run rate | lfs005 / lfs01 | +.0014 / +.0019 | | | | | FAIL (TUNE) |
| 6 RB1 script | rb1s01 | +.0047 | | | | +.0023 | FAIL |
| 6 RB targets when trailing | rbt01 / rbt02 | +.0004 / +.0018 | +.0000 | | | | FAIL (TUNE) |
Drive model is the closest miss: it helps W6, W7 and PIT@NO but hurts HOLD in every variant. Nothing harness-based passed, so stacking was moot.

### 1 INT model (scored outside the harness: Poisson log-loss per QB-game, and MAE of the published median)
Mean live λ 1.217 vs actual 0.658 INT per QB-game — the +1 pressure notch (3.3/4.2) is the main bias.
| variant | TUNE | HOLD | W6 | W7 | PNO | ALL |
|---|---|---|---|---|---|---|
| live log-loss | 1.261 | 1.385 | 1.216 | 1.369 | 1.372 | 1.282 |
| live published MAE | .740 | 1.031 | .615 | 1.0 | 1.0 | .785 |
| **I4 no notch + 50% QB season blend, log-loss** | 1.051 | 1.049 | 1.061 | .746 | .843 | 1.046 |
| **I4 published MAE** | .594 | .688 | .615 | 0 | 0 | .601 |
| I1 no notch only, log-loss | 1.109 | 1.082 | 1.083 | .721 | .782 | 1.090 (pub MAE .595) |
| I5 QB rate to league, log-loss | 1.043 | 1.037 | 1.070 | .771 | .904 | 1.041 (pub MAE .639) |
**PASS → LIVE (I4).** INT at-or-above hit rate goes .557 → .835, but that is mostly structural (the published number is lower), not skill.

### 4 Quarter/half leaders (79 games: TUNE 48, HOLD 16, W6 13, W7 1, PNO 1)
| cut for "even" | TUNE | HOLD | W6 | W7 | PNO | ALL |
|---|---|---|---|---|---|---|
| 0.5 (live) | .385 | .448 | .359 | .500 | .333 | .395 |
| 0.05 | .490 | .542 | .513 | .333 | .000 | .496 |
Live calls "even" 36% of the time; real ties are 9–24% depending on period. Cut 0.05 is +10 points overall and better on every period, but loses on the single-game W7 and PNO sets → **FAIL under the strict rule, left off** (strong candidate if the rule allows ignoring single-game sets).
Display bug fixed live: a negative 1st-half/1st-quarter margin now goes through the same even-check (no more "NO by 0.0"). Output is identical for positive values.

### 5 First-TD scorer (log-prob of actual scorer must improve on all five sets)
| variant | hits (of 79) | log-prob ALL | notes |
|---|---|---|---|
| M0 production-like | 8 | −2.948 | |
| M5 | 14 | −2.921 | worse on PNO (−2.835 vs −2.614) and W7 (−1.733 vs −1.483) |
| P10TE13 (pass TD ×1.0, TE ×1.3) | 8 | −2.954 | worse on TUNE, HOLD, W7 |
**FAIL, left off.** (PIT@NO first TD was Darnell Washington on a pass; model picked Jaylen Warren.)

### 7 Cosmetic
pts/drive label now prints the actual shrink used (e.g. "0.43x") instead of a hard-coded "0.3x". Text only. **LIVE.**

## Scratch gate/verify
bld_r3 (flag on) and bld_r3off (flag off), same inputs: INJURY FRESHNESS OK, STALE-QB OK, GATE 531 checked / 145 removed / 386 passed, SYNC OK, **GATE VERIFY OK 2473 rows** on both. Flag on vs off: only the 28 QB INT lines (19 PUBLISHED.json values) and INT note text change; required-call lists identical; no other number changes.
Applied live 2:30 PM ET (cp -a gen.py, thresholds.py, model_flags.json → /workspace/football). ./run.sh not run; week7/ not republished. Turn off: set "int_model": null.

## No-model baselines (same rows as the model)
| category | model hit | season-avg hit | last-3 hit | ±noise hit | model nMAE | season nMAE | last-3 nMAE | noise nMAE |
|---|---|---|---|---|---|---|---|---|
| completions | .592 | .605 | .592 | .569 | 1.556 | 1.687 | 1.779 | 2.105 |
| margin | .544 | .286 | .256 | .300 | 1.258 | 1.640 | 1.702 | 1.645 |
| pass att | .592 | .605 | .592 | .568 | 1.715 | 1.932 | 1.962 | 2.425 |
| pass yds | .632 | .487 | .461 | .539 | 2.142 | 2.095 | 2.171 | 2.502 |
| rec yds | .526 | .472 | .469 | .486 | 1.472 | 1.593 | 1.622 | 1.647 |
| receptions | .647 | .583 | .569 | .585 | 1.682 | 1.703 | 1.736 | 1.791 |
| rush att | .464 | .509 | .500 | .514 | 1.262 | 1.318 | 1.337 | 1.491 |
| rush yds | .422 | .393 | .400 | .391 | 1.387 | 1.482 | 1.549 | 1.590 |
| team pts | .538 | .513 | .500 | .509 | 1.790 | 2.102 | 2.181 | 2.359 |
| sacks | .677 | .601 | .595 | .604 | 1.392 | 1.508 | 1.538 | 1.564 |
| team yds | .589 | .532 | .538 | .518 | 1.592 | 1.710 | 1.763 | 2.274 |
| total | .494 | .494 | .481 | .498 | 1.637 | 1.798 | 1.764 | 2.064 |
| ALLCATS | .572 | .519 | .510 | .521 | 1.574 | 1.714 | 1.759 | 1.955 |
League average: team pts hit .538 / nMAE 1.856; total hit .405 / nMAE 1.738; margin 0 nMAE 1.322 (model 1.258).
Winners (78): model .641, home team .487, coin flip .500.
Per set mean nMAE, season average: TUNE 1.799, HOLD 1.776, W6 1.522, W7 1.152 (beat the model on the one TNF game), PNO 1.465.

**Honest verdict.** For a median, at-or-above is a coin flip by construction (~50%), and any number can be pushed toward 60–80% just by publishing lower; hit rate is not a skill measure. On error (nMAE) the model beats season average on 11 of 12 categories (loses pass yards), and beats last-3 and noise on all 12, but the edge is modest (≈8% lower error than season average) and only slight over a league-average guess for team points and margin. Winners .641 vs .487 home team / .500 coin flip is the clearest real edge, on 78 games.

## Conservative publishing (James 2:47 / 2:50 PM ET) — LIVE since 2:58 PM ET Oct 25

Rule: hit = actual ≥ published for every stat (no flip). Published stat number = round(k × model number), yards to 5s, counts whole; k per category is a walk-forward fit (largest k ≤ 1 whose hit rate on earlier 2026 weeks reaches the category target τ; needs ≥ 30 earlier rows, so week 2 and some week-3 categories are unchanged). INT / pass TD / team FG: highest count n with Poisson P(X ≥ n) ≥ 0.75. A count the model puts at ≥ 1 never publishes as 0 (count_floor_1). Lowering a number can only turn misses into hits, so hit rate cannot fall; the cost is error (MAE) and usefulness.
τ = 0.90 where the number stays useful (k ≥ ~0.5, zeros ≤ ~15%); otherwise the best τ ≥ 0.75 (flagged). Caveat: τ per category was picked after looking at the whole table (mild selection bias); k itself is walk-forward. Out-of-sample (OOS) = HOLD + W6 + W7(TNF) + PNO, each scored with k fit only on earlier weeks.

| Category | τ | live k (fit thru W6) | hit before → after, all weeks | OOS hit before → after | mean published / model median (all rows) | zeros after | MAE before → after | flag |
|---|---|---|---|---|---|---|---|---|
| INT | 0.75 |  | 0.84 → 0.99 | 0.76 → 1.00 | 0.0 / 0.7 | 99% | 0.60 → 0.66 | flag: trivial — every INT line publishes 0 |
| completions | 0.9 | 0.73 | 0.59 → 0.72 | 0.57 → 0.76 | 18.5 / 21.0 | 0% | 4.70 → 6.16 | below 90 (OOS .76): single bad games (benched/blowout) sink QB lines |
| pass att | 0.9 | 0.78 | 0.59 → 0.72 | 0.57 → 0.76 | 29.9 / 33.2 | 0% | 6.83 → 8.50 | below 90 (OOS .76) |
| pass yds | 0.85 | 0.76 | 0.63 → 0.70 | 0.65 → 0.75 | 196.1 / 215.1 | 0% | 64.33 → 75.82 | below 90 (OOS .75); τ .90 (k .64) gave no extra OOS hits |
| rec yds | 0.8 | 0.49 | 0.53 → 0.75 | 0.51 → 0.83 | 18.0 / 32.8 | 10% | 22.10 → 25.51 | flag: k .49 (about half the median); 90% needs k .21 / 28% zeros |
| receptions | 0.85 | 0.5 | 0.65 → 0.80 | 0.62 → 0.85 | 1.9 / 3.1 | 10% | 1.67 → 1.90 | OOS .85 (.84 with count floor) |
| rush att | 0.9 | 0.55 | 0.46 → 0.77 | 0.45 → 0.88 | 8.7 / 13.1 | 0% | 3.76 → 5.31 | ≈90 OOS (.885) |
| rush yds | 0.75 | 0.53 | 0.42 → 0.66 | 0.43 → 0.77 | 30.7 / 51.2 | 0% | 20.88 → 24.97 | flag: 90% needs k ≈ .29 (useless); best useful ≥75% |
| rush+rec yds | 0.75 | 0.68 | 0.51 → 0.61 | 0.50 → 0.65 | 53.5 / 68.2 | 0% | 26.33 → 29.79 | flag: stuck ≈ .65 (derived, small sample) |
| team points | 0.85 | 0.58 | 0.54 → 0.84 | 0.52 → 0.89 | 13.2 / 22.7 | 0% | 7.13 → 12.35 | flag: ~58% of model points; sum ≠ Total points pick |
| team sacks | 0.75 | 0.74 | 0.68 → 0.72 | 0.68 → 0.77 | 1.7 / 2.0 | 4% | 1.39 → 1.46 | flag: τ .85 gives 31% zeros |
| team total yards | 0.9 | 0.74 | 0.59 → 0.80 | 0.56 → 0.85 | 251.8 / 312.3 | 0% | 63.66 → 97.84 | OOS .855 |

All stat rows (n 2105): hit 0.593 → 0.774; OOS 0.562 → 0.825; per set TUNE 0.64→0.70, HOLD 0.54→0.79, W6 0.57→0.87, W7 0.65→0.81, PNO 0.58→0.83. MAE 15.50 → 20.19 (worse, as expected: these are no longer best-guess numbers). Keep rule note: error rises on every set by construction; this change was made under James's 2:47/2:50 PM instruction (hit rate target), not the error keep rule.
Not backtested: pass TDs and team FGs (no per-player/per-team actuals in the harness); the Poisson 75% rule is model-implied only.

Live week-7 build (scratch bld_r3c, 2:57 PM ET) mean published vs model median: team points 12.9 vs 22.4; team total yards 231 vs 313; team sacks 1.7 vs 2.7 (multi-sack lines); team FGs 0.7 vs 1.7 (30% zero); pass att 26.6 vs 34.1; completions 15.8 vs 21.5; pass yds 165 vs 218; pass TDs 0.5 vs 1.5 (57% zero); INTs all 0 (9 lines changed from 1); rush att 6.2 vs 11.2; rush yds 24.6 vs 46.6; receptions 1.8 vs 3.4 (lines with model ≥ 2); rec yds 13.9 vs 30.1 (11% zero); rush+rec yds 32.6 vs 48.0.

Iteration tried after release: size-binned k (2 bins per category at the prior median) — OOS hit equal or lower in 8 of 11 categories at the same τ → rejected (cons3b.py).

### Exactly what is live (cp -a into /workspace/football 2:58 PM ET; old files in audit_bak/pre_improve_round3_20261025/pre_r3c_1500/)
- model_flags.json: new `publish_conservative` {fit_through_week 6, tau, k (above), poisson_tau 0.75, count_floor_1 true}. Set it to null to turn it off.
- thresholds.py: applies it to every published stat line after all other rules; header note in THRESHOLDS.md; first header line no longer says 'Median projections'; writes PUBLISHED_MEDIANS.md (every changed line with its model median and factor). Game files and VOLUME_ALL keep the model medians.
- published_sync.py: USER_STATS floor capped at the published number; note that the second number is the conservative published number.
- Unchanged: winner, margin, total, first-TD, leaders, anytime-TD and yes/no picks (diffed: identical). Scratch gate/verify: GATE VERIFY OK 2472 rows, SYNC OK. week7/ not rebuilt by me; the ~6:55 PM ET routine (and any earlier routine build) picks it up.
