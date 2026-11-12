# Week 7 review — Pittsburgh Steelers at New Orleans Saints (Paris, Sun Oct 25 2026, 9:30 AM ET)
Built Sun Oct 25 2026, ~12:37–12:45 PM ET. Scored after the game. **No model change.** gen.py, volume.py, thresholds.py, model_flags.json and the root pickles were not touched. Nothing in week7/ was rewritten, and run.sh was not run.

**Actuals:** ESPN summary API, event 401873011 (status Final), cached at backtest/w7pitno/espn/401873011.json (fetched 12:37 PM ET).
- **nflverse cross-check: not available yet.** play_by_play_2026.csv.gz was last modified 9:43 AM ET Oct 25 (13:43 UTC). Its only week-7 game is 2026_07_NE_CHI; PIT@NO is not in it.
- **Substitute check:** I used ESPN's own play-by-play text instead. The scoring plays sum to 16–10. Warren's 18 carries for 101 yds, Dowdle's 9 for 41 and Dowdle's 6 catches for 45 match the box play by play. Olave's 6th catch is the 14-yd completion overturned on NO's challenge (Q4 7:04). Bernard's and Kamara's yards match once penalty-nullified yardage is counted the box-score way.
- **To do:** re-check against nflverse once the nightly file includes the game.

**Version scored:** the PIT@NO block of the 8:13 AM ET Oct 25 post-inactives build, from audit_bak/window_20261025_113816/THRESHOLDS.md.
- The script asserts that this block is identical to the current week7/THRESHOLDS.md. The 11:39 rebuild did not change it.
- Would-be numbers for blanks come from the 8:13 snapshot audit_bak/window_20261025_113816/PIT_at_NO.md (identical to week7/PIT_at_NO.md, mtime 08:13).
- I did NOT use root VP.pkl for those numbers. It is the 11:39 rebuild, and it had already dropped CJ Donaldson and re-split NO's carries after his in-game shoulder injury. For example, it has Kendre Miller at 12.9 rush att, while the scored build had 10.6.

