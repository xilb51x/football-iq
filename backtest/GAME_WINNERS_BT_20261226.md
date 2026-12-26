# Game winners slip backtest, v1.0 (Dec 26 2026, Claude)
James: "add a quick slip for picking game winners and put them all on one slip ... go back and look at data winners to determine the rules for this".
Script: `backtest/game_winners_bt.py` (plain code). Numbers: `backtest/game_winners_bt_20261226.json`.
Football data only: nflverse scores, rest days, division flag. No moneylines, spreads or totals were read. Ties dropped.

## Data
- A) Walk-forward Elo (`football/elo_pick.elo_table`, pre-kickoff ratings only): 3,876 regular-season games, 2012 to 2026 week 15, 259 weeks. Chance = Phi(|margin| / 13.5), the same curve the dashboard uses.
- B) Published Football IQ picks, 2026 weeks 12-15 (football-results `grades_games.csv`): 58 games. Small sample, so the rules come from A and B is a check.

## Pick chance vs how often the pick won (A, n = 3,876)
| Pick chance | Games | Won | Model said |
|---|---|---|---|
| 50-55% | 886 | 52.5% | 52.5% |
| 55-60% | 853 | 60.1% | 57.5% |
| 60-65% | 714 | 65.1% | 62.3% |
| 65-70% | 557 | 69.3% | 67.4% |
| 70-75% | 409 | 73.3% | 72.4% |
| 75-80% | 255 | 78.8% | 77.3% |
| 80%+ | 202 | 84.7% | 84.1% |

Published model (B, 58 games): 62.1% right overall (Elo on the same games 58.6%). 50-55%: 9 of 14; 55-60%: 6 of 11; 60-65%: 9 of 15; 65-70%: 5 of 6; 70-75%: 5 of 6; 75-80%: 2 of 6.

## Other factors (A), pick won vs model
- Home pick 65.1% (model 64.3%, n 2,515); road pick 63.4% (60.3%, n 1,361).
- Rest: same rest 63.5% (62.9%, n 2,502); pick 1-2 more days 68.9% (61.6%, n 225); 3+ more 66.9% (63.2%, n 438); 1-2 fewer 67.1% (63.2%, n 277); 3+ fewer 64.1% (63.2%, n 434). More AND fewer rest both beat the model, so no steady direction.
- Division game 63.4% (64.0%, n 1,406); other 65.2% (62.3%, n 2,470).
- Weeks 1-4 62.6%; 5-9 65.2%; 10-14 65.1%; 15+ 65.2%.
None of these moves a pick more than a few points in a steady direction, so none became a rule.

## How many legs (A: each week, the k highest-chance picks; did all of them win)
| Legs | Weeks | All won | Model said |
|---|---|---|---|
| 1 | 259 | 82.6% | 80.2% |
| 3 | 259 | 51.4% | 44.1% |
| 5 | 259 | 23.3% | 21.1% |
| 7 | 258 | 10.9% | 8.9% |
| 9 | 258 | 5.4% | 3.4% |
| 11 | 258 | 1.2% | 1.2% |
| 12-16 | 121-257 | 0% | 0.1-0.7% |
A slip of every game won 1 week in 259.

## Slip by cutoff (A; all picks at or above the cutoff, one slip a week)
| Cutoff | Avg legs | Legs won | Slip won | Model said |
|---|---|---|---|---|
| 55%+ | 11.5 | 68.1% | 1.5% | 1.2% |
| 60%+ | 8.3 | 71.3% | 8.9% | 6.3% |
| 65%+ | 5.5 | 74.3% | 21.6% | 20.8% |
| 70%+ | 3.4 | 77.6% | 47.2% | 43.4% |
Published model (B, 4 weeks): 60%+ picks won 63.6% as legs, no 60%+ slip won (model said 5.5%).

## Rules shipped (dashboard autoslip.js 2.1, "Game winners" button)
1. One slip, the model's pick in every upcoming game (or the picked game), best chance first.
2. Picks under 60% stay off and are named in the message (50-55% won 52.5%, a coin flip).
3. Picks 60-65% go on, marked "weak leg" on the slip (65.1%, the softest legs kept).
4. No home/road, rest or division rule (no steady effect above).
Expect about 8 legs and a slip that hits about 1 week in 11. For a slip that hits about 1 week in 5, drop the weak legs (65%+).
