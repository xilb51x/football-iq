# Self-improvement round 14 (Tue Oct 27 2026, about 10:05-10:25 AM ET)

**No new games** since the Week 7 MNF review (Week 8 starts Thursday), so nothing new to grade. Football metrics only; no betting or line data used anywhere.

**KEEP rule:** better or equal on every 2026 test set (W5, W6, W7 early, W7 late, MNF) and better somewhere, beat the matched-hit live baseline on published/actual ratio, pass the 2022-25 walk-forward history check, winners not lower, no look-ahead.

**Harness:** backtest/improve_round14_20261027/ (r14_lib.py, r14.py, r14b.py, r14_hist.py, r14_hist2.py, pkl results).

## Live per-category floor hit rates before this round (2026 walk-forward W5-W7 MNF)
receptions .843, rec yds .809, rush yds .774, rush+rec .750, team sacks .826 (R13-02), team FGs .870, completions .917, pass att .917, pass yds .903, rush att .923, team points .907, team total yards .977, INT .952, pass TD .936.

## Tests
| ID | Metric | Result | Verdict |
|---|---|---|---|
| **R14-01** | receptions Poisson floor | tau .91: 2026 hit .843 -> .881, every set >= (W5 .829->.880, W6 .848->.899, W7e .863->.873, W7l .864->.886, MNF .7 tie); ratio .388 vs matched live frontier .329. History 2022-25 with rounded medians (the form production uses): .874 -> .892, higher every season, ratio .446 vs .438. tau .85-.90 passed 2026 only. | **PASS, APPLIED** |
| R14-01b | receptions Poisson, walk-forward tau | no gain, W5 lower | FAIL |
| R14-02 | tiered k by prediction size (yardage, receptions) | no category improves on every set | FAIL |
| R14-03 | team FGs Poisson floor | gains only by publishing 0 | FAIL |

Lesson from R13 confirmed: count stats want a distribution floor rather than a flat multiplier. Low-median receivers (2-4 catches) now publish 1, high-volume receivers keep useful numbers (median 6 -> 3, median 8 -> 4).

## Live change
- model_flags.json publish_conservative.receptions_poisson_tau = 0.91 (off switch: 0 or null, back to k .50). thresholds.py _cons_lines applies it like the R13-02 sack rule; header text adds a ROUND 14 sentence.
- lower_probability.rates.receptions .84 -> .88 (display tag now matches the new rule's measured 2026 rate).
- Bug fix: pub_lib.py STAT now maps singular "reception" to the Rec column (a "1 reception" floor was blanked in USER_STATS by published_sync; pre-existing, now far more common).
- Backup + revert: audit_bak/r14_01_20261027_100758/ (`bash revert.sh`).
- Scratch build /workspace/fb_r13/bld_r1401b (week 7 data, no fetch/publish): NO-MARKET CHECK OK, STALE-QB OK, SYNC OK, GATE VERIFY OK 1709 rows. vs bld_nomkt only receptions lines change (MNF: J.Williams 2->1, Pickens 2->1, Flournoy 2->1, Lamb 3 stays). Gate count 149/387 vs 150/386 comes from live ESPN status at build time, not this change (gate runs before thresholds).
- week7/ untouched; ./run.sh not run. Takes effect on the Week 8 build.

## Next ideas
1. Negative-binomial (overdispersed) floor for receptions and team sacks with walk-forward dispersion per player role.
2. Distribution floors for rush att (Poisson on carries) and completions tied to attempts with a binomial.
3. Yardage floors from a per-player gamma fit of game-to-game spread (role-based CV) instead of one k per category.
4. Lead-script RB receiving segment: re-test once Week 8 adds rows.
5. CIRC_PTS -1.5 re-size from points-only evidence (James to decide).
