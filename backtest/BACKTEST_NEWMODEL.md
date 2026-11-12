# New model vs old model: walk-forward backtest, weeks 2-6 (every game)

Updated Oct 20 2026 (ET) after refinement rounds R1-R3 and the variance pass (backtest/ev2.py, sc2.py, va.py, bt_newmodel_report3.py; log in backtest/LOG.md, REFINE_R2.md, VARIANCE_ANALYSIS.md). Each week is predicted using only play-by-play from earlier weeks; actives = that week's game-day roster status (ACT; game-day inactives removed), i.e. what the 90-minute inactives showed at kickoff. Nothing from the game itself or later weeks is used.

- OLD = model before the Week 6 review (home field +2.0, no trailing pass boost, receiver yards not reconciled, minor-role receivers blank).
- NEW = the Week 6 review model (home field +1.5, trailing pass-rate boost, receiver yards reconciled to pass yards, minor-role receivers published) PLUS the refinement-round keeps: R1 all-situation pass-rate offset, neutral-site games get no home field, division home games −0.5; R2 second plays shrink (2 pseudo-games), QB YPA last-2 weight 0.5, completion-rate prior 300 attempts. Volatile, small-sample and trailing-script blanks are unchanged in both.
- Variance pass (Oct 20, user-directed): completion-rate prior now uses the 2026 league completion rate (was fixed 64%); the inactives score adjustment is ON (user decision; it had failed the keep rule in R1); trailing/leading script split: the pass-rate shift when LEADING is halved (lead_k 0.5); receiver target-share prior raised from 20 to 40 targets (ypt_k 40). Probability recalibration NOT applied (awaiting approval). Target double-count fix is in both models. Longest reception >= average catch is scored separately in REFINE_R2.md (not part of scaled error).
- Hit = projection within the fixed tolerance: pass yds ±30, rush yds ±15, rec yds ±15, pass att ±4, completions ±3, rush att ±3, receptions ±1, team sacks ±1, team total yards ±40, team points ±4, margin ±7, total ±7. Scaled error = average over the 11 line types of (mean absolute error ÷ tolerance); lower is better.
- Week 6 rosters use the Oct 20 08:51 ET roster pull (corrected 6 San Francisco MNF statuses).

## Per-week summary

| Week | Games | Winners old | Winners new | Lines old | Lines new | Hit old | Hit new | Scaled err old | Scaled err new | New worse? |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 16 | 8/16 | 9/16 | 128 | 128 | 43.0% | 41.4% | 1.769 | 1.729 | hit rate |
| 3 | 16 | 11/16 | 8/16 | 128 | 128 | 41.4% | 41.4% | 1.552 | 1.558 | winners, scaled error |
| 4 | 16 | 10/16 | 10/16 | 509 | 570 | 39.7% | 42.5% | 1.673 | 1.580 | no |
| 5 | 14 | 9/14 | 10/14 | 488 | 550 | 37.5% | 41.1% | 1.739 | 1.664 | no |
| 6 | 14 | 9/14 | 9/14 | 489 | 546 | 40.9% | 44.9% | 1.513 | 1.422 | no |
| All | 76 | 47/76 | 46/76 | 1742 | 1922 | 39.8% | 42.6% | 1.670 | 1.585 | winners |

Games counted for winners exclude ties (none so far). "Lines new" is higher because minor-role receivers are now published.

## Per-stat hit rate (published lines), old → new

