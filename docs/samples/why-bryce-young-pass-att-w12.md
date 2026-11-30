# Sample write-up: Bryce Young pass attempts, Week 12 CAR @ TB

Generated with templates from the last full Week 12 publish (Actions artifact from run 45872947281, still the root PUBLISHED.json in the Nov 29 7:14 PM ET SNF window artifact). Pulled Nov 26, 2026 1:05 PM ET (America/New_York). This predates the Monday, Nov 30 6:45 PM ET MNF window, so a later publish can change the numbers, especially weather.

One write-up per player-stat (not per over/under strike). No betting or Kalshi data.

---

Bryce Young — Pass attempts
Floor 25 / Prediction 35 / Ceiling 44

These numbers come only from football metrics (play-by-play, usage, injuries, weather, travel, and ratings built from game results). They are not set from a betting line.
Source build: Nov 26, 2026 1:05 PM ET (America/New_York).

The prediction starts from the team's expected pass volume in this game. CAR is projected for 63.0 offensive plays. The pass rate starts at 58.3%, a 60/40 blend of the last 4 games (53.1%) and the 2026 season (58.8%) in neutral score states (381 snaps). That is rule F14.17 / F14.26.

After the adjustments below, the pass rate is 62.3%, or 39.3 dropbacks. Pass attempts = dropbacks minus expected sacks (3.1) and scrambles (0.7), which is about 35.5, rounded to the published prediction of 35.

This uses 10 of the quarterback's 2026 games with at least 8 offensive snaps.

Adjustments that moved the prediction:
- game script: pass-rate adjustment +0.002 (about +0.1 on the raw prediction)
- trailing-team pass boost (Week 6 review K1): +0.001 pass rate (about +0.1 on the raw prediction)
- R17 opponent pace: TB pass rate faced +0.037 (shrunk n/(n+3)); plays -2.3 (about +2.3 on the raw prediction)
- expected sacks and scrambles: sacks 3.1, scrambles 0.7 (about -3.8 on the raw prediction). Attempts = dropbacks minus these.

Floor 25 is not this player's lowest game. It is the conservative published number: 0.72 × the prediction (35), rounded, from a walk-forward 2026 fit through week 7 that targeted a 92% hit rate (actual ≥ floor). The published floor is a fixed transform of this line's prediction, not this player's own lowest game. The volume model also computes a per-player 20th-percentile band; that band is not what is published (except receiving yards under A2).

Ceiling 44 is the published high number: prediction (35) + 1.55 × √(prediction × 1), a walk-forward 2026 fit aimed at covering about 85% of actuals (actual ≤ ceiling).

Historical hit rate for pass attempts: the floor has been reached 92% of the time. Design target for the conservative floor (fit through week 7); this is the target, not a measured post-fit rate on later weeks.

Metrics that were checked but did not change this line:
- 8.1 weather: This build had no usable hourly forecast for the kickoff window, so the weather flag was not set and no wind or precipitation adjustment was applied.
- 3.3 pressure trigger: The 3.3 trigger is on for this quarterback, but it does not change this attempt line. It can pull passing yards toward the floor band and trim the completion rate by 2%.
- opponent pass/run defense quality: Removed in backtest R17 (it hurt MAE on both splits). A later retry, R19-03, failed the keep rule. Not used in player stats or team points.
- referee crew tendencies: The crew is listed when the ESPN game summary has it. Crew tendencies are not sourced, so there is no adjustment.
- play-caller identity and defensive-coordinator tenure (F2): Not in the pulled sources. IQ factor F2 is scored 0.
- personnel grouping matchups (rule 5.3): 2026 participation and FTN files are not available (nflverse 404).
- NGS / FTN / PFF pressure, blitz rate, and coverage: 2026 NGS, FTN, participation and PFR advanced stats are still 404 on nflverse.
- head-to-head with the same personnel: Not evaluated, so there is no head-to-head lean.
- situational spots (let-down, look-ahead, revenge, hot-seat): Not sourced. Division-game familiarity is the one 8.6 item that can move home-field (minus 0.5).
- stadium kicker adjustment: Not sourced. Distance field-goal rates are shown, shrunk toward the league, but no stadium factor is applied.
- OL continuity, seconds per play, special-teams penalties, and PROE: These can appear in the game report when the data exists. They are display only and do not move floor, prediction, or ceiling.
- opponent points allowed: Dropped from team points in backtest R17. The only opponent-informed total is the 25% Elo total blend, which is built from football results only.
- 3.9 rush-EPA matchup notch: Dropped in backtest R17 with the other automated rush adjustments.
- QB chemistry / years-together terms: No sourced chemistry metric is wired into floor, prediction, or ceiling.

