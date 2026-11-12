# Improve Round 16 (Oct 29 2026, ET): model improvement on the weakest categories

Scope: football metrics only. No betting or line data was read anywhere, and the no_market_guard passes on football.duckdb (0 banned fields after book_features was added).
KEEP rule (r16_lib):
- **2026:** the candidate must be ≥ live on every test set (W5, W6, W7early, W7late, W7MNF), better somewhere, and its published/actual ratio must be above the live tau-frontier at the candidate's hit rate.
- **History 2022-25:** walk-forward with trailing-8 means. Hit must be ≥ live every season, and the ratio must be above the history frontier.
- **Parameter choice:** tau, gamma and weights are picked on history; 2026 is out-of-sample.

Scripts and logs are in backtest/improve_round16_20261029/ (b16.py, b3.py, t1-t6.py, t*.log, t*.pkl).

## Housekeeping
- wx.py, then `update.py --week 8 --light`, finished at 09:15 ET (DONE).
  - weather_forecast has 48 rows, pulled at 09:14 ET.
  - The Week 8 published files are unchanged (sha check against audit_bak/wx_20261029_0914).

## Results
| ID | Test | Category | Result | Live → candidate (2026) | History 2022-25 |
|---|---|---|---|---|---|
| R16-01 | NB receptions floor (r by position: WR 11.7, TE 12.4, RB 6.4), tau .88 | receptions | **KEEP pass (marginal)**, NOT live | .881 → .883 (+1 hit, W7late 39→40/44); ratio .382 vs frontier .379 | .855 → .857; ratio .448 vs .447 |
| R16-02a | NB team-sack floor (r≈6) | team sacks | FAIL (every tau) | best tau .85: .826 → .837, ratio .433 = frontier (a tie) | ties the frontier |
| R16-03 | per-position yardage k | rec yds / rush yds / rush+rec | FAIL | rec .809 → .804 (W6 lower); rush .774 → .782 passes 2026 only; rush+rec .750 unchanged, ratio below frontier | rush 2022 .737 → .733 |
| R16-04 | pressure-based sack λ (pfr pressures, or pbp hits + sacks), blended | team sacks | FAIL | history pick (pfr w0 tau .80): W5 28 → 27/30. Best near miss w.5 tau .88: .837, ratio .433 = frontier (tie) | many passes; pressure λ correlates .20 with sacks vs .10 for the trailing mean |
| R16-05a | opp rec yds/target allowed to the position, ×m^1.0 | rec yds | **KEEP pass (fragile)**, NOT live | .809 → .811 (+1, W6 114 → 115); ratio .376 vs .362 | .813 → .814; ratio .263 vs .261. γ .5 and 1.5 FAIL |
| R16-05b | opp air yds/target (WR/TE) | rec yds | FAIL | W5 98 → 94 | ties or fails |
| R16-05c | opp YPC by run direction × rusher's direction shares | rush yds | FAIL | γ1.5 passes 2026 (.774 → .798) | 2022 .759 → .735, 2025 drops |
| R16-05d | yards-share mix of the rec ypt and rush dir multipliers, γ1.5 | rush+rec | **KEEP pass (fragile)**, NOT live | .750 → .760 (+1, W5 17 → 18/28); ratio .571 vs .562 | .750 → .752; ratio .421 vs .417. γ1.0 FAILS on 2026 (W5 17 → 16) |
| R16-06 | TD calibration of the live R11 logit (isotonic / Platt, all or by position, walk-forward) | anytime TD | FAIL (all 4) | W6 Brier worse for every method; isotonic W7 log-loss .577 → .605 | not better every season |
| R16-07 | Elo p≥.75 'strong favorite' label retest | winners (label) | FAIL (strict) | 2026 all 11/13 (.846); published-89 10/12 (.833) | 2015-25 348/447 (.779), but 2015 .681 and 2021 .731. Label mean p .806 > hit .779 (slightly overconfident) |
| R16-08 | 15 book features (table book_features), ridge on Elo + home-minus-away diffs; swap-Elo or add λ×residual | winners / margin | FAIL (168 configs, 0 pass) | best is still the live 60/89. Core (tov, ypp, xp) λ1: MAE 9.22 → 9.06, but winners 57/89 | best accuracy .642 → .651 ('all'), but some season always drops (min gain −.007 to −.033) |

Note on the book's "+2 explosive" rule: it is in-game and descriptive, not predictive. Across 2005-26, the team with ≥2 more 20+ yard plays won 68.5% of 2,813 games, not 80-85%. Pre-game trailing explosive differential adds nothing beyond Elo.

## Hit rates per category (live, unchanged; nothing went live)
| Category | Hit rate | If the 3 marginal passes were enabled |
|---|---|---|
| receptions | .881 (472) | .883 (R16-01) |
| rec yds | .809 (387) | .811 (R16-05a) |
| rush yds | .774 (124) | — |
| rush+rec yds | .750 (104) | .760 (R16-05d) |
| team sacks | .826 (86) | — |
| winners | 60/89 (67%) | — |

## Decision
- **Nothing went live.**
- The three formal passes (R16-01, R16-05a, R16-05d) are each a net +1 hit on 2026, with history gains of ≤ .002. In R16-05a and R16-05d the neighboring γ fails, so they look like selection noise. A one-sided sign test on a net +1 gives p ≈ .5, which fails the queued R15-19 p < .10 rule.
- Recommendation: shadow-grade all three on Week 8 (out-of-sample). Enable one only if it still holds, behind a model_flags off switch (receptions_nb, opp_card_rec, opp_card_rr) with a backup and revert.sh.

## DB change
- New additive table `book_features` (11,940 team-game rows, 35 pre-game bf_* columns, trailing-8, crosses seasons). Builder: /workspace/football-db/book_features.py (`--write`).
- Revert: audit_bak/book_features_20261029/revert.sh (drop table). The guard passes.
- update.py does not rebuild it yet. To refresh weekly, rerun book_features.py --write.
- Time-to-pressure has no source, so the pressure feature is a pbp proxy (QB hits + sacks per dropback).

## Caveats
- PL_DIR direction shares exist only for games in which the player rushed. Elsewhere the multiplier is 1. The values are pre-game.
- 2026 participation is not published, so pressure uses PFR/pbp.