| Stat | W2 | W3 | W4 | W5 | W6 | All |
|---|---|---|---|---|---|---|
| pass yds | nan% → nan% | nan% → nan% | 28% → 20% | 22% → 13% | 38% → 50% | 29% → 28% |
| rush yds | nan% → nan% | nan% → nan% | 34% → 39% | 27% → 30% | 50% → 51% | 37% → 40% |
| rec yds | nan% → nan% | nan% → nan% | 38% → 42% | 40% → 48% | 43% → 52% | 40% → 47% |
| pass att | nan% → nan% | nan% → nan% | 40% → 44% | 43% → 39% | 29% → 33% | 38% → 39% |
| completions | nan% → nan% | nan% → nan% | 40% → 36% | 43% → 39% | 42% → 50% | 42% → 42% |
| rush att | nan% → nan% | nan% → nan% | 40% → 47% | 35% → 46% | 50% → 45% | 42% → 46% |
| receptions | nan% → nan% | nan% → nan% | 37% → 39% | 42% → 45% | 31% → 38% | 37% → 41% |
| team sacks | 62% → 66% | 53% → 50% | 69% → 69% | 47% → 40% | 50% → 54% | 56% → 56% |
| team total yards | 44% → 31% | 47% → 44% | 31% → 38% | 23% → 30% | 43% → 46% | 38% → 38% |
| team points | 41% → 41% | 28% → 31% | 41% → 53% | 37% → 37% | 39% → 36% | 37% → 40% |
| margin | 25% → 31% | 56% → 62% | 62% → 56% | 47% → 47% | 71% → 64% | 52% → 52% |
| total | 25% → 25% | 19% → 19% | 38% → 44% | 27% → 40% | 36% → 21% | 29% → 30% |

## Per-stat scaled error (MAE ÷ tolerance), old → new

| Stat | W2 | W3 | W4 | W5 | W6 | All |
|---|---|---|---|---|---|---|
| pass yds | nan → nan | nan → nan | 2.34 → 2.28 | 2.37 → 2.33 | 1.57 → 1.43 | 2.09 → 2.02 |
| rush yds | nan → nan | nan → nan | 1.69 → 1.61 | 1.73 → 1.62 | 1.27 → 1.16 | 1.57 → 1.47 |
| rec yds | nan → nan | nan → nan | 2.00 → 1.75 | 1.74 → 1.46 | 1.54 → 1.28 | 1.76 → 1.49 |
| pass att | nan → nan | nan → nan | 1.98 → 1.82 | 1.76 → 1.65 | 1.93 → 1.81 | 1.89 → 1.76 |
| completions | nan → nan | nan → nan | 1.87 → 1.71 | 1.63 → 1.56 | 1.47 → 1.39 | 1.66 → 1.56 |
| rush att | nan → nan | nan → nan | 1.45 → 1.36 | 1.42 → 1.27 | 1.32 → 1.23 | 1.40 → 1.29 |
| receptions | nan → nan | nan → nan | 2.04 → 1.89 | 1.61 → 1.56 | 1.88 → 1.70 | 1.85 → 1.72 |
| team sacks | 1.12 → 1.06 | 1.47 → 1.56 | 1.12 → 1.19 | 1.80 → 1.83 | 1.71 → 1.57 | 1.44 → 1.44 |
| team total yards | 1.65 → 1.65 | 1.40 → 1.35 | 1.61 → 1.54 | 1.83 → 1.81 | 1.42 → 1.44 | 1.58 → 1.56 |
| team points | 2.25 → 2.21 | 1.92 → 1.92 | 1.47 → 1.41 | 1.87 → 1.86 | 1.57 → 1.55 | 1.82 → 1.79 |
| margin | 1.83 → 1.78 | 1.27 → 1.24 | 1.03 → 1.01 | 1.54 → 1.47 | 0.87 → 0.87 | 1.31 → 1.28 |
| total | 1.99 → 1.93 | 1.71 → 1.72 | 1.46 → 1.40 | 1.58 → 1.53 | 1.62 → 1.62 | 1.67 → 1.64 |

## Like-for-like check (only lines the OLD model published)

| Week | Hit old | Hit new | Scaled err old | Scaled err new |
|---|---|---|---|---|
| 2 | 43.0% | 41.4% | 1.769 | 1.729 |
| 3 | 41.4% | 41.4% | 1.552 | 1.558 |
| 4 | 39.7% | 40.4% | 1.673 | 1.613 |
| 5 | 37.5% | 37.1% | 1.739 | 1.689 |
| 6 | 40.9% | 41.0% | 1.513 | 1.458 |
| All | 39.8% | 39.8% | 1.670 | 1.617 |

## Side-of-the-line accuracy (STANDARD RUNGS, not real posted lines)

