# Round 18 - Oct 31 2026 ~10:05 ET (daily self-improvement)

No games finished since Round 17 (Week 8 resumes Sun Nov 1). R16-01/05a/05d stay held for full Week 8 shadow grading.

## R18-01 usage-volatility (snap-share CV) floors - FAIL (held as idea)
Script: r18/r18_volfloor.py (DB read_only, football-only, no betting columns), output r18/r18_volfloor.csv.
Walk-forward: each player's 2026 offense snap% CV from games before the line's week (min 3 games; 97.6% coverage, 1,445 lines
in receptions / rec yds / rush yds / rush+rec yds). High-CV lines get floor x m. Control: same count of random lines, same m (300 draws).
Base rates here use the stored backtest floor column (not live-rule floors), so this is a relative test.

| CV thr | m | lines | TUNE vs random | W5-6 vs random | W7 vs random |
|---|---|---|---|---|---|
| .30 | .75 | 327 | .838 vs .843 (worse) | .853 vs .849 (p .25) | .835 vs .817 (p .01) |
| .40 | .75 | 175 | .830 vs .830 (tie) | .840 vs .838 (p .36) | .827 vs .803 (p .00) |

Targeting beats random clearly only on W7 (where CV uses the most prior games); TUNE and W5-6 show no signal.
Fails keep rule (must beat control on all sets). Nothing live. Revisit after Week 8 (more games per CV) as a shadow check on W8 lines.

## Next ideas
- After Week 8 Sun/MNF load: exact shadow grade of R16-01/05a/05d and R18-01 (thr .40, m .75) on all Week 8 lines.
- R18-01 variant: CV from last-4 games only, and backup-RB-only subset.
