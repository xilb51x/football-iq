# Category hit rates under James's rule — Week 6 and Week 6 + W7 TNF (Oct 23 2026)
**Rule** (backtest/grading.py default):
- **Stat lines:** hit if actual ≥ projected. No tolerance.
- **Picks:** right/wrong.
- **Spread and total:** graded only against the model's own projected numbers, two ways: within ±7, and at-or-above/direction (the model's favoured team won by at least the projected margin; the total landed at or above the projected total).
- Blanks and DNPs are not counted.

**Sources:** w6final/james.pkl (all 13 Week 6 games, the published version graded in WEEK6_FINAL_REVIEW.md: HOU@JAX frozen, WAS@SF MNF final, others post-inactives) and w7tnf/james.pkl (TNF NE@CHI), both from regrade_james.py.

| Category | Week 6 | Week 6 + W7 TNF |
|---|---|---|
| Pass attempts | 14/22 (64%) | 16/24 (67%) |
| Completions | 15/22 (68%) | 17/24 (71%) |
| Pass yards | 17/22 (77%) | 19/24 (79%) |
| Pass TDs | 14/22 (64%) | 16/24 (67%) |
| Interceptions | 18/22 (82%) | 18/24 (75%) |
| Rush attempts | 13/35 (37%) | 14/41 (34%) |
| Rush yards | 14/39 (36%) | 15/45 (33%) |
| Receptions | 65/117 (56%) | 74/130 (57%) |
| Receiving yards | 42/94 (45%) | 49/105 (47%) |
| Rush+rec yards | 16/31 (52%) | 21/40 (52%) |
| Team points | 12/26 (46%) | 14/28 (50%) |
| Team field goals | 19/26 (73%) | 21/28 (75%) |
| Team sacks | 17/26 (65%) | 19/28 (68%) |
| Team total yards | 14/26 (54%) | 16/28 (57%) |
| Longest lines | 41/105 (39%) | 47/117 (40%) |
| PPR | 68/148 (46%) | 77/162 (48%) |
| Winner | 7/13 (54%) | 8/14 (57%) |
| Quarter leaders | 7/16 (44%) | 9/20 (45%) |
| Half leaders | 7/14 (50%) | 8/16 (50%) |
| Halftime/full-time | 6/13 (46%) | 7/14 (50%) |
| Yes/no props (BTTS, every-quarter scoring, OT, D/ST TD) | 50/52 (96%) | 54/56 (96%) |
| First TD team | 8/13 (62%) | 8/14 (57%) |
| First TD scorer | 1/13 (8%) | 2/14 (14%) |
| Anytime TD | 12/22 (55%) | 13/23 (57%) |
| Most rushing/receiving yards | 10/25 (40%) | 11/27 (41%) |
| Spread (winning margin) within ±7 of model | 8/13 (62%) | 9/14 (64%) |
| Spread (winning margin) at-or-above model (direction) | 6/13 (46%) | 7/14 (50%) |
| Total points within ±7 of model | 5/13 (38%) | 5/14 (36%) |
| Total points at-or-above model (direction) | 6/13 (46%) | 7/14 (50%) |
| **Total incl. longest + PPR** (spread/total by direction) | 519/990 (52%) | 587/1098 (53%) |
| **Total excl. longest + PPR** (spread/total by direction) | 410/737 (56%) | 463/819 (57%) |
| Total incl. longest + PPR (spread/total within ±7) | 520/990 (53%) | 587/1098 (53%) |
| Total excl. longest + PPR (spread/total within ±7) | 411/737 (56%) | 463/819 (57%) |

## Rollups (excl. longest + PPR)
| Group | Week 6 | Week 6 + W7 TNF |
|---|---|---|
| Player stat lines | 228/426 (54%) | 259/481 (54%) |
| Team stat lines | 62/104 (60%) | 70/112 (62%) |
| Picks / yes-no | 108/181 (60%) | 120/198 (61%) |

**TNF reference check** (against w7tnf/lines_james.csv / james.pkl): all 29 reference counts match.

## Week 6 per game: model vs actual
| Game | Model winner / margin | Actual | Winner | Margin ±7 / direction | Total proj → actual | Total ±7 / direction |
|---|---|---|---|---|---|---|
| HOU@JAX | Jacksonville by 1.7 | Houston Texans by 3 | ✗ | ✓ / ✗ | 48 → 65 | ✗ / ✓ |
| CAR@PHI | Carolina by 3.6 | Carolina Panthers by 11 | ✓ | ✗ / ✓ | 45 → 39 | ✓ / ✗ |
| NO@NYG | NY Giants by 5.1 | New Orleans Saints by 7 | ✗ | ✗ / ✗ | 45 → 61 | ✗ / ✓ |
| CHI@ATL | Chicago by 1.1 | Chicago Bears by 8 | ✓ | ✓ / ✓ | 49 → 54 | ✓ / ✓ |
| BAL@CLE | Cleveland by 4.5 | Cleveland Browns by 3 | ✓ | ✓ / ✗ | 46 → 23 | ✗ / ✗ |
| NYJ@NE | New England by 5.8 | New England Patriots by 7 | ✓ | ✓ / ✓ | 44 → 45 | ✓ / ✓ |
| PIT@TB | Tampa Bay by 3.8 | Pittsburgh Steelers by 7 | ✗ | ✗ / ✗ | 47 → 45 | ✓ / ✗ |
| TEN@IND | Indianapolis by 6.9 | Tennessee Titans by 6 | ✗ | ✗ / ✗ | 39 → 46 | ✓ / ✓ |
| ARI@LA | LA Rams by 3.5 | Arizona Cardinals by 2 | ✗ | ✓ / ✗ | 45 → 34 | ✗ / ✗ |
| LAC@KC | Kansas City by 10.9 | Kansas City Chiefs by 16 | ✓ | ✓ / ✓ | 48 → 28 | ✗ / ✗ |
| BUF@LV | Las Vegas by 1.5 | Buffalo Bills by 3 | ✗ | ✓ / ✗ | 51 → 63 | ✗ / ✓ |
| DAL@GB | Green Bay by 0.6 | Green Bay Packers by 10 | ✓ | ✗ / ✓ | 47 → 36 | ✗ / ✗ |
| WAS@SF | San Francisco by 4.9 | San Francisco 49ers by 6 | ✓ | ✓ / ✓ | 48 → 40 | ✗ / ✗ |

