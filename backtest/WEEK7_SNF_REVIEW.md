# Week 7 SNF review: Kansas City Chiefs at Seattle Seahawks (plus the three 4 PM games)

Written Mon Oct 26 2026, morning ET. Nothing in week7/ was changed and ./run.sh was not run.

## What was graded
- **Version graded:** the published SNF version, week7/FINAL_SNF.md (19:04 ET Oct 25). It shows the conservative "floor" numbers, with the model medians in parentheses.
  - The floor lines come from week7/THRESHOLDS.md, KC@SEA block. That block is byte-identical to week7_build_snf/THRESHOLDS.md.
  - The medians come from week7_build_snf/PUBLISHED_MEDIANS.md, which has 46 substitutions. Lines it doesn't list were already published at the median.
- **Box score:** ESPN summary API, event 401873022, status Final. Fetched about 8:45 AM ET Oct 26 and saved to backtest/w7_snf/espn/.
  - **Cross-check:** the seahawks.com box score, the AP recap (TribLive), deepfieldsports and seahawks.net. All of them match ESPN on every stat graded here.
  - Pro-Football-Reference sits behind a Cloudflare block for the fetcher, so it wasn't used.
- **Rule (James):** a stat line is a HIT if actual >= published number. There is no tolerance, and INT and sack lines are not flipped.
  - Winner and yes/no picks are simply right or wrong.
  - Spread and total are graded against the model's own numbers (SEA by 0.8, total 47), two ways: direction (James's default) and within 7.
  - Longest-play and PPR lines are dropped.
- **Median view:** the same lines with the number in parentheses. A line hits if actual >= median.
- **Code:** backtest/review_w7_snf_late.py (follows review_w7pitno.py and review_w7_1pm.py) and w7_snf/mk_tables.py. Every line is in w7_snf/lines.csv.

## Game facts
- **Final:** Seattle 20, Kansas City 3. Quarters: KC 0-0-3-0, SEA 0-10-3-7. Halftime SEA 10-0. No overtime.
- **Scoring:**
  - Q2 8:22, Myers 25-yd FG
  - Q2 1:44, Smith-Njigba 28-yd TD catch from Darnold
  - Q3 8:09, Myers 35-yd FG
  - Q3 1:42, Butker 50-yd FG
  - Q4 3:47, Emanuel Wilson 21-yd TD run
- **Team stats:**

| | KC | SEA |
|---|---|---|
| Plays / yds | 50 / 213 (4.3 per play) | 69 / 410 (5.9 per play) |
| Rushing | 16 runs, 50 yds | 41 runs, 153 yds |
| 3rd down | 3-11 | 11-16 |
| Red-zone trips | 0 | 3, no TDs |
| Possession time | 24:09 | 35:51 |
| Drives | 8 | 8 |

- The model assumed **11.7 drives per team**. There were 8 each.
- **Kicking:** Butker made 1 of 3. He missed a 58-yd try at the end of the first half and missed again on the 11-play Q4 drive.
- **Turnovers:**
  - Mahomes was intercepted by Ty Okada; Royals was the intended receiver.
  - Darnold was intercepted in the end zone by Nohl Williams just before halftime, and it was returned 64 yds.
- **Sacks:** Mahomes was sacked once. Darnold was sacked 0 times.
- **Inactives the model already had:** Rashee Rice, Brashard Smith and Jaylon Moore for KC; Zach Charbonnet for SEA.