**Rule (James's, grading.py `regrade(R,'james')`):**
- Stat and team lines are a HIT if actual ≥ projected.
- Picks are right or wrong.
- Spread and total are graded against our own numbers only, two ways: within ±7, and at-or-above/direction. No market lines.
- Longest and PPR lines are not graded.
- Blanks and DNPs are not counted.

Script: backtest/review_w7pitno.py. It reuses full_review_w6 / final_review_w6 unchanged and writes w7pitno/lines.csv and w7pitno/res.pkl.

## Game facts
- **Final:** Pittsburgh 16, New Orleans 10.
  - By quarter: PIT 3-10-3-0, NO 0-10-0-0.
  - Half-time PIT 13-10. No OT.
- **Scoring:**
  - Q1 10:51 PIT FG 28 (Boswell)
  - Q2 10:17 NO FG 38 (Carlson)
  - Q2 6:45 PIT Darnell Washington 4-yd pass from Rodgers (first TD)
  - Q2 1:45 NO Devaughn Vele 1-yd pass from Shough
  - Q2 0:00 PIT FG 47
  - Q3 0:14 PIT FG 39
- **Team box:**
  - **PIT:** 343 yds on 63 plays (30 rushes for 148; 19/30 passing for 212, sacked 3-17). 0 turnovers. Red zone 1-4. 7 drives. TOP 32:03.
  - **NO:** 281 yds on 57 plays (17 rushes for 18, 1.1 a carry; 30/38 for 278, sacked 2-15). 1 INT (at the PIT 11). Red zone 1-3. 1 missed FG. 6 drives. TOP 27:57.
- **CJ Donaldson (NO RB):** ruled out in-game with a shoulder injury (ESPN injury note, 11:19 AM ET). He has no stats in the box, so his 2 published lines are ungraded (dnp).

## Game lines
| Line | Projected | Actual | Result |
|---|---|---|---|
| Winner | Pittsburgh | Pittsburgh by 6 | HIT |
| Spread (margin), within ±7 | PIT by 0.2 | PIT by 6 | HIT (off by 5.8) |
| Spread (margin), at-or-above | PIT by 0.2 | PIT by 6 | HIT |
| Total points, within ±7 | 46 | 26 | miss (off by 20) |
| Total points, at-or-above | 46 | 26 | miss |
| 1st-half leader | even (0.0) | PIT by 3 (13-10) | miss |
| 2nd-half leader | even (0.1) | PIT 3-0 | miss |
| 1st-quarter leader | "New Orleans by 0.0" | PIT 3-0 | miss |
| 2nd-quarter leader | even (0.1) | tied 10-10 | HIT |
| 3rd-quarter leader | even (0.0) | PIT 3-0 | miss |
| 4th-quarter leader | even (0.1) | tied 0-0 | HIT |
| Half-time/full-time | PIT / PIT | PIT / PIT | HIT |
| Both teams score | yes (99%) | yes | HIT |
| Both score every quarter | no (4% yes) | no | HIT |
| Overtime | no (4% yes) | no | HIT |
| Def/ST TD | no (21% yes) | no | HIT |
| First team to score a TD | Pittsburgh (55%) | Pittsburgh | HIT |
| First TD scorer | Jaylen Warren (18%) | Darnell Washington (passing TD) | miss |
| Most rushing yds | Jaylen Warren (71%) | Warren 101 | HIT |
| Most receiving yds | blank (top: Olave at 30%) | Kamara and Barion Brown tied at 57; Olave 56 | blank justified (Olave did not lead) |

## Pittsburgh — projection vs actual
| Line | Projected | Actual | Result |
|---|---|---|---|
| Pittsburgh team points | 23 | 16 | miss |
| Pittsburgh team FGs | 2 | 3 | HIT |
| Pittsburgh team sacks | 3 | 2 | miss |
| Pittsburgh team total yards | 305 | 343 | HIT |
| Aaron Rodgers pass att | 36 | 30 | miss |
| Aaron Rodgers completions | 22 | 19 | miss |
| Aaron Rodgers pass yds | 205 | 212 | HIT |
| Aaron Rodgers pass TDs | 2 | 1 | miss |
| Aaron Rodgers INT | 1 | 0 | miss |
| Jaylen Warren rush att | 13 | 18 | HIT |
| Jaylen Warren rush yds | 65 | 101 | HIT |
| Jaylen Warren receptions | 4 | 3 | miss |
| Jaylen Warren rec yds | 35 | 36 | HIT |
| Jaylen Warren rush+rec yds | 90 | 137 | HIT |
| Rico Dowdle rush att | 7 | 9 | HIT |
| Rico Dowdle rush yds | 25 | 41 | HIT |
| Rico Dowdle receptions | 2 | 6 | HIT |
| Rico Dowdle rec yds | 10 | 45 | HIT |
| Rico Dowdle rush+rec yds | 35 | 86 | HIT |
| DK Metcalf receptions | 4 | 2 | miss |
| DK Metcalf rec yds | 50 | 56 | HIT |
| DK Metcalf rush+rec yds | 50 | 56 | HIT |
| Germie Bernard receptions | 4 | 3 | miss |
| Germie Bernard rec yds | 45 | 27 | miss |
| Germie Bernard rush+rec yds | 45 | 27 | miss |
| Pat Freiermuth receptions | 4 | 2 | miss |
| Pat Freiermuth rec yds | 30 | 20 | miss |
| Pat Freiermuth rush+rec yds: blank, occasional carries make it less stable than rec yds | — | rush+rec yds 20 (no model number) | blank: no model number (blank by necessity) |
| Darnell Washington receptions | 3 | 1 | miss |
| Darnell Washington rec yds | 25 | 4 | miss |
| Darnell Washington rush+rec yds | 25 | 4 | miss |
| Jaylen Warren anytime TD (55%) | yes | no TD | miss |

## New Orleans — projection vs actual
| Line | Projected | Actual | Result |
|---|---|---|---|
| New Orleans team points | 23 | 10 | miss |
| New Orleans team FGs | 2 | 1 | miss |
| New Orleans team sacks | 4 | 3 | miss |
| New Orleans team total yards | 280 | 281 | HIT |
| Tyler Shough pass att | 37 | 38 | HIT |
| Tyler Shough completions | 23 | 30 | HIT |
| Tyler Shough pass yds | 180 | 278 | HIT |
| Tyler Shough pass TD | 1 | 1 | HIT |
| Tyler Shough INTs | 2 | 1 | miss |
| Tyler Shough rush att | 4 | 3 | miss |
| Tyler Shough rush yds | 20 | 7 | miss |
| Kendre Miller rush att / rush yds: blank, NO projected to trail and lean on the pass, carries too volatile | — | rush att 8 (would-be 11, would miss); rush yds 6 (would-be 35, would miss) | blank: justified (volatile result) |
| Kendre Miller reception | 1 | 3 | HIT |
| Kendre Miller rec yds | 5 | 22 | HIT |
| Kendre Miller rush+rec yds: blank, components too volatile | — | rush+rec yds 28 (would-be 40, would miss) | blank: justified (volatile result) |
| Alvin Kamara rush att | 7 | 6 | miss |
| Alvin Kamara rush yds | 25 | 5 | miss |
| Alvin Kamara receptions | 3 | 7 | HIT |
| Alvin Kamara rec yds | 15 | 57 | HIT |
| Alvin Kamara rush+rec yds | 35 | 62 | HIT |
| CJ Donaldson 1 reception | — | did not play | dnp: not graded |
| CJ Donaldson 5 rec yds | — | did not play | dnp: not graded |
| Chris Olave receptions | 5 | 6 | HIT |
| Chris Olave rec yds | 50 | 56 | HIT |
| Chris Olave rush+rec yds | 50 | 56 | HIT |
| Devaughn Vele receptions | 4 | 5 | HIT |
| Devaughn Vele rec yds | 30 | 54 | HIT |
| Devaughn Vele rush+rec yds | 30 | 54 | HIT |
| Juwan Johnson receptions | 4 | 1 | miss |
| Juwan Johnson rec yds | 25 | 7 | miss |
| Juwan Johnson rush+rec yds | 25 | 7 | miss |
| Bryce Lance reception | 1 | 2 | HIT |
| Bryce Lance rec yds | 15 | 12 | miss |
| Noah Fant reception | 1 | 2 | HIT |
| Noah Fant rec yds | 10 | 11 | HIT |
| Barion Brown: blank, minor role (about 0.8 catches, 10 yds projected), too thin to call | — | receptions 3 (would-be 1, would hit); rec yds 57 (would-be 10, would hit) | blank: missed opportunity |
| Oscar Delp: blank, minor role (about 0.6 catches, 5 yds projected), too thin to call | — | receptions 1 (would-be 1, would hit); rec yds 2 (would-be 5, would miss) | blank: justified (volatile result) |

## Hit rates by category (James's rule; blanks and DNPs not counted)
| Category | PIT@NO | Backtest W6 + W7 TNF (uncalibrated, CATEGORY_HIT_RATES.md) |
|---|---|---|
| Pass attempts | 1/2 | 16/24 (67%) |
| Completions | 1/2 | 17/24 (71%) |
| Pass yards | 2/2 | 19/24 (79%) |
| Pass TDs | 1/2 | 16/24 (67%) |
| Interceptions | 0/2 | 18/24 (75%) |
| Rush attempts | 2/4 | 14/41 (34%) |
| Rush yards | 2/4 | 15/45 (33%) |
| Receptions | 7/13 (54%) | 74/130 (57%) |
| Receiving yards | 8/13 (62%) | 49/105 (47%) |
| Rush+rec yards | 6/9 (67%) | 21/40 (52%) |
| Team points | 0/2 | 14/28 (50%) |
| Team FGs | 1/2 | 21/28 (75%) |
| Team sacks | 0/2 | 19/28 (68%) |
| Team total yards | 2/2 | 16/28 (57%) |
| Winner | 1/1 | 8/14 (57%) |
| Spread within ±7 / at-or-above | 1/1 / 1/1 | 9/14 (64%) / 7/14 (50%) |
| Total within ±7 / at-or-above | 0/1 / 0/1 | 5/14 (36%) / 7/14 (50%) |
| Quarter leaders | 2/4 | 9/20 (45%) |
| Half leaders | 0/2 | 8/16 (50%) |
| Halftime/full-time | 1/1 | 7/14 (50%) |
| Yes/no props (BTTS, every-quarter, OT, D/ST TD) | 4/4 | 54/56 (96%) |
| First TD team | 1/1 | 8/14 (57%) |
| First TD scorer | 0/1 | 2/14 (14%) |
| Anytime TD | 0/1 | 13/23 (57%) |
| Most rush/rec yds | 1/1 (rec yds blank) | 11/27 (41%) |
| **Player stat lines** | **30/53 (57%)** | 259/481 (54%) |
| **Team stat lines** | **3/8 (38%)** | 70/112 (62%) |
| **Game picks, incl. margin and total** | **11/18 (61%)** | — |
| **All graded lines** | **44/79 (56%)**, the same either way for spread/total | 463/819 (57%) |

Blanks: 6 in total.
- **Missed opportunity (1):** Barion Brown. The would-be lines were 1 catch / 10 yds; he had 3 catches for 57.
- **Justified (4):** most receiving yds; Kendre Miller rush att/yds (would-be 11 att / 35 yds vs actual 8 / 6); Kendre Miller rush+rec (would-be 40 vs 28); Oscar Delp (would-be 1 catch / 5 yds vs 1 / 2).
- **No model number (1):** Freiermuth rush+rec. He had 20, with no carries.

## Biggest misses — root cause
1. **Total 46 vs 26 (−20) and both team-points lines (23/23 vs 16/10). Main cause: game flow and randomness (drive count plus red-zone finishing). Efficiency was not the problem.**
   - The model assumed about 11.8 drives per team, roughly 23.6 in total. The game had only 13 (PIT 7, NO 6).
   - Plays were normal: PIT 63, against a projected 63.1. The drives were simply very long: 9 of 13 went 8 or more plays, three took 7+ minutes, and there were no PIT turnovers.
   - Points per drive were close to the model: PIT 16 on 7 drives (2.29) vs the 1.89 assumed; NO 10 on 6 (1.67) vs 2.11.
   - PIT went 1-of-4 in the red zone, settling for 3 FGs. NO threw an INT at the PIT 11 and missed a FG.
   - **Rule implicated:** the drives-per-game input. It is a team average, with no game-level adjustment for two long-drive, low-turnover offenses. It is not something the new score_model fixes.
2. **NO rushing (Kamara 6 att / 5 yds vs 7 / 25; Shough 3 / 7 vs 4 / 20). Efficiency collapse, plus an in-game injury.**
   - NO ran 17 times for 18 yds. Carries went Miller 8, Kamara 6, Shough 3. Donaldson, projected at about 4 carries, left early.
   - Kamara's 6 carries were close to his volume; his 0.8 yds per carry was the miss.
   - **Rule implicated:** "no opponent YPC factor" (backtest R17). One game is not evidence to bring it back.
3. **PIT tight ends and WR2 (Freiermuth 2/20, Washington 1/4, Bernard 3/27, all short). Volume and script.**
   - PIT led for most of the game and ran 30 times, so Rodgers threw only 30 passes against 36 projected.
   - Targets went to the backs (Dowdle 6, Warren 4) and to Brandon Smith (2 targets, 24 yds, not listed). Washington got 1 target, which was the TD.
   - **Rule implicated:** the leading-script pass-rate shift. It runs at half strength (lead_k 0.5) and moved Rodgers by only −0.001. PIT's lead was small, so the half-strength shift barely registered.
4. **Shough 278 pass yds and 30 completions (both hits, but 98 yds over). Efficiency and role.**
   - He completed 79% (30/38). NO used the backs as receivers (Kamara 7 targets / 7 catches / 57 yds; Miller 5 targets / 3 / 22). Barion Brown added a 49-yd catch. Juwan Johnson got only 3 targets.
   - These count as hits under at-or-above, but the pass yds and Kamara rec yds numbers were well short of what happened.
5. **INT lines missed on both QBs (Rodgers 1 vs 0; Shough 2 vs 1). A model issue worth testing.**
   - The published Poisson rates were λ = 1.54 (Rodgers) and 1.79 (Shough).
   - Both QBs had 5 INTs in 6 games in 2026 (0.83 per game, from nflverse pbp weeks 1–6), and the 2026 league rate is 0.70 per team-game. The rates used were about twice their own.
   - A line of 2 INTs needs at least 2 to hit, so the inflated λ turns a usually reliable category into misses. INT hit rate was 82% in W6 and 75% after TNF.
   - **Rules implicated:** the INT λ adjustments tagged "3.4 / 9.2" in the PIT_at_NO.md rows.
6. **First TD scorer, Warren (an RB) picked; actual Washington (a TE, passing TD).** This is the same pattern as Week 6, where 12 of 13 picks were RBs and 11 of 13 actual first TDs were passing.
7. **Team sacks (PIT 3 vs 2; NO 4 vs 3).** Each was one short. A 4-sack line for NO is high. I'd treat this as noise for now.

## Rules checked
- **Calibration (rush att ×.95, rush yds ×.91, receptions ×.94, rec yds ×.94; live since the Oct 24 publish).**
  - The PIT_at_NO.md rows show the uncalibrated medians, so I re-graded those 34 calibrated player lines without calibration: **0 grades change.**
  - Several published numbers were rounded down by calibration: Warren rush yds 70→65, Dowdle rush yds 30→25, Dowdle rec yds 15→10, Olave 55→50 rec yds and 6→5 catches, Vele rec yds 35→30, Freiermuth rec yds 35→30, Washington rec yds 30→25, Lance and Fant catches 2→1. Every one of them ended up on the same side of the actual. Neutral in this game.
  - Rush+rec lines were not recomputed separately.
- **score_model: points-per-drive shrink k=8 plus TO term ×0.9 (live today).**
  - It moved PIT's points per drive from about 1.93 to 1.89 and NO's from about 2.09 to 2.11. The TO term moved from about +0.1/−0.33 to +0.1/−0.3.
  - My rough reconstruction from the printed inputs, NOT a re-run: without the change the projection would have been about PIT 23.8 – NO 22.8 (margin PIT by about 1.0, total about 46.6).
  - Winner, margin (both ways), total, and team points grade the same either way.
  - The only possible effect is on the "even" half and quarter picks. Those print a team only when the simulated margin is 0.5 or more. A margin of about 1.0 could have put the 1st or 2nd half at PIT by 0.5 or more, and both of those would have hit. That is not verifiable without a re-run, which I did not do.
  - It was neutral to slightly negative here. One game says nothing about its backtest gain (winners 47→50).
- **Display bugs found (cosmetic, not applied):**
  - The score derivation text still says "0.3x(off − lg)" while the number uses the games/(games+8) shrink.
  - The 1st-quarter line prints "New Orleans by 0.0" where every other period prints "even (projected margin …)". thresholds.py `lead()` uses the dog branch for any negative value, unlike `_lead()`.

## Consistent with the backtests?
Yes.
- **Overall:** 44/79 (56%), against 57% in the W6 + TNF backtest and the .573 calibrated James rate.
- **Player stat lines:** 57% vs 54%.
- **Team lines:** 3/8 here, low, mainly because of the 13-drive game. Team total yards went 2/2.
- **Period-leader "even" picks:** 2/6. They can only hit on a tied period, which is a known weak spot (45–50% in backtests).
- **First TD scorer:** missed, in line with 14%.
- **Rush lines:** 4/8 here, better than the 33–34% backtest rate. Half of that came from PIT's run-heavy script.
- **Biggest error:** the total, which is a variance outcome. The pre-game confidence was low, both scripts were shown, and the variance analysis says about 84% of error is single-game noise.

## Candidate fixes (for later backtesting; NOT applied)
1. **INT λ:** cap the published λ at the QB's shrunk season INT rate, or remove the 3.4/9.2 uplift. Then backtest the INT hit rate and log-score for weeks 2–7.
2. **Game-level drive count:** project drives from both teams' plays per drive and seconds per play, not a flat team average. Test the total ±7 and direction rates.
3. **Period picks:** always pick the favoured side, instead of "even", for half and quarter leaders when the margin is below 0.5. Alternatively, leave those as blanks. Backtest against the 45–50% rates.
4. **First TD scorer:** weight passing TDs (TE/WR red-zone targets) by the team's 2026 pass-TD share. This repeats the Week 6 note; the IMPROVE cand 2 base-rate model was rejected on log-prob, so a narrower version is needed.
5. **Leading-script pass-rate shift:** test a magnitude that scales with the projected lead (here it was −0.001), in addition to the lead_k 0.5 sweep already done.
6. **RB receiving role:** add a pass-catching-back target share for trailing scripts (Kamara 7 targets and 7 catches vs 3 catches projected).
7. **Display (no model effect):** update the ppd label text, and make the 1st-quarter "by 0.0" wording consistent.

## Outputs
- w7pitno/lines.csv (all 87 lines with verdicts)
- w7pitno/res.pkl
- w7pitno/espn/401873011.json
- week7_tracking.csv rows appended (run "2026-10-25 12:40 ET", game PIT@NO, same schema incl. hit_james; categories are the LOG-tolerance categories plus winner, as for NE@CHI)
- LOG.md entry
