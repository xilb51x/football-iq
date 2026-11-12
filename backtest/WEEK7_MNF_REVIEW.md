# Week 7 MNF review: Dallas Cowboys at Philadelphia Eagles

Written Tue Oct 27 2026, about 12:30 AM ET. Nothing in week7/ was changed and ./run.sh was not run.

## What was graded
- **Version graded:** the published MNF version, week7/FINAL_MNF.md (inactives rebuild Oct 26, 6:56 PM ET): DAL 22, PHI 17, total 38, Dallas by 5.3.
  - The Round 8 Elo blend went live after the game (apply_after_mnf.sh), so it did not affect this grade. The scratch rebuild with Round 8 shows Dallas by 3.9, same pick.
- **Box score:** ESPN summary API event 401873009, Final, saved in backtest/w7_mnf/espn/.
- **Rule (James):** a stat line is a HIT if actual >= floor, with no tolerance. Winner and yes/no picks are simply right or wrong. The total and margin are graded on direction and within 7.
- **Files:** every line is in w7_mnf/lines.csv (71 rows: 60 graded, 11 blanks with would-have values). Tables come from w7_mnf/mk_tables.py. 33 graded rows were appended to backtest/week7_tracking.csv (backup w7_mnf/week7_tracking.csv.bak_pre_append and audit_bak/pre_mnf_review_20261027/).

## Game facts
- **Final:** Dallas 38, Philadelphia 21. Quarters DAL 10-10-8-10, PHI 7-7-7-0. Halftime DAL 20-14.
- **Scoring:**
  - Aubrey 55 FG
  - Barkley 8 run (first TD)
  - Lamb 9 catch
  - Pierce 5 run
  - Pickens 21 catch
  - Aubrey 27 FG at the half
  - Lemon 4 catch from McKee
  - Lamb 16 catch plus a Prescott 2-point run
  - Aubrey 24 FG
  - J. Williams 2 run
- **Team stats:**

| | DAL | PHI |
|---|---|---|
| Total yards | 416 | 321 |
| Pass (net) / rush | 212 / 204 | 200 / 121 |
| Yards per play | 6.4 | 5.2 |
| 3rd down | 8 of 13 | 5 of 12 |
| Turnovers | 0 | 1 |
| Sacks taken | 0 | 2 |

## Hit rates (floor = graded number)

| Group | Floor hit | Median view |
|---|---|---|
| Player stat lines | 26/33 (79%) | 16/33 (48%) |
| Team stat lines | 6/8 (75%) | |
| Game picks (winner, leaders, yes/no, first TD, most yds) | 17/19 (89%) | |
| **All graded** (direction) | **49/60 (82%)** | 38/60 (63%) |
| All graded (total/margin within 7) | 47/60 (78%) | |
| **Winner** | **1/1 (DAL)** | |

- **Week 7 winners:** 9/14 (64%). Misses: CLE@TEN, MIA@NYJ, TB@CAR, NYG@HOU, LA@LV.
- **Category detail:**
  - Receptions 7/10, rec yds 7/9, rush+rec 6/7.
  - Pass att 1/1, completions 0/1, pass yds 1/1, pass TD 1/1, INT 1/1, rush att 1/1, rush yds 1/1.
  - Team points 2/2, team FGs 2/2, team total yards 2/2, team sacks 0/2.
  - First TD team and first TD scorer both missed. Anytime TD 1/1 (Javonte Williams).
- **Scenario block:** Brier .195 vs .25 for a coin flip.
- **Round 11 TD model (pregame, display only):**
  - Brier .288 vs .248 for the base rate. The model was under-leveled in a 59-point game.
  - Its ranking was good: the top 6 by p caught 5 of the 6 scorers.
  - No player reached p ≥ .50.

## Misses (11 of 60)

| Line | Floor | Actual | Read |
|---|---|---|---|
| Dak Prescott completions | 16 | 15 | Attempts finished at the floor (27). DAL ran 34 times while leading, so the volume shrank. Completions are capped by attempts × comp%. |
| Javonte Williams receptions / rec yds | 2 / 5 | 0 / 0 | 25 carries for 155 yards in a lead script. The RB check-down role vanished. |
| Tyler Goodson reception | 1 | 0 | Same script: backup RB passing-down snaps disappeared. |
| Jake Ferguson rec / rec yds / rush+rec | 2 / 10 / 15 | 0 / 0 / 0 | No catches. Targets went to Lamb, Pickens and Flournoy. This was the largest single-player failure. |
| Dallas team sacks | 3 | 2 | k .74 × median 4 = 3. The Poisson rule gives 2. |
| Philadelphia team sacks | 1 | 0 | DAL allowed 0 sacks. A floor of 1 is the minimum count, and it missed. |
| First team to score a TD | Dallas (53%) | PHI | Near coin flip. |
| First TD scorer | J. Williams (19%) | Barkley | Barkley was the model's #2 TD option. |

- **Total:** projected 38, actual 59, off by 21. It was right on direction but missed within 7.
  - Both offenses beat their efficiency rates: DAL 6.4 yards per play, 8 of 13 on 3rd down; PHI scored 21 with McKee at QB.
  - The walk-forward Elo total was 48, which was closer.
- **Margin:** projected DAL by 5.3, actual 17. Right on direction, outside 7.

Self-analysis and the Round 13 tests: backtest/WEEK7_MNF_SELF_ANALYSIS.md.