## 3 weakest categories, Week 6 (min 10 graded; longest/PPR excluded)
1. **First TD scorer, 1/13 (8%).** Every pick was the single most likely player, at 14–36% each, so about 2.9 hits were expected from the published probabilities. The bigger miss is the mix: 12 of 13 picks were running backs (Isaiah Likely, a tight end, was the exception), but 11 of the 13 actual first TDs were passing TDs (2 rushing). The model weights red-zone carries too heavily for the first score.
2. **Rush yards, 14/39 (36%).** Projections ran high: the median projected-minus-actual was +9 yds. The miss is concentrated on teams that lost: 5/19 hit with a median over-projection of +23 yds, versus 9/20 (+3.5) for teams that won. The rush volume does not come down enough when the game script turns against a team, made worse by the model picking only 7/13 winners.
3. **Rush attempts, 13/35 (37%).** Same cause, same pattern. Losing teams hit 4/18 with a median over-projection of +3.5 carries; winning teams hit 9/17 (median error 0.0).

Bias for reference (median projected − actual): receptions 0.0, rec yds +5.5, team points +1.0, team total yards −6.

## Round 4 (Oct 25 2026): Week 7 1 PM games + conservative refit
1 PM games, 11:39 AM ET version at medians (actual ≥ published = hit):
pass att 5/12, completions 5/12, pass yds 7/12, pass TD 8/12, INT 7/12, rush att 7/18, rush yds 8/17, receptions 45/76, rec yds 25/64, rush+rec 17/40, team points 9/14, team FGs 6/14, team sacks 9/14, team total yards 9/14, winner 3/7, margin 2/7, total 6/7, yes/no 26/28, 1st-half/Q1/HT-FT leaders 0/7 each.

Conservative publishing, walk-forward OOS (HOLD+W6+W7 TNF+PIT@NO+W7 1PM). Columns: median / round-3 live / **round-4 live (4:32 PM ET)** / 90% verdict:
| Category | Median | R3 | R4 | Verdict |
|---|---|---|---|---|
| Completions | .54 | .76 | **.92** | ≥90 |
| Pass att | .52 | .76 | **.94** | ≥90 |
| Pass yds | .62 | .73 | **.89** | borderline |
| Rush att | .48 | .88 | **.90** | ≥90 |
| Team points | .53 | .88 | **.91** | ≥90 |
| Team total yards | .58 | .84 | **.90** | ≥90 (borderline) |
| Receptions | .63 | .83 | .83 | cannot: ~85% best (10.7% zero catches) |
| Rec yds | .50 | .81 | .81 | cannot usefully (90% needs 0.18× median) |
| Rush yds | .45 | .77 | .77 | cannot usefully (0.27×) |
| Rush+rec | .54 | .68 | .75 | cannot usefully (0.38×) |
| Team sacks | .67 | .78 | .78 | cannot: 84% max (16.5% zero-sack games) |
| Pooled | — | .808 | .838 | |
Next: P(0 catches) model, game-script volume, a recency-weighted k, and a refit after MNF/Week 8.


## Oct 26 2026 — Floor / prediction / ceiling backtest, all 2026 weeks (backtest/TRIPLET_BACKTEST_20261026.md)
Walk-forward, no look-ahead; fitted lines W3–W7 SNF (n 2,538). Hit rules: floor = actual ≥ floor, pred = actual ≥ median, ceiling = actual ≤ ceiling.

| category | n | floor | pred | ceil | in-range |
|---|--:|--:|--:|--:|--:|
| pass att | 96 | 93 | 55 | 88 | 80 |
| completions | 96 | 92 | 55 | 91 | 82 |
| pass yds | 96 | 90 | 61 | 84 | 74 |
| pass TD | 46 | 93 | 67 | 89 | 83 |
| INT | 178 | 97 | 81 | 91 | 88 |
| rush att | 137 | 92 | 50 | 81 | 73 |
| rush yds | 164 | 77 | 45 | 83 | 60 |
| receptions | 624 | 85 | 65 | 88 | 72 |
| rec yds | 508 | 81 | 51 | 86 | 68 |
| rush+rec yds | 97 | 74 | 53 | 86 | 60 |
| team points | 148 | 95 | 55 | 82 | 76 |
| team FGs | 52 | 87 | 67 | 85 | 71 |
| team sacks | 148 | 72 | 62 | 82 | 54 |
| team total yards | 148 | 92 | 63 | 83 | 75 |
| **ALL** | 2538 | 86 | 59 | 86 | 71 |

OOS W5+: 85/57/87/72 (n 1,808). Groups: QB 92/65/89/81, RB 82/53/84/67, WR/TE 84/59/87/71, Team 86/61/83/69. Ceiling z was raised live Oct 26 for pass yds, rush att, rush yds and team points (OOS ceiling .872→.888). The ceiling numbers above are pre-change.
