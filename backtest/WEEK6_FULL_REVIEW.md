# Week 6 full review — every published projection, line by line
Built Mon Oct 19 2026, 3:55 AM ET. Scored against ESPN box scores (site.api.espn.com summary endpoint; the same cached files as backtest/week6_tracking.md, Dallas Cowboys at Green Bay Packers pulled 3:53 AM ET). No model changes (the Tuesday review owns that).
**Version scored:** the post-inactives file (week7/THRESHOLDS.md: 11:49 AM ET build, reformatted at 1:05 PM with no number changes) for 11 games. Houston Texans at Jacksonville Jaguars uses the frozen snapshot (backtest/week6_published/THRESHOLDS.md), because it kicked off at 9:30 AM and was dropped from the post-inactives file. Washington Commanders at San Francisco 49ers (MNF) has not been played yet.
**Hit rules:**
- Numeric lines use the fixed tolerances in LOG.md: margin ±7, total ±7, team points ±4, team sacks ±1, team total yards ±40, pass yds ±30, rush/rec yds ±15, pass att ±4, completions ±3, rush att ±3, receptions ±1. Winner = straight-up pick.
- Lines with no LOG.md tolerance are tagged **[provisional tolerance]** and use: team FGs ±1, pass TDs ±1, INTs ±1 (same rule as LOG's Poisson-count team sacks), rush+rec yds ±15, longest reception/rush ±10, fantasy points ±5. They are reported separately from the LOG-tolerance totals.
- Pick lines are hit if the pick was right: winner, 1H/1Q leader ("even" = a pick of a tie), HT/FT (both halves must be right), both teams score, both score every quarter, OT, def/ST TD, first TD team, first TD scorer, most rushing/receiving yards (ties count) and anytime TD.
**Blanks:** each blank lists the actual, plus the model's would-be (unpublished) number from the same build, rounded the way it would have been published. Verdicts:
- **Missed opportunity:** at least half the would-be numbers would have hit.
- **Justified:** the result was volatile and the would-be number would have missed.
- **Blank by necessity:** no model number existed (for example, no games with the team).
Blanks are not counted in the hit totals.
**Did not play:** the player had no stat in the ESPN box score. This can also include players who were active but never touched the ball.

## 9:30 AM ET | Houston Texans at Jacksonville Jaguars
Final: Houston Texans 34, Jacksonville Jaguars 31. Version scored: frozen snapshot.

**Game**
- Winner (straight up): Jacksonville by 1.7, actual Houston Texans by 3, miss
- Winning margin: Jacksonville by 1.7 (margin ±7), actual Houston Texans by 3, hit
- 1st-half leader: Jacksonville by 0.8, actual Houston Texans by 3 (17-14), miss
- 1st-quarter leader: even (projected margin 0.4), actual Houston Texans by 7 (7-0), miss
- Total points: 48, actual 65, miss
- Half-time/full-time leader: Jacksonville / Jacksonville, actual Houston Texans / Houston Texans, miss
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (4% yes), actual no (7-10-14-3 / 0-14-7-10), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: Jacksonville (61%), actual Houston Texans, miss
- First TD scorer: Woody Marks (15%), actual Foster Moreau (passing touchdown, Houston Texans), miss
- Most rushing yards: Bhayshul Tuten (64%), actual Woody Marks 56, miss
- Most receiving yards: Nico Collins (53%), actual Jaylin Noel 107, miss

**Houston Texans**
- Houston 23 team points, actual 34, miss
- Houston 2 team FGs, actual 2, hit [provisional tolerance]
- Houston 2 team sacks, actual 0, miss
- Houston 340 team total yards, actual 426, miss
- C.J. Stroud 37 pass att, actual 34, hit
- C.J. Stroud 24 completions, actual 24, hit
- C.J. Stroud 285 pass yds, actual 312, hit
- C.J. Stroud 2 pass TDs, actual 3, hit [provisional tolerance]
- C.J. Stroud 0 INTs, actual 1, hit [provisional tolerance]
- C.J. Stroud 16.9 fantasy points (PPR), actual 23.0, miss [provisional tolerance]
- Woody Marks rush att / rush yds: blank, HOU projected to trail and lean on the pass, carries too volatile — actual rush att 15 (would-be 14, would hit); rush yds 56 (would-be 50, would hit); missed opportunity
- Woody Marks 2 receptions, actual 2, hit
- Woody Marks rec yds: blank, receiving yards swing too much week to week — actual rec yds 25 (would-be 10, would hit); missed opportunity
- Woody Marks rush+rec yds: blank, components too volatile — actual rush+rec yds 81 (would-be 60, would miss); justified (volatile result)
- Woody Marks longest reception: blank, too few catches projected for a stable longest — actual longest reception 19 (would-be 10, would hit); missed opportunity
- Woody Marks fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 10.1 (would-be 13.7, would hit); missed opportunity
- Dare Ogunbowale: blank, no games with HOU yet, so no usage to project from — actual rush att 0 (would-be 2, would hit); rush yds 0 (would-be 5, would hit); missed opportunity
- Nico Collins 7 receptions, actual 3, miss
- Nico Collins 90 rec yds, actual 74, miss
- Nico Collins 25 longest reception, actual 42, miss [provisional tolerance]
- Nico Collins 18.4 fantasy points (PPR), actual 10.9, miss [provisional tolerance]
- Xavier Hutchinson 3 receptions, actual 2, hit
- Xavier Hutchinson 50 rec yds, actual 10, miss
- Xavier Hutchinson 20 longest reception, actual 5, miss [provisional tolerance]
- Xavier Hutchinson 9.6 fantasy points (PPR), actual 3.0, miss [provisional tolerance]
- Jaylin Noel 3 receptions, actual 4, hit
- Jaylin Noel 45 rec yds, actual 107, miss
- Jaylin Noel 35 longest reception, actual 50, miss [provisional tolerance]
- Jaylin Noel 8.4 fantasy points (PPR), actual 20.7, miss [provisional tolerance]
- Dalton Schultz 4 receptions, actual 4, hit
- Dalton Schultz rec yds: blank, receiving yards swing too much week to week — actual rec yds 33 (would-be 40, would hit); missed opportunity
- Dalton Schultz 20 longest reception, actual 16, hit [provisional tolerance]
- Dalton Schultz 9.4 fantasy points (PPR), actual 7.3, hit [provisional tolerance]
- Kayshon Boutte 3 receptions, actual 2, hit
- Kayshon Boutte 40 rec yds, actual 16, miss
- Kayshon Boutte 20 longest reception, actual 10, hit [provisional tolerance]
- Kayshon Boutte 7.9 fantasy points (PPR), actual 3.6, hit [provisional tolerance]
- Foster Moreau 2 receptions, actual 2, hit
- Foster Moreau 15 rec yds, actual 7, hit
- Foster Moreau longest reception: blank, too few catches projected for a stable longest — actual longest reception 6 (would-be 5, would hit); missed opportunity
- Foster Moreau 4.0 fantasy points (PPR), actual 14.7, miss [provisional tolerance]
- Woody Marks anytime TD (61%), actual no TD, miss

**Jacksonville Jaguars**
- Jacksonville 25 team points, actual 31, miss
- Jacksonville 2 team FGs, actual 1, hit [provisional tolerance]
- Jacksonville 2 team sacks, actual 0, miss
- Jacksonville 290 team total yards, actual 412, miss
- Trevor Lawrence 30 pass att, actual 41, miss
- Trevor Lawrence 19 completions, actual 24, miss
- Trevor Lawrence 205 pass yds, actual 306, miss
- Trevor Lawrence 2 pass TDs, actual 4, miss [provisional tolerance]
- Trevor Lawrence 0 INTs, actual 1, hit [provisional tolerance]
- Trevor Lawrence 14.7 fantasy points (PPR), actual 27.3, miss [provisional tolerance]
- Bhayshul Tuten 15 rush att, actual 12, hit
- Bhayshul Tuten 65 rush yds, actual 39, miss
- Bhayshul Tuten 2 receptions, actual 4, miss
- Bhayshul Tuten 15 rec yds, actual 48, miss
- Bhayshul Tuten 75 rush+rec yds, actual 87, hit [provisional tolerance]
- Bhayshul Tuten longest reception: blank, too few catches projected for a stable longest — actual longest reception 27 (would-be 15, would miss); justified (volatile result)
- Bhayshul Tuten 10 longest rush, actual 5, hit [provisional tolerance]
- Bhayshul Tuten 13.2 fantasy points (PPR), actual 24.7, miss [provisional tolerance]
- Chris Rodriguez Jr. 5 rush att, actual 11, miss
- Chris Rodriguez Jr. 20 rush yds, actual 55, miss
- Chris Rodriguez Jr. receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 0, would hit); rec yds 0 (would-be 0, would hit); missed opportunity
- Chris Rodriguez Jr. 20 rush+rec yds, actual 55, miss [provisional tolerance]
- Chris Rodriguez Jr. longest rush: blank, too few carries projected for a stable longest — actual longest rush 14 (would-be 10, would hit); missed opportunity
- Chris Rodriguez Jr. 3.8 fantasy points (PPR), actual 5.5, hit [provisional tolerance]
- Parker Washington 4 receptions, actual 4, hit
- Parker Washington 55 rec yds, actual 64, hit
- Parker Washington 30 longest reception, actual 27, hit [provisional tolerance]
- Parker Washington 12.1 fantasy points (PPR), actual 10.4, hit [provisional tolerance]
- Brenton Strange 5 receptions, actual 5, hit
- Brenton Strange 50 rec yds, actual 44, hit
- Brenton Strange 25 longest reception, actual 24, hit [provisional tolerance]
- Brenton Strange 12.3 fantasy points (PPR), actual 9.4, hit [provisional tolerance]
- Jakobi Meyers 3 receptions, actual 5, miss
- Jakobi Meyers 35 rec yds, actual 83, miss
- Jakobi Meyers 25 longest reception, actual 28, hit [provisional tolerance]
- Jakobi Meyers 8.6 fantasy points (PPR), actual 13.3, hit [provisional tolerance]
- Josh Cameron 2 receptions, actual 0, miss
- Josh Cameron 20 rec yds, actual 0, miss
- Josh Cameron longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 20, would miss); justified (volatile result)
- Josh Cameron 5.1 fantasy points (PPR), actual 0, miss [provisional tolerance]
- Brian Thomas Jr. 2 receptions, actual 0, miss
- Brian Thomas Jr. 20 rec yds, actual 0, miss
- Brian Thomas Jr. longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 15, would miss); justified (volatile result)
- Brian Thomas Jr. 5.2 fantasy points (PPR), actual 0.0, miss [provisional tolerance]

**Houston Texans at Jacksonville Jaguars: 38/87 hits (44%)** — LOG-tolerance and pick lines 20/55 (36%), provisional-tolerance lines 18/32. Blanks: 13 (4 justified, 9 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | Carolina Panthers at Philadelphia Eagles
Final: Carolina Panthers 25, Philadelphia Eagles 14. Version scored: post-inactives.

**Game**
- Winner (straight up): Carolina by 3.6, actual Carolina Panthers by 11, hit
- Winning margin: Carolina by 3.6 (margin ±7), actual Carolina Panthers by 11, miss
- 1st-half leader: Carolina by 1.9, actual Carolina Panthers by 3 (10-7), hit
- 1st-quarter leader: Carolina by 0.9, actual Carolina Panthers by 3 (3-0), hit
- Total points: 45, actual 39, hit
- Half-time/full-time leader: Carolina / Carolina, actual Carolina Panthers / Carolina Panthers, hit
- Both teams score points: yes (98%), actual yes, hit
- Both teams score in every quarter: no (3% yes), actual no (3-7-3-12 / 0-7-0-7), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (18% yes), actual no, hit
- First team to score a TD: Carolina (54%), actual Carolina Panthers, hit
- First TD scorer: Chuba Hubbard (20%), actual Tommy Tremble (passing touchdown, Carolina Panthers), miss
- Most rushing yards: Chuba Hubbard (100%), actual Chuba Hubbard 120, hit
- Most receiving yards: DeVonta Smith (38%), actual Jalen Coker 97, miss

**Carolina Panthers**
- Carolina 24 team points, actual 25, hit
- Carolina 2 team FGs, actual 2, hit [provisional tolerance]
- Carolina 2 team sacks, actual 3, hit
- Carolina 325 team total yards, actual 399, miss
- Bryce Young 36 pass att, actual 39, hit
- Bryce Young 22 completions, actual 20, hit
- Bryce Young 215 pass yds, actual 281, miss
- Bryce Young 2 pass TDs, actual 2, hit [provisional tolerance]
- Bryce Young 0 INTs, actual 0, hit [provisional tolerance]
- Bryce Young 14.5 fantasy points (PPR), actual 19.8, miss [provisional tolerance]
- Chuba Hubbard 24 rush att, actual 28, miss
- Chuba Hubbard 105 rush yds, actual 120, hit
- Chuba Hubbard 2 receptions, actual 1, hit
- Chuba Hubbard 15 rec yds, actual 1, hit
- Chuba Hubbard 115 rush+rec yds, actual 121, hit [provisional tolerance]
- Chuba Hubbard longest reception: blank, too few catches projected for a stable longest — actual longest reception 1 (would-be 20, would miss); justified (volatile result)
- Chuba Hubbard 15 longest rush, actual 19, hit [provisional tolerance]
- Chuba Hubbard 19.8 fantasy points (PPR), actual 19.1, hit [provisional tolerance]
- Trevor Etienne: blank, no games with CAR yet, so no usage to project from — actual rush att 1 (would-be 2, would hit); rush yds -1 (would-be 10, would hit); missed opportunity
- Tetairoa McMillan 5 receptions, actual 6, hit
- Tetairoa McMillan 80 rec yds, actual 86, hit
- Tetairoa McMillan 25 longest reception, actual 21, hit [provisional tolerance]
- Tetairoa McMillan 16.6 fantasy points (PPR), actual 14.6, hit [provisional tolerance]
- Jalen Coker 5 receptions, actual 6, hit
- Jalen Coker 60 rec yds, actual 97, miss
- Jalen Coker 25 longest reception, actual 32, hit [provisional tolerance]
- Jalen Coker 13.6 fantasy points (PPR), actual 15.7, hit [provisional tolerance]
- Darren Waller 3 receptions, actual 0, miss
- Darren Waller 35 rec yds, actual 0, miss
- Darren Waller 15 longest reception, actual 0, miss [provisional tolerance]
- Darren Waller 8.2 fantasy points (PPR), actual 0.0, miss [provisional tolerance]
- John Metchie III: blank, only 2 games in his current CAR role, no reliable sample — actual receptions 2 (would-be 2, would hit); rec yds 24 (would-be 30, would hit); missed opportunity
- Tommy Tremble 2 receptions, actual 4, miss
- Tommy Tremble 20 rec yds, actual 46, miss
- Tommy Tremble longest reception: blank, too few catches projected for a stable longest — actual longest reception 19 (would-be 10, would hit); missed opportunity
- Tommy Tremble 5.3 fantasy points (PPR), actual 20.6, miss [provisional tolerance]
- Brycen Tremayne: blank, minor role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 1, would hit); rec yds 0 (would-be 20, would miss); missed opportunity
- Chuba Hubbard anytime TD (63%), actual 1 TD, hit

