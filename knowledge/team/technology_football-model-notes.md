# Football game model notes (distilled, Oct 29 2026)
Source: `libsearch --bot parlay-bot` (James's Scribd library). Search worked; snippets are thin on formulas, so
items tagged [published method] are standard public methods (538 NFL Elo, Pro-Football-Reference SRS, de Prado), not from a library page.
Used by /workspace/football-db/backtest/baseline.py.

## Elo
- Elo was built for chess pairwise ratings; for teams it can carry opponent strength and winning margin, which beats league-table ratings (Probability and risk management for sports betting, doc 56 sec. 37-38).
- 538 NFL Elo: teams carry ratings across seasons, start of season R = 0.7 x R_prev + 0.3 x league mean; scale factor 400 (Sports Analytics, MacLean & Ziemba, doc 68 sec. 177).
- Ratings start at 1500 and evolve game by game (Sports Analytics, MacLean & Ziemba, doc 68 sec. 195).
- [published method] 538 margin multiplier ln(|MOV|+1) x 2.2/(0.001 x winner Elo diff + 2.2), K about 20, 25 Elo pts about 1 point of spread.
- Our tune (2005-2011 only): K 20, carryover 0.67, matches the 538/elo_pick values.

## SRS / power ratings
- Power ratings = numeric team strength adjusted for opponent quality (Sharp Sports Betting, doc 71 sec. 97; Fixed Odds Sports Betting, doc 124 p. 57).
- Shrink noisy team rates toward the mean before using them; the book does this for baseball run differential via regression (Winning Sports Betting, Kanemoto, doc 91 sec. 66).
- [published method] SRS = least squares margin = rating_home - rating_away + HFA; ridge penalty = shrink to league mean; recency weights.
- Our tune: half-life 200 days over a 700-day window, ridge lambda 3 (margin), 10 (team points).

## Margin to win probability
- NFL score margin vs expectation is close to normal, SD about 13.9 points (Sports Analytics, MacLean & Ziemba, doc 68 sec. 140).
- [published method] P(home win) = Phi(a x predicted margin); we fit a by maximum likelihood on prior seasons only (a about 1/13 to 1/14).

## Home field and rest
- NFL home-field advantage about 3 points on average, varies game to game (Sharp Sports Betting, doc 71 sec. 187, sec. 124).
- Home edge in the NFL is real but smaller than soccer (Sports Analytics From A to Z, Holman, doc 102 sec. 203).
- Thursday games and byes change rest days (Sports Analytics From A to Z, doc 102 sec. 158).
- Box finding (football/backtest LOG.md): league HFA has shrunk; 2026 home teams won .472. Use a rolling prior-3-season HFA, not a fixed 3.
- Our fit: rest diff about +0.15 to +0.28 pts per day (prior seasons only), close to live .25/day.

## Injuries / QB
- Most non-QB players are worth 0.5 pts or less vs replacement, the very best about 1.5; QB is the exception (Winning Sports Betting, Kanemoto, doc 91 sec. 31).
- QB injury forces simplified game plans with backup (Big Book Playbook, doc 1893 sec. 402).
- Our fit (2009 to season-1): previous-game starting QB listed Out/Doubtful = about -2 to -3.4 pts margin, about -1.4 pts total; position-group counts mostly small (0.1-0.6 pts each).

## Regression to the mean between seasons
- Season carryover toward the mean (0.7 / 0.3) (Sports Analytics, MacLean & Ziemba, doc 68 sec. 177).
- Separate skill from luck before trusting a record (Untangling Skill and Luck, doc 127; title only, not page-checked).

## Walk-forward validation and overfit
- Backtest overfitting is likely when many configs are tried on one sample; prefer tests that do not reuse the holdout (Probability of Backtest Overfit, doc 135 p. 5-6).
- Using same-game stats (turnovers, yards) to predict winners is look-ahead (box note on doc 61, IMPROVE_20261024.md).
- [published method] Tune on an early window (2005-11), freeze, then evaluate 2012+; every calibration/weight refit uses prior seasons only; bootstrap by week clusters.
