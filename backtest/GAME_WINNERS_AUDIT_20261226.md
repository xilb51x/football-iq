# Game winners backtest audit, v1.1 (Dec 26 2026, Claude)
James on the PR 203 numbers: "Do a deeper analysis on this I think that's Sus". Then: "this is football metric data only".
v1.1 removes the market-odds comparison from v1.0. Football data only: nflverse scores, rest days and division flag.
Script `backtest/game_winners_audit.py`, numbers `backtest/game_winners_audit_20261226.json`.

## Verdict
The 71% holds up and nothing leaked. Picks at 60%+ won 71.3% of 2,136 games while the ratings said 69.4%, so the chances
run about 2 points low, not high. Slip hit rates match the product of their legs' chances (a little better).

## 1. Leakage: none found
- A game's rating uses only games already final (`elo_pick.elo_table` updates after each score). Test: hid the 2025 week 17-18
  scores and re-ran; all 16 week-17 pre-kickoff margins were unchanged (max change 0.0).
- Early season uses last season's rating times 0.67 and home edge from prior seasons only. Hit rate: wk1 64.8% (236 games),
  wk2 62.8% (239), wk3 61.5% (239), wk4 61.1% (229), so early weeks are not inflated.
- Caveat: the Elo settings (K, carryover) and the 13.5 curve were picked on history in Oct 2026, so they are not fully out of sample.

## 2. Calibration (3,876 games 2012-2026 wk15)
| Bucket | Games | Won | Ratings said |
|---|---|---|---|
| 50-55% | 886 | 52.5% | 52.5% |
| 55-60% | 853 | 60.1% | 57.5% |
| 60-65% | 714 | 65.1% | 62.3% |
| 65-70% | 557 | 69.3% | 67.4% |
| 70-75% | 409 | 73.3% | 72.4% |
| 75-80% | 255 | 78.8% | 77.3% |
| 80-85% | 145 | 82.1% | 82.4% |
| 85-90% | 46 | 91.3% | 87.7% |
| 90%+ | 11 | 90.9% | 91.3% |
| 60-65 / 65-70 / 70%+ | 714 / 557 / 866 | 65.1 / 69.3 / 77.6% | 62.3 / 67.4 / 76.5% |

Published Football IQ picks (58 games, wk 12-15): 62.1% right; the Elo alone on the same games 58.6%. Too few games to grade
the model's own buckets (its 75-80% picks went 2 of 6).

## 3. Slips (each week, the k best 60%+ picks)
| Legs | Weeks | All won | Won % | Ratings said |
|---|---|---|---|---|
| 3 | 259 | 133 | 51.4% | 44.1% |
| 4 | 257 | 91 | 35.4% | 31.1% |
| 5 | 253 | 59 | 23.3% | 21.3% |
| 6 | 237 | 38 | 16.0% | 14.3% |
| 7 | 216 | 26 | 12.0% | 9.5% |
| 8 | 171 | 14 | 8.2% | 6.5% |
| every 60%+ pick (avg 8.3) | 259 | 23 | 8.9% | 6.3% |
The "1 in 11" is right (23 of 259 weeks). Every leg count won a bit more often than the product of its chances.