**Philadelphia Eagles**
- Philadelphia 21 team points, actual 14, miss
- Philadelphia 1 team FG, actual 0, hit [provisional tolerance]
- Philadelphia 3 team sacks, actual 2, hit
- Philadelphia 315 team total yards, actual 222, miss
- Tanner McKee: blank, no games with PHI yet, so no usage to project from — actual pass att 45 (would-be 32, would miss); completions 26 (would-be 20, would miss); pass yds 215 (would-be 225, would hit); justified (volatile result)
- Dameon Pierce: blank, only 1 game in his current PHI role, no reliable sample — actual rush att 12 (would-be 17, would miss); rush yds 35 (would-be 60, would miss); receptions 4 (would-be 3, would hit); rec yds 15 (would-be 20, would hit); missed opportunity
- Jaydon Blue: blank, no games with PHI yet, so no usage to project from — actual did not play; justified (did not play)
- Carson Steele: blank, no games with PHI yet, so no usage to project from — actual rush att 0 (would-be 4, would miss); rush yds 0 (would-be 15, would hit); missed opportunity
- DeVonta Smith 7 receptions, actual 7, hit
- DeVonta Smith 90 rec yds, actual 75, hit
- DeVonta Smith 25 longest reception, actual 19, hit [provisional tolerance]
- DeVonta Smith 18.5 fantasy points (PPR), actual 20.5, hit [provisional tolerance]
- Dontayvion Wicks 3 receptions, actual 2, hit
- Dontayvion Wicks 50 rec yds, actual 24, miss
- Dontayvion Wicks 15 longest reception, actual 17, hit [provisional tolerance]
- Dontayvion Wicks 11.2 fantasy points (PPR), actual 4.4, miss [provisional tolerance]
- Dallas Goedert 3 receptions, actual 6, miss
- Dallas Goedert 35 rec yds, actual 61, miss
- Dallas Goedert 15 longest reception, actual 18, hit [provisional tolerance]
- Dallas Goedert 7.9 fantasy points (PPR), actual 12.1, hit [provisional tolerance]
- Makai Lemon 2 receptions, actual 3, hit
- Makai Lemon 20 rec yds, actual 19, hit
- Makai Lemon longest reception: blank, too few catches projected for a stable longest — actual longest reception 13 (would-be 15, would hit); missed opportunity
- Makai Lemon 4.8 fantasy points (PPR), actual 4.9, hit [provisional tolerance]
- Darius Cooper: blank, minor role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 9 (would-be 15, would hit); missed opportunity

**Carolina Panthers at Philadelphia Eagles: 45/66 hits (68%)** — LOG-tolerance and pick lines 28/44 (64%), provisional-tolerance lines 17/22. Blanks: 11 (3 justified, 8 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | New Orleans Saints at New York Giants
Final: New Orleans Saints 34, New York Giants 27. Version scored: post-inactives.

**Game**
- Winner (straight up): NY Giants by 5.1, actual New Orleans Saints by 7, miss
- Winning margin: NY Giants by 5.1 (margin ±7), actual New Orleans Saints by 7, miss
- 1st-half leader: NY Giants by 2.5, actual tied 10-10, miss
- 1st-quarter leader: NY Giants by 1.2, actual New York Giants by 7 (0-7), hit
- Total points: 45, actual 61, miss
- Half-time/full-time leader: NY Giants / NY Giants, actual Tie / New Orleans Saints, miss
- Both teams score points: yes (97%), actual yes, hit
- Both teams score in every quarter: no (2% yes), actual no (0-10-17-7 / 7-3-0-17), hit
- Overtime: no (3% yes), actual no, hit
- Defensive or special-teams TD: no (24% yes), actual no, hit
- First team to score a TD: New Orleans (51%), actual New York Giants, miss
- First TD scorer: Isaiah Likely (14%), actual Tyrone Tracy Jr. (passing touchdown, New York Giants), miss
- Most rushing yards: Cam Skattebo (76%), actual Kendre Miller 70, miss
- Most receiving yards: Chris Olave (64%), actual Malik Nabers 165, miss

**New Orleans Saints**
- New Orleans 20 team points, actual 34, miss
- New Orleans 0 team FGs, actual 2, miss [provisional tolerance]
- New Orleans 3 team sacks, actual 5, miss
- New Orleans 315 team total yards, actual 319, hit
- Tyler Shough 36 pass att, actual 30, miss
- Tyler Shough 24 completions, actual 16, miss
- Tyler Shough 230 pass yds, actual 144, miss
- Tyler Shough 2 pass TDs, actual 3, hit [provisional tolerance]
- Tyler Shough 1 INT, actual 0, hit [provisional tolerance]
- Tyler Shough 14.1 fantasy points (PPR), actual 27.0, miss [provisional tolerance]
- Kendre Miller 11 rush att, actual 20, miss
- Kendre Miller 35 rush yds, actual 70, miss
- Kendre Miller receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 0 (would-be 5, would hit); missed opportunity
- Kendre Miller 45 rush+rec yds, actual 70, miss [provisional tolerance]
- Kendre Miller 5 longest rush, actual 11, hit [provisional tolerance]
- Kendre Miller 8.3 fantasy points (PPR), actual 9.0, hit [provisional tolerance]
- Alvin Kamara 9 rush att, actual 7, hit
- Alvin Kamara 35 rush yds, actual 34, hit
- Alvin Kamara 3 receptions, actual 2, hit
- Alvin Kamara rec yds: blank, receiving yards swing too much week to week — actual rec yds 35 (would-be 15, would miss); justified (volatile result)
- Alvin Kamara rush+rec yds: blank, components too volatile — actual rush+rec yds 69 (would-be 50, would miss); justified (volatile result)
- Alvin Kamara 5 longest reception, actual 31, miss [provisional tolerance]
- Alvin Kamara 5 longest rush, actual 15, hit [provisional tolerance]
- Alvin Kamara 10.1 fantasy points (PPR), actual 14.9, hit [provisional tolerance]
- CJ Donaldson: blank, minor role (about 1 catch projected), too thin to call — actual rush att 6 (would-be 4, would hit); rush yds 39 (would-be 15, would miss); receptions 0 (would-be 1, would hit); rec yds 0 (would-be 5, would hit); missed opportunity
- Chris Olave 7 receptions, actual 4, miss
- Chris Olave 95 rec yds, actual 43, miss
- Chris Olave 20 longest reception, actual 18, hit [provisional tolerance]
- Chris Olave 19.4 fantasy points (PPR), actual 14.3, miss [provisional tolerance]
- Devaughn Vele 5 receptions, actual 3, miss
- Devaughn Vele 50 rec yds, actual 42, hit
- Devaughn Vele 15 longest reception, actual 18, hit [provisional tolerance]
- Devaughn Vele 12.1 fantasy points (PPR), actual 7.2, hit [provisional tolerance]
- Juwan Johnson 5 receptions, actual 0, miss
- Juwan Johnson 45 rec yds, actual 0, miss
- Juwan Johnson 20 longest reception, actual 0, miss [provisional tolerance]
- Juwan Johnson 11.8 fantasy points (PPR), actual 0.0, miss [provisional tolerance]
- Bryce Lance 2 receptions, actual 2, hit
- Bryce Lance 20 rec yds, actual 9, hit
- Bryce Lance longest reception: blank, too few catches projected for a stable longest — actual longest reception 7 (would-be 10, would hit); missed opportunity
- Bryce Lance 4.3 fantasy points (PPR), actual 8.9, hit [provisional tolerance]
- Noah Fant 2 receptions, actual 0, miss
- Noah Fant 15 rec yds, actual 0, hit
- Noah Fant longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 10, would hit); missed opportunity
- Noah Fant 4.2 fantasy points (PPR), actual 0.0, hit [provisional tolerance]

**New York Giants**
- NY Giants 25 team points, actual 27, hit
- NY Giants 2 team FGs, actual 2, hit [provisional tolerance]
- NY Giants 2 team sacks, actual 0, miss
- NY Giants 270 team total yards, actual 461, miss
- Jameis Winston 28 pass att, actual 26, hit
- Jameis Winston 17 completions, actual 14, hit
- Jameis Winston 150 pass yds, actual 152, hit
- Jameis Winston 2 pass TDs, actual 1, hit [provisional tolerance]
- Jameis Winston 0 INTs, actual 2, miss [provisional tolerance]
- Jameis Winston 13.0 fantasy points (PPR), actual 6.5, miss [provisional tolerance]
- Cam Skattebo 16 rush att, did not play
- Cam Skattebo 60 rush yds, did not play
- Cam Skattebo 2 receptions, did not play
- Cam Skattebo rec yds: blank, receiving yards swing too much week to week — actual did not play; justified (did not play)
- Cam Skattebo rush+rec yds: blank, components too volatile — actual did not play; justified (did not play)
- Cam Skattebo longest reception: blank, too few catches projected for a stable longest — actual did not play; justified (did not play)
- Cam Skattebo 15 longest rush, did not play
- Cam Skattebo 12.0 fantasy points (PPR), did not play
- Najee Harris 7 rush att, actual 4, hit
- Najee Harris 25 rush yds, actual 2, miss
- Najee Harris receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 0, would hit); rec yds 0 (would-be 0, would hit); missed opportunity
- Najee Harris 30 rush+rec yds, actual 2, miss [provisional tolerance]
- Najee Harris longest rush: blank, too few carries projected for a stable longest — actual longest rush 4 (would-be 10, would hit); missed opportunity
- Najee Harris 4.3 fantasy points (PPR), actual 0.2, hit [provisional tolerance]
- Devin Singletary: blank, only 2 games in his current NYG role, no reliable sample — actual rush att 4 (would-be 5, would hit); rush yds 14 (would-be 20, would hit); receptions 1 (would-be 2, would hit); rec yds 19 (would-be 10, would hit); missed opportunity
- Malik Nabers 4 receptions, actual 12, miss
- Malik Nabers 50 rec yds, actual 165, miss
- Malik Nabers 15 longest reception, actual 46, miss [provisional tolerance]
- Malik Nabers 12.9 fantasy points (PPR), actual 28.5, miss [provisional tolerance]
- Isaiah Likely 5 receptions, actual 6, hit
- Isaiah Likely 50 rec yds, actual 99, miss
- Isaiah Likely 15 longest reception, actual 24, hit [provisional tolerance]
- Isaiah Likely 14.8 fantasy points (PPR), actual 21.9, miss [provisional tolerance]
- Malachi Fields: blank, minor role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 19 (would-be 20, would hit); missed opportunity
- Darnell Mooney: blank, minor role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 1, would hit); rec yds 0 (would-be 20, would miss); missed opportunity
- Tyrone Tracy Jr.: blank, only 2 games in his current NYG role, no reliable sample — actual rush att 6 (would-be 2, would miss); rush yds 18 (would-be 10, would hit); receptions 2 (would-be 1, would hit); rec yds 27 (would-be 5, would miss); missed opportunity
- Isaiah Likely anytime TD (53%), actual 1 TD, hit