## Game lines (the same in both views)
| Line | Model | Actual | Result (both views) |
|---|---|---|---|
| Winner: Seattle | SEA | Seattle Seahawks by 17 | HIT |
| Winning margin: Seattle by 0.8 — direction | 0.8 (home-signed) | Seattle Seahawks by 17 | HIT |
| margin — within 7 | | off by 16.2 | miss |
| 1st-half leader: Seattle by 0.3 | | Seattle Seahawks by 10 (0-10) | HIT |
| 2nd-half leader: Seattle by 0.3 | | Seattle Seahawks by 7 (3-10) | HIT |
| 1st-quarter leader: Seattle by 0.2 | | tied 0-0 | miss |
| 2nd-quarter leader: Seattle by 0.1 | | Seattle Seahawks by 10 (0-10) | HIT |
| 3rd-quarter leader: Seattle by 0.1 | | tied 3-3 | miss |
| 4th-quarter leader: Seattle by 0.2 | | Seattle Seahawks by 7 (0-7) | HIT |
| Total points: 47 — at-or-above | 47 | 23 | miss |
| total — within 7 | | off by 24 | miss |
| Half-time/full-time leader: Seattle / Seattle | | Seattle Seahawks / Seattle Seahawks | HIT |
| Both teams score points: yes (99%) | | yes | HIT |
| Both teams score in every quarter: no (4% yes) | | no (0-0-3-0 / 0-10-3-7) | HIT |
| Overtime: no (4% yes) | | no | HIT |
| Defensive or special-teams TD: no (6% yes) | | no | HIT |
| First team to score a TD: Kansas City (57%) | | Seattle Seahawks | miss |
| First TD scorer: Kenneth Walker III (29%) | | Jaxon Smith-Njigba (passing touchdown, Seattle Seahawks) | miss |
| Most rushing yards: Kenneth Walker III (78%) | | Emanuel Wilson 100 | miss |
| Most receiving yards: Jaxon Smith-Njigba (59%) | | Jaxon Smith-Njigba 150 | HIT |

Note: "Direction" for the margin means the favoured team won by at least the projected margin.

## Every stat line: floor, median, actual

**KC**

| Line | Floor | Median | Actual | Floor | Median |
|---|---|---|---|---|---|
| Kansas City points | 12 | 23 | 3 | miss | miss |
| Kansas City FG | 1 | 1 | 1 | HIT | HIT |
| Kansas City sacks | 3 | 4 | 0 | miss | miss |
| Kansas City total yards | 220 | 315 | 213 | miss | miss |
| Patrick Mahomes pass att | 24 | 33 | 33 | HIT | HIT |
| Patrick Mahomes completions | 14 | 21 | 19 | HIT | miss |
| Patrick Mahomes pass yds | 125 | 215 | 165 | HIT | miss |
| Patrick Mahomes pass TD | 1 | 1 | 0 | miss | miss |
| Patrick Mahomes INTs | 0 | 1 | 1 | HIT | HIT |
| Kenneth Walker III rush att | 8 | 17 | 14 | HIT | miss |
| Kenneth Walker III rush yds | 40 | 80 | 36 | miss | miss |
| Kenneth Walker III receptions | 2 | 3 | 4 | HIT | HIT |
| Travis Kelce receptions | 2 | 4 | 4 | HIT | HIT |
| Travis Kelce rec yds | 20 | 45 | 44 | HIT | miss |
| Travis Kelce rush+rec yds | 30 | 45 | 44 | HIT | miss |
| Xavier Worthy receptions | 2 | 4 | 3 | HIT | miss |
| Xavier Worthy rec yds | 20 | 45 | 11 | miss | miss |
| Xavier Worthy rush+rec yds | 30 | 45 | 11 | miss | miss |
| Noah Gray reception | 1 | 2 | 3 | HIT | HIT |
| Jalen Royals reception | 1 | 2 | 0 | miss | miss |
| Jalen Royals rec yds | 5 | 15 | 0 | miss | miss |
| Jalen Royals rush+rec yds | 10 | 15 | 0 | miss | miss |
| Emmett Johnson reception | 1 | 1 | 2 | HIT | HIT |
| Emmett Johnson rec yds | 5 | 10 | 17 | HIT | HIT |
| Kenneth Walker III anytime TD (72%) | pick | pick | no TD | miss | miss |

**SEA**

