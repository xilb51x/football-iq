# Improve Round 17 (Oct 30 2026, ~10:10 ET): Week 8 TNF grade + shadow check of held R16 passes

Football metrics only; no betting or line data read. Nothing went live; model_flags.json untouched; run.sh not run; week8/ untouched.

## New data
- football.duckdb reloaded 07:38 ET with Week 8 TNF box score (player_week 2026 W8: 74 rows).
- `grade.py --week 8` re-run 10:08 ET: CAR@GB player lines now graded (prediction_grades; holdout data for walk-forward).
  - pre-inactives (live-4f3e31725750): floor hit 38/42 (90.5%), pred hit 57.1%, in-range 81.0%, anytime TD 1/1, winner 1/1, margin err 6.6, total err 2.0.
  - post-inactives (published): floor hit 41/45 (91.1%), pred hit 60.0%, in-range 84.4%, anytime TD 1/1, winner 1/1, margin err 7.4, total err 4.0.
- Per category (post-inactives floors): INT 2/2, completions 2/2, pass TD 2/2, pass att 2/2, pass yds 2/2, rec yds 10/10, rush att 2/2, receptions 10/11, rush yds 1/2, rush+rec 8/10.

## Misses (root cause)
| Player | Line | Floor | Actual | Cause |
|---|---|---|---|---|
| MarShawn Lloyd (GB) | rush yds | 10 | 7 | in-game injury / role: snaps 16% vs 44% prior |
| Pierre Strong (GB) | receptions | 1 | 0 | role: snaps 13% vs 36% prior |
| John Metchie III (CAR) | rush+rec | 15 | 14 | matchup: GB allowed 0.88x league rec yds/target to WRs (W1-7) |
| Darren Waller (CAR) | rush+rec | 15 | 11 | matchup: GB allowed 0.78x league rec yds/target to TEs (W1-7) |

## Shadow check of held R16 passes (1 game, not decisive)
- R16-01 (NB receptions tau .88): identical floors on all 11 lines (every line already at the 1-catch minimum); no change.
- R16-05a (opp rec yds/target multiplier): proxy multipliers both <1 (GB D: WR .88, TE .78; CAR D: WR .89, TE .84, RB .87), so floors only drop; rec yds already 10/10, so no hit change.
- R16-05d (rush+rec mix, gamma 1.5): proxy says the two CAR WR/TE near-misses (Metchie, Waller) would likely flip to hits (8/10 -> ~10/10). Proxy uses position-level W1-7 2026 rates, not the exact r16 trailing-8 machinery.
- Decision: keep all three held; full Week 8 Sunday/Monday slate is the real out-of-sample test (enable only if each still passes the keep rule there and the sign test, behind flags receptions_nb / opp_card_rec / opp_card_rr with backup + revert.sh).

## Next ideas
- After Week 8 Sunday/MNF are loaded: exact r16 shadow grade of R16-01/05a/05d on all Week 8 lines.
- In-game role collapse (Lloyd, Strong) is not forecastable pre-game; consider a backup-RB snap-volatility floor test (usage-volatility floors, queued since R15).