**New Orleans Saints at New York Giants: 35/76 hits (46%)** — LOG-tolerance and pick lines 20/48 (42%), provisional-tolerance lines 15/28. Blanks: 15 (5 justified, 10 missed opportunity, 0 by necessity). Lines on players who did not play: 5.

## 1:00 PM ET | Chicago Bears at Atlanta Falcons
Final: Chicago Bears 31, Atlanta Falcons 23. Version scored: post-inactives.

**Game**
- Winner (straight up): Chicago by 1.1, actual Chicago Bears by 8, hit
- Winning margin: Chicago by 1.1 (margin ±7), actual Chicago Bears by 8, hit
- 1st-half leader: Chicago by 0.6, actual Chicago Bears by 14 (21-7), hit
- 1st-quarter leader: even (projected margin 0.3), actual Chicago Bears by 14 (14-0), miss
- Total points: 49, actual 54, hit
- Half-time/full-time leader: Chicago / Chicago, actual Chicago Bears / Chicago Bears, hit
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (4% yes), actual no (14-7-7-3 / 0-7-0-16), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (16% yes), actual no, hit
- First team to score a TD: Chicago (54%), actual Chicago Bears, hit
- First TD scorer: D'Andre Swift (23%), actual Colston Loveland (passing touchdown, Chicago Bears), miss
- Most rushing yards: Bijan Robinson (55%), actual Bijan Robinson 61, hit
- Most receiving yards: Drake London (66%), actual Luther Burden III 95, miss

**Chicago Bears**
- Chicago 25 team points, actual 31, miss
- Chicago 1 team FG, actual 1, hit [provisional tolerance]
- Chicago 1 team sack, actual 5, miss
- Chicago 360 team total yards, actual 368, hit
- Caleb Williams: blank, only 2 games in his current CHI role, no reliable sample — actual pass att 36 (would-be 28, would miss); completions 30 (would-be 18, would miss); pass yds 305 (would-be 200, would miss); rush att 4 (would-be 8, would miss); rush yds 3 (would-be 45, would miss); justified (volatile result)
- D'Andre Swift 18 rush att, actual 16, hit
- D'Andre Swift 80 rush yds, actual 44, miss
- D'Andre Swift 2 receptions, actual 4, miss
- D'Andre Swift rec yds: blank, receiving yards swing too much week to week — actual rec yds 26 (would-be 15, would hit); missed opportunity
- D'Andre Swift rush+rec yds: blank, components too volatile — actual rush+rec yds 70 (would-be 95, would miss); justified (volatile result)
- D'Andre Swift longest reception: blank, too few catches projected for a stable longest — actual longest reception 8 (would-be 10, would hit); missed opportunity
- D'Andre Swift 10 longest rush, actual 14, hit [provisional tolerance]
- D'Andre Swift 19.2 fantasy points (PPR), actual 23.0, hit [provisional tolerance]
- Roschon Johnson: blank, only 2 games in his current CHI role, no reliable sample — actual rush att 13 (would-be 6, would miss); rush yds 51 (would-be 25, would miss); receptions 2 (would-be 2, would hit); rec yds 34 (would-be 15, would miss); justified (volatile result)
- Zavier Scott: blank, no games with CHI yet, so no usage to project from — actual rush att 0 (would-be 2, would hit); rush yds 0 (would-be 10, would hit); missed opportunity
- Luther Burden III 4 receptions, actual 8, miss
- Luther Burden III 45 rec yds, actual 95, miss
- Luther Burden III 20 longest reception, actual 25, hit [provisional tolerance]
- Luther Burden III 10.5 fantasy points (PPR), actual 17.5, miss [provisional tolerance]
- Rome Odunze 3 receptions, actual 3, hit
- Rome Odunze 45 rec yds, actual 39, hit
- Rome Odunze 20 longest reception, actual 23, hit [provisional tolerance]
- Rome Odunze 8.6 fantasy points (PPR), actual 6.9, hit [provisional tolerance]
- Kalif Raymond 3 receptions, actual 2, hit
- Kalif Raymond 30 rec yds, actual 18, hit
- Kalif Raymond 15 longest reception, actual 13, hit [provisional tolerance]
- Kalif Raymond 7.5 fantasy points (PPR), actual 3.8, hit [provisional tolerance]
- Colston Loveland 2 receptions, actual 6, miss
- Colston Loveland 25 rec yds, actual 65, miss
- Colston Loveland longest reception: blank, too few catches projected for a stable longest — actual longest reception 16 (would-be 10, would hit); missed opportunity
- Colston Loveland 6.1 fantasy points (PPR), actual 18.5, miss [provisional tolerance]
- D'Andre Swift anytime TD (72%), actual 2 TD, hit

**Atlanta Falcons**
- Atlanta 24 team points, actual 23, hit
- Atlanta 1 team FG, actual 0, hit [provisional tolerance]
- Atlanta 2 team sacks, actual 4, miss
- Atlanta 340 team total yards, actual 257, miss
- Michael Penix Jr. 30 pass att, actual 33, hit
- Michael Penix Jr. 19 completions, actual 19, hit
- Michael Penix Jr. 215 pass yds, actual 225, hit
- Michael Penix Jr. 1 pass TD, actual 3, miss [provisional tolerance]
- Michael Penix Jr. 0 INTs, actual 0, hit [provisional tolerance]
- Michael Penix Jr. 12.8 fantasy points (PPR), actual 21.1, miss [provisional tolerance]
- Bijan Robinson 18 rush att, actual 9, miss
- Bijan Robinson 90 rush yds, actual 61, miss
- Bijan Robinson 4 receptions, actual 2, miss
- Bijan Robinson rec yds: blank, receiving yards swing too much week to week — actual rec yds -8 (would-be 30, would miss); justified (volatile result)
- Bijan Robinson rush+rec yds: blank, components too volatile — actual rush+rec yds 53 (would-be 115, would miss); justified (volatile result)
- Bijan Robinson 15 longest reception, actual -3, miss [provisional tolerance]
- Bijan Robinson 40 longest rush, actual 23, miss [provisional tolerance]
- Bijan Robinson 23.7 fantasy points (PPR), actual 7.3, miss [provisional tolerance]
- Brian Robinson 9 rush att, actual 2, miss
- Brian Robinson 35 rush yds, actual 1, miss
- Brian Robinson receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 9 (would-be 5, would hit); missed opportunity
- Brian Robinson 40 rush+rec yds, actual 10, miss [provisional tolerance]
- Brian Robinson 10 longest rush, actual 2, hit [provisional tolerance]
- Brian Robinson 7.5 fantasy points (PPR), actual 3.0, hit [provisional tolerance]
- Drake London 6 receptions, actual 4, miss
- Drake London 95 rec yds, actual 62, miss
- Drake London 30 longest reception, actual 39, hit [provisional tolerance]
- Drake London 17.6 fantasy points (PPR), actual 10.2, miss [provisional tolerance]
- Jahan Dotson 2 receptions, actual 3, hit
- Jahan Dotson 30 rec yds, actual 87, miss
- Jahan Dotson longest reception: blank, too few catches projected for a stable longest — actual longest reception 41 (would-be 20, would miss); justified (volatile result)
- Jahan Dotson 6.8 fantasy points (PPR), actual 17.7, miss [provisional tolerance]
- Kyle Pitts 2 receptions, actual 5, miss
- Kyle Pitts rec yds: blank, receiving yards swing too much week to week — actual rec yds 60 (would-be 25, would miss); justified (volatile result)
- Kyle Pitts longest reception: blank, too few catches projected for a stable longest — actual longest reception 29 (would-be 15, would miss); justified (volatile result)
- Kyle Pitts 6.5 fantasy points (PPR), actual 23.0, miss [provisional tolerance]
- Bijan Robinson anytime TD (75%), actual no TD, miss

**Chicago Bears at Atlanta Falcons: 36/70 hits (51%)** — LOG-tolerance and pick lines 23/46 (50%), provisional-tolerance lines 13/24. Blanks: 13 (8 justified, 5 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | Baltimore Ravens at Cleveland Browns
Final: Baltimore Ravens 10, Cleveland Browns 13. Version scored: post-inactives.

**Game**
- Winner (straight up): Cleveland by 4.5, actual Cleveland Browns by 3, hit
- Winning margin: Cleveland by 4.5 (margin ±7), actual Cleveland Browns by 3, hit
- 1st-half leader: Cleveland by 2.3, actual Baltimore Ravens by 10 (10-0), miss
- 1st-quarter leader: Cleveland by 1.2, actual Baltimore Ravens by 10 (10-0), miss
- Total points: 46, actual 23, miss
- Half-time/full-time leader: Cleveland / Cleveland, actual Baltimore Ravens / Cleveland Browns, miss
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (4% yes), actual no (10-0-0-0 / 0-0-3-10), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: Baltimore (60%), actual Baltimore Ravens, hit
- First TD scorer: Derrick Henry (26%), actual Josh Cuevas (passing touchdown, Baltimore Ravens), miss
- Most rushing yards: Derrick Henry (93%), actual Derrick Henry 58, hit
- Most receiving yards: Zay Flowers (61%), actual Jerry Jeudy 69, miss

**Baltimore Ravens**
- Baltimore 21 team points, actual 10, miss
- Baltimore 2 team FGs, actual 1, hit [provisional tolerance]
- Baltimore 3 team sacks, actual 5, miss
- Baltimore 265 team total yards, actual 235, hit
- Tyler Huntley: blank, only 1 game in his current BAL role, no reliable sample — actual pass att 31 (would-be 27, would hit); completions 19 (would-be 18, would hit); pass yds 165 (would-be 140, would hit); rush att 5 (would-be 6, would hit); rush yds 28 (would-be 30, would hit); missed opportunity
- Derrick Henry 21 rush att, actual 17, miss
- Derrick Henry 80 rush yds, actual 58, miss
- Derrick Henry receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 2 (would-be 10, would hit); missed opportunity
- Derrick Henry 85 rush+rec yds, actual 60, miss [provisional tolerance]
- Derrick Henry 20 longest rush, actual 17, hit [provisional tolerance]
- Derrick Henry 15.2 fantasy points (PPR), actual 7.0, miss [provisional tolerance]
- Justice Hill: blank, minor role (about 1 catch projected), too thin to call — actual rush att 0 (would-be 3, would hit); rush yds 0 (would-be 15, would hit); receptions 3 (would-be 1, would miss); rec yds 9 (would-be 10, would hit); missed opportunity
- Zay Flowers 5 receptions, actual 6, hit
- Zay Flowers 75 rec yds, actual 66, hit
- Zay Flowers 40 longest reception, actual 31, hit [provisional tolerance]
- Zay Flowers 15.0 fantasy points (PPR), actual 12.7, hit [provisional tolerance]
- Mark Andrews 4 receptions, actual 1, miss
- Mark Andrews 35 rec yds, actual 4, miss
- Mark Andrews 10 longest reception, actual 4, hit [provisional tolerance]
- Mark Andrews 9.5 fantasy points (PPR), actual 1.4, miss [provisional tolerance]
- Rashod Bateman 2 receptions, actual 0, miss
- Rashod Bateman 25 rec yds, actual 0, miss
- Rashod Bateman longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 25, would miss); justified (volatile result)
- Rashod Bateman 5.3 fantasy points (PPR), actual 0.0, miss [provisional tolerance]
- Ja'Kobi Lane: blank, only 1 game in his current BAL role, no reliable sample — actual receptions 4 (would-be 2, would miss); rec yds 40 (would-be 20, would miss); justified (volatile result)
- Derrick Henry anytime TD (59%), actual no TD, miss