| Line | Floor | Median | Actual | Floor | Median |
|---|---|---|---|---|---|
| Seattle points | 12 | 24 | 20 | HIT | miss |
| Seattle FG | 1 | 2 | 2 | HIT | HIT |
| Seattle sack | 1 | 2 | 1 | HIT | miss |
| Seattle total yards | 195 | 280 | 410 | HIT | HIT |
| Sam Darnold pass att | 24 | 34 | 28 | HIT | miss |
| Sam Darnold completions | 14 | 21 | 20 | HIT | miss |
| Sam Darnold pass yds | 110 | 190 | 257 | HIT | HIT |
| Sam Darnold pass TD | 1 | 1 | 1 | HIT | HIT |
| Sam Darnold INTs | 0 | 1 | 1 | HIT | HIT |
| Emanuel Wilson rush att | 7 | 14 | 24 | HIT | HIT |
| Emanuel Wilson rush yds | 25 | 50 | 100 | HIT | HIT |
| Emanuel Wilson reception | 1 | 2 | 1 | HIT | miss |
| George Holani rush att | 2 | 4 | 5 | HIT | HIT |
| George Holani rush yds | 10 | 15 | 11 | HIT | miss |
| George Holani reception | 1 | 2 | 1 | HIT | miss |
| Jaxon Smith-Njigba receptions | 4 | 7 | 9 | HIT | HIT |
| Jaxon Smith-Njigba rec yds | 35 | 70 | 150 | HIT | HIT |
| Jaxon Smith-Njigba rush+rec yds | 50 | 70 | 163 | HIT | HIT |
| Rashid Shaheed reception | 1 | 2 | 2 | HIT | HIT |
| Rashid Shaheed rec yds | 10 | 25 | 1 | miss | miss |
| Cooper Kupp reception | 1 | 2 | 2 | HIT | HIT |
| Cooper Kupp rec yds | 10 | 20 | 20 | HIT | HIT |
| Cooper Kupp rush+rec yds | 15 | 20 | 20 | HIT | HIT |
| AJ Barner receptions | 2 | 3 | 4 | HIT | HIT |
| AJ Barner rec yds | 10 | 20 | 42 | HIT | HIT |
| AJ Barner rush+rec yds | 15 | 20 | 46 | HIT | HIT |
| Jaxon Smith-Njigba anytime TD (50%) | pick | pick | 1 TD | HIT | HIT |

**Blanks (not graded):**
- Kenneth Walker III rec yds: blank, receiving yards swing too much week to week — rec yds 21 (would-be 20, would hit); missed opportunity
- Kenneth Walker III rush+rec yds: blank, components too volatile — rush+rec yds 57 (would-be 100, would miss); justified (volatile result)
- Noah Gray rec yds: blank, receiving yards swing too much week to week — rec yds 44 (would-be 25, would hit); missed opportunity
- Noah Gray rush+rec yds: blank, receiving yards not called — rush+rec yds 44 (no model number); no model number (blank by necessity)
- Cyrus Allen: blank, only 1 game in his current KC role, no reliable sample — receptions 1 (would-be 2, would miss); rec yds 18 (would-be 20, would miss); justified (volatile result)
- Andrew Armstrong: blank, only 1 game in his current KC role, no reliable sample — receptions 1 (would-be 1, would hit); rec yds 3 (would-be 15, would miss); missed opportunity
- Emanuel Wilson rec yds: blank, receiving yards swing too much week to week — rec yds 15 (would-be 10, would hit); missed opportunity
- Emanuel Wilson rush+rec yds: blank, components too volatile — rush+rec yds 115 (would-be 60, would hit); missed opportunity
- George Holani rec yds: blank, receiving yards swing too much week to week — rec yds 12 (would-be 10, would hit); missed opportunity
- George Holani rush+rec yds: blank, components too volatile — rush+rec yds 23 (would-be 25, would miss); justified (volatile result)
- Velus Jones Jr.: blank, only 1 game in his current SEA role, no reliable sample — rush att 5 (would-be 4, would hit); rush yds 8 (would-be 15, would miss); receptions 0 (would-be 0, would hit); rec yds 0 (would-be 5, would miss); missed opportunity
- Rashid Shaheed rush+rec yds: blank, occasional carries make it less stable than rec yds — rush+rec yds 1 (no model number); no model number (blank by necessity)
- Tory Horton: blank, minor role (about 0.9 catches, 12 yds projected), too thin to call — receptions 0 (would-be 1, would miss); rec yds 0 (would-be 10, would miss); justified (volatile result)
- Brady Russell: blank, minor role (about 0.6 catches, 5 yds projected), too thin to call — receptions 0 (would-be 1, would miss); rec yds 0 (would-be 5, would miss); justified (volatile result)