---

## Game-level tab (CAR @ TB)

CAR at TB — team totals and margin
Mon Nov 30 2026, 8:15 PM ET, Raymond James Stadium, grass, outdoors

These team numbers come only from football metrics. The projected margin is ours, not a betting spread.

Projected score: CAR 23.0 – TB 23.4 (margin TB by 0.4, total 46.4). Script: TB LEAD / CAR TRAIL (low confidence - present both scripts). Confidence: low.

How each team's points were built:
- CAR base: 11.4 drives × 2.08 points per drive = 23.8, finishing at 23.0 after the adjustments below.
- TB base: 11.4 drives × 1.80 points per drive = 20.6, finishing at 23.4 after the adjustments below.

Weather: Raymond James Stadium: weather.gov hourly forecast was not found. ESPN report: 68F, gust 8 mph, precip chance 43%.

Adjustments that moved the team totals:
- CAR: 4.2 QB form (L2 vs season, 50/50): 4.2 QB form (L2 vs season, 50/50) (-1.3 points)
- CAR: 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2): 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) (+0.4 points)
- CAR: F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept): F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept) (+0.0 points)
- CAR: R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share: R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share (+0.1 points)
- TB: 4.2 QB form (L2 vs season, 50/50): 4.2 QB form (L2 vs season, 50/50) (+1.4 points)
- TB: 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2): 9.2 TO diff regressed 50% (x1.5 pts/TO, cap ±2) x0.9 (IMPROVE R2) (+0.3 points)
- TB: F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept): F14.64 rest diff 8-8 days x0.25 (cap ±1.5; BACKTEST R17 kept) (+0.0 points)
- TB: home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1; division game -0.5 (REFINE R1, 8.6 division familiarity, schedule-sourced)): home field (JUDGMENT, rulebook silent; +1.5 per backtest W6 review K1; division game -0.5 (REFINE R1, 8.6 division familiarity, schedule-sourced)) (+1.0 points)
- TB: R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share: R13-01 Elo total blend: game total 0.75x model 46.2 + 0.25x Elo 46.8 = 46.4, split by model share (+0.1 points)

Metrics that were checked but did not change the score:
- referee crew tendencies: No crew assignment was pulled, so there was no adjustment.
- 8.1 weather: This build had no usable hourly forecast for the kickoff window, so the weather flag was not set and no wind or precipitation adjustment was applied.
- opponent pass/run defense quality: Removed in backtest R17 (it hurt MAE on both splits). A later retry, R19-03, failed the keep rule. Not used in player stats or team points.
- play-caller identity and defensive-coordinator tenure (F2): Not in the pulled sources. IQ factor F2 is scored 0.
- personnel grouping matchups (rule 5.3): 2026 participation and FTN files are not available (nflverse 404).
- NGS / FTN / PFF pressure, blitz rate, and coverage: 2026 NGS, FTN, participation and PFR advanced stats are still 404 on nflverse.
- head-to-head with the same personnel: Not evaluated, so there is no head-to-head lean.
- situational spots (let-down, look-ahead, revenge, hot-seat): Not sourced. Division-game familiarity is the one 8.6 item that can move home-field (minus 0.5).
- stadium kicker adjustment: Not sourced. Distance field-goal rates are shown, shrunk toward the league, but no stadium factor is applied.
- OL continuity, seconds per play, special-teams penalties, and PROE: These can appear in the game report when the data exists. They are display only and do not move floor, prediction, or ceiling.
- opponent points allowed: Dropped from team points in backtest R17. The only opponent-informed total is the 25% Elo total blend, which is built from football results only.
- 3.9 rush-EPA matchup notch: Dropped in backtest R17 with the other automated rush adjustments.
- QB chemistry / years-together terms: No sourced chemistry metric is wired into floor, prediction, or ceiling.