**Cleveland Browns**
- Cleveland 25 team points, actual 13, miss
- Cleveland 2 team FGs, actual 2, hit [provisional tolerance]
- Cleveland 2 team sacks, actual 3, hit
- Cleveland 300 team total yards, actual 237, miss
- Deshaun Watson 31 pass att, actual 26, miss
- Deshaun Watson 19 completions, actual 16, hit
- Deshaun Watson 185 pass yds, actual 164, hit
- Deshaun Watson 2 pass TDs, actual 0, miss [provisional tolerance]
- Deshaun Watson 0 INTs, actual 0, hit [provisional tolerance]
- Deshaun Watson 35 rush yds, actual 29, hit
- Deshaun Watson 19.0 fantasy points (PPR), actual 9.5, miss [provisional tolerance]
- Jaleel McLaughlin: blank, only 2 games in his current CLE role, no reliable sample — actual rush att 9 (would-be 15, would miss); rush yds 41 (would-be 65, would miss); receptions 4 (would-be 1, would miss); rec yds 14 (would-be 5, would hit); justified (volatile result)
- Audric Estime: blank, no games with CLE yet, so no usage to project from — actual rush att 9 (would-be 4, would miss); rush yds 19 (would-be 15, would hit); missed opportunity
- Denzel Boston 4 receptions, actual 1, miss
- Denzel Boston 55 rec yds, actual 15, miss
- Denzel Boston 50 longest reception, actual 15, miss [provisional tolerance]
- Denzel Boston 13.1 fantasy points (PPR), actual 2.5, miss [provisional tolerance]
- Isaiah Bond: blank, only 1 game in his current CLE role, no reliable sample — actual did not play; justified (did not play)
- Harold Fannin Jr. 4 receptions, actual 1, miss
- Harold Fannin Jr. 35 rec yds, actual 9, miss
- Harold Fannin Jr. 15 longest reception, actual 9, hit [provisional tolerance]
- Harold Fannin Jr. 10.4 fantasy points (PPR), actual 1.9, miss [provisional tolerance]
- KC Concepcion 4 receptions, actual 4, hit
- KC Concepcion 35 rec yds, actual 37, hit
- KC Concepcion 10 longest reception, actual 17, hit [provisional tolerance]
- KC Concepcion 9.8 fantasy points (PPR), actual 7.9, hit [provisional tolerance]
- Jerry Jeudy 2 receptions, actual 4, miss
- Jerry Jeudy 20 rec yds, actual 69, miss
- Jerry Jeudy longest reception: blank, too few catches projected for a stable longest — actual longest reception 33 (would-be 15, would miss); justified (volatile result)
- Jerry Jeudy 4.5 fantasy points (PPR), actual 10.9, miss [provisional tolerance]

**Baltimore Ravens at Cleveland Browns: 27/61 hits (44%)** — LOG-tolerance and pick lines 17/41 (41%), provisional-tolerance lines 10/20. Blanks: 9 (5 justified, 4 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | New York Jets at New England Patriots
Final: New York Jets 19, New England Patriots 26. Version scored: post-inactives.

**Game**
- Winner (straight up): New England by 5.8, actual New England Patriots by 7, hit
- Winning margin: New England by 5.8 (margin ±7), actual New England Patriots by 7, hit
- 1st-half leader: New England by 3.0, actual New England Patriots by 14 (3-17), hit
- 1st-quarter leader: New England by 1.4, actual New England Patriots by 4 (3-7), hit
- Total points: 44, actual 45, hit
- Half-time/full-time leader: New England / New England, actual New England Patriots / New England Patriots, hit
- Both teams score points: yes (98%), actual yes, hit
- Both teams score in every quarter: no (2% yes), actual no (3-0-10-6 / 7-10-0-9), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (16% yes), actual no, hit
- First team to score a TD: New England (52%), actual New England Patriots, hit
- First TD scorer: Braelon Allen (18%), actual Romeo Doubs (passing touchdown, New England Patriots), miss
- Most rushing yards: blank, the likeliest leader (Braelon Allen, 48%) has a script-dependent, volatile workload — actual Braelon Allen 78; missed opportunity (the likeliest leader, Braelon Allen, did lead)
- Most receiving yards: Garrett Wilson (61%), actual Omar Cooper Jr. 103, miss

**New York Jets**
- NY Jets 19 team points, actual 19, hit
- NY Jets 1 team FG, actual 4, miss [provisional tolerance]
- NY Jets 2 team sacks, actual 0, miss
- NY Jets 255 team total yards, actual 324, miss
- Geno Smith 34 pass att, actual 30, hit
- Geno Smith 22 completions, actual 20, hit
- Geno Smith 185 pass yds, actual 252, miss
- Geno Smith 1 pass TD, actual 1, hit [provisional tolerance]
- Geno Smith 0 INTs, actual 1, hit [provisional tolerance]
- Geno Smith 12.7 fantasy points (PPR), actual 12.0, hit [provisional tolerance]
- Braelon Allen rush att / rush yds: blank, NYJ projected to trail and lean on the pass, carries too volatile — actual rush att 17 (would-be 15, would hit); rush yds 78 (would-be 55, would miss); missed opportunity
- Braelon Allen 2 receptions, actual 2, hit
- Braelon Allen 15 rec yds, actual 26, hit
- Braelon Allen rush+rec yds: blank, components too volatile — actual rush+rec yds 104 (would-be 65, would miss); justified (volatile result)
- Braelon Allen longest reception: blank, too few catches projected for a stable longest — actual longest reception 16 (would-be 5, would miss); justified (volatile result)
- Braelon Allen fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 12.4 (would-be 14.2, would hit); missed opportunity
- Andrew Beck: blank, no games with NYJ yet, so no usage to project from — actual did not play; justified (did not play)
- Kene Nwangwu: blank, no games with NYJ yet, so no usage to project from — actual rush att 0 (would-be 1, would hit); rush yds 0 (would-be 5, would hit); missed opportunity
- Garrett Wilson 7 receptions, actual 4, miss
- Garrett Wilson 90 rec yds, actual 44, miss
- Garrett Wilson 30 longest reception, actual 15, miss [provisional tolerance]
- Garrett Wilson 19.0 fantasy points (PPR), actual 8.4, miss [provisional tolerance]
- Kenyon Sadiq 4 receptions, actual 1, miss
- Kenyon Sadiq rec yds: blank, receiving yards swing too much week to week — actual rec yds 12 (would-be 45, would miss); justified (volatile result)
- Kenyon Sadiq 10 longest reception, actual 12, hit [provisional tolerance]
- Kenyon Sadiq 10.9 fantasy points (PPR), actual 2.2, miss [provisional tolerance]
- Isaiah Williams 2 receptions, actual 0, miss
- Isaiah Williams rec yds: blank, receiving yards swing too much week to week — actual rec yds 0 (would-be 35, would miss); justified (volatile result)
- Isaiah Williams longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 15, would miss); justified (volatile result)
- Isaiah Williams 6.8 fantasy points (PPR), actual 0.4, miss [provisional tolerance]
- Mason Taylor 2 receptions, actual 4, miss
- Mason Taylor rec yds: blank, receiving yards swing too much week to week — actual rec yds 33 (would-be 20, would hit); missed opportunity
- Mason Taylor longest reception: blank, only 2 games with a catch — actual longest reception 9 (would-be 10, would hit); missed opportunity
- Mason Taylor 4.2 fantasy points (PPR), actual 7.3, hit [provisional tolerance]
- Isaiah Davis: blank, only 1 game in his current NYJ role, no reliable sample — actual rush att 7 (would-be 2, would miss); rush yds 16 (would-be 5, would hit); receptions 1 (would-be 2, would hit); rec yds 10 (would-be 15, would hit); missed opportunity
- Braelon Allen anytime TD (57%), actual no TD, miss

**New England Patriots**
- New England 25 team points, actual 26, hit
- New England 1 team FG, actual 2, hit [provisional tolerance]
- New England 3 team sacks, actual 3, hit
- New England 330 team total yards, actual 383, miss
- Drake Maye 28 pass att, actual 32, hit
- Drake Maye 18 completions, actual 18, hit
- Drake Maye 185 pass yds, actual 235, miss
- Drake Maye 2 pass TDs, actual 3, hit [provisional tolerance]
- Drake Maye 1 INT, actual 0, hit [provisional tolerance]
- Drake Maye 35 rush yds, actual 24, hit
- Drake Maye 17.0 fantasy points (PPR), actual 23.8, miss [provisional tolerance]
- Rhamondre Stevenson 11 rush att, actual 14, hit
- Rhamondre Stevenson 45 rush yds, actual 36, hit
- Rhamondre Stevenson 3 receptions, actual 0, miss
- Rhamondre Stevenson 20 rec yds, actual 0, miss
- Rhamondre Stevenson 60 rush+rec yds, actual 36, miss [provisional tolerance]
- Rhamondre Stevenson 10 longest reception, actual 0, hit [provisional tolerance]
- Rhamondre Stevenson 15 longest rush, actual 12, hit [provisional tolerance]
- Rhamondre Stevenson 13.6 fantasy points (PPR), actual 3.6, miss [provisional tolerance]
- TreVeyon Henderson 9 rush att, actual 7, hit
- TreVeyon Henderson 40 rush yds, actual 31, hit
- TreVeyon Henderson receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 9 (would-be 5, would hit); missed opportunity
- TreVeyon Henderson 40 rush+rec yds, actual 40, hit [provisional tolerance]
- TreVeyon Henderson 10 longest rush, actual 8, hit [provisional tolerance]
- TreVeyon Henderson 6.8 fantasy points (PPR), actual 5.0, hit [provisional tolerance]
- Corey Kiner 6 rush att, actual 11, miss
- Corey Kiner 25 rush yds, actual 57, miss
- Corey Kiner receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 0, would hit); rec yds 0 (would-be 5, would hit); missed opportunity
- Corey Kiner 30 rush+rec yds, actual 57, miss [provisional tolerance]
- Corey Kiner longest rush: blank, too few carries projected for a stable longest — actual longest rush 12 (would-be 5, would hit); missed opportunity
- Corey Kiner 5.1 fantasy points (PPR), actual 5.7, hit [provisional tolerance]
- Romeo Doubs 2 receptions, actual 1, hit
- Romeo Doubs 35 rec yds, actual 42, hit
- Romeo Doubs longest reception: blank, too few catches projected for a stable longest — actual longest reception 42 (would-be 20, would miss); justified (volatile result)
- Romeo Doubs 8.0 fantasy points (PPR), actual 11.2, hit [provisional tolerance]
- Hunter Henry 3 receptions, actual 4, hit
- Hunter Henry 30 rec yds, actual 48, miss
- Hunter Henry 20 longest reception, actual 16, hit [provisional tolerance]
- Hunter Henry 7.4 fantasy points (PPR), actual 14.8, miss [provisional tolerance]
- DeMario Douglas 2 receptions, actual 7, miss
- DeMario Douglas 25 rec yds, actual 86, miss
- DeMario Douglas longest reception: blank, too few catches projected for a stable longest — actual longest reception 39 (would-be 10, would miss); justified (volatile result)
- DeMario Douglas 6.4 fantasy points (PPR), actual 21.6, miss [provisional tolerance]
- A.J. Brown: blank, only 1 game in his current NE role, no reliable sample — actual receptions 3 (would-be 2, would hit); rec yds 27 (would-be 25, would hit); missed opportunity
- Efton Chism III 2 receptions, actual 0, miss
- Efton Chism III rec yds: blank, receiving yards swing too much week to week — actual rec yds 0 (would-be 20, would miss); justified (volatile result)
- Efton Chism III longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 10, would hit); missed opportunity
- Efton Chism III 4.8 fantasy points (PPR), actual 0.0, hit [provisional tolerance]
- Kyle Williams: blank, minor role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 12 (would-be 20, would hit); missed opportunity
- Eli Raridon 2 receptions, actual 1, hit
- Eli Raridon rec yds: blank, receiving yards swing too much week to week — actual rec yds 11 (would-be 20, would hit); missed opportunity
- Eli Raridon longest reception: blank, too few catches projected for a stable longest — actual longest reception 11 (would-be 20, would hit); missed opportunity
- Eli Raridon 4.7 fantasy points (PPR), actual 2.1, hit [provisional tolerance]
- Rhamondre Stevenson anytime TD (52%), actual no TD, miss