## Hit rates by category (blanks not counted; no DNPs in this game)
| Category | KC@SEA floor | KC@SEA median |
|---|---|---|
| Pass attempts | 2/2 | 1/2 |
| Completions | 2/2 | 0/2 |
| Pass yards | 2/2 | 1/2 |
| Pass TDs | 1/2 | 1/2 |
| Interceptions | 2/2 | 2/2 |
| Rush attempts | 3/3 (100%) | 2/3 (67%) |
| Rush yards | 2/3 (67%) | 1/3 (33%) |
| Receptions | 11/12 (92%) | 8/12 (67%) |
| Receiving yards | 5/8 (62%) | 4/8 (50%) |
| Rush+rec yards | 4/6 (67%) | 3/6 (50%) |
| Team points | 1/2 | 0/2 |
| Team FGs | 2/2 | 2/2 |
| Team sacks | 1/2 | 0/2 |
| Team total yards | 1/2 | 1/2 |
| Winner | 1/1 | 1/1 |
| Spread, direction (James default) | 1/1 | 1/1 |
| Spread, within 7 | 0/1 | 0/1 |
| Total, at-or-above (James default) | 0/1 | 0/1 |
| Total, within 7 | 0/1 | 0/1 |
| Quarter leaders | 2/4 (50%) | 2/4 (50%) |
| Half leaders | 2/2 | 2/2 |
| Halftime/full-time | 1/1 | 1/1 |
| Yes/no props (BTTS, every-qtr, OT, D/ST TD) | 4/4 (100%) | 4/4 (100%) |
| First TD team | 0/1 | 0/1 |
| First TD scorer | 0/1 | 0/1 |
| Anytime TD | 1/2 | 1/2 |
| Most rush/rec yds | 1/2 | 1/2 |
| **Player stat lines** | 34/42 (81%) | 23/42 (55%) |
| **Team stat lines** | 5/8 (62%) | 3/8 (38%) |
| **Game picks incl. spread + total (direction)** | 13/20 (65%) | 13/20 (65%) |
| **All graded lines (spread/total by direction)** | 52/70 (74%) | 39/70 (56%) |
| **All graded lines (spread/total within 7)** | 51/70 (73%) | 38/70 (54%) |

## What was missed, and why
1. **Total 47 vs 23 (off by 24), and KC points 12 floor / 23 median vs 3. Main causes: script, KC efficiency, and drive count.**
   - KC reached the red zone **zero** times, went 3-11 on 3rd down and averaged 4.3 yds per play.
   - Seattle had 35:51 of possession and 11-16 on 3rd down, which cut the game to 16 drives against the 23.4 the model assumed.
   - Randomness made it worse. Butker went 1 of 3, which took away about 6 KC points. Darnold's end-zone INT took away at least 3 SEA points. SEA went 0-for-3 on red-zone TDs and scored both TDs from outside the 20.
   - **Rule implicated:** drives per game is a flat team average, as in the PIT@NO review. Nothing adjusts it for a ball-control opponent. The KC pts/drive base (2.23) came from a KC offense that hadn't faced the SEA defense; the opponent D term was dropped per backtest R17.
2. **KC sacks 3 floor / 4 median vs 0. Volume and script.**
   - Seattle led all night and ran 41 times against 28 passes, so KC had few chances to rush the passer, and Darnold was never sacked.
   - A floor of 3 sacks was aggressive for a team whose opponent was projected to lead.
