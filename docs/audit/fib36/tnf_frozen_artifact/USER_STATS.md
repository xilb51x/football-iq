# Week 14 projections (Thu Dec 10, 2026) — games in kickoff order (ET); finished games dropped
LEGACY CONSERVATIVE NUMBERS (Oct 25 2026 publish_conservative; Fix F Dec 5 2026 relabel): the second number in each cell is the THRESHOLDS.md conservative number, NOT the dashboard prediction. The dashboard floor / prediction / ceiling are the model range (10th percentile / model median x football factors / 90th percentile, Nov 30 2026 rule): see PUBLISHED.json and PUBLISHED_MEDIANS.md. This file does not feed the TD model (US.pkl is built from the volume-model medians before this rewrite).
Window rebuild (tnf, inactives pulled 2026-12-10 18:46 ET): MIN at NE re-projected from scratch with official inactives; other games unchanged from their last published build.
Built from 2026 game data only. Format is **floor / median**: floor ≈ a bad-script game (about the 20th percentile), median = most likely. Players listed are confirmed on current active rosters and not ruled out. Every median here is the published THRESHOLDS.md number, and anything THRESHOLDS.md leaves blank (Questionable players, small samples, volatile roles) is blank here too, with the reason listed under each team.
## Thu 8:15 PM ET | Minnesota Vikings at New England Patriots
The model expects a close game where either script is live; projected MIN 22, NE 24. Main reasons: K.Cousins faces a pass-rush mismatch; T.DeVito faces a pass-rush mismatch. Treat both scripts as the base case.

**Game:** total points 46 | winning margin: New England by 2.3 | first team to score a TD: New England (50%)
**Most rushing yards:** Rhamondre Stevenson (58%) | **Most receiving yards:** Justin Jefferson (71%)


| Team | Points | Field goals (floor / median) | Sacks by defense (floor / median) | Pass yds (median) | Rush yds (median) | Total yards (floor / median) |
|---|---|---|---|---|---|---|
| MIN | 9 | 0 / 0 | 2 / 2 | 210 | 75 | 190 / 190 |
| NE | 9 | 0 / 0 | 0 / 0 | 160 | 125 | 185 / 185 |

**MIN**

| Player | Pass att | Comp | Pass yds | Pass TD | INT | Rush att | Rush yds | Rec | Rec yds | Rush+rec yds |
|---|---|---|---|---|---|---|---|---|---|---|
| K.Cousins | 24 / 24 | 14 / 14 | 145 / 145 | 0 / 0 | 0 / 0 | — | — | — | — | — |
| Aaron Jones | — | — | — | — | — | blank | blank | 0 / 0 | blank | blank |
| Jordan Mason | — | — | — | — | — | 5 / 5 | 20 / 20 | 0 / 0 | 0 / 0 | 20 / 20 |
| Justin Jefferson | — | — | — | — | — | — | — | 3 / 3 | 15 / 15 | 20 / 20 |
| T.J. Hockenson | — | — | — | — | — | — | — | 0 / 0 | 5 / 5 | 5 / 5 |
| Tai Felton | — | — | — | — | — | — | — | 0 / 0 | 5 / 5 | 5 / 5 |
| Gavin Bartholomew | — | — | — | — | — | — | — | 0 / 0 | 0 / 0 | — |


Blanks (MIN): Aaron Jones (rush att, rush yds): MIN projected to trail and lean on the pass, carries too volatile; Aaron Jones (rec yds): receiving yards swing too much week to week; Aaron Jones (rush+rec yds): components too volatile
**NE**

| Player | Pass att | Comp | Pass yds | Pass TD | INT | Rush att | Rush yds | Rec | Rec yds | Rush+rec yds |
|---|---|---|---|---|---|---|---|---|---|---|
| T.DeVito | 18 / 18 | 10 / 10 | 95 / 95 | 0 / 0 | 0 / 0 | 2 / 2 | 10 / 10 | — | — | — |
| Rhamondre Stevenson | — | — | — | — | — | 7 / 7 | 10 / 10 | 1 / 1 | blank | blank |
| Corey Kiner | — | — | — | — | — | 5 / 5 | 10 / 10 | 0.0 / 0 | 0 / 0 | 10 / 10 |
| DeMario Douglas | — | — | — | — | — | — | — | 0 / 0 | 0 / 0 | 0 / 0 |
| Mack Hollins | — | — | — | — | — | — | — | 1 / 1 | 10 / 10 | 15 / 15 |
| Romeo Doubs | — | — | — | — | — | — | — | 0 / 0 | 0 / 0 | 0 / 0 |
| Hunter Henry | — | — | — | — | — | — | — | 0 / 0 | 5 / 5 | 5 / 5 |
| Eli Raridon | — | — | — | — | — | — | — | 0 / 0 | 0 / 0 | — |
| Lan Larison | blank | blank | blank | blank | blank | blank | blank | blank | blank | blank |
| Efton Chism III | — | — | — | — | — | — | — | 0.0 / 0 | 0 / 0 | — |


Blanks (NE): Rhamondre Stevenson (rec yds): receiving yards swing too much week to week; Rhamondre Stevenson (rush+rec yds): components too volatile; Lan Larison: only 2 games in his current NE role, no reliable sample