Rungs: rec/rush yds 25/40/50/60/75/100+; pass yds 150–300+ by 25; receptions 2–7+; rush att 10/15/20+; pass att 25/30/35/40+; completions 15/18/20/22/25+; team sacks 1–4+; team yards 250/300/350/400+; team points 13.5–30.5; totals 38.5/41.5/44.5/47.5/50.5; favourite margin 1.5/3.5/6.5/9.5. Nearest = the rung closest to the median, called over/under by the median. High-confidence (HC) = a rung the median clears by at least max(20% of the rung, one tolerance). Oracle = each player's/team's own true walk-forward median (ceiling).

| Week | Nearest old | Nearest new | Nearest oracle | HC-over old | HC-over new (n) | HC-over oracle | HC both sides new |
|---|---|---|---|---|---|---|---|
| 2 | 60.9% | 57.0% | 67.7% | 70.4% | 72.3% (101) | 74.7% | 69.6% |
| 3 | 49.2% | 53.9% | 57.0% | 75.6% | 79.1% (86) | 78.4% | 74.1% |
| 4 | 56.6% | 58.2% | 67.2% | 75.7% | 74.8% (329) | 83.4% | 75.1% |
| 5 | 57.6% | 55.3% | 67.8% | 74.5% | 74.9% (315) | 82.3% | 76.2% |
| 6 | 56.0% | 59.5% | 65.6% | 72.7% | 75.1% (301) | 79.6% | 75.4% |
| All | 56.5% | 57.4% | 66.3% | 74.1% | 75.0% (1132) | 81.0% | 75.1% |

Real posted lines available: only the 7 Monday-night legs (Washington Commanders at San Francisco 49ers, week7/MNF_LOCKED_PICKS.md); see REFINE_R2.md (6 of 7 for every model version).

## Weeks where the new model is worse than the old one

- **Week 3:** winners 11/16 → 8/16 (hit rate equal at 41.4%; scaled error 1.552 → 1.558). Two picks flipped when home field went from 2.0 to 1.5 (Seattle Seahawks at Washington Commanders, Philadelphia Eagles at Chicago Bears); the user-directed league completion rate + inactives adjustment then flipped Tennessee Titans at New York Giants and Los Angeles Rams at Denver Broncos to losses while fixing Philadelphia Eagles at Chicago Bears.
- **Week 2:** hit rate 43.0% → 41.4% (team total yards hits fell); scaled error improved 1.769 → 1.729; winners 8 → 9.
- **Weeks 4, 5 and 6:** equal or better on winners, hit rate and error. Across all weeks the user-directed changes (league completion rate, inactives score adjustment) moved winners 47 → 46; the variance-pass keeps (lead_k, ypt_k) changed no winner.

## Per-game detail (kickoff order, away team first)

Score = projected away–home (actual). Winner ✔/✘. Lines = published lines (hits).


### Week 2

| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |
|---|---|---|---|---|---|---|---|---|---|---|
| Thu Sep 17 20:15 | Detroit Lions at Buffalo Bills | 31–41 | 29.4–34.8 | 29.4–34.3 | BUF ✔ | BUF ✔ | 8 (4, 50%) | 8 (4, 50%) | 1.10 | 1.15 |
| Sun Sep 20 13:00 | Carolina Panthers at Atlanta Falcons | 34–3 | 30.6–22.4 | 30.6–21.4 | CAR ✔ | CAR ✔ | 8 (5, 62%) | 8 (5, 62%) | 1.87 | 1.80 |
| Sun Sep 20 13:00 | Cincinnati Bengals at Houston Texans | 20–6 | 23.2–23.8 | 23.2–22.5 | HOU ✘ | CIN ✔ | 8 (2, 25%) | 8 (1, 12%) | 2.29 | 2.24 |
| Sun Sep 20 13:00 | Cleveland Browns at Tampa Bay Buccaneers | 23–19 | 14.9–17.2 | 14.9–16.7 | TB ✘ | TB ✘ | 8 (6, 75%) | 8 (5, 62%) | 0.91 | 1.00 |
| Sun Sep 20 13:00 | Green Bay Packers at New York Jets | 20–17 | 22.9–27.0 | 22.9–26.5 | NYJ ✘ | NYJ ✘ | 8 (2, 25%) | 8 (3, 38%) | 1.74 | 1.69 |
| Sun Sep 20 13:00 | Minnesota Vikings at Chicago Bears | 9–3 | 32.6–39.0 | 33.1–38.0 | CHI ✘ | CHI ✘ | 8 (1, 12%) | 8 (1, 12%) | 4.28 | 4.19 |
| Sun Sep 20 13:00 | New Orleans Saints at Baltimore Ravens | 24–17 | 27.5–35.5 | 27.1–33.1 | BAL ✘ | BAL ✘ | 8 (2, 25%) | 8 (3, 38%) | 2.24 | 1.77 |
| Sun Sep 20 13:00 | Philadelphia Eagles at Tennessee Titans | 24–20 | 22.9–20.9 | 22.9–20.4 | PHI ✔ | PHI ✔ | 8 (8, 100%) | 8 (8, 100%) | 0.28 | 0.27 |
| Sun Sep 20 13:00 | Pittsburgh Steelers at New England Patriots | 3–20 | 19.4–21.0 | 19.4–20.5 | NE ✔ | NE ✔ | 8 (3, 38%) | 8 (3, 38%) | 1.90 | 1.90 |
| Sun Sep 20 16:05 | Jacksonville Jaguars at Denver Broncos | 13–20 | 29.2–19.2 | 29.2–18.4 | JAX ✘ | JAX ✘ | 8 (3, 38%) | 8 (2, 25%) | 1.92 | 1.92 |
| Sun Sep 20 16:05 | Las Vegas Raiders at Los Angeles Chargers | 26–14 | 23.3–20.5 | 23.3–19.5 | LV ✔ | LV ✔ | 8 (6, 75%) | 8 (6, 75%) | 0.78 | 0.73 |
| Sun Sep 20 16:25 | Miami Dolphins at San Francisco 49ers | 13–35 | 17.6–27.3 | 17.6–26.8 | SF ✔ | SF ✔ | 8 (2, 25%) | 8 (1, 12%) | 1.35 | 1.45 |
| Sun Sep 20 16:25 | Seattle Seahawks at Arizona Cardinals | 31–7 | 22.7–25.5 | 22.7–24.5 | ARI ✘ | ARI ✘ | 8 (2, 25%) | 8 (2, 25%) | 2.55 | 2.40 |
| Sun Sep 20 16:25 | Washington Commanders at Dallas Cowboys | 20–37 | 19.8–24.6 | 19.8–23.6 | DAL ✔ | DAL ✔ | 8 (2, 25%) | 8 (2, 25%) | 1.56 | 1.63 |
| Sun Sep 20 20:20 | Indianapolis Colts at Kansas City Chiefs | 30–33 | 24.5–29.6 | 24.5–29.1 | KC ✔ | KC ✔ | 8 (4, 50%) | 8 (4, 50%) | 1.18 | 1.18 |
| Mon Sep 21 20:15 | New York Giants at Los Angeles Rams | 6–28 | 19.9–16.4 | 19.9–15.6 | NYG ✘ | NYG ✘ | 8 (3, 38%) | 8 (3, 38%) | 2.35 | 2.34 |

### Week 3

| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |
|---|---|---|---|---|---|---|---|---|---|---|
| Thu Sep 24 20:15 | Atlanta Falcons at Green Bay Packers | 35–14 | 13.3–24.9 | 13.3–24.7 | GB ✘ | GB ✘ | 8 (1, 12%) | 8 (1, 12%) | 2.89 | 2.88 |
| Sun Sep 27 13:00 | Carolina Panthers at Cleveland Browns | 18–21 | 26.7–22.6 | 27.0–22.1 | CAR ✘ | CAR ✘ | 8 (5, 62%) | 8 (4, 50%) | 1.08 | 1.12 |
| Sun Sep 27 13:00 | Cincinnati Bengals at Pittsburgh Steelers | 27–30 | 23.8–20.1 | 23.8–20.0 | CIN ✘ | CIN ✘ | 8 (4, 50%) | 8 (4, 50%) | 1.36 | 1.46 |
| Sun Sep 27 13:00 | Houston Texans at Indianapolis Colts | 17–19 | 20.6–25.7 | 19.7–24.4 | IND ✔ | IND ✔ | 8 (3, 38%) | 8 (3, 38%) | 1.63 | 1.48 |
| Sun Sep 27 13:00 | Kansas City Chiefs at Miami Dolphins | 24–10 | 24.1–21.0 | 24.1–20.2 | KC ✔ | KC ✔ | 8 (3, 38%) | 8 (3, 38%) | 1.64 | 1.61 |
| Sun Sep 27 13:00 | Los Angeles Chargers at Buffalo Bills | 16–24 | 16.8–31.2 | 17.5–30.7 | BUF ✔ | BUF ✔ | 8 (4, 50%) | 8 (4, 50%) | 1.09 | 1.06 |
| Sun Sep 27 13:00 | New England Patriots at Jacksonville Jaguars | 6–35 | 15.4–23.4 | 15.4–22.9 | JAX ✔ | JAX ✔ | 8 (5, 62%) | 8 (5, 62%) | 1.24 | 1.26 |
| Sun Sep 27 13:00 | New York Jets at Detroit Lions | 24–31 | 22.0–28.8 | 21.4–28.3 | DET ✔ | DET ✔ | 8 (6, 75%) | 8 (6, 75%) | 0.69 | 0.74 |
| Sun Sep 27 13:00 | Seattle Seahawks at Washington Commanders | 31–33 | 20.1–20.3 | 20.1–19.8 | WAS ✔ | SEA ✘ | 8 (2, 25%) | 8 (2, 25%) | 2.01 | 1.99 |
| Sun Sep 27 13:00 | Tennessee Titans at New York Giants | 7–12 | 17.4–18.0 | 17.4–17.4 | NYG ✔ | TEN ✘ | 8 (3, 38%) | 8 (3, 38%) | 1.45 | 1.55 |
| Sun Sep 27 16:05 | Arizona Cardinals at San Francisco 49ers | 30–36 | 18.5–26.0 | 18.5–24.7 | SF ✔ | SF ✔ | 8 (2, 25%) | 8 (2, 25%) | 1.80 | 1.78 |
| Sun Sep 27 16:05 | Minnesota Vikings at Tampa Bay Buccaneers | 23–16 | 20.4–20.2 | 20.9–19.7 | MIN ✔ | MIN ✔ | 8 (4, 50%) | 8 (5, 62%) | 1.18 | 1.16 |
| Sun Sep 27 16:25 | Baltimore Ravens at Dallas Cowboys | 34–31 | 20.0–25.3 | 20.0–23.4 | DAL ✘ | DAL ✘ | 8 (2, 25%) | 8 (3, 38%) | 1.81 | 1.81 |
| Sun Sep 27 16:25 | Las Vegas Raiders at New Orleans Saints | 35–27 | 24.6–26.3 | 24.6–25.8 | NO ✘ | NO ✘ | 8 (4, 50%) | 8 (4, 50%) | 1.32 | 1.37 |
| Sun Sep 27 20:20 | Los Angeles Rams at Denver Broncos | 26–30 | 18.9–21.0 | 20.4–20.3 | DEN ✔ | LA ✘ | 8 (3, 38%) | 8 (2, 25%) | 1.72 | 1.75 |
| Mon Sep 28 20:15 | Philadelphia Eagles at Chicago Bears | 7–27 | 22.5–23.0 | 22.0–22.5 | CHI ✔ | CHI ✔ | 8 (2, 25%) | 8 (2, 25%) | 1.91 | 1.91 |

### Week 4

| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |
|---|---|---|---|---|---|---|---|---|---|---|
| Thu Oct 1 20:15 | Pittsburgh Steelers at Cleveland Browns | 24–27 | 21.6–25.4 | 22.9–24.4 | CLE ✔ | CLE ✔ | 35 (19, 54%) | 36 (20, 56%) | 1.08 | 1.03 |
| Sun Oct 4 09:30 | Indianapolis Colts at Washington Commanders | 30–13 | 23.4–22.9 | 23.9–19.8 | IND ✔ | IND ✔ | 27 (9, 33%) | 29 (9, 31%) | 1.55 | 1.38 |
| Sun Oct 4 13:00 | Arizona Cardinals at New York Giants | 24–36 | 18.7–18.6 | 18.7–18.1 | ARI ✘ | ARI ✘ | 35 (12, 34%) | 35 (14, 40%) | 1.55 | 1.52 |
| Sun Oct 4 13:00 | Dallas Cowboys at Houston Texans | 34–30 | 24.3–20.8 | 24.4–20.3 | DAL ✔ | DAL ✔ | 35 (13, 37%) | 41 (15, 37%) | 1.96 | 1.83 |
| Sun Oct 4 13:00 | Green Bay Packers at Tampa Bay Buccaneers | 17–14 | 21.9–18.3 | 22.1–17.8 | GB ✔ | GB ✔ | 32 (15, 47%) | 41 (21, 51%) | 1.15 | 1.08 |
| Sun Oct 4 13:00 | Jacksonville Jaguars at Cincinnati Bengals | 22–17 | 21.7–24.6 | 21.7–24.1 | CIN ✘ | CIN ✘ | 38 (12, 32%) | 42 (14, 33%) | 2.15 | 2.09 |
| Sun Oct 4 13:00 | Los Angeles Rams at Philadelphia Eagles | 24–20 | 20.0–19.8 | 20.6–18.8 | LA ✔ | LA ✔ | 30 (12, 40%) | 34 (14, 41%) | 1.64 | 1.67 |
| Sun Oct 4 13:00 | New England Patriots at Buffalo Bills | 29–26 | 14.9–24.6 | 14.9–23.6 | BUF ✘ | BUF ✘ | 34 (8, 24%) | 36 (9, 25%) | 1.90 | 1.73 |
| Sun Oct 4 13:00 | New York Jets at Chicago Bears | 12–23 | 21.5–24.0 | 21.7–23.5 | CHI ✔ | CHI ✔ | 31 (9, 29%) | 33 (12, 36%) | 2.75 | 2.73 |
| Sun Oct 4 13:00 | Tennessee Titans at Baltimore Ravens | 18–24 | 19.5–24.4 | 19.5–23.9 | BAL ✔ | BAL ✔ | 32 (20, 62%) | 38 (20, 53%) | 0.88 | 0.75 |
| Sun Oct 4 16:05 | Miami Dolphins at Minnesota Vikings | 10–15 | 19.3–20.6 | 17.9–18.3 | MIN ✔ | MIN ✔ | 21 (6, 29%) | 23 (9, 39%) | 2.11 | 2.04 |
| Sun Oct 4 16:25 | Denver Broncos at San Francisco 49ers | 14–24 | 20.0–28.4 | 19.8–27.7 | SF ✔ | SF ✔ | 35 (18, 51%) | 39 (22, 56%) | 0.94 | 0.85 |
| Sun Oct 4 16:25 | Kansas City Chiefs at Las Vegas Raiders | 30–27 | 27.7–28.4 | 27.7–27.7 | LV ✘ | LV ✘ | 32 (13, 41%) | 36 (18, 50%) | 1.67 | 1.51 |
| Sun Oct 4 16:25 | Los Angeles Chargers at Seattle Seahawks | 23–30 | 19.7–21.7 | 20.3–22.8 | SEA ✔ | SEA ✔ | 30 (12, 40%) | 34 (15, 44%) | 1.29 | 1.11 |
| Sun Oct 4 20:20 | Detroit Lions at Carolina Panthers | 26–32 | 28.2–27.3 | 28.2–26.0 | DET ✘ | DET ✘ | 37 (13, 35%) | 40 (14, 35%) | 2.14 | 2.10 |
| Mon Oct 5 20:15 | Atlanta Falcons at New Orleans Saints | 45–24 | 17.2–26.1 | 17.2–26.3 | NO ✘ | NO ✘ | 25 (11, 44%) | 33 (16, 48%) | 2.02 | 2.02 |

### Week 5

| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |
|---|---|---|---|---|---|---|---|---|---|---|
| Thu Oct 8 20:15 | Tampa Bay Buccaneers at Dallas Cowboys | 24–16 | 20.2–25.2 | 20.2–24.8 | DAL ✘ | DAL ✘ | 34 (17, 50%) | 36 (17, 47%) | 1.76 | 1.62 |
| Sun Oct 11 09:30 | Philadelphia Eagles at Jacksonville Jaguars | 17–19 | 17.4–26.2 | 17.0–24.2 | JAX ✔ | JAX ✔ | 32 (13, 41%) | 37 (17, 46%) | 1.57 | 1.33 |
| Sun Oct 11 13:00 | Chicago Bears at Green Bay Packers | 7–31 | 21.7–23.7 | 19.9–22.6 | GB ✔ | GB ✔ | 34 (11, 32%) | 37 (12, 32%) | 2.21 | 1.95 |
| Sun Oct 11 13:00 | Cincinnati Bengals at Miami Dolphins | 31–24 | 21.4–18.1 | 21.4–17.1 | CIN ✔ | CIN ✔ | 31 (12, 39%) | 34 (16, 47%) | 1.35 | 1.37 |
| Sun Oct 11 13:00 | Cleveland Browns at New York Jets | 12–17 | 23.6–22.5 | 23.6–22.5 | CLE ✘ | CLE ✘ | 32 (13, 41%) | 35 (13, 37%) | 1.56 | 1.58 |
| Sun Oct 11 13:00 | Houston Texans at Tennessee Titans | 26–3 | 22.6–20.3 | 22.6–19.5 | HOU ✔ | HOU ✔ | 34 (8, 24%) | 42 (10, 24%) | 1.91 | 1.80 |
| Sun Oct 11 13:00 | Indianapolis Colts at Pittsburgh Steelers | 22–34 | 22.1–25.4 | 22.4–26.1 | PIT ✔ | PIT ✔ | 37 (14, 38%) | 39 (16, 41%) | 1.32 | 1.18 |
| Sun Oct 11 13:00 | Las Vegas Raiders at New England Patriots | 17–45 | 25.8–22.0 | 26.3–20.2 | LV ✘ | LV ✘ | 38 (13, 34%) | 42 (17, 40%) | 2.21 | 2.19 |
| Sun Oct 11 13:00 | Minnesota Vikings at New Orleans Saints | 23–13 | 23.0–23.4 | 24.1–22.5 | NO ✘ | MIN ✔ | 28 (8, 29%) | 34 (9, 26%) | 2.24 | 2.23 |
| Sun Oct 11 13:00 | New York Giants at Washington Commanders | 27–27 | 23.6–26.9 | 23.6–25.7 | WAS tie | WAS tie | 32 (17, 53%) | 38 (24, 63%) | 2.26 | 2.11 |
| Sun Oct 11 16:05 | Denver Broncos at Los Angeles Chargers | 23–17 | 21.7–20.5 | 20.7–20.1 | DEN ✔ | DEN ✔ | 33 (10, 30%) | 39 (16, 41%) | 1.39 | 1.33 |
| Sun Oct 11 16:25 | Detroit Lions at Arizona Cardinals | 45–21 | 26.0–22.0 | 26.0–21.5 | DET ✔ | DET ✔ | 36 (15, 42%) | 38 (18, 47%) | 1.74 | 1.65 |
| Sun Oct 11 16:25 | San Francisco 49ers at Seattle Seahawks | 32–29 | 24.9–21.2 | 24.6–21.9 | SF ✔ | SF ✔ | 35 (16, 46%) | 37 (17, 46%) | 1.31 | 1.33 |
| Sun Oct 11 20:20 | Baltimore Ravens at Atlanta Falcons | 30–23 | 24.1–26.3 | 24.1–25.8 | ATL ✘ | ATL ✘ | 23 (7, 30%) | 30 (15, 50%) | 1.43 | 1.24 |
| Mon Oct 12 20:15 | Buffalo Bills at Los Angeles Rams | 37–34 | 24.5–21.7 | 24.8–21.8 | BUF ✔ | BUF ✔ | 29 (9, 31%) | 32 (9, 28%) | 2.20 | 2.29 |