3. **Walker 36 rush yds vs 40 floor / 80 median; most rushing yds Walker (78%) vs E. Wilson 100. Efficiency.**
   - Walker got 14 carries, above his floor of 8, but averaged only 2.6 yds per carry. KC as a team ran 16 times.
   - Charbonnet was ruled out, and the model correctly moved his role to E. Wilson. Wilson cleared every rushing line (24 carries, 100 yds) but was never named for most rushing yds.
4. **Worthy 3 catches / 11 yds (floor 20, median 45), Royals 0 catches, Shaheed 2 catches for 1 yd. Efficiency and randomness.**
   - Worthy turned 6 targets into 11 yds while playing WR1 with Rice out. Royals got 2 targets, and one of them was the INT.
   - Mahomes cleared his attempt line (33 vs 24 floor / 33 median) and finished with 165 yds (above the 125 floor, below the 215 median). The volume was there; yds per pass (4.8) was not.
5. **Mahomes 1 pass TD vs 0. Efficiency (no red-zone trips).** KC had a 1-TD floor and scored no touchdowns at all.
6. **Picks:**
   - First TD team (KC) and first TD scorer (Walker) were wrong; KC never scored a TD.
   - Walker anytime TD missed.
   - Q1 (0-0) and Q3 (3-3) were ties, which count as misses.
   - Spread within 7 missed by 16.2.
7. **What went right:** winner and margin direction (SEA by 17); every half pick and HT/FT; all 4 yes/no props; Smith-Njigba most receiving yds and anytime TD (9 catches, 150 yds).
   - Every SEA receiving line except Shaheed's yds hit at the floor.
   - Mahomes, Kelce and Gray volume all hit at the floor.

**Median-view misses on top of the floor misses (13):**
- **Close misses of 1–2 under:** Mahomes completions 19 vs 21; Walker carries 14 vs 17; Kelce rec yds and rush+rec 44 vs 45 (each 1 yd short); Worthy 3 vs 4 catches; Darnold completions 20 vs 21; E. Wilson 1 vs 2 catches; Holani 1 vs 2 catches; SEA sacks 1 vs 2.
- **Further under:** Mahomes 165 vs 215 pass yds; Darnold attempts 28 vs 34; SEA points 20 vs 24; Holani 11 vs 15 rush yds.
- **Cause:** most of these are about the size of a median's normal spread. Darnold's low attempt count comes from the script: SEA ran 41 times while it led.

