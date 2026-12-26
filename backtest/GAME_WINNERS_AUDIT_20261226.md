# Game winners backtest audit, v1.0 (Dec 26 2026, Claude)
James on the PR 203 numbers: "Do a deeper analysis on this I think that's Sus".
Script `backtest/game_winners_audit.py`, numbers `backtest/game_winners_audit_20261226.json`.
Betting-market moneylines are used HERE ONLY as a yardstick to grade the picks. They never feed a projection or the slip rules.

## Verdict
The 71% holds up and nothing leaked, but it is not an edge. 60%+ picks won 71.3% of 2,136 games because they are mostly
the same favorites the betting market already priced at 70.6%. Betting them one at a time at market prices lost 2.4%.

## 1. Leakage: none found
- Ratings for a game use only games already final (`elo_pick.elo_table` updates after each score). Test: hid the 2025 week 17-18
  scores and re-ran; all 16 week-17 pre-kickoff margins were unchanged (max change 0.0).
- Early season uses last season's rating times 0.67 and home edge from prior seasons only. Hit rate by week: wk1 64.8% (236),
  wk2 62.8% (239), wk3 61.5% (239), wk4 61.1% (229), so early weeks are not inflated.
- Caveat: the Elo settings (K, carryover) and the 13.5 curve were picked on history in Oct 2026, so they are not fully out of sample.

## 2. Against the market (3,875 games 2012-2026 wk15)
- Market favorite won 66.6%; Elo pick 64.5%. They agree 85.2%; when they disagree (574 games) the Elo pick won 42.9%.
- Brier (lower is better): market .2110, Elo .2206.
- 60%+ picks: won 71.3%, Elo said 69.4%, market said 70.6%; $1 on each at market prices: -2.4%. By season the single-bet
  return was positive in 3 of 15 seasons (2014 +2.7%, 2017 +2.5%, 2024 +3.2%), worst 2025 -10.2%.
- Published Football IQ picks (58 games, wk 12-15): 62.1% right; market favorite 63.8%; agree on 67%.

## 3. Calibration (pick won / Elo said / market said / single-bet return)
| Bucket | Games | Won | Elo said | Market said | Return |
|---|---|---|---|---|---|
| 50-55% | 886 | 52.5% | 52.5% | 53.0% | -3.5% |
| 55-60% | 853 | 60.1% | 57.5% | 58.3% | +0.6% |
| 60-65% | 714 | 65.1% | 62.3% | 63.5% | -1.1% |
| 65-70% | 557 | 69.3% | 67.4% | 69.8% | -3.7% |
| 70-75% | 408 | 73.3% | 72.4% | 73.8% | -3.5% |
| 75-80% | 255 | 78.8% | 77.3% | 78.0% | -2.2% |
| 80-85% | 145 | 82.1% | 82.4% | 81.0% | -3.7% |
| 85-90% | 46 | 91.3% | 87.7% | 85.6% | +4.5% |
| 90%+ | 11 | 90.9% | 91.3% | 90.7% | -2.8% |
| 60-65 / 65-70 / 70%+ | 714 / 557 / 865 | 65.1 / 69.3 / 77.6% | | | -1.1 / -3.7 / -2.7% |

## 4. Slips (each week, the k best 60%+ picks; return = paid at the market's parlay price, vig included)
| Legs | Weeks | Won | Won % | Elo said | Market said | Return |
|---|---|---|---|---|---|---|
| 3 | 259 | 133 | 51.4% | 44.1% | 45.3% | +2.9% |
| 4 | 257 | 91 | 35.4% | 31.1% | 32.7% | -4.4% |
| 5 | 253 | 59 | 23.3% | 21.3% | 23.0% | -11.9% |
| 6 | 237 | 38 | 16.0% | 14.3% | 15.6% | -16.2% |
| 7 | 216 | 26 | 12.0% | 9.5% | 10.6% | +5.8% |
| 8 | 171 | 14 | 8.2% | 6.5% | 7.2% | +2.5% |
| every 60%+ pick (avg 8.2) | 259 | 23 | 8.9% | 6.3% | 7.3% | +8.8% |
The "1 in 11" is right (23 of 259 weeks), but returns flip sign from one leg count to the next and rest on 14-133 wins, so
they are noise around break-even, not a pattern. Kalshi combo prices are not in the history, so the market's parlay price
stands in for them.
