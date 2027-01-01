# Form study v1.0 (Jan 1 2027, Claude)

James (Jan 1 2027 1:58 PM ET): "look at football metrics and do better research ... find patterns ... a deep analysis on football metrics and all the different variables involved with a football game".

Data (football only, free): nflverse 2026 play-by-play (41,954 plays, weeks 1-17), player week stats, snap counts, schedule; our graded lines from football-results `weekNN/grades_lines.csv`, weeks 12-17 (3,201 player lines; weeks 1-11 projections are not in that branch). Every factor uses games before the line's week only. Test = walk-forward: cut points and over/under rates learned on earlier weeks, scored on weeks 14-17 one at a time. Question asked of each line: did the actual land over or under our projection? Raw output: `FORM_STUDY_20270101_raw.md`. Rerun: `python3 backtest/form_study/run.py --results football/results`.

## What predicts our misses (held-out picks, hit = actual landed on the side the factor called)
| Factor (pre-game) | Picks | Hit | w14 | w15 | w16 |
|---|---|---|---|---|---|
| Last-3-game average vs our projection | 1,102 | 60.4% | 156/254 | 260/407 | 237/417 |
| Season average vs our projection | 1,485 | 58.2% | 318/504 | 294/543 | 236/415 |
| Last game vs our projection | 883 | 55.9% | 104/190 | 195/334 | 193/349 |
| Snap share (last 3) | 1,117 | 55.1% | 216/385 | 182/339 | 207/375 |
| Target share trend | 527 | 53.5% | | | |
| Team neutral pass rate, PROE, opponent pass/rush defense EPA, pace, projected total/margin, rest, dome, wind, home | 290-860 each | 46-53% | | | |

Top pattern: our projection under-reacts to a player's recent games. When his last 3 games sit far from our number, the actual follows the recent games about 60% of the time, in every held-out week. Team-level football factors (pace, pass rate, defense EPA, pressure) add little on top of what the model already uses.

Shootout check (BAL@CIN, 67 points vs our 47): a pre-game shootout index (both offenses' EPA plus both defenses' EPA allowed) called 49.4% of 506 picks. Nothing in pre-game team metrics flagged that game.

## Fix: form blend (football/r23_model.py, FORM_BLEND 1.0)
new = pred + a * (w3 * last-3 avg + (1 - w3) * season avg - pred), (a, w3) fit per stat on earlier weeks.
| Stat | Held-out lines | MAE old -> new | Side calls at our old projection |
|---|---|---|---|
| Rush att | 149 | 4.21 -> 3.68 | 73/101 (72%) |
| Rush yds | 140 | 23.58 -> 23.00 | 83/129 (64%) |
| Completions | 56 | 4.54 -> 4.31 | 25/43 (58%) |
| Pass att | 56 | 6.11 -> 5.95 | 29/47 (62%) |
| Receptions, rec yds, rush+rec yds, pass yds | | no gain or worse | not blended |
Shipped only for the four stats that improved. Fitted (a, w3): rush att (0.8, 0.25), rush yds (0.7, 0.25), completions (0.8, 0.75), pass att (0.4, 0.75).
