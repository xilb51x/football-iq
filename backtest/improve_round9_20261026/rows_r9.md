| R9-01 | 9 | winners | rest-day diff (rd) residual on Elo, walk-forward 2005→eval 2015-26 | acc .6415→.6395, MAE worse | REJECT |
| R9-02 | 9 | winners | off a bye | no change | REJECT |
| R9-03 | 9 | winners | short week | no change | REJECT |
| R9-04 | 9 | winners | time-zone delta (tzd) | acc .6425, MAE worse | REJECT |
| R9-05 | 9 | winners | west-coast team traveling east early | .6421, negligible | REJECT |
| R9-06 | 9 | winners | season point diff/game (pd) | .6425, MAE worse | REJECT |
| R9-07 | 9 | winners | pythagorean win% diff | .6445 history; 2026 blend 58/89 (<60) | REJECT |
| R9-08 | 9 | winners | strength of schedule faced | .6438; no 2026 gain | REJECT |
| R9-09 | 9 | winners | divisional-game Elo shrink (div_pm) | no change | REJECT |
| R9-10 | 9 | winners | early-season (wk≤3) Elo shrink | no change | REJECT |
| R9-11 | 9 | winners | late-season Elo scale | no change | REJECT |
| R9-12 | 9 | winners | big-favorite Elo scale | no change | REJECT |
| R9-13 | 9 | winners | new starting QB flag (nq, <25% of team starts) | .6488, MAE 10.20→10.12, 1/12 seasons worse — best history signal; 2026 blend 59-61 but fails KEEP (MAE worse TUNE/W7E/W7L) | REJECT (near-miss; harness-rejected R7-13/14) |
| R9-14 | 9 | winners | net EPA/play diff, rolling 10 (pbp era 2021→eval 2023-26) | .6370→.6348 | REJECT |
| R9-15 | 9 | winners | turnover-margin luck regression (tom) | .6315 | REJECT |
| R9-16 | 9 | winners | QB EPA/dropback last 16 g, shrink 150 (qbq) | .6348 (MAE 10.206 slightly better); 2026 blend 56 | REJECT |
| R9-17 | 9 | winners | pace diff | .6380 (+.001, noise) | REJECT |
| R9-18 | 9 | winners | sack-rate diff (skr) | .6315 | REJECT |
| R9-19 | 9 | winners | nq+bye+short | .6492 history; 2026 no gain | REJECT |
| R9-20 | 9 | winners | nq+pd | .6492, 3/12 seasons worse | REJECT |
| R9-21 | 9 | winners | nq+qbq | .6435 | REJECT |
| R9-22 | 9 | winners | position-value-weighted Out/Doubtful starter loss (snap share ≥.5 from earlier weeks; nflverse injuries 2013-26), eval 2016-26 | acc .6426→.6416, MAE 10.193→10.176; 2026 blend 60 (=) | REJECT (MAE-only gain; live already has inact_pts) |
| R9-23 | 9 | winners | same + 0.3×Questionable | acc =, MAE 10.169; 2026 60 | REJECT |
| R9-24 | 9 | winners | nq + injury value | acc .6511, MAE 10.094, 2/11 seasons worse; 2026 60 | REJECT (no 2026 winner gain) |
| R9-25 | 9 | winners | 2026: Elo+newQB(−3.9) at blend .15 | 61/89, W6 8→9; MAE worse TUNE 9.00→9.05, W7E 12.52→12.60 | REJECT (fails KEEP) |
| R9-26 | 9 | winners | blend .05 only in division games | 61 — no history support | REJECT (overfit) |
| R9-27 | 9 | winners | div games blend .35 | 57 | REJECT |
| R9-28 | 9 | winners | weeks ≤3 blend .3 | 58 | REJECT |
| R9-29 | 9 | winners | model/Elo disagree → blend .3 | 56 (when they disagree, model right .517) | REJECT |
| R9-30 | 9 | winners | disagree → blend .05 | 57 | REJECT |
| R9-31 | 9 | winners | newQB blend .3 | 60 (=) | REJECT |
| R9-32 | 9 | winners | blend + qbq | 56 | REJECT |
| R9-33 | 9 | winners | blend + pyth | 58 | REJECT |
| R9-34 | 9 | winners | 3-way model/Elo/pyth | 56 | REJECT |
| R9-35 | 9 | rush yds / rush att | Questionable carry cut 45% (nflverse wk-7 report) | rush yds TUNE −.17 HOLD −.44 W7 −.29 PNO −.20 W7E −.38 but W6 +.26; team yds TUNE +.2-.5 | REJECT (W6 worse) |
| R9-36 | 9 | rush yds | Q cut 30% | W6 +.17 | REJECT |
| R9-37 | 9 | rush yds | Q cut 20% | W6 +.10 | REJECT |
| R9-38 | 9 | rush yds | Q+Doubtful cut 45% | W6 +.20 | REJECT |
| R9-39 | 9 | rec yds / receptions | Q cut 15% on all shares | rec yds worse | REJECT |
| R9-40 | 9 | rec yds / receptions | air-yards share blend ays_w .3 | rec yds TUNE −.36 W7 −.57 PNO −.37 but HOLD +.20 W6 +.11 W7E +.37; receptions worse 5/6 | REJECT |
| R9-41 | 9 | rec yds | aDOT yards-per-target prior ypt_air .3 | TUNE −.04 W6 −.04 PNO −.02 W7E −.04 but HOLD +.03 W7 +.05 | REJECT (closest; fails HOLD/W7) |
| R9-42 | 9 | receptions / rec yds | target share from snap share ts_snap .5 | rec yds worse 5/6 | REJECT |
| R9-43 | 9 | receptions / rec yds | RB target bump when trailing rbt_k .02 | rec yds TUNE/HOLD worse | REJECT |
| R9-44 | 9 | team sacks | offline: QB own sacks/dropback last 32 g, shrink 300 | MAE 2023-25 1.402 (league 1.431), corr .22; 2026 1.343 vs 1.377 | signal → harness test |
| R9-45 | 9 | team sacks | offline: log5 (QB+offense)/2 × defense-generated | 2026 1.321, corr .14; defense-generated alone corr ~.07 | signal → harness test |
| R9-46 | 9 | team sacks | harness: QB-history blend w .5 (sack + pass att) | TUNE −.04 HOLD −.13 W7E −.14 but W6 +.19 PNO +.50 | REJECT |
| R9-47 | 9 | team sacks | QB-history blend w 1.0 | W6 +.39 W7 +.5 PNO +1.0 | REJECT |
| R9-48 | 9 | team sacks | w .5, sacks only (pass att unchanged) | W6 +.19 PNO +.5 | REJECT |
| R9-49 | 9 | team sacks | w 1.0, sacks only | W6 +.39 | REJECT |
| R9-50 | 9 | team sacks | w .5, last 16 games | TUNE −.10 HOLD −.19 W7E −.07 but W6 +.19 | REJECT |
| R9-51 | 9 | venue | dome total bump (ven dome 1.0) | team points W7E +.07, else 0 | REJECT |
| R9-52 | 9 | venue | stadium-specific scoring effect (ven stad 1.0) | team points W7 +.73 W7E +.27 | REJECT |
| R9-53 | 9 | venue | team-specific home-field (ven thfa 1.0) | rush yds W6 +.29, pass yds HOLD +.41 | REJECT |
| R9-54 | 9 | travel | jet lag jl_k .75 | mixed ±.07 | REJECT |
| R9-55 | 9 | travel | travel flag | team yds HOLD +.34 W6 +.17 | REJECT |
| R9-56 | 9 | pass yds / team yds | weather adj (dome +2% pass, +.5 pts; wind>10 mph cut) with adj=[wx] only | big pass-yds gains but rush yds +.36 ALL — confounded: replaced harness adj {pace,rest} | INVALID (rerun as R9-57) |
| R9-57 | 9 | pass yds / team yds | weather adj on top of pace+rest | pass yds TUNE −.15 W6 −.24, team yds TUNE −.23 HOLD −.59, but rec yds TUNE +.02 HOLD +.07, team yds W6 +.03; W7 sets untestable (2026 pbp wind is NaN, so dome-only) | REJECT (fails rec yds; live gen.py already applies wind) |
| R9-58 | 9 | team sacks | defense-generated sack-rate multiplier (adj sack, shrink) | W6 +.23 W7 +.5, pass yds TUNE +.30 | REJECT |
| R9-59 | 9 | team sacks | defense multiplier + QB-history w .5 | HOLD −.19 W7E −.36 but W6 +.27 PNO +.5; pass yds W7 +5.2 | REJECT |