### Week 6

| Kickoff (ET) | Game | Actual | Old proj | New proj | Old winner | New winner | Old lines (hit) | New lines (hit) | Old scaled err | New scaled err |
|---|---|---|---|---|---|---|---|---|---|---|
| Thu Oct 15 20:15 | Seattle Seahawks at Denver Broncos | 14–17 | 21.4–23.9 | 22.6–22.3 | DEN ✔ | SEA ✘ | 38 (15, 39%) | 40 (15, 38%) | 1.65 | 1.74 |
| Sun Oct 18 09:30 | Houston Texans at Jacksonville Jaguars | 34–31 | 23.1–26.5 | 25.5–24.5 | JAX ✘ | HOU ✔ | 40 (13, 32%) | 42 (19, 45%) | 1.70 | 1.26 |
| Sun Oct 18 13:00 | Baltimore Ravens at Cleveland Browns | 10–13 | 22.9–24.0 | 22.7–23.8 | CLE ✔ | CLE ✔ | 28 (8, 29%) | 32 (12, 38%) | 1.70 | 1.67 |
| Sun Oct 18 13:00 | Carolina Panthers at Philadelphia Eagles | 25–14 | 25.8–19.7 | 26.9–18.7 | CAR ✔ | CAR ✔ | 31 (17, 55%) | 33 (20, 61%) | 0.87 | 0.93 |
| Sun Oct 18 13:00 | Chicago Bears at Atlanta Falcons | 31–23 | 25.3–23.9 | 23.5–23.4 | CHI ✔ | CHI ✔ | 32 (13, 41%) | 34 (12, 35%) | 1.42 | 1.37 |
| Sun Oct 18 13:00 | New Orleans Saints at New York Giants | 34–27 | 20.0–25.0 | 19.4–24.5 | NYG ✘ | NYG ✘ | 37 (13, 35%) | 46 (19, 41%) | 1.93 | 1.91 |
| Sun Oct 18 13:00 | New York Jets at New England Patriots | 19–26 | 19.8–24.1 | 20.3–22.3 | NE ✔ | NE ✔ | 38 (21, 55%) | 44 (26, 59%) | 0.87 | 0.85 |
| Sun Oct 18 13:00 | Pittsburgh Steelers at Tampa Bay Buccaneers | 26–19 | 22.5–26.3 | 22.0–26.1 | TB ✘ | TB ✘ | 35 (14, 40%) | 37 (13, 35%) | 1.76 | 1.71 |
| Sun Oct 18 13:00 | Tennessee Titans at Indianapolis Colts | 26–20 | 16.3–23.5 | 16.5–21.9 | IND ✘ | IND ✘ | 36 (14, 39%) | 40 (17, 42%) | 1.78 | 1.70 |
| Sun Oct 18 16:05 | Arizona Cardinals at Los Angeles Rams | 18–16 | 21.1–24.7 | 20.2–24.4 | LA ✘ | LA ✘ | 33 (13, 39%) | 37 (17, 46%) | 1.36 | 1.29 |
| Sun Oct 18 16:25 | Buffalo Bills at Las Vegas Raiders | 33–30 | 26.3–26.2 | 26.6–26.0 | BUF ✔ | BUF ✔ | 32 (12, 38%) | 40 (17, 42%) | 1.35 | 1.18 |
| Sun Oct 18 16:25 | Los Angeles Chargers at Kansas City Chiefs | 6–22 | 17.8–31.3 | 18.2–29.3 | KC ✔ | KC ✔ | 37 (17, 46%) | 40 (19, 48%) | 1.47 | 1.22 |
| Sun Oct 18 20:20 | Dallas Cowboys at Green Bay Packers | 13–23 | 23.1–23.7 | 23.2–23.7 | GB ✔ | GB ✔ | 36 (15, 42%) | 39 (19, 49%) | 1.57 | 1.44 |
| Mon Oct 19 20:15 | Washington Commanders at San Francisco 49ers | 17–23 | 25.8–26.4 | 24.9–25.9 | SF ✔ | SF ✔ | 36 (15, 42%) | 42 (20, 48%) | 1.64 | 1.50 |
