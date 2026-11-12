# Improvement round 7 — Oct 26 2026 (started ~11:00 AM ET)
Goal: winner accuracy ≥75% (stretch 90%), floor hit ≥90% every category. Keep rule as before. No run.sh, week7/ untouched.
## Progress log
- ~11:00 AM ET: started; read LOG tail, rounds 3–6, autonomy rules.
- ~11:10 AM ET: winner diagnosis (improve_round7_20261026/elo7.py; fresh nflverse games.csv incl. W7 except MNF). 89 graded non-tie games: model 56/89 = .629; walk-forward Elo (round-5 hist.py, K .06) .618; agree on 60 games (acc .683), disagree 29 (model .517 / Elo .483). Blend 50/50 off-line: 57/89 (.640), margin MAE 9.39→9.02, but W6 (8→7 wins, MAE 6.27→6.66), W7 1PM, TNF worse → fails keep rule off-line. Model bins |margin| 0–1.5 .633 (n30), 1.5–3 .706, 3–5 .652, 5–8 .50 (n12), 8+ .571 (n7): big projected margins are under-delivering (history Elo: 5–8 .685, 8+ .804). Home teams won only .472 in 2026; model mean home margin +1.22 vs actual −0.56.
- Historical ceiling (Elo walk-forward 2005–2026, n≈6.3k): .648 overall, best season .695 (2014), worst .599. No season ≥.75.
- Harness runs started (bt.py.pre_r7 backup; new off-by-default elo_w param): L3chk, e25, e50, h10 (home 1.0), h22 (home 2.2).
- ~11:25 AM ET (James 10:58 AM steering): started backtest/HYPOTHESES.md counter; built improve_round7_20261026/scenarios.py (NOT live). History walk-forward 2015–2026 (fit seasons<S): Brier skill vs base rate — fav blowout(14+) +3.7% (11/12 seasons better), upset +2.9% (10/12), shootout(55+) +3.1% (11/12), grind(≤33) +3.0% (10/12), close(≤7) +0.8%, fav win 1–13 0, TO swing and QB change no skill → base rate (14.5%, 8.9%). Reliability bins track within ~2–4 pts (scen_reliability.csv). 2026 W2–W7 (90 games, our model margin/total as features): shootout +3.7%, close +3.4%, others ≈0 or negative (upset −4.9%: model's big margins overconfident this year); with Elo features shootout +8.6%, grind +5.0%. Outputs scen_backtest.txt, scen_demo.md.

## ~11:05 ET update (hypotheses R7-04..R7-38, see HYPOTHESES.md)
- Reverted the temporary path edit to round-5 hist.py (win_hist.py now injects games.csv via hist.S instead).
- bt.py (harness only, backup bt.py.pre_r7): added qb_new_pts=None, qb_cap=3 (defaults = live behaviour; r7L3chk reproduces LIVE3 100%).
- QB-change flags help on 2005-26 history (+0.6 pt acc) but every harness version lowers 2026 winners (49-52 vs 53) → rejected.
- Best winner result: pick-only Elo blend w .15 → 60/89 (.674) vs 56/89; fails strict all-set error rule (W6/TNF/1PM margin MAE slightly worse) → for James's decision, not live.
- Floors (tiers.py / tiers2.py on triplet lines, walk-forward): team total yards re-cal k (tau .90) → .893→.988 OOS, floors ~15% lower = clean candidate for thresholds.py AFTER MNF. Receptions caps at .898 with count floor ≥1 (11% zero-catch rate across all tiers). Rec yds/rush yds/rush+rec reach .90+ only with floors at 10-28% of median (rec yds 34% zero floors) = useless floors → flag rule instead. Team sacks: 12.5% zero-sack games caps floor-1 at ~.875; pressure-proxy model D improves prediction; publish only where P(≥1)≥.90.
- No live files touched (model_flags.json, gen.py, thresholds.py, volume.py, week7/ unchanged); ./run.sh not run.
