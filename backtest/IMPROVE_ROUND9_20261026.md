# Improve round 9 — 2026-10-26 (PREPARED-ONLY; no live changes, week7/ untouched, no ./run.sh)
Rows: HYPOTHESES.md R9-01..R9-59 (119 R-rows total). Work dir: backtest/improve_round9_20261026/. Harness: fb_improve/backtest (bt.py adds harness-only q_src/INJ26 and qbsk_* params, default off; backups bt.py.pre_r9, bt.py.pre_r9wx).
Prepared set (round8_prepared/apply_after_mnf.sh): UNCHANGED — nothing in round 9 passed KEEP.

## Winners (target 75%) — best KEEP-passing rule stays the pick-only blend .85·model+.15·Elo = 60/89 (67%)
- History walk-forward residual-on-Elo (train 2005+, eval 2015-26, base acc .6415): best was new-starting-QB flag .6488 (MAE 10.20→10.12); nq+injury value .6511 (2016-26). Pyth .6445, SOS .6438; rest/bye/short/tz/west/pd/situational shrinks ≈0 or worse. pbp-era (eval 2023-26) QB EPA, net EPA, turnover luck, pace, sack rate: all ≤ base.
- 2026: best = Elo+newQB at .15 → 61/89, but margin MAE worse on TUNE/W7E/W7L (fails KEEP). Situational weights 56-61; the 61 hits do not generalize.
- Ceiling: even the history Elo with the best features is ~.65. 75% is not reachable with pre-game, no-market inputs. Flag ▽ 67%.
- New: injury position-value feature (inj9.py → INJ9.pkl, X9i.pkl): MAE-only gain, no winner gain.

## Receptions / rec yds / rush yds / rush+rec — no change
- Q carry-cut retest with nflverse week-7 injury report: helps TUNE/HOLD/W7 sets but W6 rush yds worse (+.10 to +.26) and team yds worse → reject.
- Air-yards share ays_w .3, aDOT prior ypt_air .3 (closest: 4/6 better, HOLD +.03, W7 +.05), snap-based target share, RB trailing bump: reject.

## Team sacks — no change
- Offline, QB own sack-rate persistence is the strongest signal (2026 MAE 1.343 vs league 1.377). Defense-generated rate is weak (corr ~.07).
- In the harness, every QB-history blend and the defense multiplier make W6 worse (+.19 to +.39) → reject. Floor rule from R8 stands.

## Venue / weather / travel — no change
- Dome, stadium, team-HFA, jet lag, travel: reject. The weather adj (on top of pace+rest) helps pass yds/team yds but hurts rec yds, and 2026 pbp has no wind values (dome only, W7 untestable) → reject. Live gen.py already has wind handling.
- Note: an earlier adj=[wx] run was confounded (it dropped the harness pace/rest) and is logged INVALID.

## Lower-probability flags (FLAG_DRAFT.md unchanged)
receptions 84%, rec yds 81%, team sacks ~85% (90% where P(≥1)≥.90), rush yds 77%, rush+rec 74%, winner 67%.