**New York Jets at New England Patriots: 47/80 hits (59%)** — LOG-tolerance and pick lines 29/51 (57%), provisional-tolerance lines 18/29. Blanks: 24 (9 justified, 15 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | Pittsburgh Steelers at Tampa Bay Buccaneers
Final: Pittsburgh Steelers 26, Tampa Bay Buccaneers 19 (OT). Version scored: post-inactives.

**Game**
- Winner (straight up): Tampa Bay by 3.8, actual Pittsburgh Steelers by 7, miss
- Winning margin: Tampa Bay by 3.8 (margin ±7), actual Pittsburgh Steelers by 7, miss
- 1st-half leader: Tampa Bay by 1.9, actual Tampa Bay Buccaneers by 10 (3-13), hit
- 1st-quarter leader: Tampa Bay by 1.0, actual Tampa Bay Buccaneers by 3 (0-3), hit
- Total points: 47, actual 45, hit
- Half-time/full-time leader: Tampa Bay / Tampa Bay, actual Tampa Bay Buccaneers / Pittsburgh Steelers, miss
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (5% yes), actual no (0-3-0-16 / 3-10-3-3), hit
- Overtime: no (4% yes), actual yes, miss
- Defensive or special-teams TD: no (24% yes), actual no, hit
- First team to score a TD: Pittsburgh (53%), actual Tampa Bay Buccaneers, miss
- First TD scorer: Bucky Irving (24%), actual Emeka Egbuka (passing touchdown, Tampa Bay Buccaneers), miss
- Most rushing yards: Bucky Irving (67%), actual Jaylen Warren 50, miss
- Most receiving yards: DK Metcalf (36%), actual DK Metcalf 93, hit

**Pittsburgh Steelers**
- Pittsburgh 21 team points, actual 26, miss
- Pittsburgh 2 team FGs, actual 4, miss [provisional tolerance]
- Pittsburgh 2 team sacks, actual 5, miss
- Pittsburgh 315 team total yards, actual 300, hit
- Aaron Rodgers 35 pass att, actual 49, miss
- Aaron Rodgers 21 completions, actual 33, miss
- Aaron Rodgers 230 pass yds, actual 253, hit
- Aaron Rodgers 2 pass TDs, actual 2, hit [provisional tolerance]
- Aaron Rodgers 1 INT, actual 1, hit [provisional tolerance]
- Aaron Rodgers 14.3 fantasy points (PPR), actual 16.0, hit [provisional tolerance]
- Jaylen Warren 13 rush att, actual 14, hit
- Jaylen Warren 60 rush yds, actual 50, hit
- Jaylen Warren 4 receptions, actual 2, miss
- Jaylen Warren 45 rec yds, actual 28, miss
- Jaylen Warren 100 rush+rec yds, actual 78, miss [provisional tolerance]
- Jaylen Warren 25 longest reception, actual 16, hit [provisional tolerance]
- Jaylen Warren 20 longest rush, actual 16, hit [provisional tolerance]
- Jaylen Warren 19.2 fantasy points (PPR), actual 9.8, miss [provisional tolerance]
- Rico Dowdle: blank, only 2 games in his current PIT role, no reliable sample — actual rush att 7 (would-be 6, would hit); rush yds 40 (would-be 20, would miss); receptions 3 (would-be 3, would hit); rec yds 9 (would-be 20, would hit); missed opportunity
- DK Metcalf 4 receptions, actual 11, miss
- DK Metcalf 50 rec yds, actual 93, miss
- DK Metcalf 15 longest reception, actual 17, hit [provisional tolerance]
- DK Metcalf 10.8 fantasy points (PPR), actual 20.3, miss [provisional tolerance]
- Germie Bernard 3 receptions, actual 11, miss
- Germie Bernard 40 rec yds, actual 87, miss
- Germie Bernard 15 longest reception, actual 19, hit [provisional tolerance]
- Germie Bernard 9.5 fantasy points (PPR), actual 25.7, miss [provisional tolerance]
- Pat Freiermuth 4 receptions, actual 2, miss
- Pat Freiermuth 40 rec yds, actual 11, miss
- Pat Freiermuth 15 longest reception, actual 7, hit [provisional tolerance]
- Pat Freiermuth 10.6 fantasy points (PPR), actual 3.1, miss [provisional tolerance]
- Darnell Washington 3 receptions, actual 4, hit
- Darnell Washington rec yds: blank, receiving yards swing too much week to week — actual rec yds 25 (would-be 30, would hit); missed opportunity
- Darnell Washington 15 longest reception, actual 9, hit [provisional tolerance]
- Darnell Washington 7.0 fantasy points (PPR), actual 12.5, miss [provisional tolerance]
- Jaylen Warren anytime TD (50%), actual no TD, miss

**Tampa Bay Buccaneers**
- Tampa Bay 25 team points, actual 19, miss
- Tampa Bay 2 team FGs, actual 4, miss [provisional tolerance]
- Tampa Bay 2 team sacks, actual 5, miss
- Tampa Bay 290 team total yards, actual 224, miss
- Jalon Daniels: blank, only 2 games in his current TB role, no reliable sample — actual pass att 43 (would-be 25, would miss); completions 22 (would-be 16, would miss); pass yds 164 (would-be 145, would hit); rush att 4 (would-be 7, would hit); rush yds 39 (would-be 35, would hit); missed opportunity
- Bucky Irving 19 rush att, actual 19, hit
- Bucky Irving 95 rush yds, actual 46, miss
- Bucky Irving 2 receptions, actual 2, hit
- Bucky Irving rec yds: blank, receiving yards swing too much week to week — actual rec yds 3 (would-be 15, would hit); missed opportunity
- Bucky Irving rush+rec yds: blank, components too volatile — actual rush+rec yds 49 (would-be 105, would miss); justified (volatile result)
- Bucky Irving longest reception: blank, too few catches projected for a stable longest — actual longest reception 2 (would-be 5, would hit); missed opportunity
- Bucky Irving 10 longest rush, actual 13, hit [provisional tolerance]
- Bucky Irving 21.0 fantasy points (PPR), actual 6.9, miss [provisional tolerance]
- Kenny Gainwell 4 rush att, actual 2, hit
- Kenny Gainwell 15 rush yds, actual 17, hit
- Kenny Gainwell 2 receptions, actual 1, hit
- Kenny Gainwell 10 rec yds, actual 7, hit
- Kenny Gainwell 25 rush+rec yds, actual 24, hit [provisional tolerance]
- Kenny Gainwell longest reception: blank, too few catches projected for a stable longest — actual longest reception 7 (would-be 10, would hit); missed opportunity
- Kenny Gainwell longest rush: blank, too few carries projected for a stable longest — actual longest rush 14 (would-be 5, would hit); missed opportunity
- Kenny Gainwell 6.3 fantasy points (PPR), actual 3.4, hit [provisional tolerance]
- Emeka Egbuka 3 receptions, actual 7, miss
- Emeka Egbuka 35 rec yds, actual 48, hit
- Emeka Egbuka 20 longest reception, actual 16, hit [provisional tolerance]
- Emeka Egbuka 8.5 fantasy points (PPR), actual 17.8, miss [provisional tolerance]
- Cade Otton 3 receptions, actual 1, miss
- Cade Otton 30 rec yds, actual 4, miss
- Cade Otton 15 longest reception, actual 4, miss [provisional tolerance]
- Cade Otton 7.3 fantasy points (PPR), actual 1.4, miss [provisional tolerance]
- Chris Godwin Jr. 3 receptions, actual 4, hit
- Chris Godwin Jr. 25 rec yds, actual 37, hit
- Chris Godwin Jr. 25 longest reception, actual 13, miss [provisional tolerance]
- Chris Godwin Jr. 6.3 fantasy points (PPR), actual 7.7, hit [provisional tolerance]
- Ted Hurst III: blank, minor role (about 1 catch projected), too thin to call — actual receptions 3 (would-be 1, would miss); rec yds 40 (would-be 15, would miss); justified (volatile result)
- Tez Johnson: blank, minor role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 7 (would-be 15, would hit); missed opportunity
- Bucky Irving anytime TD (73%), actual no TD, miss

**Pittsburgh Steelers at Tampa Bay Buccaneers: 35/76 hits (46%)** — LOG-tolerance and pick lines 21/49 (43%), provisional-tolerance lines 14/27. Blanks: 10 (2 justified, 8 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 1:00 PM ET | Tennessee Titans at Indianapolis Colts
Final: Tennessee Titans 26, Indianapolis Colts 20. Version scored: post-inactives.

**Game**
- Winner (straight up): Indianapolis by 6.9, actual Tennessee Titans by 6, miss
- Winning margin: Indianapolis by 6.9 (margin ±7), actual Tennessee Titans by 6, miss
- 1st-half leader: Indianapolis by 3.5, actual Indianapolis Colts by 13 (0-13), hit
- 1st-quarter leader: Indianapolis by 1.7, actual tied 0-0, miss
- Total points: 39, actual 46, hit
- Half-time/full-time leader: Indianapolis / Indianapolis, actual Indianapolis Colts / Tennessee Titans, miss
- Both teams score points: yes (97%), actual yes, hit
- Both teams score in every quarter: no (2% yes), actual no (0-0-6-20 / 0-13-0-7), hit
- Overtime: no (3% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual yes: TEN Blocked Punt Touchdown, miss
- First team to score a TD: Indianapolis (50%), actual Indianapolis Colts, hit
- First TD scorer: Jonathan Taylor (27%), actual Mo Alie-Cox (passing touchdown, Indianapolis Colts), miss
- Most rushing yards: Jonathan Taylor (75%), actual Jonathan Taylor 94, hit
- Most receiving yards: Josh Downs (37%), actual Keenan Allen 82, miss

**Tennessee Titans**
- Tennessee 16 team points, actual 26, miss
- Tennessee 1 team FG, actual 4, miss [provisional tolerance]
- Tennessee 2 team sacks, actual 6, miss
- Tennessee 280 team total yards, actual 186, miss
- Cam Ward 30 pass att, actual 22, miss
- Cam Ward 19 completions, actual 11, miss
- Cam Ward 190 pass yds, actual 102, miss
- Cam Ward 1 pass TD, actual 1, hit [provisional tolerance]
- Cam Ward 0 INTs, actual 1, hit [provisional tolerance]
- Cam Ward 10.4 fantasy points (PPR), actual 6.8, hit [provisional tolerance]
- Tony Pollard 20 rush att, actual 19, hit
- Tony Pollard 75 rush yds, actual 76, hit
- Tony Pollard 2 receptions, actual 0, miss
- Tony Pollard 10 rec yds, actual 0, hit
- Tony Pollard 85 rush+rec yds, actual 76, hit [provisional tolerance]
- Tony Pollard longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 0, would hit); missed opportunity
- Tony Pollard 15 longest rush, actual 16, hit [provisional tolerance]
- Tony Pollard 14.5 fantasy points (PPR), actual 7.6, miss [provisional tolerance]
- Tyjae Spears rush att / rush yds: blank, change-of-pace role (under 4 carries projected) — actual rush att 1 (would-be 4, would hit); rush yds 1 (would-be 15, would hit); missed opportunity
- Tyjae Spears 2 receptions, actual 1, hit
- Tyjae Spears 15 rec yds, actual 7, hit
- Tyjae Spears rush+rec yds: blank, components too volatile — actual rush+rec yds 8 (would-be 30, would miss); justified (volatile result)
- Tyjae Spears longest reception: blank, too few catches projected for a stable longest — actual longest reception 7 (would-be 10, would hit); missed opportunity
- Tyjae Spears fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 1.8 (would-be 6.1, would hit); missed opportunity
- Carnell Tate 5 receptions, actual 6, hit
- Carnell Tate 60 rec yds, actual 70, hit
- Carnell Tate 15 longest reception, actual 19, hit [provisional tolerance]
- Carnell Tate 11.6 fantasy points (PPR), actual 19.0, miss [provisional tolerance]
- Wan'Dale Robinson 4 receptions, actual 3, hit
- Wan'Dale Robinson 40 rec yds, actual 22, miss
- Wan'Dale Robinson 15 longest reception, actual 10, hit [provisional tolerance]
- Wan'Dale Robinson 9.2 fantasy points (PPR), actual 5.2, hit [provisional tolerance]
- Elic Ayomanor: blank, minor role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 3 (would-be 20, would miss); missed opportunity
- Chimere Dike: blank, only 2 games in his current TEN role, no reliable sample — actual receptions 0 (would-be 1, would hit); rec yds 0 (would-be 20, would miss); missed opportunity
- Gunnar Helm 2 receptions, did not play
- Gunnar Helm 15 rec yds, did not play
- Gunnar Helm longest reception: blank, too few catches projected for a stable longest — actual did not play; justified (did not play)
- Gunnar Helm 4.4 fantasy points (PPR), did not play

**Indianapolis Colts**
- Indianapolis 23 team points, actual 20, hit
- Indianapolis 3 team FGs, actual 2, hit [provisional tolerance]
- Indianapolis 1 team sack, actual 0, hit
- Indianapolis 300 team total yards, actual 399, miss
- Daniel Jones 28 pass att, actual 42, miss
- Daniel Jones 18 completions, actual 22, miss
- Daniel Jones 170 pass yds, actual 269, miss
- Daniel Jones 1 pass TD, actual 1, hit [provisional tolerance]
- Daniel Jones 1 INT, actual 2, hit [provisional tolerance]
- Daniel Jones 8.9 fantasy points (PPR), actual 13.8, hit [provisional tolerance]
- Jonathan Taylor 25 rush att, actual 21, miss
- Jonathan Taylor 100 rush yds, actual 94, hit
- Jonathan Taylor 3 receptions, actual 2, hit
- Jonathan Taylor 25 rec yds, actual 57, miss
- Jonathan Taylor 120 rush+rec yds, actual 151, miss [provisional tolerance]
- Jonathan Taylor 15 longest reception, actual 38, miss [provisional tolerance]
- Jonathan Taylor 20 longest rush, actual 20, hit [provisional tolerance]
- Jonathan Taylor 22.0 fantasy points (PPR), actual 23.1, hit [provisional tolerance]
- Seth McGowan 6 rush att, actual 4, hit
- Seth McGowan 25 rush yds, actual 27, hit
- Seth McGowan receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 0, would hit); rec yds 0 (would-be 0, would hit); missed opportunity
- Seth McGowan 30 rush+rec yds, actual 27, hit [provisional tolerance]
- Seth McGowan longest rush: blank, too few carries projected for a stable longest — actual longest rush 18 (would-be 10, would hit); missed opportunity
- Seth McGowan 4.5 fantasy points (PPR), actual 2.7, hit [provisional tolerance]
- Josh Downs 5 receptions, actual 4, hit
- Josh Downs 65 rec yds, actual 40, miss
- Josh Downs 25 longest reception, actual 23, hit [provisional tolerance]
- Josh Downs 13.6 fantasy points (PPR), actual 8.7, hit [provisional tolerance]
- Keenan Allen 5 receptions, actual 8, miss
- Keenan Allen 50 rec yds, actual 82, miss
- Keenan Allen 15 longest reception, actual 19, hit [provisional tolerance]
- Keenan Allen 11.5 fantasy points (PPR), actual 16.2, hit [provisional tolerance]
- Laquon Treadwell 2 receptions, actual 2, hit
- Laquon Treadwell 30 rec yds, actual 21, hit
- Laquon Treadwell longest reception: blank, too few catches projected for a stable longest — actual longest reception 14 (would-be 20, would hit); missed opportunity
- Laquon Treadwell 6.0 fantasy points (PPR), actual 4.1, hit [provisional tolerance]
- Jonathan Taylor anytime TD (66%), actual 1 TD, hit

**Tennessee Titans at Indianapolis Colts: 46/75 hits (61%)** — LOG-tolerance and pick lines 25/49 (51%), provisional-tolerance lines 21/26. Blanks: 11 (2 justified, 9 missed opportunity, 0 by necessity). Lines on players who did not play: 3.

## 4:05 PM ET | Arizona Cardinals at Los Angeles Rams
Final: Arizona Cardinals 18, Los Angeles Rams 16. Version scored: post-inactives.

**Game**
- Winner (straight up): LA Rams by 3.5, actual Arizona Cardinals by 2, miss
- Winning margin: LA Rams by 3.5 (margin ±7), actual Arizona Cardinals by 2, hit
- 1st-half leader: LA Rams by 1.7, actual tied 9-9, miss
- 1st-quarter leader: LA Rams by 0.8, actual tied 3-3, miss
- Total points: 45, actual 34, miss
- Half-time/full-time leader: LA Rams / LA Rams, actual Tie / Arizona Cardinals, miss
- Both teams score points: yes (98%), actual yes, hit
- Both teams score in every quarter: no (2% yes), actual no (3-6-3-6 / 3-6-0-7), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: LA Rams (61%), actual Los Angeles Rams, hit
- First TD scorer: Kyren Williams (23%), actual Blake Corum (passing touchdown, Los Angeles Rams), miss
- Most rushing yards: Kyren Williams (49%), actual Bam Knight 80, miss
- Most receiving yards: Puka Nacua (59%), actual Puka Nacua 80, hit

**Arizona Cardinals**
- Arizona 21 team points, actual 18, hit
- Arizona 2 team FGs, actual 6, miss [provisional tolerance]
- Arizona 2 team sacks, actual 3, hit
- Arizona 310 team total yards, actual 338, hit
- Jacoby Brissett 36 pass att, actual 35, hit
- Jacoby Brissett 24 completions, actual 24, hit
- Jacoby Brissett 220 pass yds, actual 218, hit
- Jacoby Brissett 1 pass TD, actual 0, hit [provisional tolerance]
- Jacoby Brissett 1 INT, actual 1, hit [provisional tolerance]
- Jacoby Brissett 13.1 fantasy points (PPR), actual 6.9, miss [provisional tolerance]
- Tyler Allgeier rush att / rush yds: blank, ARI projected to trail and lean on the pass, carries too volatile — actual rush att 18 (would-be 20, would hit); rush yds 38 (would-be 75, would miss); missed opportunity
- Tyler Allgeier 2 receptions, actual 1, hit
- Tyler Allgeier 10 rec yds, actual 10, hit
- Tyler Allgeier rush+rec yds: blank, components too volatile — actual rush+rec yds 48 (would-be 85, would miss); justified (volatile result)
- Tyler Allgeier longest reception: blank, too few catches projected for a stable longest — actual longest reception 10 (would-be 5, would hit); missed opportunity
- Tyler Allgeier fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 5.8 (would-be 14.2, would miss); justified (volatile result)
- Evan Hull: blank, no games with ARI yet, so no usage to project from — actual did not play; justified (did not play)
- Trey McBride 7 receptions, actual 7, hit
- Trey McBride 55 rec yds, actual 53, hit
- Trey McBride 10 longest reception, actual 26, miss [provisional tolerance]
- Trey McBride 15.9 fantasy points (PPR), actual 12.3, hit [provisional tolerance]
- Michael Wilson 5 receptions, actual 4, hit
- Michael Wilson 55 rec yds, actual 32, miss
- Michael Wilson 15 longest reception, actual 12, hit [provisional tolerance]
- Michael Wilson 13.6 fantasy points (PPR), actual 7.2, miss [provisional tolerance]
- Jalen Brooks: blank, only 1 game in his current ARI role, no reliable sample — actual receptions 2 (would-be 3, would hit); rec yds 30 (would-be 35, would hit); missed opportunity
- Kendrick Bourne 2 receptions, actual 5, miss
- Kendrick Bourne rec yds: blank, receiving yards swing too much week to week — actual rec yds 47 (would-be 30, would miss); justified (volatile result)
- Kendrick Bourne longest reception: blank, too few catches projected for a stable longest — actual longest reception 15 (would-be 15, would hit); missed opportunity
- Kendrick Bourne 6.5 fantasy points (PPR), actual 9.7, hit [provisional tolerance]
- Reggie Virgil: blank, only 1 game in his current ARI role, no reliable sample — actual did not play; justified (did not play)
- Teagan Quitoriano: blank, only 1 game in his current ARI role, no reliable sample — actual did not play; justified (did not play)

**Los Angeles Rams**
- LA Rams 24 team points, actual 16, miss
- LA Rams 1 team FG, actual 1, hit [provisional tolerance]
- LA Rams 2 team sacks, actual 0, miss
- LA Rams 415 team total yards, actual 286, miss
- Matthew Stafford 42 pass att, actual 33, miss
- Matthew Stafford 27 completions, actual 25, hit
- Matthew Stafford 295 pass yds, actual 222, miss
- Matthew Stafford 2 pass TDs, actual 2, hit [provisional tolerance]
- Matthew Stafford 1 INT, actual 0, hit [provisional tolerance]
- Matthew Stafford 17.4 fantasy points (PPR), actual 16.9, hit [provisional tolerance]
- Kyren Williams 18 rush att, actual 10, miss
- Kyren Williams 85 rush yds, actual 50, miss
- Kyren Williams 5 receptions, actual 3, miss
- Kyren Williams 40 rec yds, actual 17, miss
- Kyren Williams 120 rush+rec yds, actual 67, miss [provisional tolerance]
- Kyren Williams 20 longest reception, actual 7, miss [provisional tolerance]
- Kyren Williams 20 longest rush, actual 14, hit [provisional tolerance]
- Kyren Williams 24.9 fantasy points (PPR), actual 9.7, miss [provisional tolerance]
- Blake Corum 8 rush att, actual 9, hit
- Blake Corum 35 rush yds, actual 42, hit
- Blake Corum receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 18 (would-be 10, would hit); missed opportunity
- Blake Corum 40 rush+rec yds, actual 60, miss [provisional tolerance]
- Blake Corum longest rush: blank, too few carries projected for a stable longest — actual longest rush 13 (would-be 10, would hit); missed opportunity
- Blake Corum 7.4 fantasy points (PPR), actual 14.0, miss [provisional tolerance]
- Puka Nacua 9 receptions, actual 6, miss
- Puka Nacua 105 rec yds, actual 80, miss
- Puka Nacua 40 longest reception, actual 43, hit [provisional tolerance]
- Puka Nacua 22.8 fantasy points (PPR), actual 14.0, miss [provisional tolerance]
- Davante Adams 4 receptions, actual 3, hit
- Davante Adams 65 rec yds, actual 39, miss
- Davante Adams 20 longest reception, actual 16, hit [provisional tolerance]
- Davante Adams 14.3 fantasy points (PPR), actual 6.9, miss [provisional tolerance]
- Tyler Higbee 3 receptions, actual 4, hit
- Tyler Higbee 35 rec yds, actual 22, hit
- Tyler Higbee 20 longest reception, actual 7, miss [provisional tolerance]
- Tyler Higbee 7.6 fantasy points (PPR), actual 6.2, hit [provisional tolerance]
- Konata Mumpfield: blank, minor role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 15 (would-be 15, would hit); missed opportunity
- Kyren Williams anytime TD (69%), actual no TD, miss

**Arizona Cardinals at Los Angeles Rams: 37/71 hits (52%)** — LOG-tolerance and pick lines 24/46 (52%), provisional-tolerance lines 13/25. Blanks: 13 (6 justified, 7 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 4:25 PM ET | Los Angeles Chargers at Kansas City Chiefs
Final: Los Angeles Chargers 6, Kansas City Chiefs 22. Version scored: post-inactives.

**Game**
- Winner (straight up): Kansas City by 10.9, actual Kansas City Chiefs by 16, hit
- Winning margin: Kansas City by 10.9 (margin ±7), actual Kansas City Chiefs by 16, hit
- 1st-half leader: Kansas City by 5.5, actual Kansas City Chiefs by 16 (3-19), hit
- 1st-quarter leader: Kansas City by 2.6, actual Kansas City Chiefs by 6 (3-9), hit
- Total points: 48, actual 28, miss
- Half-time/full-time leader: Kansas City / Kansas City, actual Kansas City Chiefs / Kansas City Chiefs, hit
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (4% yes), actual no (3-0-3-0 / 9-10-0-3), hit
- Overtime: no (3% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: Kansas City (64%), actual Kansas City Chiefs, hit
- First TD scorer: Kenneth Walker III (36%), actual Kenneth Walker III (rushing touchdown, Kansas City Chiefs), hit
- Most rushing yards: Kenneth Walker III (88%), actual Kenneth Walker III 128, hit
- Most receiving yards: Travis Kelce (41%), actual Xavier Worthy 73, miss

**Los Angeles Chargers**
- LA Chargers 19 team points, actual 6, miss
- LA Chargers 2 team FGs, actual 2, hit [provisional tolerance]
- LA Chargers 1 team sack, actual 0, hit
- LA Chargers 295 team total yards, actual 259, hit
- Justin Herbert 29 pass att, actual 37, miss
- Justin Herbert 17 completions, actual 22, miss
- Justin Herbert 170 pass yds, actual 204, miss
- Justin Herbert 1 pass TD, actual 0, hit [provisional tolerance]
- Justin Herbert 1 INT, actual 1, hit [provisional tolerance]
- Justin Herbert 30 rush yds, actual 26, hit
- Justin Herbert 12.7 fantasy points (PPR), actual 8.8, hit [provisional tolerance]
- Omarion Hampton 14 rush att, actual 7, miss
- Omarion Hampton 50 rush yds, actual 18, miss
- Omarion Hampton receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 4 (would-be 1, would miss); rec yds 21 (would-be 10, would hit); missed opportunity
- Omarion Hampton 60 rush+rec yds, actual 39, miss [provisional tolerance]
- Omarion Hampton 15 longest rush, actual 4, miss [provisional tolerance]
- Omarion Hampton 10.5 fantasy points (PPR), actual 7.9, hit [provisional tolerance]
- Keaton Mitchell rush att / rush yds: blank, LAC projected to trail and lean on the pass, carries too volatile — actual rush att 2 (would-be 7, would miss); rush yds 4 (would-be 30, would miss); justified (volatile result)
- Keaton Mitchell 2 receptions, actual 0, miss
- Keaton Mitchell 15 rec yds, actual 0, hit
- Keaton Mitchell rush+rec yds: blank, components too volatile — actual rush+rec yds 4 (would-be 40, would miss); justified (volatile result)
- Keaton Mitchell longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 10, would hit); missed opportunity
- Keaton Mitchell fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 0.4 (would-be 8.0, would miss); justified (volatile result)
- Kimani Vidal rush att / rush yds: blank, LAC projected to trail and lean on the pass, carries too volatile — actual rush att 7 (would-be 4, would hit); rush yds 21 (would-be 20, would hit); missed opportunity
- Kimani Vidal 2 receptions, actual 3, hit
- Kimani Vidal 15 rec yds, actual 19, hit
- Kimani Vidal rush+rec yds: blank, components too volatile — actual rush+rec yds 40 (would-be 30, would hit); missed opportunity
- Kimani Vidal longest reception: blank, too few catches projected for a stable longest — actual longest reception 13 (would-be 10, would hit); missed opportunity
- Kimani Vidal fantasy points: blank, his main role stats can't be projected reliably — actual fantasy points 7.0 (would-be 6.6, would hit); missed opportunity
- Ladd McConkey 3 receptions, actual 1, miss
- Ladd McConkey 40 rec yds, actual 17, miss
- Ladd McConkey 20 longest reception, actual 17, hit [provisional tolerance]
- Ladd McConkey 8.2 fantasy points (PPR), actual 2.7, miss [provisional tolerance]
- Quentin Johnston 2 receptions, actual 1, hit
- Quentin Johnston 35 rec yds, actual 57, miss
- Quentin Johnston longest reception: blank, too few catches projected for a stable longest — actual longest reception 57 (would-be 15, would miss); justified (volatile result)
- Quentin Johnston 6.4 fantasy points (PPR), actual 6.7, hit [provisional tolerance]
- Oronde Gadsden II 3 receptions, actual 3, hit
- Oronde Gadsden II 25 rec yds, actual 17, hit
- Oronde Gadsden II 10 longest reception, actual 11, hit [provisional tolerance]
- Oronde Gadsden II 7.3 fantasy points (PPR), actual 4.7, hit [provisional tolerance]
- Charlie Kolar: blank, minor role (about 1 catch projected), too thin to call — actual receptions 3 (would-be 1, would miss); rec yds 20 (would-be 15, would hit); missed opportunity

**Kansas City Chiefs**
- Kansas City 30 team points, actual 22, miss
- Kansas City 2 team FGs, actual 3, hit [provisional tolerance]
- Kansas City 3 team sacks, actual 4, hit
- Kansas City 325 team total yards, actual 422, miss
- Patrick Mahomes 27 pass att, actual 30, hit
- Patrick Mahomes 17 completions, actual 23, miss
- Patrick Mahomes 185 pass yds, actual 272, miss
- Patrick Mahomes 2 pass TDs, actual 0, miss [provisional tolerance]
- Patrick Mahomes 0 INTs, actual 1, hit [provisional tolerance]
- Patrick Mahomes 14.4 fantasy points (PPR), actual 10.5, hit [provisional tolerance]
- Kenneth Walker III 24 rush att, actual 19, miss
- Kenneth Walker III 125 rush yds, actual 128, hit
- Kenneth Walker III 4 receptions, actual 2, miss
- Kenneth Walker III rec yds: blank, receiving yards swing too much week to week — actual rec yds 11 (would-be 25, would hit); missed opportunity
- Kenneth Walker III rush+rec yds: blank, components too volatile — actual rush+rec yds 139 (would-be 150, would hit); missed opportunity
- Kenneth Walker III 10 longest reception, actual 6, hit [provisional tolerance]
- Kenneth Walker III 40 longest rush, actual 33, hit [provisional tolerance]
- Kenneth Walker III 30.6 fantasy points (PPR), actual 27.9, hit [provisional tolerance]
- Emmett Johnson 4 rush att, actual 3, hit
- Emmett Johnson 15 rush yds, actual 6, hit
- Emmett Johnson receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 2 (would-be 1, would hit); rec yds 18 (would-be 10, would hit); missed opportunity
- Emmett Johnson 25 rush+rec yds, actual 24, hit [provisional tolerance]
- Emmett Johnson longest rush: blank, too few carries projected for a stable longest — actual longest rush 4 (would-be 5, would hit); missed opportunity
- Emmett Johnson 4.5 fantasy points (PPR), actual 4.4, hit [provisional tolerance]
- Travis Kelce 4 receptions, actual 4, hit
- Travis Kelce 55 rec yds, actual 53, hit
- Travis Kelce 35 longest reception, actual 24, miss [provisional tolerance]
- Travis Kelce 13.4 fantasy points (PPR), actual 9.3, hit [provisional tolerance]
- Xavier Worthy 4 receptions, actual 7, miss
- Xavier Worthy 40 rec yds, actual 73, miss
- Xavier Worthy 20 longest reception, actual 19, hit [provisional tolerance]
- Xavier Worthy 11.5 fantasy points (PPR), actual 14.3, hit [provisional tolerance]
- Noah Gray 2 receptions, actual 3, hit
- Noah Gray rec yds: blank, receiving yards swing too much week to week — actual rec yds 53 (would-be 20, would miss); justified (volatile result)
- Noah Gray longest reception: blank, too few catches projected for a stable longest — actual longest reception 31 (would-be 10, would miss); justified (volatile result)
- Noah Gray 5.9 fantasy points (PPR), actual 8.3, hit [provisional tolerance]
- Kenneth Walker III anytime TD (85%), actual 2 TD, hit

**Los Angeles Chargers at Kansas City Chiefs: 51/76 hits (67%)** — LOG-tolerance and pick lines 30/50 (60%), provisional-tolerance lines 21/26. Blanks: 17 (6 justified, 11 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## 4:25 PM ET | Buffalo Bills at Las Vegas Raiders
Final: Buffalo Bills 33, Las Vegas Raiders 30. Version scored: post-inactives.

**Game**
- Winner (straight up): Las Vegas by 1.5, actual Buffalo Bills by 3, miss
- Winning margin: Las Vegas by 1.5 (margin ±7), actual Buffalo Bills by 3, hit
- 1st-half leader: Las Vegas by 0.7, actual tied 13-13, miss
- 1st-quarter leader: even (projected margin 0.3), actual Las Vegas Raiders by 4 (3-7), miss
- Total points: 51, actual 63, miss
- Half-time/full-time leader: Las Vegas / Las Vegas, actual Tie / Buffalo Bills, miss
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (4% yes), actual no (3-10-10-10 / 7-6-0-17), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: Buffalo (52%), actual Las Vegas Raiders, miss
- First TD scorer: James Cook (24%), actual Ashton Jeanty (rushing touchdown, Las Vegas Raiders), miss
- Most rushing yards: James Cook (64%), actual James Cook III 95, hit
- Most receiving yards: Brock Bowers (65%), actual Tre Tucker 97, miss

**Buffalo Bills**
- Buffalo 25 team points, actual 33, miss
- Buffalo 1 team FG, actual 4, miss [provisional tolerance]
- Buffalo 1 team sack, actual 0, hit
- Buffalo 360 team total yards, actual 345, hit
- Josh Allen 28 pass att, actual 33, miss
- Josh Allen 18 completions, actual 23, miss
- Josh Allen 220 pass yds, actual 255, miss
- Josh Allen 1 pass TD, actual 2, hit [provisional tolerance]
- Josh Allen 0 INTs, actual 0, hit [provisional tolerance]
- Josh Allen 45 rush yds, actual 1, miss
- Josh Allen 19.5 fantasy points (PPR), actual 18.3, hit [provisional tolerance]
- James Cook 19 rush att, actual 22, hit
- James Cook 95 rush yds, actual 95, hit
- James Cook receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 3 (would-be 1, would miss); rec yds 58 (would-be 10, would miss); justified (volatile result)
- James Cook 100 rush+rec yds, actual 153, miss [provisional tolerance]
- James Cook 25 longest rush, actual 13, miss [provisional tolerance]
- James Cook 20.0 fantasy points (PPR), actual 24.3, hit [provisional tolerance]
- Khalil Shakir 3 receptions, actual 4, hit
- Khalil Shakir 40 rec yds, actual 34, hit
- Khalil Shakir 20 longest reception, actual 16, hit [provisional tolerance]
- Khalil Shakir 9.0 fantasy points (PPR), actual 13.4, hit [provisional tolerance]
- Dalton Kincaid 3 receptions, actual 7, miss
- Dalton Kincaid rec yds: blank, receiving yards swing too much week to week — actual rec yds 38 (would-be 40, would hit); missed opportunity
- Dalton Kincaid 25 longest reception, actual 14, miss [provisional tolerance]
- Dalton Kincaid 7.7 fantasy points (PPR), actual 10.8, hit [provisional tolerance]
- Keon Coleman 2 receptions, actual 4, miss
- Keon Coleman rec yds: blank, receiving yards swing too much week to week — actual rec yds 59 (would-be 35, would miss); justified (volatile result)
- Keon Coleman longest reception: blank, too few catches projected for a stable longest — actual longest reception 21 (would-be 20, would hit); missed opportunity
- Keon Coleman 7.6 fantasy points (PPR), actual 15.9, miss [provisional tolerance]
- DJ Moore 2 receptions, did not play
- DJ Moore rec yds: blank, receiving yards swing too much week to week — actual did not play; justified (did not play)
- DJ Moore longest reception: blank, too few catches projected for a stable longest — actual did not play; justified (did not play)
- DJ Moore 7.2 fantasy points (PPR), did not play
- Ty Johnson 2 receptions, actual 2, hit
- Ty Johnson rec yds: blank, receiving yards swing too much week to week — actual rec yds 24 (would-be 20, would hit); missed opportunity
- Ty Johnson longest reception: blank, too few catches projected for a stable longest — actual longest reception 14 (would-be 30, would miss); justified (volatile result)
- Ty Johnson 4.8 fantasy points (PPR), actual 4.7, hit [provisional tolerance]
- Skyler Bell: blank, only 1 game in his current BUF role, no reliable sample — actual receptions 0 (would-be 1, would hit); rec yds 0 (would-be 20, would miss); missed opportunity
- Josh Palmer: blank, minor role (about 1 catch projected), too thin to call — actual did not play; justified (did not play)
- James Cook anytime TD (76%), actual 1 TD, hit

**Las Vegas Raiders**
- Las Vegas 26 team points, actual 30, hit
- Las Vegas 1 team FG, actual 3, miss [provisional tolerance]
- Las Vegas 2 team sacks, actual 2, hit
- Las Vegas 305 team total yards, actual 378, miss
- Kirk Cousins 35 pass att, actual 41, miss
- Kirk Cousins 22 completions, actual 23, hit
- Kirk Cousins 220 pass yds, actual 313, miss
- Kirk Cousins 2 pass TDs, actual 2, hit [provisional tolerance]
- Kirk Cousins 0 INTs, actual 1, hit [provisional tolerance]
- Kirk Cousins 17.4 fantasy points (PPR), actual 18.5, hit [provisional tolerance]
- Ashton Jeanty 17 rush att, actual 10, miss
- Ashton Jeanty 60 rush yds, actual 22, miss
- Ashton Jeanty 4 receptions, actual 4, hit
- Ashton Jeanty 35 rec yds, actual 36, hit
- Ashton Jeanty 90 rush+rec yds, actual 58, miss [provisional tolerance]
- Ashton Jeanty 25 longest reception, actual 15, hit [provisional tolerance]
- Ashton Jeanty 10 longest rush, actual 8, hit [provisional tolerance]
- Ashton Jeanty 20.4 fantasy points (PPR), actual 15.8, hit [provisional tolerance]
- Mike Washington Jr. 5 rush att, actual 9, miss
- Mike Washington Jr. 25 rush yds, actual 43, miss
- Mike Washington Jr. receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 7 (would-be 5, would hit); missed opportunity
- Mike Washington Jr. 30 rush+rec yds, actual 50, miss [provisional tolerance]
- Mike Washington Jr. longest rush: blank, too few carries projected for a stable longest — actual longest rush 18 (would-be 10, would hit); missed opportunity
- Mike Washington Jr. 4.2 fantasy points (PPR), actual 6.0, hit [provisional tolerance]
- Brock Bowers 7 receptions, actual 4, miss
- Brock Bowers 95 rec yds, actual 70, miss
- Brock Bowers 25 longest reception, actual 29, hit [provisional tolerance]
- Brock Bowers 21.6 fantasy points (PPR), actual 11.0, miss [provisional tolerance]
- Tre Tucker 3 receptions, actual 5, miss
- Tre Tucker 45 rec yds, actual 97, miss
- Tre Tucker 25 longest reception, actual 44, miss [provisional tolerance]
- Tre Tucker 9.3 fantasy points (PPR), actual 26.7, miss [provisional tolerance]
- Michael Mayer 3 receptions, actual 7, miss
- Michael Mayer 30 rec yds, actual 95, miss
- Michael Mayer 15 longest reception, actual 28, miss [provisional tolerance]
- Michael Mayer 7.3 fantasy points (PPR), actual 16.5, miss [provisional tolerance]
- Malik Benson: blank, only 2 games in his current LV role, no reliable sample — actual did not play; justified (did not play)
- Jalen Nailor: blank, minor role (about 1 catch projected), too thin to call — actual receptions 1 (would-be 1, would hit); rec yds 9 (would-be 10, would hit); missed opportunity
- Ashton Jeanty anytime TD (68%), actual 1 TD, hit
- Brock Bowers anytime TD (55%), actual no TD, miss

**Buffalo Bills at Las Vegas Raiders: 36/78 hits (46%)** — LOG-tolerance and pick lines 20/49 (41%), provisional-tolerance lines 16/29. Blanks: 14 (7 justified, 7 missed opportunity, 0 by necessity). Lines on players who did not play: 2.

## 8:20 PM ET (SNF) | Dallas Cowboys at Green Bay Packers
Final: Dallas Cowboys 13, Green Bay Packers 23. Version scored: post-inactives.

**Game**
- Winner (straight up): Green Bay by 0.6, actual Green Bay Packers by 10, hit
- Winning margin: Green Bay by 0.6 (margin ±7), actual Green Bay Packers by 10, miss
- 1st-half leader: even (projected margin 0.3), actual Green Bay Packers by 17 (0-17), miss
- 1st-quarter leader: even (projected margin 0.1), actual Green Bay Packers by 7 (0-7), miss
- Total points: 47, actual 36, miss
- Half-time/full-time leader: Green Bay / Green Bay, actual Green Bay Packers / Green Bay Packers, hit
- Both teams score points: yes (99%), actual yes, hit
- Both teams score in every quarter: no (3% yes), actual no (0-0-7-6 / 7-10-3-3), hit
- Overtime: no (4% yes), actual no, hit
- Defensive or special-teams TD: no (7% yes), actual no, hit
- First team to score a TD: Dallas (53%), actual Green Bay Packers, miss
- First TD scorer: Javonte Williams (19%), actual Matthew Golden (passing touchdown, Green Bay Packers), miss
- Most rushing yards: Javonte Williams (53%), actual Javonte Williams 41, hit
- Most receiving yards: CeeDee Lamb (39%), actual Matthew Golden 104, miss

**Dallas Cowboys**
- Dallas 23 team points, actual 13, miss
- Dallas 1 team FG, actual 0, hit [provisional tolerance]
- Dallas 2 team sacks, actual 3, hit
- Dallas 295 team total yards, actual 303, hit
- Dak Prescott 34 pass att, actual 54, miss
- Dak Prescott 22 completions, actual 34, miss
- Dak Prescott 220 pass yds, actual 258, miss
- Dak Prescott 2 pass TDs, actual 1, hit [provisional tolerance]
- Dak Prescott 1 INT, actual 2, hit [provisional tolerance]
- Dak Prescott 13.4 fantasy points (PPR), actual 11.0, hit [provisional tolerance]
- Javonte Williams 13 rush att, actual 11, hit
- Javonte Williams 50 rush yds, actual 41, hit
- Javonte Williams 3 receptions, actual 2, hit
- Javonte Williams 20 rec yds, actual 9, hit
- Javonte Williams 65 rush+rec yds, actual 50, hit [provisional tolerance]
- Javonte Williams 5 longest reception, actual 9, hit [provisional tolerance]
- Javonte Williams 15 longest rush, actual 8, hit [provisional tolerance]
- Javonte Williams 15.5 fantasy points (PPR), actual 13.0, hit [provisional tolerance]
- Tyler Goodson: blank, only 2 games in his current DAL role, no reliable sample — actual rush att 2 (would-be 3, would hit); rush yds 0 (would-be 10, would hit); receptions 1 (would-be 1, would hit); rec yds 9 (would-be 5, would hit); missed opportunity
- CeeDee Lamb 6 receptions, actual 9, miss
- CeeDee Lamb 75 rec yds, actual 70, hit
- CeeDee Lamb 25 longest reception, actual 17, hit [provisional tolerance]
- CeeDee Lamb 17.0 fantasy points (PPR), actual 16.0, hit [provisional tolerance]
- George Pickens 4 receptions, actual 6, miss
- George Pickens 55 rec yds, actual 73, miss
- George Pickens 15 longest reception, actual 21, hit [provisional tolerance]
- George Pickens 12.2 fantasy points (PPR), actual 13.3, hit [provisional tolerance]
- Ryan Flournoy 3 receptions, actual 7, miss
- Ryan Flournoy 35 rec yds, actual 40, hit
- Ryan Flournoy 15 longest reception, actual 11, hit [provisional tolerance]
- Ryan Flournoy 8.1 fantasy points (PPR), actual 17.0, miss [provisional tolerance]
- Jake Ferguson 3 receptions, actual 2, hit
- Jake Ferguson 20 rec yds, actual 13, hit
- Jake Ferguson 10 longest reception, actual 7, hit [provisional tolerance]
- Jake Ferguson 6.2 fantasy points (PPR), actual 3.3, hit [provisional tolerance]
- Emari Demercado: blank, only 1 game in his current DAL role, no reliable sample — actual did not play; justified (did not play)
- Javonte Williams anytime TD (62%), actual 1 TD, hit

**Green Bay Packers**
- Green Bay 24 team points, actual 23, hit
- Green Bay 1 team FG, actual 3, miss [provisional tolerance]
- Green Bay 1 team sack, actual 1, hit
- Green Bay 325 team total yards, actual 318, hit
- Jordan Love 30 pass att, actual 41, miss
- Jordan Love 19 completions, actual 23, miss
- Jordan Love 230 pass yds, actual 276, miss
- Jordan Love 2 pass TDs, actual 1, hit [provisional tolerance]
- Jordan Love 0 INTs, actual 1, hit [provisional tolerance]
- Jordan Love 17.3 fantasy points (PPR), actual 20.2, hit [provisional tolerance]
- MarShawn Lloyd 10 rush att, actual 8, hit
- MarShawn Lloyd 40 rush yds, actual 10, miss
- MarShawn Lloyd 2 receptions, actual 0, miss
- MarShawn Lloyd rec yds: blank, receiving yards swing too much week to week — actual rec yds 0 (would-be 10, would hit); missed opportunity
- MarShawn Lloyd rush+rec yds: blank, components too volatile — actual rush+rec yds 10 (would-be 50, would miss); justified (volatile result)
- MarShawn Lloyd longest reception: blank, too few catches projected for a stable longest — actual longest reception 0 (would-be 10, would hit); missed opportunity
- MarShawn Lloyd 10 longest rush, actual 4, hit [provisional tolerance]
- MarShawn Lloyd 10.1 fantasy points (PPR), actual 1.0, miss [provisional tolerance]
- Kaleb Johnson 9 rush att, actual 1, miss
- Kaleb Johnson 40 rush yds, actual -2, miss
- Kaleb Johnson receptions / rec yds: blank, minor target role (about 1 catch projected), too thin to call — actual receptions 0 (would-be 0, would hit); rec yds 0 (would-be 5, would hit); missed opportunity
- Kaleb Johnson 40 rush+rec yds, actual -2, miss [provisional tolerance]
- Kaleb Johnson 20 longest rush, actual -2, miss [provisional tolerance]
- Kaleb Johnson 5.8 fantasy points (PPR), actual -0.2, miss [provisional tolerance]
- Pierre Strong: blank, only 1 game in his current GB role, no reliable sample — actual rush att 11 (would-be 5, would miss); rush yds 28 (would-be 20, would hit); receptions 5 (would-be 3, would miss); rec yds 39 (would-be 20, would miss); justified (volatile result)
- Christian Watson 4 receptions, actual 3, hit
- Christian Watson rec yds: blank, few catches with big-play dependence, yards per catch unstable — actual rec yds 64 (would-be 70, would hit); missed opportunity
- Christian Watson 40 longest reception, actual 28, miss [provisional tolerance]
- Christian Watson 15.0 fantasy points (PPR), actual 9.4, miss [provisional tolerance]
- Matthew Golden 4 receptions, actual 6, miss
- Matthew Golden 65 rec yds, actual 104, miss
- Matthew Golden 50 longest reception, actual 37, miss [provisional tolerance]
- Matthew Golden 14.8 fantasy points (PPR), actual 22.4, miss [provisional tolerance]
- Tucker Kraft 3 receptions, actual 5, miss
- Tucker Kraft 35 rec yds, actual 37, hit
- Tucker Kraft 20 longest reception, actual 14, hit [provisional tolerance]
- Tucker Kraft 9.7 fantasy points (PPR), actual 8.7, hit [provisional tolerance]
- Matthew Golden anytime TD (52%), actual 1 TD, hit

**Dallas Cowboys at Green Bay Packers: 46/81 hits (57%)** — LOG-tolerance and pick lines 25/50 (50%), provisional-tolerance lines 21/31. Blanks: 8 (3 justified, 5 missed opportunity, 0 by necessity). Lines on players who did not play: 0.

## Totals (12 games: post-inactives for 11, frozen for Houston Texans at Jacksonville Jaguars)

| group | stat | hits/n | rate | tolerance |
|---|---|---|---|---|
| game | winner | 6/12 | 50% | LOG.md |
| game | margin | 7/12 | 58% | LOG.md |
| game | 1st-half leader | 6/12 | 50% | pick right/wrong |
| game | 1st-quarter leader | 5/12 | 42% | pick right/wrong |
| game | total | 5/12 | 42% | LOG.md |
| game | HT/FT leader | 5/12 | 42% | pick right/wrong |
| game | both teams score | 12/12 | 100% | pick right/wrong |
| game | both score every quarter | 12/12 | 100% | pick right/wrong |
| game | overtime | 11/12 | 92% | pick right/wrong |
| game | def/ST TD | 11/12 | 92% | pick right/wrong |
| game | first TD team | 7/12 | 58% | pick right/wrong |
| game | first TD scorer | 1/12 | 8% | pick right/wrong |
| game | most rushing yds | 7/11 | 64% | pick right/wrong |
| game | most receiving yds | 2/12 | 17% | pick right/wrong |
| team | team points | 9/24 | 38% | LOG.md |
| team | team FGs | 15/24 | 62% | provisional |
| team | team sacks | 12/24 | 50% | LOG.md |
| team | team total yards | 9/24 | 38% | LOG.md |
| player | pass att | 8/20 | 40% | LOG.md |
| player | completions | 10/20 | 50% | LOG.md |
| player | pass yds | 6/20 | 30% | LOG.md |
| player | pass TD | 16/20 | 80% | provisional |
| player | INT | 19/20 | 95% | provisional |
| player | rush att | 16/30 | 53% | LOG.md |
| player | rush yds | 17/34 | 50% | LOG.md |
| player | receptions | 52/109 | 48% | LOG.md |
| player | rec yds | 37/88 | 42% | LOG.md |
| player | rush+rec yds | 8/24 | 33% | provisional |
| player | longest rush | 18/22 | 82% | provisional |
| player | longest reception | 50/72 | 69% | provisional |
| player | fantasy points | 71/137 | 52% | provisional |
| player | anytime TD | 9/18 | 50% | pick right/wrong |

- Game-level props: 97/167 (58%)
- Team lines: 45/96 (47%)
- Player lines: 337/634 (53%)
- LOG-tolerance numeric lines only: 188/417 (45%)
- Provisional-tolerance lines: 197/319 (62%)
- Pick lines (winner, leaders, yes/no, first/most, anytime TD): 94/161 (58%)
- **Overall: 479/897 (53%)**
- Blanks: 158 (60 justified, 98 missed opportunity, 0 blank by necessity). Lines on players who did not play: 10 (Cam Skattebo, Gunnar Helm and DJ Moore were in the post-inactives file but did not play).

## Frozen (Sat 11:40 PM) vs post-inactives (Sun 11:49 AM), same 11 games

| stat | frozen | post-inactives |
|---|---|---|
| winner | 5/11 (45%) | 6/11 (55%) |
| margin | 5/11 (45%) | 6/11 (55%) |
| 1st-half leader | 5/11 (45%) | 6/11 (55%) |
| 1st-quarter leader | 5/11 (45%) | 5/11 (45%) |
| total | 4/11 (36%) | 5/11 (45%) |
| HT/FT leader | 4/11 (36%) | 5/11 (45%) |
| both teams score | 11/11 (100%) | 11/11 (100%) |
| both score every quarter | 11/11 (100%) | 11/11 (100%) |
| overtime | 10/11 (91%) | 10/11 (91%) |
| def/ST TD | 10/11 (91%) | 10/11 (91%) |
| first TD team | 7/11 (64%) | 7/11 (64%) |
| first TD scorer | 1/11 (9%) | 1/11 (9%) |
| most rushing yds | 7/10 (70%) | 7/10 (70%) |
| most receiving yds | 3/11 (27%) | 2/11 (18%) |
| team points | 9/22 (41%) | 9/22 (41%) |
| team FGs | 13/22 (59%) | 13/22 (59%) |
| team sacks | 12/22 (55%) | 12/22 (55%) |
| team total yards | 8/22 (36%) | 9/22 (41%) |
| pass att | 6/18 (33%) | 7/18 (39%) |
| completions | 9/18 (50%) | 9/18 (50%) |
| pass yds | 5/18 (28%) | 5/18 (28%) |
| pass TD | 14/18 (78%) | 15/18 (83%) |
| INT | 17/18 (94%) | 17/18 (94%) |
| rush att | 15/26 (58%) | 15/28 (54%) |
| rush yds | 15/30 (50%) | 17/32 (53%) |
| receptions | 42/91 (46%) | 44/96 (46%) |
| rec yds | 35/75 (47%) | 34/77 (44%) |
| rush+rec yds | 6/21 (29%) | 7/22 (32%) |
| longest rush | 15/19 (79%) | 17/21 (81%) |
| longest reception | 43/62 (69%) | 45/64 (70%) |
| fantasy points | 60/117 (51%) | 65/122 (53%) |
| anytime TD | 8/16 (50%) | 9/17 (53%) |
| **all lines** | 420/788 (53%) | 441/810 (54%) |

Lines that differ between the two files: 235 only in post-inactives, 201 only in frozen. Blanks: frozen 135, post-inactives 145. Did-not-play lines: frozen 8, post-inactives 10.
Changed lines only: post-inactives 104/208 hit vs frozen 83/186.