## Would you have lost on this game?
- **Winner, margin and total (James's rule):**
  - Winner: right.
  - Margin direction: right (SEA by 17 vs 0.8).
  - Margin within 7: wrong (off by 16.2).
  - Total: wrong both ways (23 vs 47).
  - **So 2 of 3 by direction, or 1 of 3 with the margin judged within 7.** If the call needed winner, margin and total all right, **yes, it lost, on the total.**
- **Across all lines:**

| View | All graded lines | Stat lines | Picks incl. spread and total |
|---|---|---|---|
| Floor (published) | **52/70, 74%** | 39/50, 78% | 13/20, 65% |
| Median | **39/70, 56%** | 26/50, 52% | 13/20, 65% |

  - Counted as a parlay (every line must hit), both views lose: 18 misses at the floor and 31 at the median.
  - Counted as separate picks, the floor view is clearly above a coin flip and the median view only just.
  - **Caveat:** the floors were set low on purpose so they would usually hit. A 74% hit rate at the floors measures calibration, not edge, and shouldn't be read as money won.
- **Bottom line:** the model picked the right side but badly misjudged the kind of game this was (a projected 24-23 shootout that ended 20-3). The total and KC's offence were the big misses.

## The 4 PM games (DEN@ARI, GB@DET, LA@LV): graded the same way
None of these were in week7_tracking.csv before this run. All three ESPN events (401873019/20/21) are Final.

- **Version note:** week7/FINAL_LATE.md (15:05) says "All numbers are medians" and showed James the median values, for example Denver 21 pts. week7/THRESHOLDS.md (identical to week7_build_late, 15:02) holds the conservative floors.
  - So for the late games, the **median view is what the chat message showed**, and the floor view is what THRESHOLDS.md published.
  - Medians are from week7_build_late/PUBLISHED_MEDIANS.md (39/44/51 substitutions). The snf build's copy has different late numbers and was not used.
- **Finals and game picks:**

| Game | Final | Winner | Margin, direction | Margin, within 7 | Total, at-or-above | Total, within 7 |
|---|---|---|---|---|---|---|
| DEN@ARI | DEN 30-16 | HIT | HIT (14 vs 2.0) | miss | HIT (46 vs 39) | HIT |
| GB@DET | DET 20-17 | HIT | miss (3 vs 9.7) | HIT | miss (37 vs 55) | miss |
| LA@LV | LA 35-21 | miss (model had LV by 6.3) | miss | miss | HIT (56 vs 47) | miss |

| Category | DEN@ARI floor | DEN@ARI median | GB@DET floor | GB@DET median | LA@LV floor | LA@LV median | Late 3 games floor | Late 3 games median |
|---|---|---|---|---|---|---|---|---|
| Pass attempts | 2/2 | 1/2 | 2/2 | 1/2 | 1/2 | 1/2 | 5/6 (83%) | 3/6 (50%) |
| Completions | 2/2 | 1/2 | 2/2 | 1/2 | 2/2 | 1/2 | 6/6 (100%) | 3/6 (50%) |
| Pass yards | 2/2 | 2/2 | 2/2 | 1/2 | 1/2 | 1/2 | 5/6 (83%) | 4/6 (67%) |
| Pass TDs | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 | 2/2 | 6/6 (100%) | 5/6 (83%) |
| Interceptions | 2/2 | 1/2 | 2/2 | 2/2 | 2/2 | 1/2 | 6/6 (100%) | 4/6 (67%) |
| Rush attempts | 1/1 | 0/1 | 2/2 | 2/2 | 3/3 (100%) | 2/3 (67%) | 6/6 (100%) | 4/6 (67%) |
| Rush yards | 1/1 | 0/1 | 2/2 | 2/2 | 2/3 (67%) | 2/3 (67%) | 5/6 (83%) | 4/6 (67%) |
| Receptions | 9/10 (90%) | 7/10 (70%) | 8/10 (80%) | 7/10 (70%) | 10/12 (83%) | 8/12 (67%) | 27/32 (84%) | 22/32 (69%) |
| Receiving yards | 7/8 (88%) | 6/8 (75%) | 6/8 (75%) | 2/8 (25%) | 10/11 (91%) | 3/11 (27%) | 23/27 (85%) | 11/27 (41%) |
| Rush+rec yards | 3/5 (60%) | 3/5 (60%) | 5/7 (71%) | 3/7 (43%) | 7/8 (88%) | 4/8 (50%) | 15/20 (75%) | 10/20 (50%) |
| Team points | 2/2 | 1/2 | 2/2 | 0/2 | 2/2 | 1/2 | 6/6 (100%) | 2/6 (33%) |
| Team FGs | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 6/6 (100%) | 5/6 (83%) |
| Team sacks | 2/2 | 1/2 | 2/2 | 0/2 | 2/2 | 1/2 | 6/6 (100%) | 2/6 (33%) |
| Team total yards | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 | 2/2 | 6/6 (100%) | 5/6 (83%) |
| Winner | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 | 0/1 | 2/3 (67%) | 2/3 (67%) |
| Spread, direction (James default) | 1/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1/3 (33%) | 1/3 (33%) |
| Spread, within 7 | 0/1 | 0/1 | 1/1 | 1/1 | 0/1 | 0/1 | 1/3 (33%) | 1/3 (33%) |
| Total, at-or-above (James default) | 1/1 | 1/1 | 0/1 | 0/1 | 1/1 | 1/1 | 2/3 (67%) | 2/3 (67%) |
| Total, within 7 | 1/1 | 1/1 | 0/1 | 0/1 | 0/1 | 0/1 | 1/3 (33%) | 1/3 (33%) |
| Quarter leaders | 3/4 (75%) | 3/4 (75%) | 1/4 (25%) | 1/4 (25%) | 1/4 (25%) | 1/4 (25%) | 5/12 (42%) | 5/12 (42%) |
| Half leaders | 2/2 | 2/2 | 1/2 | 1/2 | 1/2 | 1/2 | 4/6 (67%) | 4/6 (67%) |
| Halftime/full-time | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 | 0/1 | 2/3 (67%) | 2/3 (67%) |
| Yes/no props (BTTS, every-qtr, OT, D/ST TD) | 4/4 (100%) | 4/4 (100%) | 4/4 (100%) | 4/4 (100%) | 4/4 (100%) | 4/4 (100%) | 12/12 (100%) | 12/12 (100%) |
| First TD team | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 3/3 (100%) | 3/3 (100%) |
| First TD scorer | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/3 (0%) | 0/3 (0%) |
| Anytime TD | — | — | 0/3 (0%) | 0/3 (0%) | 2/3 (67%) | 2/3 (67%) | 2/6 (33%) | 2/6 (33%) |
| Most rush/rec yds | 1/2 | 1/2 | 1/2 | 1/2 | 0/2 | 0/2 | 2/6 (33%) | 2/6 (33%) |
| **Player stat lines** | 31/35 (89%) | 23/35 (66%) | 33/39 (85%) | 22/39 (56%) | 40/47 (85%) | 25/47 (53%) | 104/121 (86%) | 70/121 (58%) |
| **Team stat lines** | 8/8 (100%) | 6/8 (75%) | 8/8 (100%) | 3/8 (38%) | 8/8 (100%) | 5/8 (62%) | 24/24 (100%) | 14/24 (58%) |
| **Game picks incl. spread + total (direction)** | 15/18 (83%) | 15/18 (83%) | 10/21 (48%) | 10/21 (48%) | 10/21 (48%) | 10/21 (48%) | 35/60 (58%) | 35/60 (58%) |
| **All graded lines (spread/total by direction)** | 54/61 (89%) | 44/61 (72%) | 51/68 (75%) | 35/68 (51%) | 58/76 (76%) | 40/76 (53%) | 163/205 (80%) | 119/205 (58%) |
| **All graded lines (spread/total within 7)** | 53/61 (87%) | 43/61 (70%) | 52/68 (76%) | 36/68 (53%) | 57/76 (75%) | 39/76 (51%) | 162/205 (79%) | 118/205 (58%) |

- **Floor-view stat misses:**
  - DEN@ARI (4): Dobbins receptions 0 vs 1; Dobbins rush+rec 23 vs 25; Bourne rec yds 9 vs 10 and rush+rec 9 vs 15.
  - GB@DET (6): Golden rec yds 39 vs 40 and rush+rec 39 vs 60; LaPorta 1 catch / 18 yds, under all 3 lines; Vaki 0 catches.
  - LA@LV (7): Stafford 29 att vs 34 and 195 yds vs 215; Kyren Williams receptions 2 vs 3; Higbee 14 rec yds vs 15 and rush+rec 14 vs 25; Jeanty 15 rush yds vs 25; Washington 0 catches.
- **Biggest pick misses:**
  - GB@DET total, 37 vs 55: four quarters and the second half were tied, and Gibbs and St. Brown both went without a TD.
  - LA@LV: wrong winner. The model had LV by 6.3; LA won by 14.
  - First TD scorer was 0/3 across the late games.

## Tracking
- **Backup:** backtest/w7_snf/week7_tracking.csv.bak_pre_append_20261026 (374 data rows).
- **Appended:** 157 floor/published rows, run label "2026-10-26 08:47 ET SNF+late review (conservative published version)", source "ESPN summary box score", ver post_inactives.
  - Rows per game: KC@SEA 41, DEN@ARI 35, GB@DET 37, LA@LV 44.
  - The file now has 531 data rows, all 11 columns, with the header unchanged.
  - As in earlier appends, only the tracked categories are written (no TD, INT, FG or rush+rec rows). Their hits match lines.csv.
- **Not yet graded:** DAL@PHI (MNF, tonight).
